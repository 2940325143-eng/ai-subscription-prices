"""Apple official direct-sale IAP-usable Gift Card verifier (zero-proxy).

Probes Apple Online Store `/shop/buy-giftcard/giftcard` pages worldwide to
verify which countries/regions sell the unified **Apple Gift Card** (redeemable
for App Store apps, games, in-app purchases, subscriptions & Apple hardware)
directly on apple.com, versus legacy hardware-only **Apple Store Gift Cards**
(which explicitly cannot be redeemed on the App Store / iTunes).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
import html as html_module
import re

from curl_cffi import requests

from collector.common import now_iso

# Complete Apple Online Store storefronts that sell or may sell online gift cards
# Tuple: (iso2, slug, name_zh, name_en, flag, region_group, region_label)
CANDIDATE_STOREFRONTS = (
    # North America
    ("US", "", "美国", "United States", "🇺🇸", "north_america", "北美"),
    ("CA", "ca", "加拿大", "Canada", "🇨🇦", "north_america", "北美"),
    # Asia-Pacific
    ("JP", "jp", "日本", "Japan", "🇯🇵", "apac", "亚太"),
    ("AU", "au", "澳大利亚", "Australia", "🇦🇺", "apac", "亚太"),
    ("NZ", "nz", "新西兰", "New Zealand", "🇳🇿", "apac", "亚太"),
    ("HK", "hk", "中国香港", "Hong Kong", "🇭🇰", "apac", "亚太"),
    ("TW", "tw", "中国台湾", "Taiwan", "🇹🇼", "apac", "亚太"),
    ("SG", "sg", "新加坡", "Singapore", "🇸🇬", "apac", "亚太"),
    ("KR", "kr", "韩国", "South Korea", "🇰🇷", "apac", "亚太"),
    ("MY", "my", "马来西亚", "Malaysia", "🇲🇾", "apac", "亚太"),
    ("TH", "th", "泰国", "Thailand", "🇹🇭", "apac", "亚太"),
    ("PH", "ph", "菲律宾", "Philippines", "🇵🇭", "apac", "亚太"),
    ("VN", "vn", "越南", "Vietnam", "🇻🇳", "apac", "亚太"),
    ("IN", "in", "印度", "India", "🇮🇳", "apac", "亚太"),
    # Middle East
    ("AE", "ae", "阿联酋", "United Arab Emirates", "🇦🇪", "middle_east", "中东"),
    ("SA", "sa-en", "沙特阿拉伯", "Saudi Arabia", "🇸🇦", "middle_east", "中东"),
    # Europe - Eurozone
    ("DE", "de", "德国", "Germany", "🇩🇪", "europe_eur", "欧洲 · 欧元区"),
    ("FR", "fr", "法国", "France", "🇫🇷", "europe_eur", "欧洲 · 欧元区"),
    ("IT", "it", "意大利", "Italy", "🇮🇹", "europe_eur", "欧洲 · 欧元区"),
    ("ES", "es", "西班牙", "Spain", "🇪🇸", "europe_eur", "欧洲 · 欧元区"),
    ("NL", "nl", "荷兰", "Netherlands", "🇳🇱", "europe_eur", "欧洲 · 欧元区"),
    ("AT", "at", "奥地利", "Austria", "🇦🇹", "europe_eur", "欧洲 · 欧元区"),
    ("BE", "be-nl", "比利时", "Belgium", "🇧🇪", "europe_eur", "欧洲 · 欧元区"),
    ("IE", "ie", "爱尔兰", "Ireland", "🇮🇪", "europe_eur", "欧洲 · 欧元区"),
    ("FI", "fi", "芬兰", "Finland", "🇫🇮", "europe_eur", "欧洲 · 欧元区"),
    ("PT", "pt", "葡萄牙", "Portugal", "🇵🇹", "europe_eur", "欧洲 · 欧元区"),
    ("LU", "lu", "卢森堡", "Luxembourg", "🇱🇺", "europe_eur", "欧洲 · 欧元区"),
    # Europe - Non-Eurozone
    ("GB", "uk", "英国", "United Kingdom", "🇬🇧", "europe_non_eur", "欧洲 · 非欧元区"),
    ("CH", "ch-de", "瑞士", "Switzerland", "🇨🇭", "europe_non_eur", "欧洲 · 非欧元区"),
    ("DK", "dk", "丹麦", "Denmark", "🇩🇰", "europe_non_eur", "欧洲 · 非欧元区"),
    ("SE", "se", "瑞典", "Sweden", "🇸🇪", "europe_non_eur", "欧洲 · 非欧元区"),
    ("NO", "no", "挪威", "Norway", "🇳🇴", "europe_non_eur", "欧洲 · 非欧元区"),
    ("PL", "pl", "波兰", "Poland", "🇵🇱", "europe_non_eur", "欧洲 · 非欧元区"),
    ("CZ", "cz", "捷克", "Czechia", "🇨🇿", "europe_non_eur", "欧洲 · 非欧元区"),
    ("HU", "hu", "匈牙利", "Hungary", "🇭🇺", "europe_non_eur", "欧洲 · 非欧元区"),
    # Latin America & Turkey
    ("CL", "cl", "智利", "Chile", "🇨🇱", "latam", "拉美"),
    ("MX", "mx", "墨西哥", "Mexico", "🇲🇽", "latam", "拉美"),
    ("BR", "br", "巴西", "Brazil", "🇧🇷", "latam", "拉美"),
    ("TR", "tr", "土耳其", "Turkey", "🇹🇷", "europe_non_eur", "欧洲 / 中东"),
)

HARDWARE_ONLY_SKU_RE = re.compile(r"^(?:ME067|ME174|ME175|MJVY2)", re.I)
HARDWARE_ONLY_COPY_RE = re.compile(
    r"not on the iTunes Music Store or the App Store"
    r"|無法在\s*iTunes\s*Music\s*Store\s*或\s*App\s*Store\s*兌換"
    r"|no sirven para el iTunes Music Store ni el App Store"
    r"|ne v iTunes Storu nebo App Storu"
    r"|az iTunes Music Store és az App Store áruházban nem"
    r"|Apple Store Gift Cards can be used (?:at an Apple Retail Store|in the Apple Online Store)",
    re.I,
)
UNIFIED_IAP_COPY_RE = re.compile(
    r"App\s*Store.{0,120}(?:Apple\s*Music|Apple\s*TV|Apple\s*Arcade|iTunes)",
    re.I,
)


def _strip_visible_text(page_html: str) -> str:
    cleaned = re.sub(
        r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>|<nav[^>]*>.*?</nav>|<footer[^>]*>.*?</footer>",
        " ",
        page_html,
        flags=re.S | re.I,
    )
    return re.sub(r"\s+", " ", html_module.unescape(re.sub(r"<[^>]+>", " ", cleaned))).strip()


def parse_buy_page(page_html: str, *, final_url: str) -> dict:
    """Classify an Apple `/shop/buy-giftcard/giftcard` page."""
    h1_match = re.search(r"<h1[^>]*>(.*?)</h1>", page_html, re.I | re.S)
    h1 = (
        re.sub(r"\s+", " ", html_module.unescape(re.sub(r"<[^>]+>", " ", h1_match.group(1)))).strip()
        if h1_match
        else ""
    )
    body_text = _strip_visible_text(page_html)

    skus = sorted(set(re.findall(r'"(?:partNumber|productKey)"\s*:\s*"([^"]+)"', page_html)))
    cur_hits = re.findall(r'"currencyCode"\s*:\s*"([A-Z]{3})"|"priceCurrency"\s*:\s*"([A-Z]{3})"', page_html)
    currency = next((a or b for a, b in cur_hits if (a or b)), None)

    min_m = re.search(r'"min(?:Amt|Amount)"\s*:\s*([0-9.]+)', page_html)
    max_m = re.search(r'"max(?:Amt|Amount)"\s*:\s*([0-9.]+)', page_html)
    min_amount = float(min_m.group(1)) if min_m else None
    max_amount = float(max_m.group(1)) if max_m else None
    presets = [
        float(p)
        for p in re.findall(r'<span class="giftcard-amount visuallyhidden">([0-9.]+)</span>', page_html)
    ]

    is_hw_sku = any(HARDWARE_ONLY_SKU_RE.match(s) for s in skus)
    is_hw_copy = bool(HARDWARE_ONLY_COPY_RE.search(body_text)) or bool(
        re.search(r"Apple\s+Store\s*(?:Gift\s*Card|禮品卡|礼品卡|‑?ajándékkártya)|dárkové karty Apple\s+Storu|บัตรของขวัญ\s*Apple\s*Store|Gift Card del\s*Apple\s*Store", h1, re.I)
    )
    is_unified_iap = (not is_hw_sku and not is_hw_copy) and bool(UNIFIED_IAP_COPY_RE.search(body_text))

    if is_unified_iap:
        card_kind = "apple_gift_card"
    elif is_hw_sku or is_hw_copy:
        card_kind = "apple_store_hardware_only"
    else:
        card_kind = "unknown"

    return {
        "cardKind": card_kind,
        "iapUsable": is_unified_iap,
        "hardwareOnly": card_kind == "apple_store_hardware_only",
        "currency": currency,
        "minAmount": int(min_amount) if min_amount is not None and min_amount.is_integer() else min_amount,
        "maxAmount": int(max_amount) if max_amount is not None and max_amount.is_integer() else max_amount,
        "presets": [int(x) if x.is_integer() else x for x in presets],
        "buyTitle": h1,
        "buyUrl": final_url,
        "skus": skus[:5],
    }


def fetch_storefront(spec: tuple, *, timeout: int = 14, session=None) -> dict:
    code, slug, name_zh, name_en, flag, region_group, region_label = spec
    prefix = f"/{slug}" if slug else ""
    url = f"https://www.apple.com{prefix}/shop/buy-giftcard/giftcard"
    observed = now_iso()
    try:
        if session is not None:
            resp = session.get(url, timeout=timeout, allow_redirects=True)
        else:
            with requests.Session(impersonate="chrome", trust_env=False) as s:
                resp = s.get(url, timeout=timeout, allow_redirects=True)
        if resp.status_code != 200 or "buy-giftcard" not in resp.url:
            return {
                "code": code,
                "name": name_zh,
                "nameEn": name_en,
                "flag": flag,
                "regionGroup": region_group,
                "regionLabel": region_label,
                "status": "not_sold_direct",
                "httpStatus": resp.status_code,
                "iapUsable": False,
                "hardwareOnly": False,
                "buyUrl": None,
                "observedAt": observed,
            }
        parsed = parse_buy_page(resp.text, final_url=resp.url)
        return {
            "code": code,
            "name": name_zh,
            "nameEn": name_en,
            "flag": flag,
            "regionGroup": region_group,
            "regionLabel": region_label,
            "status": "ok" if parsed["iapUsable"] else "hardware_only" if parsed["hardwareOnly"] else "unknown",
            "httpStatus": 200,
            "cardKind": parsed["cardKind"],
            "iapUsable": parsed["iapUsable"],
            "hardwareOnly": parsed["hardwareOnly"],
            "currency": parsed["currency"],
            "minAmount": parsed["minAmount"],
            "maxAmount": parsed["maxAmount"],
            "presets": parsed["presets"],
            "buyTitle": parsed["buyTitle"],
            "buyUrl": parsed["buyUrl"],
            "emailDelivery": True,
            "observedAt": observed,
        }
    except Exception as err:
        return {
            "code": code,
            "name": name_zh,
            "nameEn": name_en,
            "flag": flag,
            "regionGroup": region_group,
            "regionLabel": region_label,
            "status": "error",
            "error": type(err).__name__,
            "iapUsable": False,
            "hardwareOnly": False,
            "buyUrl": None,
            "observedAt": observed,
        }


def collect_all(
    *,
    existing: dict | None = None,
    workers: int = 8,
    emit=lambda m: None,
) -> dict:
    existing_by_code = {
        str(r.get("code") or "").upper(): copy.deepcopy(r)
        for r in ((existing or {}).get("countries") or [])
        if r.get("code")
    }
    emit(f"Apple 官网直售礼品卡核验开始：扫描 {len(CANDIDATE_STOREFRONTS)} 个 Apple 在线商店（0 代理）")

    with ThreadPoolExecutor(max_workers=max(1, min(10, workers))) as pool:
        fetched = list(pool.map(fetch_storefront, CANDIDATE_STOREFRONTS))

    countries: list[dict] = []
    hardware_only: list[dict] = []
    for item in fetched:
        if item["status"] == "error" and item["code"] in existing_by_code:
            prev = existing_by_code[item["code"]]
            if prev.get("iapUsable"):
                countries.append(prev)
            continue
        if item.get("iapUsable"):
            countries.append(item)
        elif item.get("hardwareOnly"):
            hardware_only.append({
                "code": item["code"],
                "name": item["name"],
                "nameEn": item["nameEn"],
                "flag": item["flag"],
                "currency": item.get("currency"),
                "buyTitle": item.get("buyTitle"),
                "buyUrl": item.get("buyUrl"),
                "reason": "官网仅售旧版 Apple Store 硬件专卡（明文不可用于 App Store / iTunes 内购）",
            })

    emit(
        f"Apple 官网直售礼品卡核验完成：{len(countries)} 个支持 App Store 内购，"
        f"{len(hardware_only)} 个仅限硬件专卡已隔离"
    )
    return {
        "product": "apple_gift_cards",
        "name": "苹果官网直售礼品卡",
        "webOnly": True,
        "source": "Apple 全球官方在线商店 /shop/buy-giftcard/giftcard（零代理直连核验）",
        "webUpdatedAt": now_iso(),
        "countries": countries,
        "hardwareOnlyCountries": hardware_only,
    }
