"""Claude App Store IAP collector (zero-proxy direct, all 4 plans, new-price priority).

Reads public App Store storefront pages for Claude by Anthropic (id6473753684):
  - proMonthly:   Claude Pro - Monthly   (period: "month")
  - proAnnual:    Claude Pro - Annual    (period: "year")
  - maxMonthly:   Claude Max - Monthly   (period: "month", web Max 5x equivalent)
  - ultraMonthly: Claude Ultra - Monthly (period: "month", web Max 20x equivalent)

Because Claude only exposes 4 IAPs on the App Store (<= 10), Apple's public
Top-10 In-App Purchases section never truncates any tier. To future-proof
against price hikes that leave lower grandfathered renewal SKUs alongside new
prices under the same plan name, each plan always selects the HIGHEST valid
non-promotional price (`max`) and isolates any unlabeled annual suspect on
monthly tiers.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import copy
import html as html_module
import json
import math
import re
import time
import unicodedata
from urllib.parse import urlparse

from curl_cffi import requests

from collector.common import now_iso, parse_apple_display_amount
from collector.google_apps import AppleRateLimiter

APP_ID = "6473753684"
APP_NAME = "Claude by Anthropic"
APP_SLUG = "claude-by-anthropic"
PLANS = ("proMonthly", "proAnnual", "maxMonthly", "ultraMonthly")
PLAN_PERIODS = {
    "proMonthly": "month",
    "proAnnual": "year",
    "maxMonthly": "month",
    "ultraMonthly": "month",
}
ANNUAL_ISOLATION_RATIO = 8.5


def clean_text(value) -> str:
    return re.sub(r"\s+", " ", html_module.unescape(re.sub(r"<[^>]+>", " ", str(value or "")))).strip()


def detect_period(raw) -> str | None:
    if isinstance(raw, dict):
        unit = str(raw.get("unit") or raw.get("periodUnit") or "").lower()
        count = raw.get("numberOfUnits", raw.get("value", 1))
        if unit in {"month", "monthly"} and count in {1, "1"}:
            return "month"
        if unit in {"year", "yearly"} and count in {1, "1"}:
            return "year"
        return "other" if unit else None
    text = unicodedata.normalize("NFKC", str(raw or "")).lower()
    if re.search(r"\b(?:[2-9]|1[0-2])\s*months?\b|季度|半年|weekly|week\b", text):
        return "other"
    if re.search(r"\b(yearly|annually|annual|year|p1y|anual|annuel|jährlich|annuale)\b|每年|年付|年度|年額|연간", text):
        return "year"
    if re.search(r"\b(monthly|month|p1m|mensual|mensuel|monatlich|mensile)\b|每月|月付|月度|月額|월간", text):
        return "month"
    return None


def identify_product_plan(name: str, source_period=None) -> str | None:
    normalized = unicodedata.normalize("NFKC", clean_text(name))
    if not normalized:
        return None
    period = detect_period(source_period) or detect_period(normalized)

    if re.match(r"^Claude\s+Pro\b", normalized, re.I):
        if period == "year":
            return "proAnnual"
        return "proMonthly"

    if re.match(r"^Claude\s+Ultra\b", normalized, re.I):
        return "ultraMonthly"

    if re.match(r"^Claude\s+Max\b", normalized, re.I):
        if re.search(r"\b20\s*x\b", normalized, re.I):
            return "ultraMonthly"
        return "maxMonthly"

    return None


def extract_text_pairs(page_html: str) -> list[dict]:
    pairs: list[dict] = []
    for match in re.finditer(
        r'<script[^>]*id=["\']serialized-server-data["\'][^>]*>(.*?)</script>',
        page_html,
        re.S | re.I,
    ):
        try:
            data = json.loads(match.group(1))
        except (ValueError, TypeError):
            continue

        def walk(node):
            if isinstance(node, dict):
                if (
                    node.get("$kind") == "textPair"
                    and isinstance(node.get("leadingText"), str)
                    and isinstance(node.get("trailingText"), str)
                ):
                    pairs.append({
                        "name": node["leadingText"],
                        "displayPrice": node["trailingText"],
                        "sourcePeriod": node.get("subscriptionPeriod") or node.get("billingPeriod") or node.get("period"),
                        "productId": node.get("productId") or node.get("adamId"),
                    })
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(data)

    for name, price in re.findall(
        r"<span(?:\s[^>]*)?>\s*(Claude\s+(?:Pro|Max|Ultra)[^<]*)\s*</span>\s*<span(?:\s[^>]*)?>(.*?)</span>",
        page_html,
        re.I | re.S,
    ):
        pairs.append({"name": clean_text(name), "displayPrice": clean_text(price), "sourcePeriod": None, "productId": None})

    unique: dict[tuple[str, str, str], dict] = {}
    for pair in pairs:
        name = clean_text(pair["name"])
        price = clean_text(pair["displayPrice"])
        period_tag = str(pair.get("sourcePeriod") or "")
        key = (name, price, period_tag)
        if key not in unique or pair.get("productId"):
            unique[key] = {**pair, "name": name, "displayPrice": price}
    return list(unique.values())


def select_plan_candidates(
    candidates: list[dict],
    plan: str,
    *,
    currency: str | None = None,
    annual_ratio: float = ANNUAL_ISOLATION_RATIO,
) -> tuple[dict, list[dict]]:
    """Select the highest valid non-promotional new-subscriber price for one Claude plan."""
    observed = now_iso()
    target_period = PLAN_PERIODS[plan]
    pool: list[dict] = []
    annotated: list[dict] = []

    for raw in candidates:
        item = copy.deepcopy(raw)
        name = clean_text(item.get("sourceProductName") or "")
        amt = item.get("amount")
        cand_currency = item.get("currency") or currency
        if type(amt) not in (int, float) or not math.isfinite(amt) or amt <= 0:
            item["excludedReason"] = "invalid_amount"
            annotated.append(item)
            continue
        promotional = bool(
            re.search(
                r"\b(trial|introductory|intro|promo(?:tional)?|discount|offer|student|legacy|old)\b|试用|优惠|折扣|学生|旧版",
                name,
                re.I,
            )
        )
        explicit_period = detect_period(item.get("sourcePeriod")) or detect_period(name)
        if promotional:
            item.update(isPromotional=True, excludedReason="promotional_offer")
            annotated.append(item)
            continue
        if target_period == "month" and explicit_period in {"year", "other"}:
            item.update(isAnnual=(explicit_period == "year"), excludedReason="explicit_annual_or_multi_month")
            annotated.append(item)
            continue
        if target_period == "year" and explicit_period in {"month", "other"}:
            item.update(excludedReason="explicit_non_annual")
            annotated.append(item)
            continue
        item.setdefault("currency", cand_currency)
        item["sourcePeriod"] = explicit_period or target_period
        pool.append(item)
        annotated.append(item)

    if not pool:
        period_cn = "年付" if target_period == "year" else "月付"
        return (
            {
                "plan": plan,
                "status": "pending",
                "amount": None,
                "currency": None,
                "period": None,
                "observedAt": observed,
                "reason": f"Apple 公开列表未露出可核验{period_cn}商品",
                "candidates": annotated,
            },
            annotated,
        )

    excluded_annual: list[float] = []
    valid_pool: list[dict] = []
    if target_period == "month":
        min_amount = min(float(c["amount"]) for c in pool)
        for c in pool:
            amt = float(c["amount"])
            explicit_name_period = detect_period(c.get("sourceProductName") or "")
            if min_amount > 0 and amt / min_amount >= annual_ratio and explicit_name_period != "month":
                excluded_annual.append(amt)
                c["isAnnual"] = True
                c["excludedAsAnnual"] = True
                c["excludedReason"] = f"unlabeled_annual_suspect (>={annual_ratio:g}x)"
            else:
                valid_pool.append(c)
        if not valid_pool:
            valid_pool = pool
    else:
        valid_pool = pool

    # Always pick the HIGHEST remaining valid price so post-hike new-subscriber SKUs beat grandfathered renewal SKUs.
    winner = copy.deepcopy(max(valid_pool, key=lambda c: float(c["amount"])))
    win_amount = float(winner["amount"])
    superseded = sorted({float(c["amount"]) for c in valid_pool if float(c["amount"]) < win_amount})

    for item in annotated:
        amt = item.get("amount")
        if (
            type(amt) in (int, float)
            and float(amt) in superseded
            and not item.get("isAnnual")
            and not item.get("isPromotional")
        ):
            item["excludedAsGrandfathered"] = True
            item["supersededByAmount"] = win_amount

    if target_period == "year":
        reason = (
            "已按苹果涨价机制取最高年付新开价（已排除低价旧续订价）"
            if superseded
            else "已核验 App Store 当地年付商品"
        )
        price_scope = "apple_public_annual_iap"
        selection_mode = "highest_new_subscriber_annual"
    else:
        reason = (
            "已按苹果涨价机制取最高月付新开价（已排除低价旧续订价）"
            if superseded
            else "已核验 App Store 当地月付商品（已隔离年付/优惠项）"
            if excluded_annual
            else "已核验 App Store 当地月付商品"
        )
        price_scope = "apple_public_monthly_iap"
        selection_mode = "highest_new_subscriber_monthly"

    ev = copy.deepcopy(winner.get("evidence") or {})
    ev.update({
        "priceSelection": selection_mode,
        "excludedAnnualPrices": sorted(set(excluded_annual)),
        "supersededGrandfatheredPrices": superseded,
    })

    winner_cell = {
        "plan": plan,
        "status": "ok",
        "amount": win_amount,
        "currency": winner.get("currency") or currency,
        "displayPrice": winner.get("displayPrice"),
        "sourceProductName": winner.get("sourceProductName"),
        "period": target_period,
        "appId": winner.get("appId") or APP_ID,
        "appName": winner.get("appName") or APP_NAME,
        "sourceUrl": winner.get("sourceUrl"),
        "observedAt": winner.get("observedAt") or observed,
        "identityVerified": True,
        "periodVerified": True,
        "regionVerified": True,
        "priceScope": price_scope,
        "reason": reason,
        "evidence": ev,
        "candidates": annotated,
    }
    return winner_cell, annotated


def parse_storefront(page_html: str, *, country: str, source_url: str) -> dict:
    currencies = set(re.findall(r'"priceCurrency"\s*:\s*"([A-Z]{3})"', page_html))
    if len(currencies) != 1:
        raise ValueError("priceCurrency missing or ambiguous")
    currency = next(iter(currencies))
    observed = now_iso()

    candidates_by_plan: dict[str, list[dict]] = {p: [] for p in PLANS}
    unmatched_claude_pairs: list[dict] = []
    for raw in extract_text_pairs(page_html):
        plan = identify_product_plan(raw["name"], raw.get("sourcePeriod"))
        if not plan or plan not in candidates_by_plan:
            if re.search(r"\bclaude\b", raw["name"], re.I) and parse_apple_display_amount(raw["displayPrice"], currency):
                unmatched_claude_pairs.append({"name": raw["name"], "displayPrice": raw["displayPrice"]})
            continue
        amount = parse_apple_display_amount(raw["displayPrice"], currency)
        candidates_by_plan[plan].append({
            "sourceProductName": raw["name"],
            "displayPrice": raw["displayPrice"],
            "amount": amount,
            "currency": currency,
            "sourcePeriod": detect_period(raw.get("sourcePeriod")) or detect_period(raw["name"]),
            "productId": raw.get("productId"),
            "appId": APP_ID,
            "appName": APP_NAME,
            "sourceUrl": source_url,
            "observedAt": observed,
        })

    cells: dict[str, dict] = {}
    all_candidates: dict[str, list[dict]] = {}
    for plan in PLANS:
        cell, annotated = select_plan_candidates(candidates_by_plan[plan], plan, currency=currency)
        cells[plan] = cell
        all_candidates[plan] = annotated

    return {
        "currency": currency,
        "cells": cells,
        "candidates": all_candidates,
        "unmatchedClaudePairs": unmatched_claude_pairs,
    }


def fetch_country(
    code: str,
    *,
    stop=None,
    emit=lambda m: None,
    timeout: int = 12,
    limiter=None,
    session=None,
) -> dict:
    country = str(code).upper()
    url = f"https://apps.apple.com/{country.lower()}/app/{APP_SLUG}/id{APP_ID}"
    attempt = 1
    max_attempts = 2
    last_http = None
    last_error = None
    while attempt <= max_attempts:
        if stop and stop.is_set():
            return {
                "countryCode": country,
                "status": "error",
                "reason": "任务已取消",
                "cells": {p: {"plan": p, "status": "error", "amount": None, "currency": None} for p in PLANS},
            }
        try:
            headers = {"Accept-Language": "en-US,en;q=0.9", "Cache-Control": "no-cache"}
            slot_ctx = limiter.slot(stop=stop) if limiter is not None else nullcontext(True)
            with slot_ctx as acquired:
                if not acquired:
                    return {
                        "countryCode": country,
                        "status": "error",
                        "reason": "任务已取消",
                        "cells": {p: {"plan": p, "status": "error", "amount": None, "currency": None} for p in PLANS},
                    }
                if session is not None:
                    resp = session.get(url, timeout=min(15, timeout), allow_redirects=True, headers=headers)
                else:
                    with requests.Session(impersonate="chrome", trust_env=False) as s:
                        resp = s.get(url, timeout=min(15, timeout), allow_redirects=True, headers=headers)
            last_http = resp.status_code
            parsed = urlparse(resp.url)
            pieces = parsed.path.strip("/").split("/")
            final_sf = pieces[0].upper() if pieces and pieces[0] else None
            if resp.status_code == 404:
                if limiter is not None:
                    limiter.note_success()
                return {
                    "countryCode": country,
                    "status": "unavailable",
                    "availabilityConfirmed": True,
                    "httpStatus": 404,
                    "observedAt": now_iso(),
                    "reason": "Apple 确认该地区未上架 Claude（HTTP 404）",
                    "cells": {
                        p: {
                            "plan": p,
                            "status": "unavailable",
                            "availabilityConfirmed": True,
                            "amount": None,
                            "currency": None,
                            "reason": "未上架",
                        }
                        for p in PLANS
                    },
                }
            if resp.status_code in {429, 503}:
                raw_ra = resp.headers.get("Retry-After") if hasattr(resp, "headers") else None
                try:
                    ra = max(0.0, min(15.0, float(raw_ra))) if raw_ra else None
                except ValueError:
                    ra = None
                if limiter is not None:
                    limiter.note_rate_limit(ra)
                max_attempts = 4
                raise ValueError(f"HTTP {resp.status_code}")
            if resp.status_code != 200:
                raise ValueError(f"HTTP {resp.status_code}")
            if limiter is not None:
                limiter.note_success()
            if parsed.hostname != "apps.apple.com" or final_sf != country:
                return {
                    "countryCode": country,
                    "status": "pending",
                    "httpStatus": resp.status_code,
                    "finalStorefront": final_sf,
                    "observedAt": now_iso(),
                    "reason": f"Apple 跨区重定向至 {final_sf or '未知'}；不采用跨区价格",
                    "cells": {
                        p: {
                            "plan": p,
                            "status": "pending",
                            "amount": None,
                            "currency": None,
                            "reason": f"跨区重定向至 {final_sf}",
                        }
                        for p in PLANS
                    },
                }
            parsed_data = parse_storefront(resp.text, country=country, source_url=resp.url)
            ok_count = sum(c["status"] == "ok" for c in parsed_data["cells"].values())
            unmatched = parsed_data.get("unmatchedClaudePairs") or []
            if unmatched:
                emit(f"Claude Apple {country} 未识别内购项：{unmatched}")
            emit(f"Claude Apple {country}：命中 {ok_count}/{len(PLANS)} 档 ({parsed_data['currency']})")
            return {
                "countryCode": country,
                "status": "ok" if ok_count == len(PLANS) else "partial" if ok_count else "pending",
                "httpStatus": resp.status_code,
                "observedAt": now_iso(),
                "currency": parsed_data["currency"],
                "sourceUrl": resp.url,
                "cells": parsed_data["cells"],
            }
        except Exception as err:
            last_error = type(err).__name__
            if attempt < max_attempts:
                delay = 0.5 if limiter is not None else min(6.0, 0.8 * attempt)
                if stop:
                    stop.wait(delay)
                else:
                    time.sleep(delay)
        attempt += 1
    return {
        "countryCode": country,
        "status": "error",
        "httpStatus": last_http,
        "observedAt": now_iso(),
        "reason": f"Claude Apple 请求失败（{last_error or last_http}）",
        "cells": {
            p: {"plan": p, "status": "error", "amount": None, "currency": None, "reason": "请求失败"}
            for p in PLANS
        },
    }


def _row_needs_retry(row: dict) -> bool:
    apple = row.get("apple")
    if not isinstance(apple, dict):
        return True
    if apple.get("status") == "unavailable" and apple.get("availabilityConfirmed"):
        return False
    cells = apple.get("cells") or {}
    return any((cells.get(p) or {}).get("status") not in {"ok", "unavailable"} for p in PLANS)


def collect_all(
    country_entries: list[dict],
    *,
    existing: dict | None = None,
    target_countries: set[str] | None = None,
    mode: str = "full",
    workers: int = 5,
    limiter=None,
    emit=lambda m: None,
) -> dict:
    existing_by_code: dict[str, dict] = {}
    if isinstance(existing, dict):
        for r in existing.get("countries") or []:
            code = str(r.get("code") or "").upper()
            if code:
                existing_by_code[code] = copy.deepcopy(r)

    rows: list[dict] = []
    seen: set[str] = set()
    for entry in country_entries:
        code = str(entry.get("code") or "").upper()
        if not code or code in seen:
            continue
        seen.add(code)
        prev = existing_by_code.get(code)
        row = copy.deepcopy(prev) if prev else {
            "code": code,
            "name": entry.get("name") or code,
            "nameEn": entry.get("nameEn") or entry.get("name") or code,
            "flag": entry.get("flag") or "",
            "proxy": {"status": "skipped"},
            "apple": {
                "countryCode": code,
                "status": "pending",
                "cells": {p: {"plan": p, "status": "pending", "amount": None, "currency": None} for p in PLANS},
            },
        }
        row["code"] = code
        row.setdefault("proxy", {"status": "skipped"})
        if entry.get("name"):
            row["name"] = entry["name"]
        if entry.get("nameEn"):
            row["nameEn"] = entry["nameEn"]
        if entry.get("flag"):
            row["flag"] = entry["flag"]
        rows.append(row)

    rows.sort(key=lambda r: r["code"])
    targets = [
        row for row in rows
        if (not target_countries or row["code"] in target_countries)
        and (mode == "full" or _row_needs_retry(row))
    ]

    effective_limiter = limiter or AppleRateLimiter(max_concurrency=max(1, min(6, workers)), min_interval=0.18)
    emit(f"Claude App Store 巡检开始：共 {len(targets)} 个官方商店区（0 住宅代理）")

    def run_one(row: dict) -> None:
        row["apple"] = fetch_country(row["code"], emit=emit, limiter=effective_limiter)

    with ThreadPoolExecutor(max_workers=max(1, min(6, workers))) as pool:
        list(pool.map(run_one, targets))

    return {
        "product": "claude",
        "name": "Claude",
        "appleOnly": True,
        "plans": list(PLANS),
        "applePlans": list(PLANS),
        "appId": APP_ID,
        "appName": APP_NAME,
        "source": f"Apple App Store 公开商店页（id{APP_ID}，全区 4 档直连零代理）",
        "appleUpdatedAt": now_iso(),
        "countries": rows,
    }
