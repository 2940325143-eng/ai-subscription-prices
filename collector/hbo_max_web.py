"""Official HBO Max global monthly pricing collector via www.hbomax.com.

Fetches regional pricing pages directly from `https://www.hbomax.com/{cc}/{lang}`
(and `https://www.hbomax.com/` for `US`) with zero residential proxy traffic.
Prefers English (`/en`) pages first (104+ countries), falling back to native
locale URLs when `/en` is unavailable (e.g., LATAM `/es`, `/pt`, Poland `/pl`),
and parses both structured Next.js `__NEXT_DATA__` `planCard` JSON and SSR
`.max-plan-picker-group` HTML (used by `US` and `MM`).

Filtering rules:
  1. Exclude 12-month installment / Saver minimum-term contracts
     (`Anual en cuotas`, `Anual parcelado`, `Saver Plans`, `12-month minimum term`)
     even when `price.period` says `month`/`mes`/`mês`.
  2. Exclude non-monthly billing (quarterly, yearly, 3 months).
  3. Exclude sports-only add-ons that do not include HBO Max (`TNT Sports`,
     `Solo TNT Sports`, `Sports only`).
  4. Retain rolling monthly HBO Max plans and monthly bundles containing HBO Max
     (`isBundle: True`, e.g., RTL+, Videoland, DAZN, TNT Sports bundle, Disney+/Hulu/HBO Max).
  5. Sort each region's plans ascending by monthly price.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import html as html_module
import json
import re
import time
from typing import Any

from bs4 import BeautifulSoup
from curl_cffi import requests

from collector.common import now_iso
from collector.disney_web import FALLBACK_COUNTRY_NAMES_ZH as DISNEY_NAMES_ZH
from collector.netflix_web import (
    DOLLAR_BY_COUNTRY,
    KNOWN_CURRENCY_CODES,
    flag_for_code,
    parse_netflix_amount,
)

HELP_HOME_URL = "https://help.hbomax.com/us-en"
WEB_URL_TEMPLATE = "https://www.hbomax.com/{country}/{lang}"
US_URL = "https://www.hbomax.com/"

EXTRA_LOCALE_HINTS: dict[str, list[str]] = {
    "PL": ["pl"],
    "DO": ["es"],
    "AD": ["es", "fr"],
    "IL": ["he"],
    "MD": ["ro"],
    "VE": ["es"],
    "US": ["en"],
}

EXTRA_COUNTRY_NAMES_ZH: dict[str, str] = {
    "AI": "安圭拉",
    "AL": "阿尔巴尼亚",
    "AM": "亚美尼亚",
    "AW": "阿鲁巴",
    "BG": "保加利亚",
    "BN": "文莱",
    "BT": "不丹",
    "CK": "库克群岛",
    "CW": "库拉索",
    "CY": "塞浦路斯",
    "EE": "爱沙尼亚",
    "FJ": "斐济",
    "FM": "密克罗尼西亚",
    "GD": "格林纳达",
    "GE": "格鲁吉亚",
    "HT": "海地",
    "KG": "吉尔吉斯斯坦",
    "KH": "柬埔寨",
    "KI": "基里巴斯",
    "KY": "开曼群岛",
    "KZ": "哈萨克斯坦",
    "LA": "老挝",
    "LK": "斯里兰卡",
    "LT": "立陶宛",
    "LV": "拉脱维亚",
    "MD": "摩尔多瓦",
    "MH": "马绍尔群岛",
    "MK": "北马其顿",
    "MM": "缅甸",
    "MN": "蒙古",
    "MO": "中国澳门",
    "MS": "蒙特塞拉特",
    "MV": "马尔代夫",
    "NP": "尼泊尔",
    "NR": "瑙鲁",
    "NU": "纽埃",
    "PG": "巴布亚新几内亚",
    "PK": "巴基斯坦",
    "PW": "帕劳",
    "SB": "所罗门群岛",
    "TC": "特克斯和凯科斯群岛",
    "TJ": "塔吉克斯坦",
    "TK": "托克劳",
    "TL": "东帝汶",
    "TO": "汤加",
    "TV": "图瓦卢",
    "UA": "乌克兰",
    "VG": "英属维尔京群岛",
    "VN": "越南",
    "VU": "瓦努阿图",
    "WS": "萨摩亚",
}
FALLBACK_COUNTRY_NAMES_ZH = {**DISNEY_NAMES_ZH, **EXTRA_COUNTRY_NAMES_ZH}

INSTALLMENT_TAB_RE = re.compile(r"saver|cuotas|parcelado", re.I)
INSTALLMENT_PERIODICITY_RE = re.compile(
    r"12[\s\-–]*(?:month|mes)|minimum\s*term|compromiso|compromisso",
    re.I,
)
NON_MONTHLY_TAB_RE = re.compile(
    r"yearly|quarterly|rocznie|ročne|ročně|annual|anual|annuel|aastane|"
    r"suku\s*tahun|setiap\s*3|3\s*months?|theo\s*năm|yıllık|évente|årlig|"
    r"årligen|vuosi|metinis|ik\s*gadu|letno|godišnje|jaarlijks|tahunan|"
    r"ετησίως|ежегодно|годишно|每年|每季|รายปี|รายไตรมาส",
    re.I,
)
MONTHLY_PERIOD_TOKENS = frozenset({
    "month", "mes", "mês", "miesiąc", "monat", "mois", "mese", "maand",
    "ay", "lună", "mēnesī", "mėn.", "mėn", "měsíc", "mesiac", "mesec",
    "mjesec", "hónap", "kuu", "kuukausi", "månad", "måned", "m.", "m",
    "μήνα", "месец", "месяц", "місяць", "חודש", "เดือน", "tháng", "bulan", "月",
})
NON_MONTHLY_PERIOD_RE = re.compile(r"\d|year|rok|aasta|jaar|ano|año|anno|jahr|év|år|έτος|год|година|рік|năm|tahun|ปี|年", re.I)
SPORTS_ONLY_NAME_RE = re.compile(r"^(?:solo\s+)?tnt\s+sports$", re.I)
SPORTS_ONLY_ATTR_RE = re.compile(r"sports\s+only", re.I)
BUNDLE_TAB_RE = re.compile(r"bundle|bundel", re.I)
BUNDLE_NAME_RE = re.compile(r"rtl\+|videoland|dazn|tnt\s+sports|disney\+|hulu|bundle", re.I)


def _clean_text(value: Any) -> str:
    if isinstance(value, dict):
        if isinstance(value.get("plainText"), str):
            value = value["plainText"]
        elif isinstance(value.get("text"), (str, dict)):
            return _clean_text(value["text"])
        else:
            return ""
    if not isinstance(value, str):
        return ""
    return " ".join(html_module.unescape(re.sub(r"<[^>]+>", " ", value)).split()).strip()


def _is_monthly_period(period_text: str) -> bool:
    norm = " ".join(str(period_text or "").casefold().split())
    if not norm:
        return False
    if NON_MONTHLY_PERIOD_RE.search(norm):
        return False
    return norm in MONTHLY_PERIOD_TOKENS


def _resolve_html_currency(price_text: str, country_code: str) -> str | None:
    for match in re.finditer(r"(?<![A-Za-z])([A-Z]{3})(?![A-Za-z])", price_text or ""):
        cand = match.group(1)
        if cand in KNOWN_CURRENCY_CODES:
            return cand
    for sym, code in (("€", "EUR"), ("£", "GBP"), ("₺", "TRY"), ("₱", "PHP"), ("₹", "INR"), ("₩", "KRW")):
        if sym in (price_text or ""):
            return code
    if "$" in (price_text or ""):
        return DOLLAR_BY_COUNTRY.get(str(country_code).upper(), "USD")
    return None


def _extract_attributes(plan_card: dict[str, Any]) -> list[str]:
    attrs: list[str] = []
    for item in plan_card.get("productAttributes") or []:
        if not isinstance(item, dict):
            continue
        text = _clean_text(item.get("text") or item.get("plainText") or item.get("title") or "")
        if text:
            attrs.append(text)
    return attrs


def _collect_plancards_from_next_data(data: Any) -> list[tuple[str, dict[str, Any]]]:
    cards: list[tuple[str, dict[str, Any]]] = []

    def walk(node: Any, tab_hint: str = "") -> None:
        if isinstance(node, dict):
            if "items" in node and isinstance(node["items"], dict):
                for tab_name, tab_val in node["items"].items():
                    walk(tab_val, str(tab_name))
                return
            if "planCard" in node and isinstance(node["planCard"], dict):
                cards.append((tab_hint, node["planCard"]))
                return
            for value in node.values():
                walk(value, tab_hint)
        elif isinstance(node, list):
            for value in node:
                walk(value, tab_hint)

    walk(data)
    return cards


def _parse_ssr_picker_html(
    document: str,
    *,
    country_code: str,
    source_url: str | None = None,
    observed_at: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Parse SSR `.max-plan-picker-group` HTML (used by US and MM)."""
    cc = str(country_code or "").upper()
    soup = BeautifulSoup(document or "", "html.parser")
    plans: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    seen: set[tuple[str, str, float]] = set()

    for sec in soup.select("section.max-plan-picker-group"):
        group = str(sec.get("data-plan-group") or "").strip().casefold()
        for card in sec.select(".max-plan-picker-group__card"):
            h3_el = card.find("h3")
            h4_el = card.find("h4")
            if not h4_el:
                continue
            raw_name = _clean_text(h3_el.get_text(" ", strip=True) if h3_el else "")
            # Always read visible <h4>; NEVER read button aria-label (US bundle aria-labels carry stale prices)
            raw_price = " ".join(h4_el.get_text("", strip=True).split()).strip()
            if not raw_name or not raw_price:
                continue

            feats = [
                _clean_text(li.get_text(" ", strip=True))
                for li in card.select("li")
                if _clean_text(li.get_text(" ", strip=True))
            ][:4]

            is_bundle = group == "bundle" or bool(BUNDLE_NAME_RE.search(raw_name))
            display_name = raw_name
            if cc == "US" and group == "bundle" and raw_name.casefold() in {"with ads", "no ads"}:
                display_name = f"Disney+, Hulu, HBO Max Bundle ({raw_name})"

            if group in {"yearly", "annual", "quarterly"} or re.search(r"/(?:year|yr|3\s*months?)\b", raw_price, re.I):
                excluded.append({"name": f"{display_name} ({raw_price})", "reason": "non_monthly_plan"})
                continue

            if group not in {"monthly", "bundle"}:
                continue

            currency = _resolve_html_currency(raw_price, cc)
            if not currency:
                raise ValueError(f"Unmapped currency in SSR picker for {cc} {display_name}: {raw_price!r}")
            amount = parse_netflix_amount(raw_price, currency)
            dedup_key = (display_name.casefold(), currency, round(amount, 4))
            if dedup_key not in seen:
                seen.add(dedup_key)
                plans.append({
                    "name": display_name,
                    "amount": amount,
                    "currency": currency,
                    "period": "month",
                    "rawPriceText": raw_price[:160],
                    "features": " · ".join(feats)[:260],
                    "isBundle": is_bundle,
                    "sourceUrl": source_url,
                    "observedAt": observed_at,
                })

    return plans, excluded


def parse_hbomax_html(
    document: str,
    *,
    country_code: str,
    source_url: str | None = None,
    observed_at: str | None = None,
) -> dict[str, Any]:
    """Parse an HBO Max regional landing page into sorted rolling monthly plans."""
    cc = str(country_code or "").upper()
    plans: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    seen: set[tuple[str, str, float]] = set()

    next_match = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        document or "",
        re.S | re.I,
    )
    plancards: list[tuple[str, dict[str, Any]]] = []
    if next_match:
        try:
            next_data = json.loads(next_match.group(1))
            plancards = _collect_plancards_from_next_data(next_data)
        except (ValueError, TypeError):
            plancards = []

    if plancards:
        for tab_name, pc in plancards:
            price = pc.get("price") or {}
            if not isinstance(price, dict):
                continue
            currency = str(price.get("currencyCode") or "").strip().upper()
            amount_str = _clean_text(price.get("amount"))
            period_str = _clean_text(price.get("period"))
            periodicity_str = _clean_text(pc.get("periodicityText"))
            name = _clean_text(pc.get("productName"))
            if not name or not currency or not amount_str:
                continue

            attrs = _extract_attributes(pc)
            # Rule 1: Exclude 12-month installment / Saver minimum-term contracts
            if INSTALLMENT_TAB_RE.search(tab_name) or INSTALLMENT_PERIODICITY_RE.search(periodicity_str):
                excluded.append({"name": f"{name} ({tab_name or periodicity_str})", "reason": "annual_installment_plan"})
                continue

            # Rule 2: Exclude quarterly / yearly / non-monthly billing
            if NON_MONTHLY_TAB_RE.search(tab_name) or not _is_monthly_period(period_str):
                excluded.append({"name": f"{name} ({tab_name or period_str})", "reason": "non_monthly_plan"})
                continue

            # Rule 3: Exclude sports-only add-ons without HBO Max
            if SPORTS_ONLY_NAME_RE.match(name) or any(SPORTS_ONLY_ATTR_RE.search(a) for a in attrs):
                excluded.append({"name": name, "reason": "no_hbo_max"})
                continue

            if currency not in KNOWN_CURRENCY_CODES:
                raise ValueError(f"Unknown currency {currency!r} for {cc} {name}")
            amount = parse_netflix_amount(amount_str, currency)
            is_bundle = bool(BUNDLE_TAB_RE.search(tab_name) or BUNDLE_NAME_RE.search(name))

            dedup_key = (name.casefold(), currency, round(amount, 4))
            if dedup_key not in seen:
                seen.add(dedup_key)
                plans.append({
                    "name": name,
                    "amount": amount,
                    "currency": currency,
                    "period": "month",
                    "rawPriceText": f"{currency} {amount_str} / {period_str}"[:160],
                    "features": " · ".join(attrs[:4])[:260],
                    "isBundle": is_bundle,
                    "sourceUrl": source_url,
                    "observedAt": observed_at,
                })
    else:
        plans, excluded = _parse_ssr_picker_html(
            document,
            country_code=cc,
            source_url=source_url,
            observed_at=observed_at,
        )

    if not plans:
        raise ValueError(f"No rolling monthly HBO Max plans parsed for {cc}")

    plans.sort(key=lambda p: (float(p["amount"]), p["name"].lower()))
    return {
        "status": "ok",
        "excluded": False,
        "reason": f"HBO Max 官网直出 {len(plans)} 个月付套餐",
        "plans": plans,
        "excludedPlans": excluded,
    }


def discover_country_locales(*, timeout: int = 15, emit=lambda m: None) -> dict[str, list[str]]:
    """Discover country -> preferred locale list (English first, then native fallbacks)."""
    native_map: dict[str, list[str]] = {}
    try:
        with requests.Session(impersonate="chrome", trust_env=False) as session:
            resp = session.get(HELP_HOME_URL, timeout=timeout)
            if resp.status_code == 200:
                for loc in sorted(set(re.findall(r'["\']/([a-z]{2}-[a-z]{2})["\'/]', resp.text))):
                    cc, lang = loc.split("-", 1)
                    cc_u = cc.upper()
                    native_map.setdefault(cc_u, [])
                    if lang not in native_map[cc_u]:
                        native_map[cc_u].append(lang)
    except Exception as err:
        emit(f"HBO Max 帮助中心地区发现异常（改用内置回退列表）：{type(err).__name__}")

    for cc, langs in EXTRA_LOCALE_HINTS.items():
        native_map.setdefault(cc, [])
        for lang in langs:
            if lang not in native_map[cc]:
                native_map[cc].append(lang)

    ordered: dict[str, list[str]] = {}
    for cc, langs in sorted(native_map.items()):
        if cc == "US":
            ordered[cc] = ["en"]
        else:
            ordered[cc] = ["en"] + [l for l in langs if l != "en"]
    return ordered


def fetch_country_prices(
    entry: dict[str, Any],
    langs: list[str],
    *,
    timeout: int = 15,
    retries: int = 3,
    emit=lambda m: None,
) -> dict[str, Any]:
    code = str(entry["code"]).upper()
    name_zh = str(entry.get("name") or FALLBACK_COUNTRY_NAMES_ZH.get(code) or code)
    name_en = str(entry.get("nameEn") or name_zh)
    flag = str(entry.get("flag") or flag_for_code(code))

    urls_to_try = [US_URL] if code == "US" else [
        WEB_URL_TEMPLATE.format(country=code.lower(), lang=lang) for lang in (langs or ["en"])
    ]
    lang_for_url = ["en"] if code == "US" else list(langs or ["en"])

    saw_transient_error = False
    last_error = "not_available"
    with requests.Session(impersonate="chrome", trust_env=False) as session:
        for lang, url in zip(lang_for_url, urls_to_try):
            for attempt in range(1, retries + 1):
                try:
                    resp = session.get(
                        url,
                        timeout=timeout,
                        allow_redirects=True,
                        headers={"Accept": "text/html,application/xhtml+xml", "Cache-Control": "no-cache"},
                    )
                    if resp.status_code == 404:
                        last_error = "HTTP 404"
                        break
                    if resp.status_code >= 500 or resp.status_code == 429:
                        saw_transient_error = True
                        last_error = f"HTTP {resp.status_code}"
                        if attempt < retries:
                            time.sleep(0.5 * attempt)
                            continue
                        break
                    if resp.status_code != 200:
                        last_error = f"HTTP {resp.status_code}"
                        break
                    final_url = resp.url
                    if code != "US" and (
                        final_url.rstrip("/") == "https://www.hbomax.com"
                        or "/geo-availability" in final_url
                    ):
                        last_error = "geo_redirect"
                        break
                    observed_at = now_iso()
                    parsed = parse_hbomax_html(
                        resp.text,
                        country_code=code,
                        source_url=final_url,
                        observed_at=observed_at,
                    )
                    return {
                        "code": code,
                        "name": name_zh,
                        "nameEn": name_en,
                        "flag": flag,
                        "locale": f"{lang}-{code}",
                        "sourceUrl": final_url,
                        "observedAt": observed_at,
                        "status": parsed["status"],
                        "reason": parsed["reason"],
                        "plans": parsed["plans"],
                        "excludedPlans": parsed["excludedPlans"],
                        "excluded": False,
                    }
                except ValueError as err:
                    # Page returned 200 but lacked valid rolling monthly plans; try next locale fallback
                    last_error = f"{type(err).__name__}: {err}"
                    break
                except Exception as err:
                    saw_transient_error = True
                    last_error = f"{type(err).__name__}: {err}"
                    if attempt < retries:
                        time.sleep(0.5 * attempt)

    if saw_transient_error:
        emit(f"HBO Max {code}：采集失败（{last_error}）")
        return {
            "code": code,
            "name": name_zh,
            "nameEn": name_en,
            "flag": flag,
            "locale": f"{(langs or ['en'])[0]}-{code}",
            "sourceUrl": urls_to_try[0],
            "observedAt": now_iso(),
            "status": "error",
            "reason": f"HBO Max 官网采集失败（{last_error}）",
            "plans": [],
            "excludedPlans": [],
            "excluded": False,
        }

    return {
        "code": code,
        "name": name_zh,
        "nameEn": name_en,
        "flag": flag,
        "locale": f"{(langs or ['en'])[0]}-{code}",
        "sourceUrl": urls_to_try[0],
        "observedAt": now_iso(),
        "status": "unavailable",
        "reason": "HBO Max 官网暂未上线或未公开月付标价",
        "plans": [],
        "excludedPlans": [],
        "excluded": True,
    }


def collect_all(
    *,
    country_entries: list[dict[str, Any]],
    existing: dict[str, Any] | None = None,
    target_countries: set[str] | None = None,
    mode: str = "full",
    workers: int = 8,
    emit=lambda m: None,
) -> dict[str, Any]:
    existing_by_code = {
        str(r.get("code") or "").upper(): r
        for r in (existing or {}).get("countries", [])
        if isinstance(r, dict) and r.get("code")
    }

    locales_map = discover_country_locales(emit=emit)

    catalog: dict[str, dict[str, Any]] = {}
    for item in country_entries:
        code = str(item.get("code") or "").upper()
        if re.fullmatch(r"[A-Z]{2}", code) and code not in catalog:
            catalog[code] = {
                "code": code,
                "name": str(item.get("name") or FALLBACK_COUNTRY_NAMES_ZH.get(code) or code),
                "nameEn": str(item.get("nameEn") or item.get("name") or code),
                "flag": str(item.get("flag") or flag_for_code(code)),
            }

    for code in sorted(locales_map):
        if code not in catalog:
            catalog[code] = {
                "code": code,
                "name": FALLBACK_COUNTRY_NAMES_ZH.get(code, code),
                "nameEn": code,
                "flag": flag_for_code(code),
            }

    target_codes = sorted(set(locales_map.keys()) | set(existing_by_code.keys()))
    targets = []
    for code in target_codes:
        if target_countries and code not in target_countries:
            continue
        prev = existing_by_code.get(code)
        if mode == "retry" and prev and (prev.get("excluded") or (prev.get("status") == "ok" and prev.get("plans"))):
            continue
        targets.append((catalog[code], locales_map.get(code, ["en"])))

    emit(f"HBO Max 官网直连采集开始：共 {len(targets)} 个候选国家/地区（零住宅代理）")
    fetched_by_code: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(10, workers))) as pool:
        for row in pool.map(lambda pair: fetch_country_prices(pair[0], pair[1], emit=emit), targets):
            fetched_by_code[row["code"]] = row

    rows: list[dict[str, Any]] = []
    for code in sorted(set(target_codes) | set(fetched_by_code.keys())):
        if code in fetched_by_code:
            rows.append(fetched_by_code[code])
        elif code in existing_by_code:
            rows.append(existing_by_code[code])

    ok_count = sum(1 for r in rows if not r.get("excluded") and r.get("status") == "ok" and r.get("plans"))
    excluded_count = sum(1 for r in rows if r.get("excluded"))
    plan_count = sum(len(r.get("plans") or []) for r in rows if not r.get("excluded"))
    emit(f"HBO Max 官网采集完成：{ok_count} 个地区有效（未上线/无价 {excluded_count} 区），共收录 {plan_count} 个月付套餐")

    stamp = now_iso()
    return {
        "product": "hbo_max",
        "title": "HBO Max",
        "webUpdatedAt": stamp,
        "updatedAt": stamp,
        "sourceDomain": "hbomax.com",
        "countries": rows,
    }
