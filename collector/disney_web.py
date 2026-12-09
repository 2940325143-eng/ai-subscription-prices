"""Official Disney+ global monthly pricing collector via help.disneyplus.com.

Fetches all official Disney+ regional pricing tables directly from Disney+'s
public Help Center Salesforce Webruntime guest API (zero residential proxy
traffic), extracts ONLY monthly local-currency plans that include Disney+
(standalone + bundles, excluding Extra Member, add-ons, non-Disney+ plans, and
discontinued legacy plans), and sorts each region's tiers ascending from lowest
to highest price.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
import html as html_module
import json
import math
import re
import time
from typing import Any

from bs4 import BeautifulSoup
from curl_cffi import requests

from collector.common import now_iso

LOCALE_OPTIONS_URL = (
    "https://help.disneyplus.com/webruntime/api/apex/execute"
    "?cacheable=true&classname=%40udd%2F01p5f00000e1rTi&isContinuation=false"
    "&method=getLocaleOptions&namespace="
    "&params=%7B%22brand%22%3A%22Disney%22%2C%22selectedLanguage%22%3A%22en-US%22%7D"
    "&language=en-US&asGuest=true&htmlEncode=false"
)
LOAD_ARTICLE_URL_TEMPLATE = (
    "https://help.disneyplus.com/webruntime/api/apex/execute"
    "?language={locale}&asGuest=true&htmlEncode=false"
)
LOAD_ARTICLE_CLASSNAME = "@udd/01p5f00000ebl3g"
PRICE_ARTICLE_ID = "ka1Wj0000000hjJIAQ"

DISNEY_TO_ISO = {"UK": "GB"}

FALLBACK_COUNTRY_NAMES_ZH = {
    "AD": "安道尔", "AE": "阿联酋", "AG": "安提瓜和巴布达", "AL": "阿尔巴尼亚",
    "AR": "阿根廷", "AT": "奥地利", "AU": "澳大利亚", "BA": "波黑",
    "BB": "巴巴多斯", "BE": "比利时", "BG": "保加利亚", "BH": "巴林",
    "BO": "玻利维亚", "BR": "巴西", "BS": "巴哈马", "BZ": "伯利兹",
    "CA": "加拿大", "CH": "瑞士", "CL": "智利", "CO": "哥伦比亚",
    "CR": "哥斯达黎加", "CZ": "捷克", "DE": "德国", "DK": "丹麦",
    "DM": "多米尼克", "DO": "多米尼加", "DZ": "阿尔及利亚", "EC": "厄瓜多尔",
    "EE": "爱沙尼亚", "EG": "埃及", "ES": "西班牙", "FI": "芬兰",
    "FR": "法国", "GB": "英国", "GD": "格林纳达", "GI": "直布罗陀",
    "GR": "希腊", "GT": "危地马拉", "GY": "圭亚那", "HK": "中国香港",
    "HN": "洪都拉斯", "HR": "克罗地亚", "HT": "海地", "HU": "匈牙利",
    "ID": "印度尼西亚", "IE": "爱尔兰", "IL": "以色列", "IQ": "伊拉克",
    "IS": "冰岛", "IT": "意大利", "JM": "牙买加", "JO": "约旦",
    "JP": "日本", "KN": "圣基茨和尼维斯", "KR": "韩国", "KW": "科威特",
    "LB": "黎巴嫩", "LC": "圣卢西亚", "LI": "列支敦士登", "LT": "立陶宛",
    "LU": "卢森堡", "LV": "拉脱维亚", "MA": "摩洛哥", "MC": "摩纳哥",
    "ME": "黑山", "MK": "北马其顿", "MT": "马耳他", "MX": "墨西哥",
    "MY": "马来西亚", "NI": "尼加拉瓜", "NL": "荷兰", "NO": "挪威",
    "NZ": "新西兰", "OM": "阿曼", "PA": "巴拿马", "PE": "秘鲁",
    "PH": "菲律宾", "PL": "波兰", "PS": "巴勒斯坦", "PT": "葡萄牙",
    "PY": "巴拉圭", "QA": "卡塔尔", "RO": "罗马尼亚", "RS": "塞尔维亚",
    "SA": "沙特阿拉伯", "SE": "瑞典", "SG": "新加坡", "SI": "斯洛文尼亚",
    "SK": "斯洛伐克", "SR": "苏里南", "SV": "萨尔瓦多", "TH": "泰国",
    "TN": "突尼斯", "TR": "土耳其", "TT": "特立尼达和多巴哥", "TW": "中国台湾",
    "US": "美国", "UY": "乌拉圭", "VC": "圣文森特和格林纳丁斯", "VE": "委内瑞拉",
    "ZA": "南非",
}

ADDON_TABLE_HEADER_RE = re.compile(
    r"add\s+to\s+your\s+plan|add-?ons?\b|complemento|adicionais?",
    re.I,
)
EXTRA_MEMBER_RE = re.compile(
    r"extra\s+member|miembro\s+extra|membro\s+extra|abonn[ée]\s+suppl[ée]mentaire|extra\s+gebruiker",
    re.I,
)
DISCONTINUED_NAME_RE = re.compile(r"\blegacy\b", re.I)
DISCONTINUED_TEXT_RE = re.compile(
    r"no\s+longer\s+available|not\s+available\s+to\s+new|"
    r"ya\s+no\s+est[aá]\s+disponible|n[aã]o\s+est[aã]\s+mais\s+dispon[ií]vel|"
    r"n['’]est\s+plus\s+disponible",
    re.I,
)
DISNEY_EXCLUDED_RE = re.compile(
    r"(?:does\s+not|doesn['’]t)\s+include[^.;]*disney\s*\+",
    re.I,
)
DISNEY_INCLUDED_RE = re.compile(r"disney\s*\+", re.I)
BUNDLE_RE = re.compile(
    r"\bbundle\b|\bhulu\b|\bespn\b|\bhbo\s*max\b|\bcrave\b|\btsn\b|\btving\b|\bwavve\b|\bnfl\+\b|\blive\s+tv\b",
    re.I,
)

MONTHLY_CUE_RE = re.compile(
    r"\b(?:monthly|mensual|mensal|mensuel|maandelijks)\b|"
    r"(?:/|\bper\s+|\bpor\s+|\bpar\s+)(?:month|mo|mes|m[êe]s|mois|maand)\b",
    re.I,
)
ANNUAL_CUT_RE = re.compile(
    r"(?:\b(?:annual|yearly|anual|annuel|jaarlijks)(?:\s+payment\s+plan)?\s*:|"
    r"(?:[\d.,]+\s*(?:[A-Z]{2,4}|[$€£¥₱₹]|HK\$|S\$|R\$)?\s*)?(?:/|\bper\s+|\bpor\s+)(?:year|yr|a[ñn]o|an|jaar)\b|"
    r"if\s+you\s+are\s+billed\s+through\s+apple)",
    re.I,
)
CTA_SPLIT_RE = re.compile(
    r"\b(?:select\s+(?:bundle\s+|payment\s+)?plan|seleccionar\s+plan|selecionar\s+plano|"
    r"s[ée]lectionner\s+l['’]abonnement|abonnement\s+selecteren)\b",
    re.I,
)

EXPLICIT_ISO_CODES = frozenset({
    "AED", "ARS", "AUD", "BHD", "BRL", "CAD", "CHF", "CLP", "COP", "CZK",
    "DKK", "DZD", "EGP", "EUR", "GBP", "HKD", "HUF", "IDR", "ILS", "IQD",
    "ISK", "JOD", "JPY", "KRW", "KWD", "MAD", "MXN", "MYR", "NOK", "NZD",
    "OMR", "PEN", "PHP", "PLN", "QAR", "RON", "SAR", "SEK", "SGD", "THB",
    "TND", "TRY", "TWD", "USD", "ZAR",
})

DOLLAR_CURRENCY_BY_COUNTRY = {
    "AU": "AUD",
    "CA": "CAD",
    "HK": "HKD",
    "NZ": "NZD",
    "SG": "SGD",
    "TW": "TWD",
    "US": "USD",
}
KR_CURRENCY_BY_COUNTRY = {
    "DK": "DKK",
    "IS": "ISK",
    "NO": "NOK",
    "SE": "SEK",
}
DOT_THOUSANDS_CURRENCIES = frozenset({"ARS", "CLP", "COP", "IDR", "JPY", "KRW", "PYG", "VND"})
THREE_DECIMAL_DOT_CURRENCIES = frozenset({"BHD", "JOD", "KWD", "LYD", "OMR", "TND"})

PREFIX_TOKEN_RE = re.compile(
    r"(?<![A-Za-z])"
    r"(HK\$|S\$|R\$|NT\$|NTD|NIS|RM|Rp|TL|€|£|₱|₪|"
    r"AED|ARS|AUD|BHD|BRL|CAD|CHF|CLP|COP|CZK|DKK|DZD|EGP|EUR|GBP|HKD|HUF|IDR|ILS|IQD|ISK|"
    r"JOD|JPY|KRW|KWD|MAD|MXN|MYR|NOK|NZD|OMR|PEN|PHP|PLN|QAR|RON|SAR|SEK|SGD|THB|TND|TRY|TWD|USD|ZAR|"
    r"\$|R(?=\s*\d))"
    r"\s*(?:\$\s*)?(\d[\d.,]*)",
    re.UNICODE,
)
SUFFIX_TOKEN_RE = re.compile(
    r"(\d[\d.,]*)\s*"
    r"(AED|ARS|AUD|BHD|BRL|CAD|CHF|CLP|COP|CZK|DKK|DZD|EGP|EUR|GBP|HKD|HUF|IDR|ILS|IQD|ISK|"
    r"JOD|JPY|KRW|KWD|MAD|MXN|MYR|NIS|NOK|NTD|NZD|OMR|PEN|PHP|PLN|QAR|RON|SAR|SEK|SGD|THB|TND|TL|TRY|TWD|USD|ZAR|"
    r"z[łl]|Lei|kr|€|£|₱|₪)"
    r"(?![A-Za-z])",
    re.UNICODE | re.I,
)


def flag_for_code(code: str) -> str:
    cc = str(code or "").upper()
    if not re.fullmatch(r"[A-Z]{2}", cc):
        return ""
    return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in cc)


def clean_text(value: Any) -> str:
    text = html_module.unescape(str(value or "")).replace("\u00a0", " ").replace("\u202f", " ")
    return re.sub(r"\s+", " ", text).strip()


def clean_plan_name(name: str) -> str:
    cleaned = clean_text(name)
    cleaned = re.sub(r"[*†‡^]+$", "", cleaned).strip()
    return cleaned


def resolve_currency_symbol(token: str, country_code: str) -> str | None:
    raw = token.strip()
    upper = raw.upper()
    if upper in EXPLICIT_ISO_CODES:
        return upper
    if raw == "€":
        return "EUR"
    if raw == "£":
        return "GBP"
    if raw == "₱":
        return "PHP"
    if raw == "₪" or upper == "NIS":
        return "ILS"
    if upper == "TL":
        return "TRY"
    if raw == "R$":
        return "BRL"
    if raw == "HK$":
        return "HKD"
    if raw == "S$":
        return "SGD"
    if upper in {"NTD", "NT$"}:
        return "TWD"
    if upper == "RP":
        return "IDR"
    if upper == "RM":
        return "MYR"
    if raw.lower() in {"zł", "zl"}:
        return "PLN"
    if raw.lower() == "lei":
        return "RON"
    if raw.lower() == "kr":
        return KR_CURRENCY_BY_COUNTRY.get(country_code)
    if raw == "R" and country_code == "ZA":
        return "ZAR"
    if raw == "$":
        return DOLLAR_CURRENCY_BY_COUNTRY.get(country_code, "USD")
    return None


def parse_disney_amount(num_str: str, currency: str, locale: str = "en-US") -> float:
    raw = num_str.strip().rstrip(".,")
    if not raw or not re.search(r"\d", raw):
        raise ValueError(f"Invalid amount string: {num_str!r}")
    loc = str(locale or "").lower()

    if "." in raw and "," in raw:
        if raw.rfind(",") > raw.rfind("."):
            normalized = raw.replace(".", "").replace(",", ".")
        else:
            normalized = raw.replace(",", "")
    elif "," in raw:
        parts = raw.split(",")
        if len(parts) > 2:
            normalized = "".join(parts)
        elif len(parts[1]) == 3 and currency not in THREE_DECIMAL_DOT_CURRENCIES:
            # e.g. 1,250 JPY / 7,000 KRW / 9,999 IQD
            normalized = "".join(parts)
        else:
            # e.g. R$ 29,90 / PEN 49,90 / 15,99 USD
            normalized = parts[0] + "." + parts[1]
    elif "." in raw:
        parts = raw.split(".")
        if len(parts) > 2:
            normalized = "".join(parts)
        elif len(parts[1]) == 3 and (
            currency in DOT_THOUSANDS_CURRENCIES
            or loc.startswith(("es-ar", "es-cl", "es-co", "pt-br"))
        ):
            # e.g. Rp 59.000 / CLP 8.490 / COP 25.900 / ARS 11.999
            normalized = "".join(parts)
        else:
            # e.g. 4.990 JOD / 49.99 AED / 12.49 USD
            normalized = raw
    else:
        normalized = raw

    try:
        dec = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"Unparseable amount {num_str!r} -> {normalized!r}") from exc
    if not dec.is_finite() or dec <= 0:
        raise ValueError(f"Non-positive amount: {num_str!r}")
    return float(dec)


def extract_monthly_price(price_text: str, *, country_code: str, locale: str = "en-US") -> dict[str, Any] | None:
    text = clean_text(price_text)
    if not text:
        return None
    before_annual = ANNUAL_CUT_RE.split(text, maxsplit=1)[0].strip()
    if not before_annual or not MONTHLY_CUE_RE.search(before_annual):
        return None
    segment = CTA_SPLIT_RE.split(before_annual, maxsplit=1)[0].strip()
    if not segment:
        segment = before_annual

    candidates: list[tuple[int, str, str]] = []
    for m in PREFIX_TOKEN_RE.finditer(segment):
        token, num = m.group(1), m.group(2)
        if token == "R" and country_code != "ZA":
            continue
        cur = resolve_currency_symbol(token, country_code)
        if cur:
            candidates.append((m.start(), cur, num))
    for m in SUFFIX_TOKEN_RE.finditer(segment):
        num, token = m.group(1), m.group(2)
        cur = resolve_currency_symbol(token, country_code)
        if cur:
            candidates.append((m.start(), cur, num))

    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    for _, cur, num in candidates:
        try:
            amount = parse_disney_amount(num, cur, locale)
            return {
                "amount": amount,
                "currency": cur,
                "rawPriceText": segment[:160],
            }
        except ValueError:
            continue
    return None


def parse_disney_price_html(
    html_text: str,
    *,
    country_code: str,
    locale: str = "en-US",
    source_url: str | None = None,
    observed_at: str | None = None,
) -> dict[str, Any]:
    """Parse Disney+ Help Center article HTML into sorted monthly plans containing Disney+."""
    cc = DISNEY_TO_ISO.get(str(country_code).upper(), str(country_code).upper())
    soup = BeautifulSoup(html_text or "", "html.parser")
    plans: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    seen_keys: set[tuple[str, str, float]] = set()

    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if len(rows) < 2:
            continue
        header_cells = [clean_text(c.get_text(" ", strip=True)) for c in rows[0].find_all(["th", "td"])]
        header0 = header_cells[0] if header_cells else ""
        if ADDON_TABLE_HEADER_RE.search(header0):
            for tr in rows[1:]:
                tds = [clean_text(c.get_text(" ", strip=True)) for c in tr.find_all(["th", "td"])]
                if tds and tds[0]:
                    excluded.append({"name": clean_plan_name(tds[0]), "reason": "addon_table"})
            continue

        table_is_bundle = bool(BUNDLE_RE.search(header0))

        for tr in rows[1:]:
            cells = [clean_text(c.get_text(" ", strip=True)) for c in tr.find_all(["th", "td"])]
            if len(cells) < 2:
                continue
            plan_name = clean_plan_name(cells[0])
            if not plan_name or plan_name.lower() == header0.lower():
                continue
            features = " · ".join(c for c in cells[1:-1] if c)
            price_cell = cells[-1]
            combined_text = f"{plan_name} {features} {price_cell}"

            if EXTRA_MEMBER_RE.search(plan_name):
                excluded.append({"name": plan_name, "reason": "extra_member"})
                continue
            if DISCONTINUED_NAME_RE.search(plan_name) or DISCONTINUED_TEXT_RE.search(combined_text):
                excluded.append({"name": plan_name, "reason": "discontinued_or_legacy"})
                continue
            if not DISNEY_INCLUDED_RE.search(plan_name) or DISNEY_EXCLUDED_RE.search(features):
                excluded.append({"name": plan_name, "reason": "no_disney_plus"})
                continue

            monthly = extract_monthly_price(price_cell, country_code=cc, locale=locale)
            if not monthly:
                excluded.append({"name": plan_name, "reason": "no_monthly_price"})
                continue

            dedup_key = (plan_name.lower(), monthly["currency"], round(monthly["amount"], 4))
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            is_bundle = table_is_bundle or bool(BUNDLE_RE.search(plan_name))
            plans.append({
                "name": plan_name,
                "amount": monthly["amount"],
                "currency": monthly["currency"],
                "period": "month",
                "rawPriceText": monthly["rawPriceText"],
                "features": features[:260],
                "isBundle": is_bundle,
                "sourceUrl": source_url,
                "observedAt": observed_at,
            })

    plans.sort(key=lambda p: (float(p["amount"]), p["name"].lower()))
    return {
        "plans": plans,
        "excludedPlans": excluded,
    }


def _pick_preferred_locale(items: list[dict[str, Any]]) -> dict[str, Any]:
    for item in items:
        if str(item.get("languageCode") or "").upper() == "EN":
            return item
    for item in items:
        if item.get("primaryLocale"):
            return item
    return items[0]


def fetch_locale_catalog(*, timeout: int = 15, retries: int = 3) -> dict[str, dict[str, Any]]:
    last_err = None
    with requests.Session(impersonate="chrome", trust_env=False) as session:
        for attempt in range(1, retries + 1):
            try:
                resp = session.get(
                    LOCALE_OPTIONS_URL,
                    timeout=timeout,
                    headers={"Accept": "application/json", "Cache-Control": "no-cache"},
                )
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}")
                data = resp.json()
                entries = data.get("returnValue") if isinstance(data, dict) else None
                if not isinstance(entries, list) or len(entries) < 50:
                    raise ValueError("Unexpected locale catalog size")
                grouped: dict[str, list[dict[str, Any]]] = {}
                for item in entries:
                    if isinstance(item, dict) and item.get("countryCode"):
                        grouped.setdefault(str(item["countryCode"]).upper(), []).append(item)
                catalog: dict[str, dict[str, Any]] = {}
                for disney_cc, opts in sorted(grouped.items()):
                    chosen = _pick_preferred_locale(opts)
                    iso_cc = DISNEY_TO_ISO.get(disney_cc, disney_cc)
                    catalog[iso_cc] = {
                        "code": iso_cc,
                        "disneyCode": disney_cc,
                        "nameEn": str(chosen.get("countryName") or iso_cc),
                        "localeCode": str(chosen.get("localeCode") or "en-US"),
                        "masterLabel": str(chosen.get("masterLabel") or ""),
                    }
                return catalog
            except Exception as err:
                last_err = err
                if attempt < retries:
                    time.sleep(0.6 * attempt)
    raise RuntimeError(f"Failed to fetch Disney+ locale catalog: {last_err}")


def fetch_country_prices(
    entry: dict[str, Any],
    *,
    name_map: dict[str, tuple[str, str]] | None = None,
    timeout: int = 15,
    retries: int = 4,
    emit=lambda m: None,
) -> dict[str, Any]:
    iso_cc = entry["code"]
    disney_cc = entry["disneyCode"]
    locale = entry["localeCode"]
    master_label = entry["masterLabel"]
    name_en = entry["nameEn"]
    known_zh, known_flag = (name_map or {}).get(iso_cc, (None, None))
    name_zh = known_zh or FALLBACK_COUNTRY_NAMES_ZH.get(iso_cc) or name_en
    flag = known_flag or flag_for_code(iso_cc)

    url = LOAD_ARTICLE_URL_TEMPLATE.format(locale=locale)
    payload = {
        "namespace": "",
        "classname": LOAD_ARTICLE_CLASSNAME,
        "method": "loadArticle",
        "isContinuation": False,
        "params": {
            "articleId": PRICE_ARTICLE_ID,
            "brand": "Disney",
            "country": disney_cc,
            "selectedMeta": master_label,
            "isPreview": False,
        },
        "cacheable": False,
    }

    last_error = "request_failed"
    with requests.Session(impersonate="chrome", trust_env=False) as session:
        for attempt in range(1, retries + 1):
            try:
                resp = session.post(
                    url,
                    json=payload,
                    timeout=timeout,
                    headers={"Accept": "application/json", "Content-Type": "application/json; charset=utf-8"},
                )
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code}"
                    if attempt < retries:
                        time.sleep(0.5 * attempt)
                        continue
                    break
                data = resp.json()
                rv = data.get("returnValue") if isinstance(data, dict) else None
                if not isinstance(rv, dict) or not rv.get("HowTo_Details__c"):
                    last_error = "empty_article_body"
                    if attempt < retries:
                        time.sleep(0.5 * attempt)
                        continue
                    break
                url_name = str(rv.get("UrlName") or "disneyplus-price").strip()
                source_url = (
                    f"https://help.disneyplus.com/article/{url_name}"
                    if locale == "en-US"
                    else f"https://help.disneyplus.com/{locale}/article/{url_name}"
                )
                observed_at = now_iso()
                parsed = parse_disney_price_html(
                    str(rv.get("HowTo_Details__c") or ""),
                    country_code=iso_cc,
                    locale=locale,
                    source_url=source_url,
                    observed_at=observed_at,
                )
                plans = parsed["plans"]
                return {
                    "code": iso_cc,
                    "disneyCode": disney_cc,
                    "name": name_zh,
                    "nameEn": name_en,
                    "flag": flag,
                    "locale": locale,
                    "sourceUrl": source_url,
                    "observedAt": observed_at,
                    "status": "ok" if plans else "pending",
                    "reason": f"官方帮助中心直出 {len(plans)} 个含 Disney+ 月付套餐" if plans else "官方页面未解析到含 Disney+ 的月付套餐",
                    "plans": plans,
                    "excludedPlans": parsed["excludedPlans"],
                    "excluded": False,
                }
            except Exception as err:
                last_error = type(err).__name__
                if attempt < retries:
                    time.sleep(0.5 * attempt)

    emit(f"Disney+ {iso_cc}：采集失败（{last_error}）")
    return {
        "code": iso_cc,
        "disneyCode": disney_cc,
        "name": name_zh,
        "nameEn": name_en,
        "flag": flag,
        "locale": locale,
        "sourceUrl": "https://help.disneyplus.com/article/disneyplus-price",
        "observedAt": now_iso(),
        "status": "error",
        "reason": f"Disney+ 官方价格页请求失败（{last_error}）",
        "plans": [],
        "excludedPlans": [],
        "excluded": False,
    }


def collect_all(
    *,
    existing: dict[str, Any] | None = None,
    name_map: dict[str, tuple[str, str]] | None = None,
    target_countries: set[str] | None = None,
    mode: str = "full",
    workers: int = 6,
    emit=lambda m: None,
) -> dict[str, Any]:
    catalog = fetch_locale_catalog()
    existing_by_code = {
        str(r.get("code") or "").upper(): r
        for r in (existing or {}).get("countries", [])
        if isinstance(r, dict) and r.get("code")
    }

    target_entries = []
    for code, entry in sorted(catalog.items()):
        if target_countries and code not in target_countries:
            continue
        prev = existing_by_code.get(code)
        if mode == "retry" and prev and prev.get("status") == "ok" and prev.get("plans"):
            continue
        target_entries.append(entry)

    emit(f"Disney+ 官网直连采集开始：共 {len(target_entries)} / {len(catalog)} 个官方国家/地区（零住宅代理）")
    fetched_by_code: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(8, workers))) as pool:
        for row in pool.map(
            lambda e: fetch_country_prices(e, name_map=name_map, emit=emit),
            target_entries,
        ):
            fetched_by_code[row["code"]] = row

    rows: list[dict[str, Any]] = []
    for code in sorted(catalog):
        if code in fetched_by_code:
            rows.append(fetched_by_code[code])
        elif code in existing_by_code:
            rows.append(existing_by_code[code])

    ok_count = sum(1 for r in rows if r.get("status") == "ok" and r.get("plans"))
    plan_count = sum(len(r.get("plans") or []) for r in rows)
    emit(f"Disney+ 官网采集完成：{ok_count}/{len(rows)} 个地区有效，共收录 {plan_count} 个含 Disney+ 月付套餐")

    stamp = now_iso()
    return {
        "product": "disney_plus",
        "title": "Disney+",
        "webUpdatedAt": stamp,
        "updatedAt": stamp,
        "sourceDomain": "disneyplus.com",
        "countries": rows,
    }
