"""Microsoft Store Certified Refurbished Surface collector (zero-proxy direct).

Discovers ALL official US Certified Refurbished Surface products across:
  - /en-us/store/collections/certifiedrefurbishedsurface (consumer)
  - /en-us/store/collections/certifiedrefurbished (consumer + business)
  - /en-us/store/collections/certifiedrefurbishedsurfaceforbusiness (business)

Paginates every collection (`skipitems=0, 12, ...`), calls Microsoft's public
`msstoreapiprod/api/configurator` JSON endpoint per product to expand EVERY SKU
configuration (chip, screen size, display type, RAM, SSD, network, color, stock,
list price, MSRP), and strictly filters out non-refurbished new devices mixed
into the business collection.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
import math
import re
from typing import Any

from curl_cffi import requests

from collector.common import now_iso

COLLECTIONS: tuple[dict[str, str], ...] = (
    {
        "key": "consumer_surface",
        "label": "个人版 Surface 官翻集合",
        "url": "https://www.microsoft.com/en-us/store/collections/certifiedrefurbishedsurface",
    },
    {
        "key": "all_refurbished",
        "label": "Microsoft 官翻总集合",
        "url": "https://www.microsoft.com/en-us/store/collections/certifiedrefurbished",
    },
    {
        "key": "business_surface",
        "label": "商用版 Surface 官翻集合",
        "url": "https://www.microsoft.com/en-us/store/collections/certifiedrefurbishedsurfaceforbusiness",
    },
)

CONFIGURATOR_API = "https://www.microsoft.com/msstoreapiprod/api/configurator?productId={product_id}&locale=en-US"
DISPLAYCATALOG_API = "https://displaycatalog.mp.microsoft.com/v7.0/products?bigIds={product_id}&market=US&languages=en-US"
AUTOSUGGEST_API = "https://www.microsoft.com/msstoreapiprod/api/autosuggest?market=en-US&clientId=7F27B536-CF6B-4C65-8638-A0F8CBDFCA65&sources=Iris-Products&filter=+ClientType:StoreWeb&counts=10&query={query}"
ANY_PRODUCT_LINK_RE = re.compile(r"/en-us/d/[a-z0-9\-]+/[a-z0-9]{10,16}", re.I)
SURFACE_LINK_RE = re.compile(r"/en-us/d/(surface-[a-z0-9\-]+)/([a-z0-9]{10,16})", re.I)

COLOR_LABELS: dict[str, str] = {
    "platinum": "铂金灰",
    "black": "亮铂黑",
    "matte black": "哑光黑",
    "graphite": "石墨灰",
    "sapphire": "宝石蓝",
    "dune": "沙丘金",
    "violet": "浅紫色",
    "ocean": "海蓝色",
    "sage": "鼠尾草绿",
    "sage (metal)": "鼠尾草绿",
    "jade": "玉绿色",
    "ice blue": "冰晶蓝",
    "sandstone": "砂岩金",
    "forest": "森绿色",
}

COLOR_HEX_LABELS: dict[str, str] = {
    "86888a": "铂金灰",
    "000000": "亮铂黑",
    "1f1f1f": "亮铂黑",
    "25282a": "石墨灰",
    "9ebbe6": "宝石蓝",
    "e8ccb2": "沙丘金",
    "d3c1e5": "浅紫色",
    "9aa58e": "鼠尾草绿",
    "6e8ea8": "海蓝色",
}


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\xa0", " ").replace("®", "").replace("™", "")).strip()


def _format_size(raw: Any) -> str:
    s = _clean_text(raw).lower()
    if not s:
        return ""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(gb|tb)\b", s)
    if not m:
        return ""
    return f"{m.group(1)} {m.group(2).upper()}"


def _format_screen_size(raw: Any, title: str) -> str:
    src = f"{_clean_text(raw)} {title}"
    m = re.search(r"\b(10\.5|12\.4|13\.5|13\.8|12|13|14\.4|15|28)\s*(?:-\s*inch|inch|\")", src, re.I)
    return f'{m.group(1)}"' if m else ""


def _detect_series(parent_title: str, sku_title: str) -> str:
    combined = f"{parent_title} {sku_title}".lower()
    if "laptop studio" in combined:
        return "Surface Laptop Studio"
    if "laptop go" in combined:
        return "Surface Laptop Go"
    if "surface laptop" in combined:
        return "Surface Laptop"
    if "surface pro" in combined:
        return "Surface Pro"
    if "surface go" in combined:
        return "Surface Go"
    if "surface studio" in combined:
        return "Surface Studio"
    if "surface book" in combined:
        return "Surface Book"
    return "Surface"


def _format_model_label(parent_title: str, sku_title: str, series: str, screen_size: str, channel: str) -> str:
    base = re.sub(r"\(\s*certified\s+refurbished\s*\)", "", parent_title, flags=re.I)
    base = re.sub(r"\|\s*(snapdragon|intel|amd).*$", "", base, flags=re.I)
    base = _clean_text(base).replace(" ,", ",")
    ed_match = re.search(r"\((\d+(?:st|nd|rd|th)\s+Edition)\)", base, re.I)
    ed_label = ""
    if ed_match:
        num = re.search(r"\d+", ed_match.group(1))
        ed_label = f"{num.group(0)} 代" if num else ed_match.group(1)
    biz_tag = "商用版" if channel == "business" else ""

    # Shorten long titles like "Surface Laptop, 13.8 and 15-inch (7th Edition)" cleanly per SKU screen size.
    if series in {"Surface Pro", "Surface Laptop"} and ed_label:
        parts = [series]
        if screen_size:
            parts.append(screen_size)
        parts.append(f"({ed_label})")
        if biz_tag:
            parts.append(biz_tag)
        return " ".join(parts)

    clean_base = re.sub(r"\s*for\s+Business\s*", " ", base, flags=re.I)
    clean_base = _clean_text(clean_base).strip(" -|,")
    if biz_tag and "商用" not in clean_base:
        return f"{clean_base} 商用版".strip()
    return clean_base or series


def _extract_chip(tile_texts: list[str], sku_title: str) -> str:
    candidates = list(tile_texts) + [sku_title]
    for text in candidates:
        t = _clean_text(text)
        m = re.search(
            r"(Snapdragon\s+X\s+(?:Elite|Plus|2\s+Elite|2\s+Plus|[A-Za-z0-9]+)(?:\s*\(\s*\d+\s*-?\s*Core\s*\))?)",
            t,
            re.I,
        )
        if m:
            chip = _clean_text(m.group(1))
            chip = re.sub(r"\(\s*(\d+)\s*-?\s*Core\s*\)", r"(\1核)", chip, flags=re.I)
            return chip
        m = re.search(
            r"(Intel\s+Core\s+Ultra\s+\d+(?:\s+\d+[A-Za-z]+)?|Intel\s+Core\s+i[3579](?:-\d+[A-Za-z0-9]+)?|Intel\s+(?:Processor\s+)?N\d+|Core\s+Ultra\s+\d+(?:\s+\d+[A-Za-z]+)?|Core\s+i[3579](?:-\d+[A-Za-z0-9]+)?)",
            t,
            re.I,
        )
        if m:
            return _clean_text(m.group(1))
        m = re.search(r"(Snapdragon\s+\S+)", t, re.I)
        if m:
            return _clean_text(m.group(1))
    return ""


def _extract_display(tile_texts: list[str], sku_title: str) -> str:
    combined = " ".join(tile_texts + [sku_title])
    if re.search(r"\bOLED\b", combined, re.I):
        return "OLED"
    if re.search(r"\bLCD\b", combined, re.I):
        return "LCD"
    return ""


def _extract_network(cfg_obj: dict[str, Any], tile_texts: list[str], sku_title: str) -> str:
    raw = _clean_text(cfg_obj.get("network"))
    combined = f"{raw} {' '.join(tile_texts)} {sku_title}"
    if re.search(r"\b5G\b", combined, re.I):
        return "5G"
    if re.search(r"\bLTE\b", combined, re.I):
        return "LTE"
    if re.search(r"\bWi-?Fi\b", combined, re.I):
        return "Wi-Fi"
    return ""


def _extract_color(cfg_obj: dict[str, Any], tile_texts: list[str]) -> str:
    hex_key = re.sub(r"[^0-9a-f]", "", str(cfg_obj.get("color") or "").lower())
    for text in tile_texts:
        t = _clean_text(text).lower()
        if t in COLOR_LABELS:
            return COLOR_LABELS[t]
    if hex_key in COLOR_HEX_LABELS:
        return COLOR_HEX_LABELS[hex_key]
    if len(tile_texts) >= 2:
        # Fallback if a tile token looks like a short single/two-word color name (not processor/RAM/SSD/network).
        for text in tile_texts:
            t = _clean_text(text)
            if not t or len(t) > 18:
                continue
            if re.search(r"\d|gb|tb|wi-?fi|5g|lte|inch|oled|lcd|intel|snapdragon|core|ram|ssd|business", t, re.I):
                continue
            return COLOR_LABELS.get(t.lower(), t)
    return ""


def _parse_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        val = float(value)
        return val if (math.isfinite(val) and val > 0) else None
    m = re.search(r"([0-9][0-9,]*(?:\.[0-9]+)?)", str(value))
    if not m:
        return None
    try:
        val = float(m.group(1).replace(",", ""))
        return val if (math.isfinite(val) and val > 0) else None
    except ValueError:
        return None


def parse_collection_links(page_html: str) -> list[tuple[str, str]]:
    """Extract unique (slug, product_id) pairs for Surface products from collection HTML."""
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for match in SURFACE_LINK_RE.finditer(page_html or ""):
        slug = match.group(1).lower()
        pid = match.group(2).lower()
        if pid in seen:
            continue
        seen.add(pid)
        found.append((slug, pid))
    return found


def parse_configurator_product(
    payload: dict[str, Any],
    *,
    slug: str,
    product_id: str,
    observed_at: str | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Parse all certified refurbished SKU configurations from Microsoft configurator JSON."""
    if not isinstance(payload, dict):
        return None, []
    parent_title = _clean_text(payload.get("title") or payload.get("productConfigurationDrawerTitle") or "")
    skus = payload.get("skus")
    if not isinstance(skus, list) or not skus:
        return None, []

    parent_is_refurb = "refurb" in parent_title.lower() or "refurb" in slug.lower()
    if not parent_is_refurb:
        has_refurb_sku = any("refurb" in str(sk.get("title") or "").lower() for sk in skus if isinstance(sk, dict))
        if not has_refurb_sku:
            return None, []

    stamp = observed_at or now_iso()
    channel = "business" if ("for business" in parent_title.lower() or "for-business" in slug.lower()) else "consumer"
    product_slug = _clean_text(payload.get("slugTitle") or slug).lower() or slug
    buy_url = (
        f"https://www.microsoft.com/en-us/store/configure/{product_slug}/{product_id}"
        if len(skus) > 1
        else f"https://www.microsoft.com/en-us/d/{product_slug}/{product_id}"
    )
    pdp_url = f"https://www.microsoft.com/en-us/d/{product_slug}/{product_id}"

    items: list[dict[str, Any]] = []
    seen_skus: set[str] = set()
    for sk in skus:
        if not isinstance(sk, dict):
            continue
        sku_title = _clean_text(sk.get("title") or parent_title)
        if not parent_is_refurb and "refurb" not in sku_title.lower():
            continue
        price_obj = sk.get("price") or {}
        amount = _parse_float(price_obj.get("listPrice"))
        if amount is None:
            amount = _parse_float(price_obj.get("displayListprice"))
        currency = str(price_obj.get("currencyCode") or "USD").upper()
        if amount is None or not re.fullmatch(r"[A-Z]{3}", currency):
            continue

        msrp = _parse_float(price_obj.get("msrp")) or _parse_float(price_obj.get("displaymsrp"))
        if msrp is not None and msrp <= amount:
            msrp = None

        sku_id = _clean_text(sk.get("skuId") or "")
        mpn = _clean_text(sk.get("inventoryControlSku") or "")
        dedup_key = f"{product_id}:{sku_id or mpn or sku_title}"
        if dedup_key in seen_skus:
            continue
        seen_skus.add(dedup_key)

        cfg_obj = sk.get("configuration") if isinstance(sk.get("configuration"), dict) else {}
        tile_texts = [_clean_text(t) for t in (sk.get("tileText") or []) if _clean_text(t)]

        series = _detect_series(parent_title, sku_title)
        screen_size = _format_screen_size(cfg_obj.get("screensize"), f"{' '.join(tile_texts)} {sku_title}")
        model_label = _format_model_label(parent_title, sku_title, series, screen_size, channel)
        chip = _extract_chip(tile_texts, sku_title)
        display = _extract_display(tile_texts, sku_title)
        memory = _format_size(cfg_obj.get("memory")) or _format_size(
            next((t for t in tile_texts if "ram" in t.lower()), sku_title)
        )
        storage = _format_size(cfg_obj.get("storage")) or _format_size(
            next((t for t in tile_texts if "ssd" in t.lower() or "ufs" in t.lower() or "emmc" in t.lower()), "")
        )
        network = _extract_network(cfg_obj, tile_texts, sku_title)
        color = _extract_color(cfg_obj, tile_texts)

        inv_obj = sk.get("inventory") if isinstance(sk.get("inventory"), dict) else {}
        in_stock = inv_obj.get("inStock") is True
        stock_text = "有货" if in_stock else "缺货"
        badge_obj = sk.get("badge") if isinstance(sk.get("badge"), dict) else {}
        savings_text = _clean_text(badge_obj.get("savingsPrice") or "")

        items.append({
            "id": f"US:{dedup_key}",
            "productId": product_id,
            "productTitle": parent_title,
            "skuId": sku_id,
            "partNumber": mpn,
            "series": series,
            "channel": channel,
            "channelLabel": "商用版" if channel == "business" else "个人版",
            "countryCode": "US",
            "countryName": "美国",
            "flag": "🇺🇸",
            "title": sku_title,
            "modelLabel": model_label,
            "screenSize": screen_size,
            "chip": chip,
            "display": display,
            "memory": memory,
            "storage": storage,
            "network": network,
            "color": color,
            "inStock": in_stock,
            "stockText": stock_text,
            "amount": amount,
            "msrp": msrp,
            "savingsText": savings_text,
            "currency": currency,
            "taxNote": "不含州消费税",
            "productUrl": buy_url,
            "pdpUrl": pdp_url,
            "sourceUrl": CONFIGURATOR_API.format(product_id=product_id),
            "observedAt": stamp,
        })

    if not items:
        return None, []

    in_stock_count = sum(1 for it in items if it["inStock"])
    line_meta = {
        "productId": product_id,
        "slug": product_slug,
        "title": parent_title,
        "series": items[0]["series"],
        "channel": channel,
        "skuCount": len(items),
        "inStockCount": in_stock_count,
        "productUrl": pdp_url,
        "configureUrl": buy_url,
    }
    return line_meta, items


def parse_displaycatalog_product(
    payload: dict[str, Any],
    *,
    slug: str,
    product_id: str,
    observed_at: str | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Fallback parser using Microsoft DisplayCatalog v7 JSON when configurator API fails."""
    products = (payload or {}).get("Products") if isinstance(payload, dict) else None
    if not isinstance(products, list) or not products:
        return None, []
    prod = products[0] if isinstance(products[0], dict) else {}
    loc_props = prod.get("LocalizedProperties") or []
    parent_title = _clean_text((loc_props[0] if loc_props else {}).get("ProductTitle") or "")
    avails = prod.get("DisplaySkuAvailabilities") or []
    if not isinstance(avails, list) or not avails:
        return None, []

    parent_is_refurb = "refurb" in parent_title.lower() or "refurb" in slug.lower()
    if not parent_is_refurb:
        has_refurb = any(
            "refurb" in str((((a.get("Sku") or {}).get("LocalizedProperties") or [{}])[0]).get("SkuTitle") or "").lower()
            for a in avails
            if isinstance(a, dict)
        )
        if not has_refurb:
            return None, []

    stamp = observed_at or now_iso()
    channel = "business" if ("for business" in parent_title.lower() or "for-business" in slug.lower()) else "consumer"
    pdp_url = f"https://www.microsoft.com/en-us/d/{slug}/{product_id}"
    buy_url = f"https://www.microsoft.com/en-us/store/configure/{slug}/{product_id}" if len(avails) > 1 else pdp_url

    items: list[dict[str, Any]] = []
    seen_skus: set[str] = set()
    for entry in avails:
        if not isinstance(entry, dict):
            continue
        sku = entry.get("Sku") or {}
        sku_id = _clean_text(sku.get("SkuId") or "")
        sku_locs = sku.get("LocalizedProperties") or []
        sku_title = _clean_text((sku_locs[0] if sku_locs else {}).get("SkuTitle") or parent_title)
        if not parent_is_refurb and "refurb" not in sku_title.lower():
            continue
        sku_props = sku.get("Properties") or {}
        mpn = _clean_text(sku_props.get("InventoryControlSkuId") or "")
        avail_list = entry.get("Availabilities") or []
        avail0 = avail_list[0] if (avail_list and isinstance(avail_list[0], dict)) else {}
        price_obj = ((avail0.get("OrderManagementData") or {}).get("Price") or {})
        amount = _parse_float(price_obj.get("ListPrice"))
        currency = str(price_obj.get("CurrencyCode") or "USD").upper()
        if amount is None or not re.fullmatch(r"[A-Z]{3}", currency):
            continue
        msrp = _parse_float(price_obj.get("MSRP"))
        if msrp is not None and msrp <= amount:
            msrp = None

        dedup_key = f"{product_id}:{sku_id or mpn or sku_title}"
        if dedup_key in seen_skus:
            continue
        seen_skus.add(dedup_key)

        avail_props = avail0.get("Properties") if isinstance(avail0.get("Properties"), dict) else {}
        if "InStock" in avail_props:
            in_stock = avail_props.get("InStock") is True
        else:
            actions = [str(a).lower() for a in (avail0.get("Actions") or [])]
            in_stock = "purchase" in actions

        series = _detect_series(parent_title, sku_title)
        screen_size = _format_screen_size("", f"{parent_title} {sku_title}")
        model_label = _format_model_label(parent_title, sku_title, series, screen_size, channel)
        chip = _extract_chip([], sku_title)
        display = _extract_display([], sku_title)
        mem_m = re.search(r"(\d+\s*GB)\s*(?:LPDDR\w*\s*)?RAM", sku_title, re.I)
        memory = _format_size(mem_m.group(1) if mem_m else "")
        stor_m = re.search(r"(\d+(?:\.\d+)?\s*(?:GB|TB))\s*(?:SSD|UFS|eMMC)", sku_title, re.I)
        storage = _format_size(stor_m.group(1) if stor_m else "")
        network = _extract_network({}, [], sku_title)
        color = _extract_color({}, [part.strip() for part in sku_title.split(",")])
        savings_text = f"Save ${msrp - amount:,.2f}" if msrp else ""

        items.append({
            "id": f"US:{dedup_key}",
            "productId": product_id,
            "productTitle": parent_title,
            "skuId": sku_id,
            "partNumber": mpn,
            "series": series,
            "channel": channel,
            "channelLabel": "商用版" if channel == "business" else "个人版",
            "countryCode": "US",
            "countryName": "美国",
            "flag": "🇺🇸",
            "title": sku_title,
            "modelLabel": model_label,
            "screenSize": screen_size,
            "chip": chip,
            "display": display,
            "memory": memory,
            "storage": storage,
            "network": network,
            "color": color,
            "inStock": in_stock,
            "stockText": "有货" if in_stock else "缺货",
            "amount": amount,
            "msrp": msrp,
            "savingsText": savings_text,
            "currency": currency,
            "taxNote": "不含州消费税",
            "productUrl": buy_url,
            "pdpUrl": pdp_url,
            "sourceUrl": DISPLAYCATALOG_API.format(product_id=product_id),
            "fallbackSource": "displaycatalog",
            "observedAt": stamp,
        })

    if not items:
        return None, []

    line_meta = {
        "productId": product_id,
        "slug": slug,
        "title": parent_title,
        "series": items[0]["series"],
        "channel": channel,
        "skuCount": len(items),
        "inStockCount": sum(1 for it in items if it["inStock"]),
        "productUrl": pdp_url,
        "configureUrl": buy_url,
        "fallbackSource": "displaycatalog",
    }
    return line_meta, items


def _discover_collection_products(session: requests.Session, col: dict[str, str], emit=lambda m: None) -> tuple[list[tuple[str, str]], str | None]:
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    last_err = None
    skip = 0
    while skip <= 240:
        url = col["url"] if skip == 0 else f"{col['url']}?s=store&skipitems={skip}"
        try:
            resp = session.get(url, timeout=18, allow_redirects=True, headers={"Cache-Control": "no-cache"})
        except Exception as err:
            last_err = type(err).__name__
            break
        if resp.status_code != 200:
            last_err = f"HTTP {resp.status_code}"
            break
        total_page_cards = len({m.group(0).lower() for m in ANY_PRODUCT_LINK_RE.finditer(resp.text or "")})
        links = parse_collection_links(resp.text)
        added_this_page = 0
        for slug, pid in links:
            if pid not in seen:
                seen.add(pid)
                found.append((slug, pid))
                added_this_page += 1
        # Microsoft Store collections paginate at 12 items (including non-Surface items like Xbox),
        # so check total `/en-us/d/` card count rather than Surface-only count!
        if total_page_cards < 12 or (skip > 0 and added_this_page == 0):
            break
        skip += 12
    emit(f"Surface 官翻集合 {col['key']}：发现 {len(found)} 个产品入口")
    return found, last_err


def _discover_via_autosuggest(session: requests.Session, emit=lambda m: None) -> list[tuple[str, str]]:
    """Emergency fallback discovery via Microsoft Store autosuggest API."""
    found: dict[str, str] = {}
    col_urls: list[str] = []
    for query in ("surface+certified+refurbished", "certified+refurbished+surface"):
        try:
            resp = session.get(AUTOSUGGEST_API.format(query=query), timeout=12, headers={"Accept": "application/json"})
            if resp.status_code != 200:
                continue
            data = resp.json()
            for rs in data.get("ResultSets") or []:
                for s in rs.get("Suggests") or []:
                    u = str(s.get("Url") or "")
                    if "/collections/" in u.lower():
                        col_urls.append(u.split("?", 1)[0])
                    for slug, pid in parse_collection_links(u):
                        found.setdefault(pid, slug)
        except Exception:
            continue
    for cu in dict.fromkeys(col_urls):
        try:
            resp = session.get(cu, timeout=18, allow_redirects=True, headers={"Cache-Control": "no-cache"})
            if resp.status_code == 200:
                for slug, pid in parse_collection_links(resp.text):
                    found.setdefault(pid, slug)
        except Exception:
            continue
    if found:
        emit(f"Surface 官翻 autosuggest 回退发现 {len(found)} 个产品入口")
    return [(slug, pid) for pid, slug in found.items()]


def _fetch_one_product(pair: tuple[str, str], observed_at: str) -> tuple[dict[str, Any] | None, list[dict[str, Any]], str | None, str | None]:
    slug, pid = pair
    url = CONFIGURATOR_API.format(product_id=pid)
    last_err = None
    for _ in range(1, 3):
        try:
            with requests.Session(impersonate="chrome", trust_env=False) as session:
                resp = session.get(url, timeout=20, headers={"Accept": "application/json", "Cache-Control": "no-cache"})
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}"
                continue
            payload = resp.json()
            meta, items = parse_configurator_product(payload, slug=slug, product_id=pid, observed_at=observed_at)
            if meta is None and not items:
                # Parent title cleanly confirmed non-refurbished — do not trigger fallback unnecessarily
                parent_title = _clean_text(payload.get("title") or payload.get("productConfigurationDrawerTitle") or "")
                skus = payload.get("skus") or []
                if parent_title and skus:
                    return None, [], None, None
                last_err = "empty_configurator"
                continue
            return meta, items, None, None
        except Exception as err:
            last_err = type(err).__name__

    # Automatic fallback to Microsoft DisplayCatalog v7 API
    dc_url = DISPLAYCATALOG_API.format(product_id=pid)
    try:
        with requests.Session(impersonate="chrome", trust_env=False) as session:
            resp = session.get(dc_url, timeout=20, headers={"Accept": "application/json", "Cache-Control": "no-cache"})
        if resp.status_code == 200:
            meta, items = parse_displaycatalog_product(resp.json(), slug=slug, product_id=pid, observed_at=observed_at)
            if meta and items:
                return meta, items, None, "displaycatalog"
            return None, [], None, None
        last_err = f"{last_err}; displaycatalog HTTP {resp.status_code}"
    except Exception as err:
        last_err = f"{last_err}; displaycatalog {type(err).__name__}"
    return None, [], last_err, None


def collect_all(
    *,
    existing: dict[str, Any] | None = None,
    workers: int = 6,
    emit=lambda m: None,
) -> dict[str, Any]:
    """Collect ALL official US Certified Refurbished Surface products & SKU configurations."""
    observed = now_iso()
    emit("Microsoft Surface 官翻巡检开始：遍历美区个人版 / 总集合 / 商用版全部官翻入口并展开全部配置")
    discovered: dict[str, str] = {}
    collection_errors: list[str] = []
    fallback_events: list[str] = []

    with requests.Session(impersonate="chrome", trust_env=False) as session:
        for col in COLLECTIONS:
            links, err = _discover_collection_products(session, col, emit=emit)
            for slug, pid in links:
                discovered.setdefault(pid, slug)
            if err and not links:
                collection_errors.append(f"{col['key']}:{err}")
        if not discovered:
            for slug, pid in _discover_via_autosuggest(session, emit=emit):
                discovered.setdefault(pid, slug)
            if discovered:
                fallback_events.append("discovery:autosuggest")

    if not discovered:
        prev_items = copy.deepcopy((existing or {}).get("items") or [])
        prev_lines = copy.deepcopy((existing or {}).get("productLines") or [])
        emit("Microsoft Surface 官翻集合页拉取失败（含回退入口），暂保留上次数据")
        return {
            "product": "surface_refurbished",
            "title": "Surface 官翻",
            "webOnly": True,
            "webUpdatedAt": (existing or {}).get("webUpdatedAt") or observed,
            "updatedAt": observed,
            "applePlans": [],
            "productLines": prev_lines,
            "items": prev_items,
            "summary": {
                "productLineCount": len(prev_lines),
                "totalItems": len(prev_items),
                "inStockCount": sum(1 for it in prev_items if it.get("inStock")),
                "outOfStockCount": sum(1 for it in prev_items if not it.get("inStock")),
                "errorCount": len(collection_errors) or 1,
            },
        }

    pairs = [(slug, pid) for pid, slug in sorted(discovered.items())]
    product_lines: list[dict[str, Any]] = []
    all_items: list[dict[str, Any]] = []
    errors = list(collection_errors)

    with ThreadPoolExecutor(max_workers=max(1, min(6, workers))) as pool:
        futs = [(pid, pool.submit(_fetch_one_product, pair, observed)) for pair in pairs for pid in (pair[1],)]
        for pid, fut in futs:
            meta, items, err, fb = fut.result()
            if fb:
                fallback_events.append(f"{pid}:{fb}")
                emit(f"Surface 官翻 {pid}：configurator 异常，已自动回退至 {fb}")
            if err:
                errors.append(f"{pid}:{err}")
                continue
            if meta and items:
                product_lines.append(meta)
                all_items.extend(items)

    # Preserve previous items for any product ID that failed transiently
    if errors and existing and isinstance(existing.get("items"), list):
        failed_pids = {e.split(":", 1)[0] for e in errors if ":" in e}
        loaded_pids = {it["productId"] for it in all_items}
        preserved = 0
        for prev_it in existing["items"]:
            pid = prev_it.get("productId")
            if pid in failed_pids and pid not in loaded_pids:
                all_items.append(copy.deepcopy(prev_it))
                preserved += 1
        if preserved:
            fallback_events.append(f"preserved:{preserved}")
            emit(f"Surface 官翻：部分产品异常，已回退保留上次 {preserved} 个配置")

    product_lines.sort(key=lambda ln: (ln["series"], ln["channel"], ln["title"]))
    in_stock = sum(1 for it in all_items if it.get("inStock"))
    out_of_stock = len(all_items) - in_stock
    emit(f"Microsoft Surface 官翻完成：{len(product_lines)} 个产品线 / {len(all_items)} 个配置（有货 {in_stock}，缺货 {out_of_stock}）")

    result: dict[str, Any] = {
        "product": "surface_refurbished",
        "title": "Surface 官翻",
        "webOnly": True,
        "webUpdatedAt": observed,
        "updatedAt": observed,
        "applePlans": [],
        "productLines": product_lines,
        "items": all_items,
        "summary": {
            "productLineCount": len(product_lines),
            "totalItems": len(all_items),
            "inStockCount": in_stock,
            "outOfStockCount": out_of_stock,
            "errorCount": len(errors),
        },
    }
    if fallback_events:
        result["fallbackUsed"] = fallback_events
    return result
