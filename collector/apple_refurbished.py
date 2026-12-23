"""Apple Certified Refurbished collector (zero-proxy direct).

Tracks official Apple Certified Refurbished inventory for:
  - Mac mini across JP, KR, SG, TW, HK, and US (MO has no official online store)
  - iPhone on Apple Japan (JP is the only one of the 6 regions offering
    official certified refurbished iPhones)

Parses `window.REFURB_GRID_BOOTSTRAP` directly from Apple's public refurbished
storefront pages, extracts exact RAM/SSD/chip/core/ethernet/color metadata from
`filters.dimensions` and product titles, strips volatile `?fnode=` tokens from
product URLs, and returns structured per-region availability plus item lists.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
import json
import math
import re
from typing import Any
from urllib.parse import urljoin, urlsplit

from curl_cffi import requests

from collector.common import now_iso

MAC_MINI_REGIONS: tuple[dict[str, str], ...] = (
    {
        "code": "JP",
        "name": "日本",
        "nameEn": "Japan",
        "flag": "🇯🇵",
        "currency": "JPY",
        "url": "https://www.apple.com/jp/shop/refurbished/mac/mac-mini",
        "fallbackUrl": "https://www.apple.com/jp/shop/refurbished/mac",
    },
    {
        "code": "KR",
        "name": "韩国",
        "nameEn": "South Korea",
        "flag": "🇰🇷",
        "currency": "KRW",
        "url": "https://www.apple.com/kr/shop/refurbished/mac/mac-mini",
        "fallbackUrl": "https://www.apple.com/kr/shop/refurbished/mac",
    },
    {
        "code": "SG",
        "name": "新加坡",
        "nameEn": "Singapore",
        "flag": "🇸🇬",
        "currency": "SGD",
        "url": "https://www.apple.com/sg/shop/refurbished/mac/mac-mini",
        "fallbackUrl": "https://www.apple.com/sg/shop/refurbished/mac",
    },
    {
        "code": "TW",
        "name": "台湾",
        "nameEn": "Taiwan",
        "flag": "🇹🇼",
        "currency": "TWD",
        "url": "https://www.apple.com/tw/shop/refurbished/mac/mac-mini",
        "fallbackUrl": "https://www.apple.com/tw/shop/refurbished/mac",
    },
    {
        "code": "HK",
        "name": "香港",
        "nameEn": "Hong Kong",
        "flag": "🇭🇰",
        "currency": "HKD",
        "url": "https://www.apple.com/hk-zh/shop/refurbished/mac/mac-mini",
        "fallbackUrl": "https://www.apple.com/hk-zh/shop/refurbished/mac",
    },
    {
        "code": "US",
        "name": "美国",
        "nameEn": "United States",
        "flag": "🇺🇸",
        "currency": "USD",
        "url": "https://www.apple.com/shop/refurbished/mac/mac-mini",
        "fallbackUrl": "https://www.apple.com/shop/refurbished/mac",
    },
)

JP_IPHONE_REGION: dict[str, str] = {
    "code": "JP",
    "name": "日本",
    "nameEn": "Japan",
    "flag": "🇯🇵",
    "currency": "JPY",
    "url": "https://www.apple.com/jp/shop/refurbished/iphone",
}

COLOR_LABELS: dict[str, str] = {
    "silver": "银色",
    "spacegray": "深空灰",
    "spacegrey": "深空灰",
    "spaceblack": "深空黑",
    "black": "黑色",
    "white": "白色",
    "pink": "粉色",
    "yellow": "黄色",
    "green": "绿色",
    "blue": "蓝色",
    "ultramarine": "群青色",
    "teal": "深青色",
    "purple": "紫色",
    "red": "红色",
    "gold": "金色",
    "starlight": "星光色",
    "midnight": "午夜色",
    "blacktitanium": "黑色钛金属",
    "whitetitanium": "白色钛金属",
    "naturaltitanium": "原色钛金属",
    "bluetitanium": "蓝色钛金属",
    "deserttitanium": "沙漠色钛金属",
    "titanium": "钛金属",
}

BOOTSTRAP_MARKER = re.compile(r"window\.REFURB_GRID_BOOTSTRAP\s*=\s*")


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\xa0", " ")).strip()


def _format_size(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if not s:
        return ""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(gb|tb|mb)", s)
    if not m:
        return s.upper()
    num, unit = m.group(1), m.group(2).upper()
    return f"{num} {unit}"


def _format_color(raw: Any) -> str:
    key = re.sub(r"[^a-z]", "", str(raw or "").lower())
    if not key:
        return ""
    return COLOR_LABELS.get(key, str(raw).strip())


def _extract_chip(title: str) -> str:
    m = re.search(r"\b(M\d+(?:\s+(?:Pro|Max|Ultra))?)\b", title, re.I)
    if not m:
        return ""
    parts = m.group(1).split()
    return " ".join(p.upper() if p.lower().startswith("m") and p[1:].isdigit() else p.title() for p in parts)


def _extract_cores(title: str) -> str:
    patterns = (
        r"(\d+)\s*[-\s]?Core\s*CPU[^0-9]{1,20}(\d+)\s*[-\s]?Core\s*GPU",
        r"(\d+)\s*核心\s*CPU[^0-9]{1,20}(\d+)\s*核心\s*GPU",
        r"(\d+)\s*コア\s*CPU[^0-9]{1,20}(\d+)\s*コア\s*GPU",
        r"(\d+)\s*코어\s*CPU[^0-9]{1,20}(\d+)\s*코어\s*GPU",
    )
    for pat in patterns:
        m = re.search(pat, title, re.I)
        if m:
            return f"{m.group(1)}C/{m.group(2)}G"
    return ""


def _extract_ethernet(title: str) -> str:
    if re.search(r"\b10\s*Gb(?:it)?\b|10GB\s*(?:Ethernet|이더넷)|10Gb\s*Ethernet", title, re.I):
        return "10Gb 以太网"
    if re.search(r"Gigabit\s*Ethernet|ギガビット\s*Ethernet|기가비트\s*이더넷|千兆", title, re.I):
        return "千兆以太网"
    return ""


def _format_iphone_model(clear_model: str, title: str) -> str:
    cm = re.sub(r"\s+", "", str(clear_model or "").lower())
    m = re.fullmatch(r"iphone(\d+|se)(promax|pro|plus|mini|air)?(\d+)?", cm)
    if m:
        gen = m.group(1).upper() if m.group(1) == "se" else m.group(1)
        suffix_map = {
            "promax": "Pro Max",
            "pro": "Pro",
            "plus": "Plus",
            "mini": "mini",
            "air": "Air",
        }
        parts = [f"iPhone {gen}"]
        if m.group(2):
            parts.append(suffix_map[m.group(2)])
        if m.group(3):
            parts.append(f"({m.group(3)})")
        return " ".join(parts)
    tm = re.search(r"(iPhone\s+(?:SE|\d+(?:\s+(?:Pro Max|Pro|Plus|mini|Air))?))", title, re.I)
    return _clean_text(tm.group(1)) if tm else "iPhone"


def _clean_product_url(raw_url: str | None, fallback_url: str) -> str:
    if not raw_url:
        return fallback_url
    parsed = urlsplit(str(raw_url))
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    if parsed.path.startswith("/"):
        return urljoin("https://www.apple.com", parsed.path)
    return fallback_url


def extract_refurb_bootstrap(page_html: str) -> dict[str, Any] | None:
    """Extract `window.REFURB_GRID_BOOTSTRAP` JSON payload safely via raw_decode."""
    match = BOOTSTRAP_MARKER.search(page_html or "")
    if not match:
        return None
    start = match.end()
    while start < len(page_html) and page_html[start].isspace():
        start += 1
    if start >= len(page_html) or page_html[start] != "{":
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(page_html, start)
        return obj if isinstance(obj, dict) else None
    except ValueError:
        return None


def _extract_amount(price_obj: dict[str, Any]) -> tuple[float | None, str]:
    cur_obj = price_obj.get("currentPrice")
    if isinstance(cur_obj, dict):
        raw_amt = cur_obj.get("raw_amount")
        display = _clean_text(cur_obj.get("amount"))
    else:
        raw_amt = None
        display = _clean_text(cur_obj)
    amt: float | None = None
    if raw_amt is not None and str(raw_amt).strip():
        try:
            val = float(str(raw_amt).replace(",", "").strip())
            if math.isfinite(val) and val > 0:
                amt = val
        except ValueError:
            amt = None
    if amt is None and display:
        m = re.search(r"([0-9][0-9,]*(?:\.[0-9]+)?)", display)
        if m:
            try:
                val = float(m.group(1).replace(",", ""))
                if math.isfinite(val) and val > 0:
                    amt = val
            except ValueError:
                amt = None
    return amt, display


def parse_refurb_tiles(
    page_html: str,
    *,
    category: str,
    region: dict[str, str],
    source_url: str,
    observed_at: str | None = None,
) -> list[dict[str, Any]]:
    """Parse matching Mac mini or iPhone tiles from an Apple refurbished HTML page."""
    bootstrap = extract_refurb_bootstrap(page_html)
    if not bootstrap:
        return []
    tiles = bootstrap.get("tiles")
    if not isinstance(tiles, list):
        return []
    stamp = observed_at or now_iso()
    code = region["code"]
    default_currency = region["currency"]
    seen_parts: set[str] = set()
    items: list[dict[str, Any]] = []

    for tile in tiles:
        if not isinstance(tile, dict):
            continue
        title = _clean_text(tile.get("title"))
        dims = ((tile.get("filters") or {}).get("dimensions") or {})
        clear_model = str(dims.get("refurbClearModel") or "").strip().lower()
        lob = str(tile.get("lob") or "").strip().lower()

        if category == "mac_mini":
            is_match = clear_model == "macmini" or bool(re.search(r"\bmac\s*mini\b", title, re.I))
        elif category == "iphone_jp":
            is_match = lob == "iphone" or clear_model.startswith("iphone") or bool(re.search(r"\biphone\b", title, re.I))
        else:
            is_match = False
        if not is_match:
            continue

        price_obj = tile.get("price") or {}
        amount, display_price = _extract_amount(price_obj)
        currency = str(price_obj.get("priceCurrency") or default_currency).upper()
        if amount is None or not re.fullmatch(r"[A-Z]{3}", currency):
            continue

        part_number = _clean_text(tile.get("partNumber") or price_obj.get("partNumber") or "")
        dedup_key = part_number or f"{title}:{amount}"
        if dedup_key in seen_parts:
            continue
        seen_parts.add(dedup_key)

        memory = _format_size(dims.get("tsMemorySize"))
        storage = _format_size(dims.get("dimensionCapacity"))
        color = _format_color(dims.get("dimensionColor"))
        rel_year = _clean_text(dims.get("dimensionRelYear"))
        product_url = _clean_product_url(tile.get("productDetailsUrl"), source_url)

        if category == "mac_mini":
            chip = _extract_chip(title)
            cores = _extract_cores(title)
            ethernet = _extract_ethernet(title)
            model_label = f"Mac mini {chip}".strip() if chip else "Mac mini"
        else:
            chip = ""
            cores = ""
            ethernet = ""
            model_label = _format_iphone_model(clear_model, title)

        items.append({
            "id": f"{code}:{dedup_key}",
            "category": category,
            "countryCode": code,
            "countryName": region["name"],
            "flag": region["flag"],
            "partNumber": part_number,
            "title": title,
            "modelLabel": model_label,
            "chip": chip,
            "cores": cores,
            "memory": memory,
            "storage": storage,
            "ethernet": ethernet,
            "color": color,
            "releaseYear": rel_year,
            "amount": amount,
            "currency": currency,
            "displayPrice": display_price or f"{currency} {amount:,.2f}",
            "productUrl": product_url,
            "sourceUrl": source_url,
            "observedAt": stamp,
        })

    return items


def _fetch_one_region(
    category: str,
    region: dict[str, str],
    *,
    previous_region: dict[str, Any] | None = None,
    previous_items: list[dict[str, Any]] | None = None,
    timeout: int = 15,
    emit=lambda m: None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    url = region["url"]
    code = region["code"]
    observed = now_iso()
    last_err = None

    candidate_urls: list[tuple[str, str]] = [("primary", url)]
    fallback_url = region.get("fallbackUrl")
    if fallback_url and fallback_url != url:
        candidate_urls.append(("fallback_mac", fallback_url))

    for kind, target_url in candidate_urls:
        for _ in range(1, 3):
            try:
                with requests.Session(impersonate="chrome", trust_env=False) as session:
                    resp = session.get(
                        target_url,
                        timeout=timeout,
                        allow_redirects=True,
                        headers={"Cache-Control": "no-cache"},
                    )
                if resp.status_code != 200:
                    last_err = f"{kind} HTTP {resp.status_code}"
                    continue
                final_url = resp.url or target_url
                has_bootstrap = extract_refurb_bootstrap(resp.text) is not None
                if not has_bootstrap:
                    last_err = f"{kind} missing_bootstrap"
                    break
                items = parse_refurb_tiles(
                    resp.text,
                    category=category,
                    region=region,
                    source_url=final_url,
                    observed_at=observed,
                )
                status = "in_stock" if items else "out_of_stock"
                region_meta: dict[str, Any] = {
                    "code": code,
                    "name": region["name"],
                    "nameEn": region["nameEn"],
                    "flag": region["flag"],
                    "currency": region["currency"],
                    "status": status,
                    "count": len(items),
                    "sourceUrl": target_url,
                    "finalUrl": final_url,
                    "observedAt": observed,
                }
                if kind != "primary":
                    region_meta["fallbackUsed"] = kind
                    emit(f"苹果官翻 {code} 主页异常，已自动回退扫描 {target_url}")
                label = "Mac mini" if category == "mac_mini" else "iPhone"
                emit(f"苹果官翻 {code} {label}：{len(items)} 款 ({'有货' if items else '暂时缺货'})")
                return region_meta, items
            except Exception as err:
                last_err = f"{kind} {type(err).__name__}"

    # Preserve previous valid snapshot items if fetch failed transiently
    preserved = copy.deepcopy(previous_items or [])
    prev_meta = copy.deepcopy(previous_region or {})
    region_meta = {
        "code": code,
        "name": region["name"],
        "nameEn": region["nameEn"],
        "flag": region["flag"],
        "currency": region["currency"],
        "status": "error",
        "count": len(preserved),
        "sourceUrl": url,
        "errorReason": f"抓取失败（{last_err or 'unknown'}）" + ("，暂保留上次数据" if preserved else ""),
        "observedAt": prev_meta.get("observedAt") or observed,
        "lastCheckedAt": observed,
    }
    emit(f"苹果官翻 {code} {'Mac mini' if category == 'mac_mini' else 'iPhone'} 抓取失败：{last_err}")
    return region_meta, preserved


def collect_all(
    *,
    existing: dict[str, Any] | None = None,
    workers: int = 4,
    emit=lambda m: None,
) -> dict[str, Any]:
    """Collect certified refurbished Mac mini (JP/KR/SG/TW/HK) & JP iPhone inventory."""
    prev_mini_regions = {
        r["code"]: r for r in ((existing or {}).get("macMini") or {}).get("regions") or [] if isinstance(r, dict) and r.get("code")
    }
    prev_mini_items_by_cc: dict[str, list[dict[str, Any]]] = {}
    for item in ((existing or {}).get("macMini") or {}).get("items") or []:
        if isinstance(item, dict) and item.get("countryCode"):
            prev_mini_items_by_cc.setdefault(item["countryCode"], []).append(item)

    prev_ip_region = ((existing or {}).get("iphoneJp") or {}).get("region")
    prev_ip_items = ((existing or {}).get("iphoneJp") or {}).get("items") or []

    emit("苹果官翻巡检开始：Mac mini（日/韩/新/台/港/美 6 地）+ 日区 iPhone")
    tasks: list[tuple[str, dict[str, str], dict[str, Any] | None, list[dict[str, Any]]]] = [
        ("mac_mini", reg, prev_mini_regions.get(reg["code"]), prev_mini_items_by_cc.get(reg["code"], []))
        for reg in MAC_MINI_REGIONS
    ]
    tasks.append(("iphone_jp", JP_IPHONE_REGION, prev_ip_region, prev_ip_items))

    mini_regions_map: dict[str, dict[str, Any]] = {}
    mini_items: list[dict[str, Any]] = []
    iphone_region_meta: dict[str, Any] = {}
    iphone_items: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=max(1, min(6, workers))) as pool:
        futs = [
            (cat, reg["code"], pool.submit(_fetch_one_region, cat, reg, previous_region=prev_r, previous_items=prev_i, emit=emit))
            for cat, reg, prev_r, prev_i in tasks
        ]
        for cat, code, fut in futs:
            meta, items = fut.result()
            if cat == "mac_mini":
                mini_regions_map[code] = meta
                mini_items.extend(items)
            else:
                iphone_region_meta = meta
                iphone_items = items

    mini_regions = [mini_regions_map[reg["code"]] for reg in MAC_MINI_REGIONS]
    now_at = now_iso()
    in_stock_regions = sum(1 for r in mini_regions if r["status"] == "in_stock")
    error_regions = sum(1 for r in mini_regions if r["status"] == "error") + int(iphone_region_meta.get("status") == "error")

    return {
        "product": "apple_refurbished",
        "title": "苹果官翻",
        "webOnly": True,
        "webUpdatedAt": now_at,
        "updatedAt": now_at,
        "applePlans": [],
        "macMini": {
            "regions": mini_regions,
            "items": mini_items,
        },
        "iphoneJp": {
            "region": iphone_region_meta,
            "items": iphone_items,
        },
        "summary": {
            "macMiniRegions": len(mini_regions),
            "macMiniInStockRegions": in_stock_regions,
            "macMiniCount": len(mini_items),
            "iphoneJpCount": len(iphone_items),
            "totalItems": len(mini_items) + len(iphone_items),
            "errorRegions": error_regions,
        },
    }
