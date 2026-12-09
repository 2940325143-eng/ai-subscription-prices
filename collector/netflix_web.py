"""Official Netflix global monthly pricing collector via help.netflix.com.

Fetches official Netflix regional pricing pages directly from
`https://help.netflix.com/en/node/24926/{country}` (zero residential proxy
traffic), extracts ONLY monthly base subscription plans in local currency
(excluding Extra Member add-ons and discontinued notes), marks officially
unsupported regions (`CN`, `RU`, `SY`, `XK`), and sorts each region's tiers
ascending from lowest to highest monthly price.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
import html as html_module
from html.parser import HTMLParser
import re
import time
from typing import Any

from curl_cffi import requests

from collector.common import now_iso

HELP_URL_TEMPLATE = "https://help.netflix.com/en/node/24926/{country}"
AVAILABILITY_URL = "https://help.netflix.com/en/node/14164"

OFFICIALLY_UNSUPPORTED_CODES = frozenset({"CN", "KP", "RU", "SY"})

ZERO_MINOR_UNIT = frozenset({
    "BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW",
    "PYG", "RWF", "UGX", "VND", "VUV", "XAF", "XOF", "XPF",
})
THREE_MINOR_UNIT = frozenset({"BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"})

KNOWN_CURRENCY_CODES = frozenset({
    "AED", "AFN", "ALL", "AMD", "ANG", "AOA", "ARS", "AUD", "AWG",
    "AZN", "BAM", "BBD", "BDT", "BGN", "BHD", "BIF", "BMD", "BND",
    "BOB", "BRL", "BSD", "BTN", "BWP", "BYN", "BZD", "CAD", "CDF",
    "CHF", "CLP", "CNY", "COP", "CRC", "CUP", "CVE", "CZK", "DJF",
    "DKK", "DOP", "DZD", "EGP", "ERN", "ETB", "EUR", "FJD", "FKP",
    "GBP", "GEL", "GHS", "GIP", "GMD", "GNF", "GTQ", "GYD", "HKD",
    "HNL", "HTG", "HUF", "IDR", "ILS", "INR", "IQD", "IRR", "ISK",
    "JMD", "JOD", "JPY", "KES", "KGS", "KHR", "KMF", "KRW", "KWD",
    "KYD", "KZT", "LAK", "LBP", "LKR", "LRD", "LSL", "LYD", "MAD",
    "MDL", "MGA", "MKD", "MMK", "MNT", "MOP", "MRU", "MUR", "MVR",
    "MWK", "MXN", "MYR", "MZN", "NAD", "NGN", "NIO", "NOK", "NPR",
    "NZD", "OMR", "PAB", "PEN", "PGK", "PHP", "PKR", "PLN", "PYG",
    "QAR", "RON", "RSD", "RUB", "RWF", "SAR", "SBD", "SCR", "SDG",
    "SEK", "SGD", "SHP", "SLE", "SOS", "SRD", "SSP", "STN", "SVC",
    "SZL", "THB", "TJS", "TMT", "TND", "TRY", "TTD", "TWD", "TZS",
    "UAH", "UGX", "USD", "UYU", "UZS", "VES", "VND", "VUV", "WST",
    "XAF", "XCD", "XOF", "XPF", "YER", "ZAR", "ZMW", "ZWL",
})

CURRENCY_NAME_TO_CODE = {
    "argentine peso": "ARS",
    "australian dollar": "AUD",
    "bahraini dinar": "BHD",
    "brazilian real": "BRL",
    "brazilian reais": "BRL",
    "british pound": "GBP",
    "bulgarian lev": "BGN",
    "canadian dollar": "CAD",
    "chilean peso": "CLP",
    "colombian peso": "COP",
    "costa rican colon": "CRC",
    "czech crown": "CZK",
    "czech crowns": "CZK",
    "czech koruna": "CZK",
    "danish krone": "DKK",
    "danish kroner": "DKK",
    "egyptian pound": "EGP",
    "euro": "EUR",
    "georgian lari": "GEL",
    "ghanaian cedi": "GHS",
    "hong kong dollar": "HKD",
    "hungarian forint": "HUF",
    "indian rupee": "INR",
    "indonesian rupiah": "IDR",
    "israeli new shekel": "ILS",
    "japanese yen": "JPY",
    "kenyan shilling": "KES",
    "korean won": "KRW",
    "kuwaiti dinar": "KWD",
    "malaysian ringgit": "MYR",
    "mexican peso": "MXN",
    "moroccan dirham": "MAD",
    "new taiwan dollar": "TWD",
    "new zealand dollar": "NZD",
    "nigerian naira": "NGN",
    "norwegian krone": "NOK",
    "norwegian kroner": "NOK",
    "pakistani rupee": "PKR",
    "peruvian sol": "PEN",
    "philippine peso": "PHP",
    "polish zloty": "PLN",
    "pound sterling": "GBP",
    "qatari riyal": "QAR",
    "romanian leu": "RON",
    "romanian lei": "RON",
    "saudi riyal": "SAR",
    "singapore dollar": "SGD",
    "south african rand": "ZAR",
    "swedish krona": "SEK",
    "swedish kronor": "SEK",
    "swiss franc": "CHF",
    "thai baht": "THB",
    "turkish lira": "TRY",
    "uae dirham": "AED",
    "ukrainian hryvnia": "UAH",
    "us dollar": "USD",
    "vietnamese dong": "VND",
}

DOLLAR_BY_COUNTRY = {
    "AU": "AUD",
    "CA": "CAD",
    "HK": "HKD",
    "NZ": "NZD",
    "SG": "SGD",
    "TW": "TWD",
    "US": "USD",
}

PLAN_LINE_RE = re.compile(
    r"^\s*(Standard\s+with\s+(?:ads|adverts)|Mobile|Basic|Standard|Premium)"
    r"\s*\*?\s*:?\s*(.+?)(?:\s*/\s*month\b|\s+per\s+month\b)",
    re.IGNORECASE,
)
EXTRA_MEMBER_LINE_RE = re.compile(r"\bextra\s+member", re.IGNORECASE)
DISCONTINUED_BASIC_RE = re.compile(r"basic\s+plan\s+(?:has\s+been|is)\s+discontinued", re.IGNORECASE)
UNAVAILABLE_COUNTRY_RE = re.compile(r"this\s+information\s+is\s+not\s+available\s+for", re.IGNORECASE)


def flag_for_code(code: str) -> str:
    cc = str(code or "").upper()
    if not re.fullmatch(r"[A-Z]{2}", cc):
        return ""
    return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in cc)


def _minor_unit(currency: str | None) -> int:
    if currency in ZERO_MINOR_UNIT:
        return 0
    if currency in THREE_MINOR_UNIT:
        return 3
    return 2


def parse_netflix_amount(text: str, currency: str | None = None) -> float:
    """Parse localized Netflix monthly price string into a positive float."""
    cur = currency.upper() if currency else None
    match = re.search(r"\d(?:[\d\s\u00a0\u202f.,'’]*\d)?|\d", text or "")
    if not match:
        raise ValueError(f"Missing numeric amount in {text!r}")
    token = re.sub(r"[\s\u00a0\u202f'’]", "", match.group(0))
    dot_count = token.count(".")
    comma_count = token.count(",")

    decimal_sep: str | None = None
    if dot_count and comma_count:
        decimal_sep = "." if token.rfind(".") > token.rfind(",") else ","
    elif dot_count or comma_count:
        sep = "." if dot_count else ","
        groups = token.split(sep)
        tail_width = len(groups[-1])
        expected = _minor_unit(cur)
        if len(groups) == 2:
            if expected and tail_width == expected:
                decimal_sep = sep
            elif tail_width in (1, 2):
                decimal_sep = sep
            elif expected == 3 and tail_width == 3:
                decimal_sep = sep
        elif tail_width != 3 or not all(1 <= len(part) <= 3 for part in groups):
            decimal_sep = sep

    if decimal_sep:
        grouping_sep = "," if decimal_sep == "." else "."
        normalized = token.replace(grouping_sep, "")
        if normalized.count(decimal_sep) > 1:
            head, tail = normalized.rsplit(decimal_sep, 1)
            normalized = head.replace(decimal_sep, "") + "." + tail
        else:
            normalized = normalized.replace(decimal_sep, ".")
    else:
        normalized = token.replace(",", "").replace(".", "")

    try:
        dec = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid Netflix amount {text!r} -> {normalized!r}") from exc
    if not dec.is_finite() or dec <= 0:
        raise ValueError(f"Non-positive Netflix amount {text!r}")
    return float(dec)


class _NetflixHelpParser(HTMLParser):
    """Extract visible text, plan descriptions, and Pricing section lines."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self._heading_tag: str | None = None
        self._heading_parts: list[str] = []
        self._p_depth = 0
        self._p_parts: list[str] = []
        self._li_depth = 0
        self._li_parts: list[str] = []
        self.in_pricing = False
        self.pricing_heading: str | None = None
        self.pricing_lines: list[str] = []
        self.visible_parts: list[str] = []
        self._current_plan_desc: str | None = None
        self.plan_features: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in {"script", "style", "noscript"}:
            self._ignored_depth += 1
            return
        if self._ignored_depth:
            return
        if t in {"h2", "h3"}:
            self._heading_tag = t
            self._heading_parts = []
        if t == "p":
            self._p_depth += 1
            if self._p_depth == 1:
                self._p_parts = []
        if t == "li":
            self._li_depth += 1
            if self._li_depth == 1:
                self._li_parts = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in {"script", "style", "noscript"}:
            self._ignored_depth = max(0, self._ignored_depth - 1)
            return
        if self._ignored_depth:
            return
        if self._heading_tag == t:
            text = " ".join("".join(self._heading_parts).split())
            if re.match(r"^Pricing\s*\(", text, flags=re.IGNORECASE):
                self.in_pricing = True
                self.pricing_heading = text
                self._current_plan_desc = None
            elif self.in_pricing:
                self.in_pricing = False
            self._heading_tag = None
        if t == "p" and self._p_depth:
            self._p_depth -= 1
            if self._p_depth == 0:
                text = " ".join("".join(self._p_parts).split())
                if text:
                    if self.in_pricing:
                        self.pricing_lines.append(text)
                    elif self._li_depth == 0:
                        low = text.casefold()
                        if low in {"mobile", "basic", "standard", "standard with ads", "standard with adverts", "premium"}:
                            self._current_plan_desc = low
                            self.plan_features.setdefault(low, [])
                        elif self._current_plan_desc and text.lower().startswith("note:"):
                            self._current_plan_desc = None
        if t == "li" and self._li_depth:
            self._li_depth -= 1
            if self._li_depth == 0 and self._current_plan_desc and not self.in_pricing:
                text = " ".join("".join(self._li_parts).split())
                if text and len(self.plan_features[self._current_plan_desc]) < 4:
                    self.plan_features[self._current_plan_desc].append(text)

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            return
        self.visible_parts.append(data)
        if self._heading_tag:
            self._heading_parts.append(data)
        if self._p_depth:
            self._p_parts.append(data)
        if self._li_depth:
            self._li_parts.append(data)


def resolve_netflix_currency(price_text: str, heading: str | None, country_code: str = "US") -> str | None:
    for match in re.finditer(r"\b([A-Z]{3})\b", price_text or ""):
        cand = match.group(1)
        if cand in KNOWN_CURRENCY_CODES:
            return cand
    if heading:
        match = re.search(r"Pricing\s*\((.*?)\)", heading, flags=re.IGNORECASE)
        if match:
            name = " ".join(match.group(1).casefold().split())
            candidates = [name]
            if name.endswith("ies"):
                candidates.append(name[:-3] + "y")
            if name.endswith("s"):
                candidates.append(name[:-1])
            for cand in candidates:
                mapped = CURRENCY_NAME_TO_CODE.get(cand)
                if mapped:
                    return mapped
    for sym, code in (("€", "EUR"), ("£", "GBP"), ("₹", "INR"), ("₩", "KRW")):
        if sym in (price_text or ""):
            return code
    if "$" in (price_text or ""):
        return DOLLAR_BY_COUNTRY.get(str(country_code).upper(), "USD")
    return None


def parse_netflix_help_html(
    document: str,
    *,
    country_code: str,
    source_url: str | None = None,
    observed_at: str | None = None,
) -> dict[str, Any]:
    """Parse `help.netflix.com/en/node/24926/{cc}` into sorted monthly plans."""
    cc = str(country_code or "").upper()
    parser = _NetflixHelpParser()
    parser.feed(document or "")

    visible = " ".join("".join(parser.visible_parts).split())
    if UNAVAILABLE_COUNTRY_RE.search(visible) and not parser.pricing_heading:
        return {
            "status": "unavailable",
            "excluded": True,
            "reason": "Netflix 官方帮助中心明确标注该地区暂不可用",
            "plans": [],
            "excludedPlans": [],
            "selectedCountry": cc,
            "specifiedCountry": cc,
        }

    if not parser.pricing_heading:
        raise ValueError("Missing Pricing heading in Netflix help page")

    selected_match = re.search(r'["\']selectedCountry["\']\s*:\s*["\']([A-Za-z]{2})["\']', document or "")
    specified_match = re.search(r'["\']specifiedCountry["\']\s*:\s*["\']([A-Za-z]{2})["\']', document or "")
    selected_country = selected_match.group(1).upper() if selected_match else None
    specified_country = specified_match.group(1).upper() if specified_match else None
    if selected_country and specified_country and (selected_country != cc or specified_country != cc):
        raise ValueError(f"Country mismatch: expected {cc}, got selected={selected_country}, specified={specified_country}")

    plans: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    seen: set[tuple[str, str, float]] = set()

    for raw_line in parser.pricing_lines:
        line = " ".join(html_module.unescape(raw_line).split())
        if not line:
            continue

        matched = PLAN_LINE_RE.search(line)
        if matched:
            official_name = " ".join(matched.group(1).split())
            price_fragment = matched.group(2).strip()
            currency = resolve_netflix_currency(price_fragment, parser.pricing_heading, cc)
            if not currency:
                raise ValueError(f"Unmapped currency for {cc} {official_name}: {price_fragment!r} ({parser.pricing_heading!r})")
            amount = parse_netflix_amount(price_fragment, currency)

            dedup_key = (official_name.casefold(), currency, round(amount, 4))
            if dedup_key not in seen:
                seen.add(dedup_key)
                features_list = parser.plan_features.get(official_name.casefold()) or []
                plans.append({
                    "name": official_name,
                    "amount": amount,
                    "currency": currency,
                    "period": "month",
                    "rawPriceText": line[:160],
                    "features": " · ".join(features_list)[:260],
                    "isBundle": False,
                    "sourceUrl": source_url,
                    "observedAt": observed_at,
                })
            continue

        if DISCONTINUED_BASIC_RE.search(line):
            excluded.append({"name": "Basic", "reason": "discontinued_or_legacy"})
            continue
        if EXTRA_MEMBER_LINE_RE.search(line) and re.search(r"(?:/\s*|\bper\s+)month\b", line, re.IGNORECASE):
            excluded.append({"name": line[:120], "reason": "extra_member"})
            continue

    if not plans:
        raise ValueError(f"No monthly Netflix plans parsed under {parser.pricing_heading!r}")

    plans.sort(key=lambda p: (float(p["amount"]), p["name"].lower()))
    return {
        "status": "ok",
        "excluded": False,
        "reason": f"Netflix 官方帮助中心直出 {len(plans)} 个月付套餐（{parser.pricing_heading}）",
        "plans": plans,
        "excludedPlans": excluded,
        "selectedCountry": selected_country or cc,
        "specifiedCountry": specified_country or cc,
    }


def fetch_country_prices(
    entry: dict[str, Any],
    *,
    timeout: int = 15,
    retries: int = 4,
    emit=lambda m: None,
) -> dict[str, Any]:
    code = str(entry["code"]).upper()
    name_zh = str(entry.get("name") or code)
    name_en = str(entry.get("nameEn") or name_zh)
    flag = str(entry.get("flag") or flag_for_code(code))
    url = HELP_URL_TEMPLATE.format(country=code.lower())

    if code in OFFICIALLY_UNSUPPORTED_CODES:
        return {
            "code": code,
            "name": name_zh,
            "nameEn": name_en,
            "flag": flag,
            "locale": f"en-{code}",
            "sourceUrl": AVAILABILITY_URL,
            "observedAt": now_iso(),
            "status": "unavailable",
            "reason": "Netflix 官方暂不支持该国家/地区",
            "plans": [],
            "excludedPlans": [],
            "excluded": True,
        }

    last_error = "request_failed"
    with requests.Session(impersonate="chrome", trust_env=False) as session:
        for attempt in range(1, retries + 1):
            try:
                resp = session.get(
                    url,
                    timeout=timeout,
                    headers={"Accept": "text/html,application/xhtml+xml", "Cache-Control": "no-cache"},
                )
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code}"
                    if attempt < retries:
                        time.sleep(0.5 * attempt)
                        continue
                    break
                observed_at = now_iso()
                parsed = parse_netflix_help_html(
                    resp.text,
                    country_code=code,
                    source_url=url,
                    observed_at=observed_at,
                )
                return {
                    "code": code,
                    "name": name_zh,
                    "nameEn": name_en,
                    "flag": flag,
                    "locale": f"en-{code}",
                    "sourceUrl": AVAILABILITY_URL if parsed["excluded"] else url,
                    "observedAt": observed_at,
                    "status": parsed["status"],
                    "reason": parsed["reason"],
                    "plans": parsed["plans"],
                    "excludedPlans": parsed["excludedPlans"],
                    "excluded": parsed["excluded"],
                }
            except Exception as err:
                last_error = f"{type(err).__name__}: {err}"
                if attempt < retries:
                    time.sleep(0.5 * attempt)

    emit(f"Netflix {code}：采集失败（{last_error}）")
    return {
        "code": code,
        "name": name_zh,
        "nameEn": name_en,
        "flag": flag,
        "locale": f"en-{code}",
        "sourceUrl": url,
        "observedAt": now_iso(),
        "status": "error",
        "reason": f"Netflix 官方帮助页采集失败（{last_error}）",
        "plans": [],
        "excludedPlans": [],
        "excluded": False,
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

    catalog: dict[str, dict[str, Any]] = {}
    for item in country_entries:
        code = str(item.get("code") or "").upper()
        if re.fullmatch(r"[A-Z]{2}", code) and code not in catalog:
            catalog[code] = {
                "code": code,
                "name": str(item.get("name") or code),
                "nameEn": str(item.get("nameEn") or item.get("name") or code),
                "flag": str(item.get("flag") or flag_for_code(code)),
            }

    targets = []
    for code, entry in sorted(catalog.items()):
        if target_countries and code not in target_countries:
            continue
        prev = existing_by_code.get(code)
        if mode == "retry" and prev and (prev.get("excluded") or (prev.get("status") == "ok" and prev.get("plans"))):
            continue
        targets.append(entry)

    emit(f"Netflix 官网直连采集开始：共 {len(targets)} / {len(catalog)} 个国家/地区（零住宅代理）")
    fetched_by_code: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(10, workers))) as pool:
        for row in pool.map(lambda e: fetch_country_prices(e, emit=emit), targets):
            fetched_by_code[row["code"]] = row

    rows: list[dict[str, Any]] = []
    for code in sorted(catalog):
        if code in fetched_by_code:
            rows.append(fetched_by_code[code])
        elif code in existing_by_code:
            rows.append(existing_by_code[code])

    ok_count = sum(1 for r in rows if not r.get("excluded") and r.get("status") == "ok" and r.get("plans"))
    excluded_count = sum(1 for r in rows if r.get("excluded"))
    plan_count = sum(len(r.get("plans") or []) for r in rows if not r.get("excluded"))
    emit(f"Netflix 官网采集完成：{ok_count} 个地区有效（官方不支持 {excluded_count} 区），共收录 {plan_count} 个月付套餐")

    stamp = now_iso()
    return {
        "product": "netflix",
        "title": "Netflix",
        "webUpdatedAt": stamp,
        "updatedAt": stamp,
        "sourceDomain": "netflix.com",
        "countries": rows,
    }
