"""Google Store Certified Refurbished Pixel collector (zero-proxy direct).

Tracks official Google Store Certified Refurbished Pixel phones in:
  - US (store.google.com/us/magazine/refurbished_devices?hl=en-US)
  - JP (store.google.com/jp/magazine/refurbished_devices?hl=ja)

Auto-discovers every `refurbished_*` configurator slug from each region's
official magazine hub, parses the structured `AF_initDataCallback` (`ds:3`)
payload for every SKU (model/style, storage, color, connectivity, carrier,
exact local price, and live stock status).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
import json
import math
import re
from typing import Any

from curl_cffi import requests

from collector.common import now_iso

REGIONS: tuple[dict[str, str], ...] = (
    {
        "code": "US",
        "name": "美国",
        "nameEn": "United States",
        "flag": "🇺🇸",
        "currency": "USD",
        "hl": "en-US",
        "pathPrefix": "us",
        "taxNote": "不含州消费税",
        "hubUrl": "https://store.google.com/us/magazine/refurbished_devices?hl=en-US",
    },
    {
        "code": "JP",
        "name": "日本",
        "nameEn": "Japan",
        "flag": "🇯🇵",
        "currency": "JPY",
        "hl": "ja",
        "pathPrefix": "jp",
        "taxNote": "含消费税",
        "hubUrl": "https://store.google.com/jp/magazine/refurbished_devices?hl=ja",
    },
)

REFURB_SLUG_RE = re.compile(r"/(?:product|config)/(refurbished_[a-z0-9_]+)", re.I)

COLOR_LABELS: dict[str, str] = {
    "obsidian": "曜石黑",
    "hazel": "雾灰色",
    "porcelain": "瓷白色",
    "rose": "玫瑰粉",
    "rose quartz": "石英粉",
    "mint": "薄荷绿",
    "bay": "海湾蓝",
    "iris": "鸢尾紫",
    "peony": "牡丹粉",
    "wintergreen": "冬青绿",
    "aloe": "芦荟绿",
    "charcoal": "炭黑色",
    "snow": "雪白色",
    "coral": "珊瑚红",
    "sea": "海蓝色",
    "lemongrass": "柠檬草",
}


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\xa0", " ")).strip()


def _format_storage(raw: Any) -> str:
    s = _clean_text(raw)
    m = re.search(r"(\d+(?:\.\d+)?)\s*(gb|tb)\b", s, re.I)
    if not m:
        return s
    return f"{m.group(1)} {m.group(2).upper()}"


def _format_color(raw: Any) -> str:
    s = _clean_text(raw)
    if not s:
        return ""
    zh = COLOR_LABELS.get(s.lower())
    return f"{zh}" if zh else s


def _format_model_from_slug(slug: str) -> str:
    s = re.sub(r"^refurbished_", "", slug.lower()).strip("_")
    tokens = s.split("_")
    out: list[str] = []
    for tok in tokens:
        if tok in {"pro", "xl", "fold"}:
            out.append(tok.upper() if tok == "xl" else tok.title())
        elif re.fullmatch(r"\d+a", tok):
            out.append(tok.lower())
        else:
            out.append(tok.title())
    return " ".join(out)


def _normalize_model_label(style_attr: str, title: str, slug: str) -> str:
    raw = _clean_text(style_attr)
    if raw:
        raw = re.sub(r"^Google\s+", "", raw, flags=re.I)
        return raw
    m = re.search(r"(Pixel\s+\d+a?(?:\s+(?:Pro\s+XL|Pro\s+Fold|Pro|XL|Fold))?)", title, re.I)
    if m:
        return _clean_text(m.group(1))
    return _format_model_from_slug(slug)


def parse_hub_slugs(page_html: str) -> list[str]:
    """Extract unique `refurbished_*` slugs from Google Store refurbished_devices hub HTML."""
    found: list[str] = []
    seen: set[str] = set()
    for match in REFURB_SLUG_RE.finditer(page_html or ""):
        slug = match.group(1).lower()
        if slug in seen:
            continue
        seen.add(slug)
        found.append(slug)
    return found


def extract_ds3_payload(page_html: str) -> Any | None:
    """Safely extract `AF_initDataCallback` payload for `key: 'ds:3'` via raw_decode."""
    for match in re.finditer(r"AF_initDataCallback\(\{", page_html or ""):
        # Inspect small prefix for ds:3 key before attempting full JSON parse
        prefix = page_html[match.start() : match.start() + 120]
        if "key: 'ds:3'" not in prefix and 'key:"ds:3"' not in prefix and "key: \"ds:3\"" not in prefix:
            continue
        data_idx = page_html.find("data:", match.start())
        if data_idx < 0 or data_idx - match.start() > 160:
            continue
        start = data_idx + 5
        while start < len(page_html) and page_html[start].isspace():
            start += 1
        try:
            obj, _ = json.JSONDecoder().raw_decode(page_html, start)
            return obj
        except ValueError:
            continue
    return None


def parse_config_page_skus(
    page_html: str,
    *,
    region: dict[str, str],
    slug: str,
    source_url: str,
    observed_at: str | None = None,
) -> list[dict[str, Any]]:
    """Parse all Pixel refurbished SKUs (in-stock & out-of-stock) from Google Store HTML."""
    data = extract_ds3_payload(page_html)
    if data is None:
        return []
    stamp = observed_at or now_iso()
    code = region["code"]
    default_cur = region["currency"]
    items: list[dict[str, Any]] = []
    seen_skus: set[str] = set()

    def walk(node: Any) -> None:
        if not isinstance(node, list):
            return
        if (
            len(node) >= 5
            and isinstance(node[0], str)
            and node[0].startswith("_")
            and isinstance(node[1], str)
            and isinstance(node[3], list)
            and len(node[3]) >= 7
            and isinstance(node[3][4], list)
            and node[3][4]
            and isinstance(node[3][4][0], list)
            and len(node[3][4][0]) >= 2
        ):
            sku_code = _clean_text(node[0])
            if sku_code and sku_code not in seen_skus:
                seen_skus.add(sku_code)
                title = _clean_text(node[1])
                price_pair = node[3][4][0]
                cur = str(price_pair[0] or default_cur).upper()
                raw_amt = price_pair[1]
                try:
                    amount = float(raw_amt)
                except (TypeError, ValueError):
                    amount = -1.0
                if re.fullmatch(r"[A-Z]{3}", cur) and math.isfinite(amount) and amount > 0:
                    stock_flag = node[3][5]
                    stock_label = _clean_text(node[3][6])
                    in_stock = stock_flag == 1 and stock_label.lower() not in {"out of stock", "在庫なし", "sold out"}
                    attrs: dict[str, str] = {}
                    if isinstance(node[4], list):
                        for entry in node[4]:
                            if isinstance(entry, list) and len(entry) >= 3 and isinstance(entry[1], str):
                                attrs[entry[1]] = _clean_text(entry[2])
                    model_label = _normalize_model_label(attrs.get("Style", ""), title, slug)
                    storage = _format_storage(attrs.get("Capacity", ""))
                    color = _format_color(attrs.get("Color", ""))
                    conn_raw = attrs.get("Connectivity", "")
                    connectivity = "mmWave" if "mmwave" in conn_raw.lower() else ""
                    model_attr = attrs.get("Model", "")
                    if model_attr.lower() == "fi":
                        carrier = "Google Fi"
                    elif model_attr.lower() in {"unlocked", "ロック解除済み", ""}:
                        carrier = "无锁版"
                    else:
                        carrier = model_attr
                    items.append({
                        "id": f"{code}:{sku_code}",
                        "countryCode": code,
                        "countryName": region["name"],
                        "flag": region["flag"],
                        "slug": slug,
                        "skuCode": sku_code,
                        "title": title,
                        "modelLabel": model_label,
                        "storage": storage,
                        "color": color,
                        "connectivity": connectivity,
                        "carrier": carrier,
                        "inStock": in_stock,
                        "stockText": "有货" if in_stock else "缺货",
                        "amount": amount,
                        "currency": cur,
                        "taxNote": region["taxNote"],
                        "productUrl": source_url,
                        "sourceUrl": source_url,
                        "observedAt": stamp,
                    })
        for child in node:
            walk(child)

    walk(data)
    return items


def _fetch_region(
    region: dict[str, str],
    *,
    previous_region: dict[str, Any] | None = None,
    previous_items: list[dict[str, Any]] | None = None,
    emit=lambda m: None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    code = region["code"]
    observed = now_iso()
    hub_url = region["hubUrl"]
    last_err = None
    slugs: list[str] = []

    with requests.Session(impersonate="chrome", trust_env=False) as session:
        for _ in range(1, 3):
            try:
                resp = session.get(hub_url, timeout=18, allow_redirects=True, headers={"Cache-Control": "no-cache"})
                if resp.status_code != 200:
                    last_err = f"hub HTTP {resp.status_code}"
                    continue
                slugs = parse_hub_slugs(resp.text)
                break
            except Exception as err:
                last_err = type(err).__name__

        if not slugs:
            preserved = copy.deepcopy(previous_items or [])
            prev_meta = copy.deepcopy(previous_region or {})
            emit(f"Pixel 官翻 {code} 抓取失败：{last_err or 'no_slugs'}")
            return {
                "code": code,
                "name": region["name"],
                "nameEn": region["nameEn"],
                "flag": region["flag"],
                "currency": region["currency"],
                "status": "error",
                "pageCount": prev_meta.get("pageCount", 0),
                "count": len(preserved),
                "inStockCount": sum(1 for it in preserved if it.get("inStock")),
                "hubUrl": hub_url,
                "errorReason": f"抓取失败（{last_err or 'no_slugs'}）" + ("，暂保留上次数据" if preserved else ""),
                "observedAt": prev_meta.get("observedAt") or observed,
                "lastCheckedAt": observed,
            }, preserved

        items: list[dict[str, Any]] = []
        failed_slugs: list[str] = []
        for slug in slugs:
            url = f"https://store.google.com/{region['pathPrefix']}/config/{slug}?hl={region['hl']}"
            parsed: list[dict[str, Any]] = []
            ok = False
            for _ in range(1, 3):
                try:
                    rp = session.get(url, timeout=18, allow_redirects=True, headers={"Cache-Control": "no-cache"})
                    if rp.status_code != 200:
                        continue
                    parsed = parse_config_page_skus(
                        rp.text,
                        region=region,
                        slug=slug,
                        source_url=url,
                        observed_at=observed,
                    )
                    ok = True
                    break
                except Exception:
                    continue
            if not ok:
                failed_slugs.append(slug)
            else:
                items.extend(parsed)

    # Preserve previous SKUs for any slug that failed transiently
    if failed_slugs and previous_items:
        failed_set = set(failed_slugs)
        for prev_it in previous_items:
            if prev_it.get("slug") in failed_set:
                items.append(copy.deepcopy(prev_it))

    in_stock = sum(1 for it in items if it.get("inStock"))
    status = "in_stock" if in_stock > 0 else ("out_of_stock" if items else "error")
    emit(f"Pixel 官翻 {code}：{len(slugs)} 个页面 / {len(items)} 个 SKU（有货 {in_stock}，缺货 {len(items) - in_stock}）")
    return {
        "code": code,
        "name": region["name"],
        "nameEn": region["nameEn"],
        "flag": region["flag"],
        "currency": region["currency"],
        "status": status,
        "pageCount": len(slugs),
        "count": len(items),
        "inStockCount": in_stock,
        "hubUrl": hub_url,
        "observedAt": observed,
        **({"partialErrors": failed_slugs} if failed_slugs else {}),
    }, items


def collect_all(
    *,
    existing: dict[str, Any] | None = None,
    workers: int = 2,
    emit=lambda m: None,
) -> dict[str, Any]:
    """Collect official Google Store Certified Refurbished Pixel inventory (US & JP)."""
    prev_regions = {
        r["code"]: r for r in ((existing or {}).get("regions") or []) if isinstance(r, dict) and r.get("code")
    }
    prev_by_cc: dict[str, list[dict[str, Any]]] = {}
    for item in (existing or {}).get("items") or []:
        if isinstance(item, dict) and item.get("countryCode"):
            prev_by_cc.setdefault(item["countryCode"], []).append(item)

    emit("Google Pixel 官翻巡检开始：美区 + 日区官方认证翻新机")
    region_metas_map: dict[str, dict[str, Any]] = {}
    all_items: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=max(1, min(2, workers))) as pool:
        futs = [
            (
                reg["code"],
                pool.submit(
                    _fetch_region,
                    reg,
                    previous_region=prev_regions.get(reg["code"]),
                    previous_items=prev_by_cc.get(reg["code"], []),
                    emit=emit,
                ),
            )
            for reg in REGIONS
        ]
        for code, fut in futs:
            meta, items = fut.result()
            region_metas_map[code] = meta
            all_items.extend(items)

    regions = [region_metas_map[reg["code"]] for reg in REGIONS]
    now_at = now_iso()
    in_stock = sum(1 for it in all_items if it.get("inStock"))
    out_of_stock = len(all_items) - in_stock
    error_regions = sum(1 for r in regions if r.get("status") == "error")

    return {
        "product": "pixel_refurbished",
        "title": "Pixel 官翻",
        "webOnly": True,
        "webUpdatedAt": now_at,
        "updatedAt": now_at,
        "applePlans": [],
        "regions": regions,
        "items": all_items,
        "summary": {
            "regionCount": len(regions),
            "totalItems": len(all_items),
            "inStockCount": in_stock,
            "outOfStockCount": out_of_stock,
            "usCount": sum(1 for it in all_items if it.get("countryCode") == "US"),
            "jpCount": sum(1 for it in all_items if it.get("countryCode") == "JP"),
            "errorRegions": error_regions,
        },
    }
