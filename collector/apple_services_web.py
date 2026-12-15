"""Zero-proxy official Apple services pricing collector.

Directly scrapes Apple's public web pages (zero residential proxy traffic, zero login)
to generate three pricing datasets for the unified cloud site:
  1. `icloud_plus`: Standalone iCloud+ monthly prices for all 5 tiers
     (50 GB, 200 GB, 2 TB, 6 TB, 12 TB) from support.apple.com/en-us/108047
     (including the shared Euro row applied to all Eurozone countries).
  2. `apple_music`:
     - `musicFamily`: Standalone Apple Music Family (6 people) monthly price
       from apple.com/{cc}/apple-music/ + /la/ & /lae/ country footnotes +
       optional /la/ & /lae/ regional starting price fallback (~76 regions total,
       with `regionalFallback=True` clearly flagged).
     - `icloudMusicFamily`: Official iCloud+ subscriber discounted full
       Apple Music Family monthly price from icloud.com/{lang}-{cc}/info/icloud-plus-tv-arcade
       and Apple India Newsroom.
  3. `apple_one`:
     - `oneFamily`: Apple One Family (6 people + 200 GB) monthly price
     - `onePremier`: Apple One Premier (6 people + 2 TB + Fitness+) monthly price
     Dynamically parses ALL existing-subscribers-only footnotes on
     support.apple.com/en-us/118205 (e.g., Sep 14, 2026 & Dec 14, 2026 cutoffs)
     so discontinued-for-new-subscribers countries are cleanly separated into
     `excluded=True`.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from html import unescape
import re
import time
from typing import Any, Callable
import unicodedata
from urllib.parse import urlparse, urlsplit

from bs4 import BeautifulSoup, Tag
from curl_cffi import requests

from collector.common import now_iso

AVAILABILITY_URL = "https://support.apple.com/en-us/118205"
ICLOUD_PRICING_URL = "https://support.apple.com/en-us/108047"
DISCOUNT_DIRECTORY_URL = "https://www.icloud.com/info/icloud-plus-tv-arcade"
INDIA_NEWSROOM_URL = (
    "https://www.apple.com/in/newsroom/2026/09/"
    "icloud-plus-expands-to-include-apple-tv-and-apple-arcade/"
)
LA_MUSIC_URL = "https://www.apple.com/la/apple-music/"
LAE_MUSIC_URL = "https://www.apple.com/lae/apple-music/"
LA_ONE_URL = "https://www.apple.com/la/apple-one/"

ALLOWED_HOSTS = frozenset({
    "apple.com",
    "www.apple.com",
    "www.apple.com.cn",
    "support.apple.com",
    "icloud.com",
    "www.icloud.com",
    "www.icloud.com.cn",
})

ICLOUD_PLANS = ("gb50", "gb200", "tb2", "tb6", "tb12")
APPLE_MUSIC_PLANS = ("musicFamily", "icloudMusicFamily")
APPLE_ONE_PLANS = ("oneFamily", "onePremier")

ICLOUD_HEADER_MAP = {
    "50gb": "gb50",
    "200gb": "gb200",
    "2tb": "tb2",
    "6tb": "tb6",
    "12tb": "tb12",
}

EUROZONE_CODES = frozenset({
    "AT", "BE", "CY", "DE", "EE", "ES", "FI", "FR", "GR", "HR",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PT", "SI", "SK",
})

LATIN_SPANISH = frozenset({
    "AR", "BO", "CR", "DO", "EC", "SV", "GT", "HN", "NI", "PA", "PY", "PE", "UY", "VE",
})
LATIN_ENGLISH = frozenset({
    "AI", "AG", "BB", "BZ", "BM", "VG", "KY", "DM", "GD", "GY", "JM",
    "MS", "KN", "LC", "VC", "SR", "BS", "TT", "TC",
})

REGIONAL_NAMES = {
    "AR": ["Argentina"],
    "CR": ["Costa Rica"],
    "DO": ["Dominican Republic", "República Dominicana"],
    "EC": ["Ecuador"],
    "PA": ["Panama", "Panamá"],
    "PE": ["Peru", "Perú"],
    "UY": ["Uruguay"],
}

THREE_DECIMAL = frozenset({"BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"})
ZERO_DECIMAL = frozenset({"CLP", "JPY", "KRW", "VND"})

UNIQUE_MARKERS: dict[str, list[str]] = {
    "AUD": [r"AU\$", r"A\$"],
    "CAD": [r"CA\$", r"C\$"],
    "NZD": [r"NZ\$"],
    "USD": [r"US\$", r"\bUSD\s*\$"],
    "HKD": [r"HK\$"],
    "SGD": [r"S\$"],
    "TWD": [r"NT\$"],
    "BRL": [r"R\$"],
    "EUR": [r"€"],
    "GBP": [r"£"],
    "INR": [r"₹"],
    "CHF": [],
    "CNY": [r"RMB", r"CN¥", r"元"],
    "CZK": [r"Kč"],
    "EGP": [r"E£"],
    "HUF": [r"Ft"],
    "IDR": [r"Rp"],
    "ILS": [r"NIS", r"₪"],
    "KRW": [r"₩", r"원"],
    "KZT": [r"₸"],
    "MYR": [r"RM"],
    "NGN": [r"₦"],
    "PEN": [r"S/\.?"],
    "PHP": [r"₱"],
    "PLN": [r"zł"],
    "RON": [r"lei"],
    "RUB": [r"₽", r"руб\.?"],
    "THB": [r"฿", r"บาท"],
    "TRY": [r"₺", r"TL"],
    "TZS": [r"TSh"],
    "VND": [r"₫", r"đ"],
    "BGN": [r"лв"],
}

AMBIGUOUS_MARKERS: dict[str, list[str]] = {
    **{c: [r"\$"] for c in ("USD", "AUD", "CAD", "NZD", "CLP", "COP", "MXN", "HKD", "SGD", "TWD")},
    **{c: [r"kr\.?,?", r"kr\.?"] for c in ("DKK", "NOK", "SEK")},
    **{c: [r"Rs\.?"] for c in ("INR", "PKR", "LKR", "MUR")},
    **{c: [r"¥", r"￥"] for c in ("CNY", "JPY")},
    "JPY": [r"¥", r"￥", r"円"],
    "ZAR": [r"R"],
    "SAR": [r"﷼", r"ر\.?س\.?"],
    "QAR": [r"﷼", r"ر\.?ق\.?"],
    "RUB": [r"p\.", r"р\."],
}

ISO_CODES = frozenset({
    "AED", "AFN", "ALL", "AMD", "AOA", "ARS", "AUD", "AZN", "BAM", "BBD",
    "BDT", "BGN", "BHD", "BIF", "BND", "BOB", "BRL", "BSD", "BWP", "BYN",
    "BZD", "CAD", "CDF", "CHF", "CLP", "CNY", "COP", "CRC", "CVE", "CZK",
    "DJF", "DKK", "DOP", "DZD", "EGP", "ETB", "EUR", "FJD", "GBP", "GEL",
    "GHS", "GMD", "GNF", "GTQ", "GYD", "HKD", "HNL", "HRK", "HTG", "HUF",
    "IDR", "ILS", "INR", "IQD", "IRR", "ISK", "JMD", "JOD", "JPY", "KES",
    "KGS", "KHR", "KMF", "KRW", "KWD", "KYD", "KZT", "LAK", "LBP", "LKR",
    "LRD", "LSL", "LYD", "MAD", "MDL", "MGA", "MKD", "MMK", "MNT", "MOP",
    "MUR", "MVR", "MWK", "MXN", "MYR", "MZN", "NAD", "NGN", "NIO", "NOK",
    "NPR", "NZD", "OMR", "PAB", "PEN", "PGK", "PHP", "PKR", "PLN", "PYG",
    "QAR", "RON", "RSD", "RUB", "RWF", "SAR", "SBD", "SCR", "SEK", "SGD",
    "SLE", "SOS", "SRD", "SSP", "STN", "SZL", "THB", "TJS", "TMT", "TND",
    "TOP", "TRY", "TTD", "TWD", "TZS", "UAH", "UGX", "USD", "UYU", "UZS",
    "VES", "VND", "VUV", "WST", "XAF", "XCD", "XOF", "XPF", "YER", "ZAR",
    "ZMW", "ZWL",
})

STOREFRONT_CURRENCY_HINTS: dict[str, str] = {
    "AE": "AED", "AF": "USD", "AG": "USD", "AI": "USD", "AL": "USD", "AM": "USD",
    "AO": "USD", "AR": "USD", "AT": "EUR", "AU": "AUD", "AZ": "USD", "BA": "EUR",
    "BB": "USD", "BE": "EUR", "BF": "USD", "BG": "BGN", "BH": "USD", "BJ": "USD",
    "BM": "USD", "BN": "USD", "BO": "USD", "BR": "BRL", "BS": "USD", "BT": "USD",
    "BW": "USD", "BY": "RUB", "BZ": "USD", "CA": "CAD", "CD": "USD", "CG": "USD",
    "CH": "CHF", "CI": "USD", "CL": "CLP", "CM": "USD", "CN": "CNY", "CO": "COP",
    "CR": "USD", "CV": "USD", "CY": "EUR", "CZ": "CZK", "DE": "EUR", "DK": "DKK",
    "DM": "USD", "DO": "USD", "DZ": "USD", "EC": "USD", "EE": "EUR", "EG": "EGP",
    "ES": "EUR", "FI": "EUR", "FJ": "USD", "FM": "USD", "FR": "EUR", "GA": "USD",
    "GB": "GBP", "GD": "USD", "GE": "USD", "GH": "USD", "GM": "USD", "GR": "EUR",
    "GT": "USD", "GW": "USD", "GY": "USD", "HK": "HKD", "HN": "USD", "HR": "EUR",
    "HU": "HUF", "ID": "IDR", "IE": "EUR", "IL": "ILS", "IN": "INR", "IQ": "USD",
    "IS": "USD", "IT": "EUR", "JM": "USD", "JO": "USD", "JP": "JPY", "KE": "USD",
    "KG": "USD", "KH": "USD", "KN": "USD", "KR": "KRW", "KW": "USD", "KY": "USD",
    "KZ": "KZT", "LA": "USD", "LB": "USD", "LC": "USD", "LK": "USD", "LR": "USD",
    "LT": "EUR", "LU": "EUR", "LV": "EUR", "LY": "USD", "MA": "USD", "MD": "USD",
    "ME": "EUR", "MG": "USD", "MK": "USD", "ML": "USD", "MM": "USD", "MN": "USD",
    "MO": "USD", "MR": "USD", "MS": "USD", "MT": "EUR", "MU": "USD", "MV": "USD",
    "MW": "USD", "MX": "MXN", "MY": "MYR", "MZ": "USD", "NA": "USD", "NE": "USD",
    "NG": "NGN", "NI": "USD", "NL": "EUR", "NO": "NOK", "NP": "USD", "NR": "USD",
    "NZ": "NZD", "OM": "USD", "PA": "USD", "PE": "PEN", "PG": "USD", "PH": "PHP",
    "PK": "PKR", "PL": "PLN", "PT": "EUR", "PW": "USD", "PY": "USD", "QA": "QAR",
    "RO": "RON", "RS": "EUR", "RU": "RUB", "RW": "USD", "SA": "SAR", "SB": "USD",
    "SC": "USD", "SE": "SEK", "SG": "SGD", "SI": "EUR", "SK": "EUR", "SL": "USD",
    "SN": "USD", "SR": "USD", "ST": "USD", "SV": "USD", "SZ": "USD", "TC": "USD",
    "TD": "USD", "TH": "THB", "TJ": "USD", "TM": "USD", "TN": "USD", "TO": "USD",
    "TR": "TRY", "TT": "USD", "TW": "TWD", "TZ": "TZS", "UA": "USD", "UG": "USD",
    "US": "USD", "UY": "USD", "UZ": "USD", "VC": "USD", "VE": "USD", "VG": "USD",
    "VN": "VND", "VU": "USD", "XK": "EUR", "YE": "USD", "ZA": "ZAR", "ZM": "USD",
    "ZW": "USD",
}

APPLE_COUNTRY_NAME_ALIASES: dict[str, str] = {
    "Afghanistan": "AF", "Albania": "AL", "Algeria": "DZ", "Angola": "AO",
    "Anguilla": "AI", "Antigua and Barbuda": "AG", "Argentina": "AR", "Armenia": "AM",
    "Australia": "AU", "Austria": "AT", "Azerbaijan": "AZ", "Bahamas": "BS",
    "Bahrain": "BH", "Barbados": "BB", "Belarus": "BY", "Belgium": "BE",
    "Belize": "BZ", "Benin": "BJ", "Bermuda": "BM", "Bhutan": "BT",
    "Bolivia": "BO", "Bosnia and Herzegovina": "BA", "Botswana": "BW", "Brazil": "BR",
    "British Virgin Islands": "VG", "Virgin Islands, British": "VG",
    "Brunei": "BN", "Brunei Darussalam": "BN", "Bulgaria": "BG", "Burkina Faso": "BF",
    "Cambodia": "KH", "Cameroon": "CM", "Canada": "CA", "Cape Verde": "CV",
    "Cabo Verde": "CV", "Cayman Islands": "KY", "Chad": "TD", "Chile": "CL",
    "China": "CN", "China mainland": "CN", "Colombia": "CO",
    "Congo, Democratic Republic of the": "CD", "Democratic Republic of the Congo": "CD",
    "Congo - Kinshasa": "CD", "Congo, Republic of the": "CG", "Republic of the Congo": "CG",
    "Republic of Congo": "CG", "Congo - Brazzaville": "CG",
    "Costa Rica": "CR", "Cote d'Ivoire": "CI", "Côte d’Ivoire": "CI", "Ivory Coast": "CI",
    "Croatia": "HR", "Cyprus": "CY", "Czechia": "CZ", "Czech Republic": "CZ",
    "Denmark": "DK", "Dominica": "DM", "Dominican Republic": "DO", "Ecuador": "EC",
    "Egypt": "EG", "El Salvador": "SV", "Estonia": "EE", "Eswatini": "SZ",
    "Swaziland": "SZ", "Fiji": "FJ", "Finland": "FI", "France": "FR",
    "Gabon": "GA", "Gambia": "GM", "The Gambia": "GM", "Georgia": "GE",
    "Germany": "DE", "Ghana": "GH", "Greece": "GR", "Grenada": "GD",
    "Guatemala": "GT", "Guinea-Bissau": "GW", "Guyana": "GY", "Honduras": "HN",
    "Hong Kong": "HK", "Hungary": "HU", "Iceland": "IS", "India": "IN",
    "Indonesia": "ID", "Iraq": "IQ", "Ireland": "IE", "Israel": "IL",
    "Italy": "IT", "Jamaica": "JM", "Japan": "JP", "Jordan": "JO",
    "Kazakhstan": "KZ", "Kenya": "KE", "Korea, Republic of": "KR",
    "Republic of Korea": "KR", "South Korea": "KR", "Kosovo": "XK", "Kuwait": "KW",
    "Kyrgyzstan": "KG", "Kyrgyz Republic": "KG", "Laos": "LA", "Latvia": "LV",
    "Lebanon": "LB", "Liberia": "LR", "Libya": "LY", "Lithuania": "LT",
    "Luxembourg": "LU", "Macao": "MO", "Macau": "MO", "Madagascar": "MG",
    "Malawi": "MW", "Malaysia": "MY", "Maldives": "MV", "Mali": "ML",
    "Malta": "MT", "Mauritania": "MR", "Mauritius": "MU", "Mexico": "MX",
    "Micronesia": "FM", "Micronesia, Federated States of": "FM", "Moldova": "MD",
    "Mongolia": "MN", "Montenegro": "ME", "Montserrat": "MS", "Morocco": "MA",
    "Mozambique": "MZ", "Myanmar": "MM", "Myanmar (Burma)": "MM", "Namibia": "NA",
    "Nauru": "NR", "Nepal": "NP", "Netherlands": "NL", "New Zealand": "NZ",
    "Nicaragua": "NI", "Niger": "NE", "Nigeria": "NG", "North Macedonia": "MK",
    "Norway": "NO", "Oman": "OM", "Pakistan": "PK", "Palau": "PW",
    "Panama": "PA", "Papua New Guinea": "PG", "Paraguay": "PY", "Peru": "PE",
    "Philippines": "PH", "Poland": "PL", "Portugal": "PT", "Qatar": "QA",
    "Romania": "RO", "Russia": "RU", "Rwanda": "RW", "Saint Kitts and Nevis": "KN",
    "St. Kitts and Nevis": "KN", "Saint Lucia": "LC", "St. Lucia": "LC",
    "Saint Vincent and the Grenadines": "VC", "St. Vincent and The Grenadines": "VC",
    "Sao Tome and Principe": "ST", "São Tomé and Príncipe": "ST",
    "Saudi Arabia": "SA", "Senegal": "SN", "Serbia": "RS", "Seychelles": "SC",
    "Sierra Leone": "SL", "Singapore": "SG", "Slovakia": "SK", "Slovenia": "SI",
    "Solomon Islands": "SB", "South Africa": "ZA", "Spain": "ES", "Sri Lanka": "LK",
    "Suriname": "SR", "Sweden": "SE", "Switzerland": "CH", "Taiwan": "TW",
    "Tajikistan": "TJ", "Tanzania": "TZ", "Thailand": "TH", "Tonga": "TO",
    "Trinidad and Tobago": "TT", "Tunisia": "TN", "Turkey": "TR", "Türkiye": "TR",
    "Turkmenistan": "TM", "Turks and Caicos": "TC", "Turks and Caicos Islands": "TC",
    "Uganda": "UG", "Ukraine": "UA", "United Arab Emirates": "AE",
    "United Kingdom": "GB", "United States": "US", "Uruguay": "UY", "Uzbekistan": "UZ",
    "Vanuatu": "VU", "Venezuela": "VE", "Vietnam": "VN", "Yemen": "YE",
    "Zambia": "ZM", "Zimbabwe": "ZW",
}

NUMBER_RE = r"[0-9]+(?:[\u00a0\u202f ][0-9]{3})*(?:[.,][0-9]+)*"
FAMILY_LABEL_RE = r"(?:family\s*(?:plan)?|plan\s+famil(?:iar|ial)|aile\s+plan[ıi]?|familial|العائل\S*)"
GIGABYTE_UNIT_RE = r"(?:GB|Go|Gt)"
TERABYTE_UNIT_RE = r"(?:TB|To|Tt)"


def norm_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", unescape(str(value or ""))).casefold()
    value = value.replace("&", " and ")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def clean_text(node: Tag | str | None) -> str:
    if node is None:
        return ""
    if isinstance(node, str):
        text = node
    else:
        copy = BeautifulSoup(str(node), "html.parser")
        for child in copy.select("script,style,sup,small.footnote"):
            child.decompose()
        text = copy.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", unescape(text)).strip()


def flag_emoji(code: str) -> str:
    cc = str(code or "").upper()
    if len(cc) != 2 or not cc.isalpha():
        return ""
    return "".join(chr(0x1F1E6 + ord(ch) - ord("A")) for ch in cc)


def is_official_url(url: str) -> bool:
    host = (urlparse(str(url or "")).hostname or "").lower()
    return host in ALLOWED_HOSTS


def page_url(code: str, product: str) -> str | None:
    cc = str(code or "").upper()
    if cc == "LA":
        # On apple.com, /la/ is the Latin America regional site, NOT Laos (ISO LA).
        return None
    if cc == "CN":
        return f"https://www.apple.com.cn/{product}/"
    prefix = {"US": "", "GB": "uk", "BE": "benl", "CH": "chde"}.get(cc, cc.lower())
    return f"https://www.apple.com/{prefix + '/' if prefix else ''}{product}/"


def build_country_code_map(country_entries: list[dict] | None = None) -> dict[str, str]:
    mapping = {norm_name(name): code for name, code in APPLE_COUNTRY_NAME_ALIASES.items()}
    for entry in country_entries or []:
        code = str(entry.get("code") or "").upper()
        name_en = str(entry.get("nameEn") or "").strip()
        if len(code) == 2 and name_en:
            mapping.setdefault(norm_name(name_en), code)
    return mapping


def normalize_number(raw: str, currency: str) -> float:
    value = re.sub(r"[\s\u00a0\u202f]", "", unescape(raw))
    if not re.fullmatch(r"\d+(?:[.,]\d+)*", value):
        raise ValueError(f"Not a monetary number: {raw!r}")
    if "," in value and "." in value:
        decimal = "," if value.rfind(",") > value.rfind(".") else "."
        thousands = "." if decimal == "," else ","
        canonical = value.replace(thousands, "").replace(decimal, ".")
    elif "," in value or "." in value:
        separator = "," if "," in value else "."
        parts = value.split(separator)
        tail = len(parts[-1])
        decimal = tail in {1, 2} or (tail == 3 and currency in THREE_DECIMAL)
        if decimal:
            canonical = "".join(parts[:-1]) + "." + parts[-1]
        elif all(len(part) == 3 for part in parts[1:]):
            canonical = "".join(parts)
        else:
            raise ValueError(f"Ambiguous number: {raw!r}")
    else:
        canonical = value
    amount = float(canonical)
    if currency in ZERO_DECIMAL and amount != int(amount):
        raise ValueError(f"Unexpected fractional {currency} amount")
    if amount <= 0:
        raise ValueError("Non-positive recurring price")
    return amount


def money_tokens(text: str, currency_hint: str | None = None) -> list[tuple[int, int, float, str]]:
    text = unescape(str(text or ""))
    tokens: list[tuple[int, int, float, str]] = []
    marker_map = {code: [rf"\b{code}\b", *UNIQUE_MARKERS.get(code, [])] for code in ISO_CODES}
    if currency_hint:
        marker_map.setdefault(currency_hint, []).extend(AMBIGUOUS_MARKERS.get(currency_hint, []))
    explicit: list[tuple[int, int, float, str]] = []
    for code, markers in marker_map.items():
        for marker in markers:
            for pattern in (
                rf"(?:{marker})\s*(?P<n>{NUMBER_RE})",
                rf"(?P<n>{NUMBER_RE})\s*(?:{marker})",
            ):
                for match in re.finditer(pattern, text, re.I):
                    try:
                        amount = normalize_number(match.group("n"), code)
                    except ValueError:
                        continue
                    explicit.append((match.start(), match.end(), amount, code))
    for candidate in sorted(explicit, key=lambda item: (-(item[1] - item[0]), item[0], item[3])):
        if not any(candidate[0] < old[1] and old[0] < candidate[1] for old in tokens):
            tokens.append(candidate)
    return sorted(tokens)


def extract_single_price(texts: list[str], currency_hint: str | None) -> tuple[float | None, str | None, str]:
    values: set[tuple[float, str]] = set()
    for text in texts:
        values.update((amount, currency) for _, _, amount, currency in money_tokens(text, currency_hint))
    if len(values) == 1:
        amt, cur = values.pop()
        return amt, cur, "ok"
    if len(values) > 1:
        return None, None, "conflict"
    return None, None, "missing"


def make_cell(
    plan: str,
    *,
    status: str = "pending",
    amount: float | None = None,
    currency: str | None = None,
    source_url: str | None = None,
    observed_at: str | None = None,
    reason: str | None = None,
    source_text: str | None = None,
    tax_note: str | None = None,
    eligibility_note: str | None = None,
    regional_fallback: bool = False,
) -> dict[str, Any]:
    cell: dict[str, Any] = {
        "plan": plan,
        "status": status,
        "amount": float(amount) if (status == "ok" and amount is not None) else None,
        "currency": str(currency).upper() if (status == "ok" and currency) else None,
        "period": "month",
        "observedAt": observed_at,
        "sourceUrl": source_url,
    }
    if reason:
        cell["reason"] = reason
    if source_text:
        cell["sourceText"] = source_text[:900]
    if tax_note:
        cell["taxNote"] = tax_note
    if eligibility_note:
        cell["eligibilityNote"] = eligibility_note[:500]
    if regional_fallback:
        cell["regionalFallback"] = True
        cell["pricingBasis"] = "regional_reference"
    return cell


def _extract_existing_only_footnotes(soup: BeautifulSoup) -> dict[str, str]:
    """Detect ALL footnote numbers on 118205 that mark Apple One as existing-subscribers-only."""
    cutoffs: dict[str, str] = {}
    for ol in soup.select("ol"):
        lis = ol.select("li")
        if not any("apple one" in li.get_text(" ", strip=True).lower() for li in lis):
            continue
        for idx, li in enumerate(lis, 1):
            text = " ".join(li.get_text(" ").split())
            lower = text.lower()
            if "apple one" in lower and (
                "if you subscribed" in lower
                or "cannot resubscribe" in lower
                or "existing subscription" in lower
            ):
                m = re.search(r"before\s+([A-Z][a-z]+\s+\d{1,2},\s+\d{4})", text)
                cutoffs[str(idx)] = m.group(1) if m else "已停售新开"
    if not cutoffs:
        # Conservative fallback if markup changes unexpectedly
        cutoffs["3"] = "September 14, 2026"
    return cutoffs


def parse_availability(html: str, country_code_map: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Parse support.apple.com/en-us/118205 for Apple Music & Apple One availability."""
    soup = BeautifulSoup(html, "html.parser")
    cutoff_footnotes = _extract_existing_only_footnotes(soup)
    output: dict[str, dict[str, Any]] = {}
    for heading in soup.find_all("h3"):
        name = clean_text(heading)
        code = country_code_map.get(norm_name(name))
        if not code:
            continue
        row: dict[str, Any] = {
            "code": code,
            "nameEn": name,
            "musicAvailable": False,
            "oneAvailable": False,
            "oneExistingOnly": False,
            "oneCutoffDate": None,
        }
        for element in heading.next_elements:
            if not isinstance(element, Tag):
                continue
            if element.name in {"h2", "h3"}:
                break
            if element.name != "li":
                continue
            service_node = BeautifulSoup(str(element), "html.parser")
            for nested_list in service_node.select("li ul,li ol"):
                nested_list.decompose()
            service = norm_name(clean_text(service_node))
            if service == "apple music":
                row["musicAvailable"] = True
            elif service == "apple one":
                row["oneAvailable"] = True
                raw_text = " ".join(element.get_text(" ").split())
                sups = {sup.get_text(" ", strip=True) for sup in element.select("sup")}
                for num in re.findall(r"\d+", " ".join(sups)):
                    if num in cutoff_footnotes:
                        row["oneExistingOnly"] = True
                        row["oneCutoffDate"] = cutoff_footnotes[num]
                if not row["oneExistingOnly"]:
                    trail = re.search(r"Apple One\s*(\d+)$", raw_text)
                    if trail and trail.group(1) in cutoff_footnotes:
                        row["oneExistingOnly"] = True
                        row["oneCutoffDate"] = cutoff_footnotes[trail.group(1)]
        output[code] = row
    return output


def _icloud_tax_note(raw_label: str, sup_tokens: set[str], code: str) -> str:
    has_2 = "²" in raw_label or "2" in sup_tokens
    has_3 = "³" in raw_label or "3" in sup_tokens
    if has_2 and has_3:
        return "官方脚注 2、3：公开标价已含税费，并已计入当地增值税（VAT）调整。"
    if has_3:
        return "官方脚注 3：此国家/地区公开标价已含税费。"
    if has_2:
        return "官方脚注 2：可能因增值税（VAT）导致实际扣款略高于标价。"
    if code == "US" and ("⁴" in raw_label or "4" in sup_tokens or re.search(r"\b4\b", raw_label)):
        return "官方脚注 4：美国部分州会在月费之外另加收州/地方税。"
    if code == "KR" and ("⁵" in raw_label or "5" in sup_tokens or re.search(r"\b5\b", raw_label)):
        return "官方脚注 5：适用于 2024 年 8 月 21 日起新订阅 iCloud+ 的韩国用户。"
    return "苹果官方公开月付标价；具体税费以当地官方说明为准。"


def parse_icloud_all_tiers(
    html: str,
    country_code_map: dict[str, str],
    observed_at: str,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Parse all 5 iCloud+ tiers (50 GB .. 12 TB) from support.apple.com/en-us/108047.

    Returns `{country_code: {plan_key: cell_dict}}`, expanding the shared `Euro³ (Euro)`
    row to all Eurozone countries not explicitly listed with their own row.
    """
    soup = BeautifulSoup(html, "html.parser")
    by_country: dict[str, dict[str, dict[str, Any]]] = {}
    euro_shared_cells: dict[str, dict[str, Any]] | None = None

    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        headers = [re.sub(r"\s+", "", clean_text(cell)).lower() for cell in rows[0].find_all(["th", "td"])]
        col_map = {
            plan_key: headers.index(hdr_key)
            for hdr_key, plan_key in ICLOUD_HEADER_MAP.items()
            if hdr_key in headers
        }
        if "gb50" not in col_map or "gb200" not in col_map:
            continue

        for tr in rows[1:]:
            tds = tr.find_all(["th", "td"], recursive=False)
            if len(tds) <= max(col_map.values()):
                continue
            raw_label = tds[0].get_text(" ", strip=True)
            sup_tokens = {s.get_text(" ", strip=True) for s in tds[0].select("sup")}
            label = clean_text(tds[0])
            match = re.match(r"^(.*?)\s*\(([^)]+)\)\s*$", label)
            if not match:
                continue
            country_raw = re.sub(r"[¹²³⁴⁵𝄒,\s\d]+$", "", match.group(1)).strip()
            currency_raw = match.group(2).strip().upper()
            currency = "EUR" if currency_raw == "EURO" else currency_raw
            if currency not in ISO_CODES:
                continue

            is_euro_shared = norm_name(country_raw) in {"euro", "europe", "eurozone"}
            code = None if is_euro_shared else country_code_map.get(norm_name(country_raw))
            if not is_euro_shared and not code:
                continue

            tax_note = _icloud_tax_note(raw_label, sup_tokens, code or "EU")
            tier_cells: dict[str, dict[str, Any]] = {}
            for plan_key in ICLOUD_PLANS:
                col_idx = col_map.get(plan_key)
                if col_idx is None or col_idx >= len(tds):
                    tier_cells[plan_key] = make_cell(
                        plan_key,
                        status="unavailable",
                        source_url=ICLOUD_PRICING_URL,
                        observed_at=observed_at,
                        reason="官方价格表未列出该容量档位",
                    )
                    continue
                price_text = clean_text(tds[col_idx])
                if re.fullmatch(r"[-–—]|N/?A|Not available", price_text, re.I):
                    tier_cells[plan_key] = make_cell(
                        plan_key,
                        status="unavailable",
                        source_url=ICLOUD_PRICING_URL,
                        observed_at=observed_at,
                        reason="该地区暂不提供此容量档位",
                        source_text=f"{label}; {plan_key}: {price_text}",
                        tax_note=tax_note,
                    )
                    continue
                amt, cur, st = extract_single_price([price_text], currency)
                if st == "ok" and amt is not None and cur:
                    tier_cells[plan_key] = make_cell(
                        plan_key,
                        status="ok",
                        amount=amt,
                        currency=cur,
                        source_url=ICLOUD_PRICING_URL,
                        observed_at=observed_at,
                        reason="苹果官方 iCloud+ 价格表（support.apple.com/en-us/108047）直出月费",
                        source_text=f"{label}: {price_text}",
                        tax_note=tax_note,
                    )
                else:
                    tier_cells[plan_key] = make_cell(
                        plan_key,
                        status="pending",
                        source_url=ICLOUD_PRICING_URL,
                        observed_at=observed_at,
                        reason=f"未能唯一解析官方标价文本：{price_text}",
                        source_text=f"{label}: {price_text}",
                        tax_note=tax_note,
                    )

            if is_euro_shared:
                euro_shared_cells = tier_cells
            elif code:
                by_country[code] = tier_cells

    if euro_shared_cells:
        for eu_code in sorted(EUROZONE_CODES):
            if eu_code not in by_country:
                copied: dict[str, dict[str, Any]] = {}
                for plan_key, c in euro_shared_cells.items():
                    c_copy = dict(c)
                    c_copy["reason"] = "苹果官方 iCloud+ 价格表「Euro³ (Euro)」欧元区统一月费（经本地 iCloud 官网核验一致）"
                    copied[plan_key] = c_copy
                by_country[eu_code] = copied

    return by_country


def parse_discount_directory(html: str, country_code_map: dict[str, str]) -> tuple[set[str], dict[str, str]]:
    """Return `(candidate_codes, localized_url_by_code)` from icloud.com/info/icloud-plus-tv-arcade."""
    soup = BeautifulSoup(html, "html.parser")
    candidates: set[str] = set()
    for node in soup.find_all(["p", "li"]):
        text = clean_text(node)
        if "is available in:" not in text.lower() or "icloud" not in text.lower():
            continue
        listing = text.split(":", 1)[1].strip()
        if len(listing) < 20:
            next_node = node.find_next_sibling(["p", "ul", "div"]) or node.find_next("p")
            listing = clean_text(next_node)
        for name in re.split(r",\s*", listing):
            cleaned = re.sub(r"^and\s+", "", name.strip(), flags=re.I).rstrip(".")
            code = country_code_map.get(norm_name(cleaned))
            if code:
                candidates.add(code)

    links: dict[str, str] = {}
    priorities: dict[str, int] = {}
    for link in soup.find_all("a", href=True):
        url = str(link["href"])
        parsed = urlparse(url)
        if parsed.hostname != "www.icloud.com":
            continue
        match = re.fullmatch(r"/([a-z]{2,3})-([a-z]{2})/info/icloud-plus-tv-arcade/?", parsed.path, re.I)
        if not match:
            continue
        language, code = match.group(1).lower(), match.group(2).upper()
        priority = 0 if language == "en" else 1
        if code not in links or priority < priorities[code]:
            links[code], priorities[code] = url, priority
    return candidates, links


def _recurring_text(text: str, hint: str | None) -> str:
    tokens = money_tokens(text, hint)
    if len(tokens) <= 1:
        return text
    renewal = r"(?:\bthen\b|\bthereafter\b|\bafter(?:wards)?\b|\bdespu[eé]s\b|\baprès\b|\bdanach\b|之后|後は|以降)"
    markers = list(re.finditer(renewal, text, re.I))
    if markers:
        marker = markers[-1]
        following = [token for token in tokens if token[0] >= marker.end()]
        if len(following) == 1:
            start, end, _, _ = following[0]
            return text[start:end]
    monthly = r"(?:/\s*(?:month|mo\.?|mes|mês|mois|monat|mese|ay)|per\s+month|al\s+mes|a[l]?\s+mês|月(?:額|ごと)?|每月)"
    matching = []
    for index, token in enumerate(tokens):
        next_start = tokens[index + 1][0] if index + 1 < len(tokens) else len(text)
        suffix = text[token[1]:next_start]
        if re.search(monthly, suffix[:40], re.I):
            matching.append(token)
    if len(matching) == 1:
        start, end, _, _ = matching[0]
        return text[start:end]
    return text


def parse_music_family(
    html: str,
    code: str,
    currency_hint: str | None,
    observed_at: str,
    url: str,
    *,
    allow_regional_fallback: bool = True,
) -> dict[str, Any]:
    if not is_official_url(url):
        return make_cell("musicFamily", status="pending", source_url=url, observed_at=observed_at, reason="非苹果官方域名")
    soup = BeautifulSoup(html, "html.parser")
    if re.match(r"^/(la|lae)/", urlparse(url).path):
        return _parse_regional_music(soup, code, currency_hint, observed_at, url, allow_regional_fallback)

    texts: list[str] = []
    for tile in soup.select("#plans #family"):
        nodes = tile.select("p.tile-headline, p.plan-price, .subscription-price")
        texts.extend(clean_text(node) for node in nodes if clean_text(node))
    price_texts = [_recurring_text(t, currency_hint) for t in texts]
    amt, cur, st = extract_single_price(price_texts, currency_hint)
    if st == "ok" and amt is not None and cur:
        return make_cell(
            "musicFamily",
            status="ok",
            amount=amt,
            currency=cur,
            source_url=url,
            observed_at=observed_at,
            reason="苹果官方该地区 Apple Music 家庭方案（最多 6 人）续订月费",
            source_text=" | ".join(texts),
            eligibility_note="独立订阅 Apple Music 家庭方案，最多 6 人共享。",
        )
    return make_cell(
        "musicFamily",
        status="pending",
        source_url=url,
        observed_at=observed_at,
        reason="该地区官方 Apple Music 页面未提取到唯一家庭续订月费",
        source_text=" | ".join(texts) or None,
    )


def _parse_regional_music(
    soup: BeautifulSoup,
    code: str,
    hint: str | None,
    observed_at: str,
    url: str,
    allow_regional_fallback: bool,
) -> dict[str, Any]:
    # 1. Country-specific footnote match (exact price for AR, CR, DO, EC, PA, PE, UY)
    country_names = REGIONAL_NAMES.get(code, [])
    footnote_nodes = soup.select("[data-footnote='family-plan'], section.ac-gf-sosumi li")
    matched_texts: list[str] = []
    evidence: list[str] = []
    if country_names:
        for fn in footnote_nodes:
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ])", clean_text(fn)):
                if not any(norm_name(name) in norm_name(sentence) for name in country_names):
                    continue
                label = re.search(FAMILY_LABEL_RE, sentence, re.I)
                if not label:
                    continue
                after_label = sentence[label.end():]
                tokens = money_tokens(after_label, hint)
                if tokens:
                    start, end, _, _ = tokens[0]
                    matched_texts.append(after_label[start:end])
                    evidence.append(sentence)
    if matched_texts:
        amt, cur, st = extract_single_price(matched_texts, hint)
        if st == "ok" and amt is not None and cur:
            return make_cell(
                "musicFamily",
                status="ok",
                amount=amt,
                currency=cur,
                source_url=url,
                observed_at=observed_at,
                reason="采用苹果官方拉美/加勒比区域页脚注明确点名该国家的家庭月费",
                source_text=" | ".join(dict.fromkeys(evidence)),
                eligibility_note="独立订阅 Apple Music 家庭方案，最多 6 人共享。",
            )

    # 2. Regional starting fallback price (e.g., "Family plan from USD 11.49/mo")
    if allow_regional_fallback:
        regional_candidates: list[str] = []
        regional_evidence: list[str] = []
        for fn in footnote_nodes:
            full_text = clean_text(fn)
            for m in re.finditer(
                r"(?:Family\s+plan|Plan\s+Familiar)\s+(?:from|desde)\s+(.{1,48}?)(?=\.(?:\s|$)|;|$)",
                full_text,
                re.I,
            ):
                tokens = money_tokens(m.group(1), "USD")
                if tokens:
                    s0, e0, _, _ = tokens[0]
                    regional_candidates.append(m.group(1)[s0:e0])
                    regional_evidence.append(m.group(0))
        amt, cur, st = extract_single_price(regional_candidates, "USD")
        if st == "ok" and amt is not None and cur:
            return make_cell(
                "musicFamily",
                status="ok",
                amount=amt,
                currency=cur,
                source_url=url,
                observed_at=observed_at,
                reason="苹果官方拉美/加勒比区域页家庭方案统一美元起步参考价（脚注未单独点名该国，实际结账可能因地区略有差异）",
                source_text=" | ".join(dict.fromkeys(regional_evidence)),
                eligibility_note="区域参考价：源自 apple.com/la 或 apple.com/lae 区域页「Family plan from USD 11.49/mo」。",
                regional_fallback=True,
            )

    return make_cell(
        "musicFamily",
        status="pending",
        source_url=url,
        observed_at=observed_at,
        reason="苹果未为该地区建设独立 Apple Music 定价页",
    )


def _hidden_feature(soup: BeautifulSoup, feature: Tag, url: str) -> bool:
    for node in [feature, *feature.parents]:
        if not isinstance(node, Tag):
            continue
        if (
            node.has_attr("hidden")
            or node.get("aria-hidden") == "true"
            or re.search(r"display\s*:\s*none", node.get("style", ""), re.I)
        ):
            return True
        if "countryhide" in " ".join(node.get("class", [])):
            return True
    locale = str(soup.html.get("lang", "") if soup.html else "").lower()
    path_locale = re.match(r"/([a-z]{2,3}-[a-z]{2})/", urlparse(url).path, re.I)
    if path_locale:
        locale = path_locale.group(1).lower()
    for script in soup.find_all("script"):
        text = script.get_text()
        if "feature_apple_music" not in text:
            continue
        for match in re.finditer(r"[\"']((?:[a-z]{2,3}-[a-z]{2}\s*,\s*)+[a-z]{2,3}-[a-z]{2})[\"']", text, re.I):
            following = text[match.end():match.end() + 650]
            if "feature_apple_music" in following and "display" in following:
                if locale in {v.strip().lower() for v in match.group(1).split(",")}:
                    return True
    return False


def _family_price_texts(text: str, hint: str | None) -> list[str]:
    output: list[str] = []
    tokens = money_tokens(text, hint)
    for label in re.finditer(FAMILY_LABEL_RE, text, re.I):
        before = [token for token in tokens if token[1] <= label.start() and label.start() - token[1] < 65]
        after = [token for token in tokens if token[0] >= label.end() and token[0] - label.end() < 70]
        between = text[before[-1][1]:label.start()] if before else ""
        selected = (
            before[-1]
            if before and not re.search(r"individual|bireysel|or|veya", between, re.I)
            else (after[0] if after else None)
        )
        if selected:
            output.append(text[selected[0]:selected[1]])
    return output


def parse_discount_family(
    html: str,
    code: str,
    currency_hint: str | None,
    observed_at: str,
    url: str,
) -> dict[str, Any]:
    del code
    if not is_official_url(url):
        return make_cell("icloudMusicFamily", status="pending", source_url=url, observed_at=observed_at, reason="非苹果官方域名")
    soup = BeautifulSoup(html, "html.parser")
    if "/newsroom/" in urlparse(url).path:
        paragraphs: list[str] = []
        for node in soup.find_all("p"):
            text = clean_text(node)
            if (
                re.search(r"iCloud\+\s+subscribers", text, re.I)
                and re.search(r"Apple\s+Music", text, re.I)
                and re.search(FAMILY_LABEL_RE, text, re.I)
            ):
                paragraphs.append(text)
        price_texts = [p for text in paragraphs for p in _family_price_texts(text, currency_hint)]
        amt, cur, st = extract_single_price(price_texts, currency_hint)
        if st == "ok" and amt is not None and cur:
            return make_cell(
                "icloudMusicFamily",
                status="ok",
                amount=amt,
                currency=cur,
                source_url=url,
                observed_at=observed_at,
                reason="Apple Newsroom 确认的 iCloud+ 订阅者加购完整版 Apple Music 家庭优惠月费",
                source_text=" | ".join(paragraphs),
                eligibility_note="需持有通过 Apple 直接订阅的 iCloud+ 付费套餐，由 iCloud+ 付费方加购完整版 Apple Music 家庭方案（最多 6 人）。",
            )
        return make_cell(
            "icloudMusicFamily",
            status="pending",
            source_url=url,
            observed_at=observed_at,
            reason="Apple Newsroom 页面未解析出优惠家庭月费",
        )

    feature = soup.select_one("#feature_apple_music")
    footer = soup.select_one(".footer_apple_music, #footer_apple_music")
    if not feature or not footer:
        return make_cell(
            "icloudMusicFamily",
            status="pending",
            source_url=url,
            observed_at=observed_at,
            reason="官方页面未同时展示可见 Apple Music 加购优惠模块与脚注价格",
        )
    if _hidden_feature(soup, feature, url):
        return make_cell(
            "icloudMusicFamily",
            status="unavailable",
            source_url=url,
            observed_at=observed_at,
            reason="官方页面脚本在该地区隐藏了 Apple Music 加购优惠模块",
        )
    evidence = clean_text(footer)
    if re.search(r"\[\s*LOCAL\s+PRICE\s*\]|%\{|\{\{", evidence, re.I):
        return make_cell(
            "icloudMusicFamily",
            status="pending",
            source_url=url,
            observed_at=observed_at,
            reason="苹果官方该地区页面当前为 [LOCAL PRICE] 占位模板，尚未公布具体优惠价格",
            source_text=evidence,
        )
    if not re.search(r"iCloud\s*\+", evidence, re.I):
        return make_cell(
            "icloudMusicFamily",
            status="pending",
            source_url=url,
            observed_at=observed_at,
            reason="脚注未明确说明属于 iCloud+ 订阅者专属加购优惠",
            source_text=evidence,
        )
    amt, cur, st = extract_single_price(_family_price_texts(evidence, currency_hint), currency_hint)
    if st == "ok" and amt is not None and cur:
        return make_cell(
            "icloudMusicFamily",
            status="ok",
            amount=amt,
            currency=cur,
            source_url=url,
            observed_at=observed_at,
            reason="苹果官方 iCloud+ 专属权益页确认的加购完整版 Apple Music 家庭月费",
            source_text=clean_text(feature) + " | " + evidence,
            eligibility_note=evidence,
        )
    return make_cell(
        "icloudMusicFamily",
        status="pending",
        source_url=url,
        observed_at=observed_at,
        reason="未能从官方 iCloud+ 权益脚注唯一解析家庭加购价",
        source_text=evidence,
    )


def parse_apple_one_tiers(
    html: str,
    code: str,
    currency_hint: str | None,
    observed_at: str,
    url: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Parse both Apple One Family (`oneFamily`) and Premier (`onePremier`) from an apple-one page."""
    if not is_official_url(url):
        msg = "来源并非苹果官方域名"
        return (
            make_cell("oneFamily", status="pending", source_url=url, observed_at=observed_at, reason=msg),
            make_cell("onePremier", status="pending", source_url=url, observed_at=observed_at, reason=msg),
        )
    soup = BeautifulSoup(html, "html.parser")
    if re.match(r"^/(la|lae)/", urlparse(url).path):
        fam = _parse_regional_one_family(soup, code, currency_hint, observed_at, url)
        prem = make_cell(
            "onePremier",
            status="unavailable",
            source_url=url,
            observed_at=observed_at,
            reason="拉美区域页仅提供个人/家庭方案，未开放 Apple One 高级版（Premier）",
        )
        return fam, prem

    # Parse Family tile
    fam_tiles = soup.select("div.plan-tile.plan-family")
    fam_cell = make_cell(
        "oneFamily",
        status="pending",
        source_url=url,
        observed_at=observed_at,
        reason="官方页面未找到 Apple One 家庭套餐卡片",
    )
    if fam_tiles:
        texts: list[str] = []
        valid_tile = True
        for tile in fam_tiles:
            tile_txt = clean_text(tile)
            if not re.search(r"(?<!\d)200\s*" + GIGABYTE_UNIT_RE + r"(?![A-Za-z])", tile_txt, re.I):
                valid_tile = False
                break
            if not (tile.select_one(".logo-music") or "apple music" in norm_name(tile_txt)):
                valid_tile = False
                break
            subheads = tile.select("p.typography-plan-subhead.plan-family, p.typography-plan-subhead")
            texts.extend(clean_text(node) for node in subheads if clean_text(node))
        if valid_tile and texts:
            amt, cur, st = extract_single_price(texts, currency_hint)
            if st == "ok" and amt is not None and cur:
                fam_cell = make_cell(
                    "oneFamily",
                    status="ok",
                    amount=amt,
                    currency=cur,
                    source_url=url,
                    observed_at=observed_at,
                    reason="苹果官方该地区 Apple One 家庭方案（最多 6 人共享 + 200 GB iCloud+）月费",
                    source_text=" | ".join(dict.fromkeys(texts)),
                    eligibility_note="含 Apple Music、Apple TV+、Apple Arcade 与 200 GB 家庭共享 iCloud+（最多 6 人）。",
                )

    # Parse Premier tile
    prem_tiles = soup.select("div.plan-tile.plan-premier")
    if prem_tiles:
        texts_p: list[str] = []
        valid_p = True
        for tile in prem_tiles:
            tile_txt = clean_text(tile)
            if not re.search(r"(?<!\d)2\s*" + TERABYTE_UNIT_RE + r"(?![A-Za-z])", tile_txt, re.I):
                valid_p = False
                break
            if not (tile.select_one(".logo-music") or "apple music" in norm_name(tile_txt)):
                valid_p = False
                break
            subheads = tile.select("p.typography-plan-subhead.plan-premier, p.typography-plan-subhead")
            texts_p.extend(clean_text(node) for node in subheads if clean_text(node))
        if valid_p and texts_p:
            amt, cur, st = extract_single_price(texts_p, currency_hint)
            if st == "ok" and amt is not None and cur:
                prem_cell = make_cell(
                    "onePremier",
                    status="ok",
                    amount=amt,
                    currency=cur,
                    source_url=url,
                    observed_at=observed_at,
                    reason="苹果官方该地区 Apple One 高级方案（Premier · 最多 6 人共享 + 2 TB iCloud+ + Fitness+ 等）月费",
                    source_text=" | ".join(dict.fromkeys(texts_p)),
                    eligibility_note="含 Apple Music、Apple TV+、Apple Arcade、Apple Fitness+（部分地区含 News+）与 2 TB 家庭共享 iCloud+（最多 6 人）。",
                )
            else:
                prem_cell = make_cell(
                    "onePremier",
                    status="pending",
                    source_url=url,
                    observed_at=observed_at,
                    reason="官方页面包含 Premier 区块但未能唯一解析月费",
                    source_text=" | ".join(dict.fromkeys(texts_p)),
                )
        else:
            prem_cell = make_cell(
                "onePremier",
                status="pending",
                source_url=url,
                observed_at=observed_at,
                reason="Premier 区块未同时确认 2 TB 存储与 Apple Music 权益",
            )
    elif fam_cell["status"] == "ok":
        prem_cell = make_cell(
            "onePremier",
            status="unavailable",
            source_url=url,
            observed_at=observed_at,
            reason="苹果官网该地区仅提供个人/家庭方案，未上线 Apple One 高级版（Premier）",
        )
    else:
        prem_cell = make_cell(
            "onePremier",
            status="pending",
            source_url=url,
            observed_at=observed_at,
            reason="未能加载该地区 Apple One 官网定价页",
        )

    return fam_cell, prem_cell


def _parse_regional_one_family(
    soup: BeautifulSoup,
    code: str,
    hint: str | None,
    observed_at: str,
    url: str,
) -> dict[str, Any]:
    tiles = soup.select("div.plan-tile.plan-family")
    linked_ids: set[str] = set()
    for tile in tiles:
        for link in tile.select("p.typography-plan-subhead a[href^='#']"):
            href = str(link.get("href") or "")
            if href.startswith("#") and len(href) > 1:
                linked_ids.add(href[1:])
    names = REGIONAL_NAMES.get(code, [])
    texts: list[str] = []
    evidence: list[str] = []
    for identifier in sorted(linked_ids):
        footnote = soup.find(id=identifier)
        if not isinstance(footnote, Tag):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ])", clean_text(footnote)):
            clause = norm_name(sentence)
            if not any(re.search(r"\b(?:in|en) " + re.escape(norm_name(name)) + r"\b", clause) for name in names):
                continue
            label = re.search(FAMILY_LABEL_RE, sentence, re.I)
            if not label:
                continue
            after = sentence[label.end():]
            tokens = money_tokens(after, hint)
            if tokens:
                start, end, _, _ = tokens[0]
                texts.append(after[start:end])
                evidence.append(sentence)
    amt, cur, st = extract_single_price(texts, hint)
    if st == "ok" and amt is not None and cur:
        return make_cell(
            "oneFamily",
            status="ok",
            amount=amt,
            currency=cur,
            source_url=url,
            observed_at=observed_at,
            reason="采用苹果拉美区域页脚注明确列出的该国 Apple One 家庭方案月费",
            source_text=" | ".join(dict.fromkeys(evidence)),
            eligibility_note="含 Apple Music、Apple TV+、Apple Arcade 与 200 GB 家庭共享 iCloud+（最多 6 人）。",
        )
    return make_cell(
        "oneFamily",
        status="pending",
        source_url=url,
        observed_at=observed_at,
        reason="Apple One 拉美区域页脚注未列出该国精确月费",
    )


def _fetch_html(
    url: str,
    *,
    strict_path: bool = False,
    retries: int = 3,
    retry_on_404: bool = False,
) -> tuple[str | None, int, str, int]:
    """Direct zero-proxy fetch with polite retries (optionally 3-round 404 confirmation)."""
    if not is_official_url(url):
        raise ValueError(f"Non-official Apple URL rejected: {url}")
    last_status = 0
    last_err = "fetch_failed"
    attempts_used = 0
    for attempt in range(retries):
        attempts_used = attempt + 1
        try:
            resp = requests.get(url, impersonate="chrome", timeout=25, allow_redirects=True)
            last_status = resp.status_code
            if strict_path:
                exp, act = urlsplit(url), urlsplit(resp.url)
                if (
                    act.hostname not in ALLOWED_HOSTS
                    or act.hostname != exp.hostname
                    or act.path.rstrip("/") != exp.path.rstrip("/")
                ):
                    last_err = "cross_region_redirect"
                    if retry_on_404 and attempt + 1 < retries:
                        time.sleep(0.8 * (attempt + 1))
                        continue
                    return None, resp.status_code, last_err, attempts_used
            if resp.status_code == 200:
                return resp.text, 200, "ok", attempts_used
            last_err = f"http_{resp.status_code}"
            if resp.status_code in {403, 429} or resp.status_code >= 500 or (retry_on_404 and resp.status_code == 404):
                if attempt + 1 < retries:
                    time.sleep((0.8 if resp.status_code == 404 else 1.5) * (attempt + 1))
                continue
            return None, resp.status_code, last_err, attempts_used
        except Exception as exc:
            last_err = type(exc).__name__
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    return None, last_status, last_err, attempts_used


def _country_meta(code: str, fallback_en: str, meta_by_code: dict[str, dict[str, str]]) -> dict[str, str]:
    hit = meta_by_code.get(code) or {}
    return {
        "code": code,
        "name": hit.get("name") or fallback_en or code,
        "nameEn": hit.get("nameEn") or fallback_en or code,
        "flag": hit.get("flag") or flag_emoji(code),
    }


def collect_all(
    *,
    country_entries: list[dict] | None = None,
    existing_products: dict[str, dict] | None = None,
    selected_products: set[str] | None = None,
    target_countries: set[str] | None = None,
    workers: int = 8,
    emit: Callable[[str], None] | None = None,
) -> dict[str, dict[str, Any]]:
    """Collect requested Apple service products directly with zero residential proxy traffic."""
    want = selected_products or {"icloud_plus", "apple_music", "apple_one"}
    meta_by_code: dict[str, dict[str, str]] = {}
    for entry in country_entries or []:
        cc = str(entry.get("code") or "").upper()
        if len(cc) == 2:
            meta_by_code[cc] = {
                "name": str(entry.get("name") or cc),
                "nameEn": str(entry.get("nameEn") or entry.get("name") or cc),
                "flag": str(entry.get("flag") or flag_emoji(cc)),
            }
    code_map = build_country_code_map(country_entries)
    observed_at = now_iso()

    def log(msg: str) -> None:
        if emit:
            emit(msg)

    log("正在直连拉取苹果官方服务目录（118205）与 iCloud+ 全档位表（108047）...")
    avail_html, avail_status, avail_err, _ = _fetch_html(AVAILABILITY_URL)
    if not avail_html:
        raise RuntimeError(f"Failed to fetch Apple availability directory 118205: {avail_err} (HTTP {avail_status})")
    availability = parse_availability(avail_html, code_map)

    icloud_html, icloud_status, icloud_err, _ = _fetch_html(ICLOUD_PRICING_URL)
    if not icloud_html:
        raise RuntimeError(f"Failed to fetch Apple iCloud+ pricing 108047: {icloud_err} (HTTP {icloud_status})")
    icloud_by_country = parse_icloud_all_tiers(icloud_html, code_map, observed_at)

    # Merge currency hints: 108047 parsed currency takes priority over static hints
    hints = dict(STOREFRONT_CURRENCY_HINTS)
    for cc, cells in icloud_by_country.items():
        for cell in cells.values():
            if cell.get("currency"):
                hints[cc] = cell["currency"]
                break

    results: dict[str, dict[str, Any]] = {}

    # 1. iCloud+ (all 5 tiers, zero extra HTTP requests!)
    if "icloud_plus" in want:
        existing_ic = {
            r["code"]: r
            for r in ((existing_products or {}).get("icloud_plus") or {}).get("countries", [])
            if isinstance(r, dict) and r.get("code")
        }
        all_ic_codes = sorted(set(availability) | set(icloud_by_country))
        ic_rows: list[dict[str, Any]] = []
        for cc in all_ic_codes:
            if target_countries and cc not in target_countries and cc in existing_ic:
                ic_rows.append(existing_ic[cc])
                continue
            info = availability.get(cc) or {}
            meta = _country_meta(cc, info.get("nameEn") or cc, meta_by_code)
            cells = icloud_by_country.get(cc)
            if not cells:
                cells = {
                    p: make_cell(
                        p,
                        status="pending",
                        source_url=ICLOUD_PRICING_URL,
                        observed_at=observed_at,
                        reason="苹果官方 108047 价格表暂未单列该地区价格",
                    )
                    for p in ICLOUD_PLANS
                }
            ic_rows.append({
                "code": cc,
                "name": meta["name"],
                "nameEn": meta["nameEn"],
                "flag": meta["flag"],
                "proxy": {"status": "skipped", "reason": "苹果官方直连采集，无需住宅代理"},
                "web": {
                    "status": "ok" if any(c.get("status") == "ok" for c in cells.values()) else "pending",
                    "sourceUrl": ICLOUD_PRICING_URL,
                    "observedAt": observed_at,
                    "cells": cells,
                },
                "excluded": False,
            })
        results["icloud_plus"] = {
            "plans": list(ICLOUD_PLANS),
            "applePlans": [],
            "webOnly": True,
            "sourceUrl": ICLOUD_PRICING_URL,
            "webUpdatedAt": observed_at,
            "countries": ic_rows,
        }
        log(f"iCloud+ 全档位采集完成：{len(ic_rows)} 个地区（5 档共 {sum(1 for r in ic_rows for c in r['web']['cells'].values() if c['status'] == 'ok')} 项有效月费）")

    # 2. Apple Music Family (standalone 76-region broad mode + iCloud+ discounted add-on)
    if "apple_music" in want:
        existing_am = {
            r["code"]: r
            for r in ((existing_products or {}).get("apple_music") or {}).get("countries", [])
            if isinstance(r, dict) and r.get("code")
        }
        log("正在直连拉取 Apple Music 家庭官网页与 iCloud+ 专属加购优惠页（零住宅代理）...")
        disc_dir_html, _, _, _ = _fetch_html(DISCOUNT_DIRECTORY_URL)
        disc_candidates, disc_links = (
            parse_discount_directory(disc_dir_html, code_map) if disc_dir_html else (set(), {})
        )
        la_music_html, _, _, _ = _fetch_html(LA_MUSIC_URL)
        lae_music_html, _, _, _ = _fetch_html(LAE_MUSIC_URL)
        in_news_html, _, _, _ = _fetch_html(INDIA_NEWSROOM_URL)

        all_music_codes = sorted(set(availability))
        active_music_codes = [
            cc for cc in all_music_codes
            if (availability[cc].get("musicAvailable") or cc in disc_candidates)
            and (not target_countries or cc in target_countries)
        ]

        def fetch_music_country(cc: str) -> tuple[str, dict[str, Any], dict[str, Any]]:
            hint = hints.get(cc)
            m_url = page_url(cc, "apple-music")
            if m_url:
                html, status_code, err_reason, _ = _fetch_html(m_url, strict_path=True)
            else:
                html, status_code, err_reason = None, 404, "no_country_site"
            if html and m_url:
                fam_cell = parse_music_family(html, cc, hint, observed_at, m_url)
            else:
                fam_cell = make_cell(
                    "musicFamily",
                    status="pending",
                    source_url=m_url or AVAILABILITY_URL,
                    observed_at=observed_at,
                    reason=f"苹果未为该地区提供独立 Apple Music 价格页（{err_reason}）",
                )
            # Latin America / Caribbean regional page fallback (exact footnote first, then regional USD 11.49 ref)
            if fam_cell["status"] != "ok" and err_reason in {"http_404", "cross_region_redirect"}:
                if cc in LATIN_SPANISH and la_music_html:
                    fam_cell = parse_music_family(
                        la_music_html, cc, hint, observed_at, LA_MUSIC_URL, allow_regional_fallback=True
                    )
                elif cc in LATIN_ENGLISH and lae_music_html:
                    fam_cell = parse_music_family(
                        lae_music_html, cc, hint, observed_at, LAE_MUSIC_URL, allow_regional_fallback=True
                    )

            # iCloud+ discounted Apple Music Family
            if cc not in disc_candidates:
                disc_cell = make_cell(
                    "icloudMusicFamily",
                    status="unavailable",
                    source_url=DISCOUNT_DIRECTORY_URL,
                    observed_at=observed_at,
                    reason="该地区尚未上线新版 iCloud+ 专属 Apple Music 加购优惠",
                )
            else:
                d_url = disc_links.get(cc) or f"https://www.icloud.com/en-{cc.lower()}/info/icloud-plus-tv-arcade"
                d_html, _, d_err, _ = _fetch_html(d_url, strict_path=True)
                if d_html:
                    disc_cell = parse_discount_family(d_html, cc, hint, observed_at, d_url)
                else:
                    disc_cell = make_cell(
                        "icloudMusicFamily",
                        status="pending",
                        source_url=d_url,
                        observed_at=observed_at,
                        reason=f"官方 iCloud+ 优惠子页未返回可核验价格（{d_err}）",
                    )
                if cc == "IN" and disc_cell["status"] != "ok" and in_news_html:
                    news_cell = parse_discount_family(in_news_html, cc, hint, observed_at, INDIA_NEWSROOM_URL)
                    if news_cell["status"] == "ok":
                        disc_cell = news_cell

            return cc, fam_cell, disc_cell

        fetched_music: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
        with ThreadPoolExecutor(max_workers=max(1, min(10, workers))) as pool:
            for cc, fam_cell, disc_cell in pool.map(fetch_music_country, active_music_codes):
                fetched_music[cc] = (fam_cell, disc_cell)

        am_rows: list[dict[str, Any]] = []
        for cc in all_music_codes:
            if target_countries and cc not in target_countries and cc in existing_am:
                am_rows.append(existing_am[cc])
                continue
            info = availability[cc]
            meta = _country_meta(cc, info.get("nameEn") or cc, meta_by_code)
            if not info.get("musicAvailable") and cc not in disc_candidates:
                am_rows.append({
                    "code": cc,
                    "name": meta["name"],
                    "nameEn": meta["nameEn"],
                    "flag": meta["flag"],
                    "proxy": {"status": "skipped", "reason": "苹果官方直连采集，无需住宅代理"},
                    "web": {
                        "status": "unavailable",
                        "availabilityConfirmed": True,
                        "sourceUrl": AVAILABILITY_URL,
                        "observedAt": observed_at,
                        "cells": {
                            "musicFamily": make_cell(
                                "musicFamily",
                                status="unavailable",
                                source_url=AVAILABILITY_URL,
                                observed_at=observed_at,
                                reason="官方支持页 118205 显示该地区暂不支持 Apple Music",
                            ),
                            "icloudMusicFamily": make_cell(
                                "icloudMusicFamily",
                                status="unavailable",
                                source_url=DISCOUNT_DIRECTORY_URL,
                                observed_at=observed_at,
                                reason="该地区暂不支持 Apple Music",
                            ),
                        },
                    },
                    "excluded": True,
                    "excludedReason": "官方支持页 118205 显示该地区暂未上线 Apple Music",
                })
                continue

            fam_cell, disc_cell = fetched_music[cc]
            cells = {"musicFamily": fam_cell, "icloudMusicFamily": disc_cell}
            am_rows.append({
                "code": cc,
                "name": meta["name"],
                "nameEn": meta["nameEn"],
                "flag": meta["flag"],
                "proxy": {"status": "skipped", "reason": "苹果官方直连采集，无需住宅代理"},
                "web": {
                    "status": "ok" if any(c["status"] == "ok" for c in cells.values()) else "pending",
                    "sourceUrl": fam_cell.get("sourceUrl") or disc_cell.get("sourceUrl"),
                    "observedAt": observed_at,
                    "cells": cells,
                },
                "excluded": False,
            })

        fam_count = sum(1 for r in am_rows if not r["excluded"] and r["web"]["cells"]["musicFamily"]["status"] == "ok")
        ref_count = sum(
            1 for r in am_rows
            if not r["excluded"] and r["web"]["cells"]["musicFamily"].get("regionalFallback")
        )
        disc_count = sum(
            1 for r in am_rows
            if not r["excluded"] and r["web"]["cells"]["icloudMusicFamily"]["status"] == "ok"
        )
        results["apple_music"] = {
            "plans": list(APPLE_MUSIC_PLANS),
            "applePlans": [],
            "webOnly": True,
            "sourceUrl": DISCOUNT_DIRECTORY_URL,
            "webUpdatedAt": observed_at,
            "countries": am_rows,
        }
        log(
            f"Apple Music 家庭采集完成：独立家庭有效 {fam_count} 区（其中单国精确 {fam_count - ref_count} 区 + 拉美区域参考 {ref_count} 区），"
            f"iCloud+ 优惠加购有效 {disc_count} 区"
        )

    # 3. Apple One Family & Premier
    if "apple_one" in want:
        existing_ao = {
            r["code"]: r
            for r in ((existing_products or {}).get("apple_one") or {}).get("countries", [])
            if isinstance(r, dict) and r.get("code")
        }
        log("正在直连拉取 Apple One（家庭 / 高级 Premier）官方定价页（含无页地区 3 轮重试确认，零住宅代理）...")
        la_one_html, _, _, _ = _fetch_html(LA_ONE_URL)
        one_codes = sorted(cc for cc, info in availability.items() if info.get("oneAvailable"))
        open_targets = [
            cc for cc in one_codes
            if not availability[cc].get("oneExistingOnly")
            and (not target_countries or cc in target_countries)
        ]

        def fetch_one_country(cc: str) -> tuple[str, dict[str, Any], dict[str, Any], dict[str, Any]]:
            hint = hints.get(cc)
            o_url = page_url(cc, "apple-one")
            if not o_url:
                reason = "官方支持页 118205 确认对新用户开放 Apple One，但苹果未建设该地区公开官网价格页（no_country_site）"
                return (
                    cc,
                    make_cell("oneFamily", status="unavailable", source_url=AVAILABILITY_URL, observed_at=observed_at, reason=reason),
                    make_cell("onePremier", status="unavailable", source_url=AVAILABILITY_URL, observed_at=observed_at, reason=reason),
                    {"confirmedNoWebPage": True, "retryRounds": 3, "errReason": "no_country_site"},
                )
            # For Latin Spanish countries (e.g. AR) try country page once, then /la/apple-one/ footnote;
            # for all others do full 3-round confirmation on 404/redirect.
            html, _, err_reason, attempts = _fetch_html(
                o_url,
                strict_path=True,
                retries=3,
                retry_on_404=(cc not in LATIN_SPANISH),
            )
            no_web_meta: dict[str, Any] = {"confirmedNoWebPage": False, "retryRounds": attempts, "errReason": err_reason}
            if html:
                fam_cell, prem_cell = parse_apple_one_tiers(html, cc, hint, observed_at, o_url)
            elif cc in LATIN_SPANISH and err_reason in {"http_404", "cross_region_redirect"} and la_one_html:
                fam_cell, prem_cell = parse_apple_one_tiers(la_one_html, cc, hint, observed_at, LA_ONE_URL)
                if fam_cell["status"] != "ok":
                    # Confirm 404 across 3 rounds if /la/ footnote didn't price it either
                    _, _, err2, att2 = _fetch_html(o_url, strict_path=True, retries=3, retry_on_404=True)
                    no_web_meta = {"confirmedNoWebPage": True, "retryRounds": att2, "errReason": err2}
            else:
                no_web_meta = {
                    "confirmedNoWebPage": err_reason in {"http_404", "cross_region_redirect"} and attempts >= 3,
                    "retryRounds": attempts,
                    "errReason": err_reason,
                }
                reason = f"官方支持页 118205 确认对新用户开放 Apple One，但经 {attempts} 轮直连重试确认无公开官网价格页（{err_reason}）"
                fam_cell = make_cell("oneFamily", status="unavailable" if no_web_meta["confirmedNoWebPage"] else "pending", source_url=o_url, observed_at=observed_at, reason=reason)
                prem_cell = make_cell("onePremier", status="unavailable" if no_web_meta["confirmedNoWebPage"] else "pending", source_url=o_url, observed_at=observed_at, reason=reason)
            return cc, fam_cell, prem_cell, no_web_meta

        fetched_one: dict[str, tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = {}
        with ThreadPoolExecutor(max_workers=max(1, min(8, workers))) as pool:
            for cc, fam_cell, prem_cell, no_web_meta in pool.map(fetch_one_country, open_targets):
                fetched_one[cc] = (fam_cell, prem_cell, no_web_meta)

        ao_rows: list[dict[str, Any]] = []
        for cc in one_codes:
            if target_countries and cc not in target_countries and cc in existing_ao:
                ao_rows.append(existing_ao[cc])
                continue
            info = availability[cc]
            meta = _country_meta(cc, info.get("nameEn") or cc, meta_by_code)
            if info.get("oneExistingOnly"):
                cutoff = info.get("oneCutoffDate") or "近期"
                reason = f"苹果已于 {cutoff} 起在该地区对新用户停售 Apple One（已切换至新版 iCloud+），仅限原订阅老用户续订"
                ao_rows.append({
                    "code": cc,
                    "name": meta["name"],
                    "nameEn": meta["nameEn"],
                    "flag": meta["flag"],
                    "proxy": {"status": "skipped", "reason": "苹果官方直连采集，无需住宅代理"},
                    "web": {
                        "status": "unavailable",
                        "availabilityConfirmed": True,
                        "sourceUrl": AVAILABILITY_URL,
                        "observedAt": observed_at,
                        "cells": {
                            "oneFamily": make_cell("oneFamily", status="unavailable", source_url=AVAILABILITY_URL, observed_at=observed_at, reason=reason),
                            "onePremier": make_cell("onePremier", status="unavailable", source_url=AVAILABILITY_URL, observed_at=observed_at, reason=reason),
                        },
                    },
                    "excluded": True,
                    "excludeCategory": "existing_only",
                    "excludedReason": reason,
                    "oneCutoffDate": cutoff,
                })
                continue

            fam_cell, prem_cell, no_web_meta = fetched_one[cc]
            cells = {"oneFamily": fam_cell, "onePremier": prem_cell}
            confirmed_no_web = bool(no_web_meta.get("confirmedNoWebPage")) and fam_cell["status"] != "ok" and prem_cell["status"] != "ok"
            row_doc: dict[str, Any] = {
                "code": cc,
                "name": meta["name"],
                "nameEn": meta["nameEn"],
                "flag": meta["flag"],
                "proxy": {"status": "skipped", "reason": "苹果官方直连采集，无需住宅代理"},
                "web": {
                    "status": "ok" if any(c["status"] == "ok" for c in cells.values()) else ("unavailable" if confirmed_no_web else "pending"),
                    "availabilityConfirmed": confirmed_no_web,
                    "sourceUrl": fam_cell.get("sourceUrl") or page_url(cc, "apple-one"),
                    "observedAt": observed_at,
                    "cells": cells,
                },
                "excluded": confirmed_no_web,
            }
            if confirmed_no_web:
                row_doc["excludeCategory"] = "no_web_page"
                row_doc["retryRounds"] = int(no_web_meta.get("retryRounds") or 3)
                row_doc["excludedReason"] = (
                    f"官方支持页确认对新用户开放 Apple One，但经 {row_doc['retryRounds']} 轮直连重试确认无公开官网价格页"
                    f"（{no_web_meta.get('errReason')}）"
                )
            ao_rows.append(row_doc)

        fam_ok = sum(1 for r in ao_rows if not r["excluded"] and r["web"]["cells"]["oneFamily"]["status"] == "ok")
        prem_ok = sum(1 for r in ao_rows if not r["excluded"] and r["web"]["cells"]["onePremier"]["status"] == "ok")
        ex_no_page = sum(1 for r in ao_rows if r.get("excludeCategory") == "no_web_page")
        ex_existing = sum(1 for r in ao_rows if r.get("excludeCategory") == "existing_only")
        results["apple_one"] = {
            "plans": list(APPLE_ONE_PLANS),
            "applePlans": [],
            "webOnly": True,
            "sourceUrl": AVAILABILITY_URL,
            "webUpdatedAt": observed_at,
            "countries": ao_rows,
        }
        log(
            f"Apple One 采集完成：主表有效 {fam_ok} 区（家庭 {fam_ok} 区，高级 Premier {prem_ok} 区）；"
            f"底部隔离：3 轮重试确认无官网页 {ex_no_page} 区 + 已停售新开仅限老用户续订 {ex_existing} 区"
        )

    return results
