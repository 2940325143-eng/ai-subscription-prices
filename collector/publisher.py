"""Unified dataset builder, validator, override applier, ledger integration, and summary computation."""
from __future__ import annotations

import copy
import math
from pathlib import Path
import re
from typing import Any

from collector.anomaly_guard import apply_grandfathered_guard
from collector.common import DATA_DIR, now_iso, read_json, write_json
from collector.history_ledger import record_and_resolve_apple_cell
from collector import chatgpt_apple, chatgpt_web, claude_apple, google_apple, google_web

CHATGPT_PLANS = chatgpt_web.PLANS
CHATGPT_APPLE_PLANS = chatgpt_apple.PLANS
CLAUDE_PLANS = claude_apple.PLANS
GOOGLE_PLANS = google_apple.PLANS

OVERRIDES_PATH = DATA_DIR / "overrides.json"
LEDGER_PATH = DATA_DIR / "apple-history.json"
PUBLISHED_PATH = DATA_DIR / "published.json"


def empty_overrides() -> dict[str, Any]:
    return {"schemaVersion": 1, "updatedAt": None, "entries": {}}


def load_overrides(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path else OVERRIDES_PATH
    raw = read_json(target)
    if isinstance(raw, dict) and isinstance(raw.get("entries"), dict):
        return raw
    return empty_overrides()


def override_key(product: str, country: str, channel: str, plan: str) -> str:
    return f"{product}:{country}:{channel}:{plan}"


def compact_google_app_entry(app: dict) -> dict:
    if not isinstance(app, dict):
        return {}
    out = {
        key: app[key]
        for key in (
            "appId",
            "appName",
            "status",
            "httpStatus",
            "finalStorefront",
            "observedAt",
            "lastCheckedAt",
            "skippedStorefrontRedirect",
            "retainedVerified",
        )
        if key in app and app[key] is not None
    }
    products = app.get("products")
    if isinstance(products, list) and products:
        compact_products = []
        for p in products:
            if not isinstance(p, dict):
                continue
            compact_products.append({
                k: p[k]
                for k in (
                    "plan",
                    "status",
                    "amount",
                    "currency",
                    "displayPrice",
                    "sourceProductName",
                    "isGrandfathered",
                    "excludedAsGrandfathered",
                )
                if k in p and p[k] is not None
            })
        if compact_products:
            out["products"] = compact_products
    return out


def compact_cell_candidates(candidates: list | None) -> list[dict]:
    if not isinstance(candidates, list):
        return []
    compact = []
    for c in candidates:
        if not isinstance(c, dict):
            continue
        item = {
            k: c[k]
            for k in (
                "plan",
                "status",
                "amount",
                "currency",
                "sourceAmount",
                "sourceCurrency",
                "displayPrice",
                "sourceProductName",
                "appId",
                "appName",
                "sourceUrl",
                "observedAt",
                "sourcePeriod",
                "isPromotional",
                "isAnnual",
                "isGrandfathered",
                "excludedAsAnnual",
                "excludedAsMonthly",
                "excludedAsGrandfathered",
                "supersededByAmount",
                "retainedVerified",
                "reason",
            )
            if k in c and c[k] is not None
        }
        ev = c.get("evidence")
        if isinstance(ev, dict):
            ev_small = {
                k: ev[k]
                for k in ("excludedAsGrandfathered", "supersededByAmount", "sourcePeriod", "identityBasis")
                if k in ev and ev[k] is not None
            }
            if ev_small:
                item["evidence"] = ev_small
        compact.append(item)
    return compact


def apply_override_to_cell(cell: dict, entry: dict) -> dict:
    updated = copy.deepcopy(cell) if isinstance(cell, dict) else {}
    currency = str(entry.get("currency") or "").upper()
    amount = entry.get("amount")
    if not (re.fullmatch(r"[A-Z]{3}", currency) and type(amount) in (int, float) and math.isfinite(amount) and amount > 0):
        return updated
    if updated.get("amount") is not None and not updated.get("manualOverride"):
        updated["rawObserved"] = {
            "amount": updated.get("amount"),
            "currency": updated.get("currency"),
            "displayPrice": updated.get("displayPrice"),
            "observedAt": updated.get("observedAt"),
            "reason": updated.get("reason"),
        }
    updated.update(
        status="ok",
        amount=float(amount),
        currency=currency,
        period="month",
        identityVerified=True,
        periodVerified=True,
        regionVerified=True,
        manualOverride=True,
        manualOverrideNote=str(entry.get("note") or "管理员实测校准价"),
        manualOverrideAt=entry.get("updatedAt") or now_iso(),
        observedAt=entry.get("updatedAt") or updated.get("observedAt") or now_iso(),
        suspectGrandfathered=False,
        excludeFromMinCard=False,
        reason=f"实测校准价：{entry.get('note') or '已人工核验新开月付价'}",
    )
    updated.pop("suspectRatio", None)
    updated.pop("suspectReason", None)
    return updated


def _cell_is_usable(product: str, channel: str, plan: str, cell: Any, country: str, allowed_google_apps=None) -> bool:
    if not isinstance(cell, dict) or cell.get("status") != "ok":
        return False
    amt = cell.get("amount")
    cur = cell.get("currency")
    if not (type(amt) in (int, float) and math.isfinite(amt) and amt > 0 and re.fullmatch(r"[A-Z]{3}", str(cur or ""))):
        return False
    if cell.get("manualOverride"):
        return True
    if product == "google_ultra":
        if channel == "web":
            return google_web.valid_web_price(cell, country)
        if channel == "apple":
            return google_apple.valid_apple_price(cell, country, allowed_apps=allowed_google_apps)
        return False
    if product == "chatgpt":
        if channel == "web":
            return chatgpt_web.valid_monthly_subscription_cell(cell)
        if channel == "apple":
            if plan == "plusAnnual":
                return (
                    cell.get("period") == "year"
                    and not cell.get("isPromotional")
                )
            return (
                plan in CHATGPT_APPLE_PLANS
                and cell.get("period") == "month"
                and not cell.get("isPromotional")
                and not cell.get("isAnnual")
            )
    return False


def _finalize_product(
    product: str,
    rows: list[dict],
    plans: tuple[str, ...],
    apple_plans: tuple[str, ...],
    *,
    ledger: dict[str, Any],
    overrides: dict[str, Any],
    now_at: str,
    allowed_google_apps=None,
    update_ledger_for_apple: bool = True,
) -> dict[str, Any]:
    counts = {
        "candidateCount": len(rows),
        "iproyalCount": sum(1 for r in rows if r.get("inProxyCatalog", True)),
        "extraStorefrontCount": sum(1 for r in rows if not r.get("inProxyCatalog", True)),
        "displayedCount": 0,
        "excludedCount": 0,
        "validRegions": 0,
        "pendingRegions": 0,
        "webValidCells": 0,
        "appleValidCells": 0,
        "pendingCells": 0,
        "errorCells": 0,
        "suspectCells": 0,
        "historyRetainedCells": 0,
        "historyStaleCells": 0,
        "overrideCells": 0,
    }
    override_entries = (overrides or {}).get("entries") or {}

    for row in rows:
        cc = row["code"]
        web_ch = row.setdefault("web", {"status": "pending", "cells": {}})
        web_cells = web_ch.setdefault("cells", {})

        # Google Web 5x >= 20x conflict guard
        if product == "google_ultra":
            w5 = web_cells.get("ultra5x")
            w20 = web_cells.get("ultra20x")
            if (
                _cell_is_usable(product, "web", "ultra5x", w5, cc)
                and _cell_is_usable(product, "web", "ultra20x", w20, cc)
                and w5.get("currency") == w20.get("currency")
                and w5.get("amount", 0) >= w20.get("amount", 0)
            ):
                raw_amount = w5.get("amount")
                ev = w5.setdefault("evidence", {}) if isinstance(w5.get("evidence"), dict) else {}
                ev["currencyAmountConflict"] = True
                ev["rawAmount"] = raw_amount
                w5.update(
                    status="pending",
                    amount=None,
                    currency=None,
                    reason="官网价格源币种与数值冲突（5× 标价不低于 20×），已拦截不计入",
                )

        apple_ch = row.setdefault("apple", {"status": "pending", "cells": {}})
        apple_cells = apple_ch.setdefault("cells", {})

        # Validate & resolve Apple via ledger
        for plan in apple_plans:
            cell = apple_cells.get(plan) or {"plan": plan, "status": "pending"}
            # Compact candidates before storing
            if isinstance(cell.get("candidates"), list):
                cell["candidates"] = compact_cell_candidates(cell["candidates"])
            if not _cell_is_usable(product, "apple", plan, cell, cc, allowed_google_apps=allowed_google_apps):
                if cell.get("status") == "ok" and not cell.get("manualOverride"):
                    cell.update(status="pending", amount=None, currency=None, reason="套餐、月付账期或当前地区证据未通过校验")
                elif cell.get("status") not in {"ok", "unavailable"}:
                    cell.update(amount=None, currency=None)
            if update_ledger_for_apple and not cell.get("manualOverride"):
                cell = record_and_resolve_apple_cell(
                    ledger,
                    product=product,
                    country=cc,
                    plan=plan,
                    live_cell=cell,
                    now_at=now_at,
                )
            elif not cell.get("manualOverride"):
                # Still apply read-only resolution if needed when non-apple updates run
                existing_records = (
                    ledger.get("entries", {}).get(product, {}).get(cc, {}).get(plan, {})
                )
                if existing_records and (cell.get("status") != "ok" or any(
                    float(rec.get("amount") or 0) > float(cell.get("amount") or 0)
                    for rec in existing_records.values()
                    if rec.get("currency") == cell.get("currency")
                )):
                    cell = record_and_resolve_apple_cell(
                        ledger,
                        product=product,
                        country=cc,
                        plan=plan,
                        live_cell=cell,
                        now_at=now_at,
                    )
            apple_cells[plan] = cell

        # Compact google_ultra per-app metadata and hoist duplicated per-row policy
        if product == "google_ultra":
            apple_ch.pop("policy", None)
            if isinstance(apple_ch.get("apps"), list):
                apple_ch["apps"] = [compact_google_app_entry(a) for a in apple_ch["apps"]]

        # Validate Web cells
        for plan in plans:
            wcell = web_cells.get(plan) or {"plan": plan, "status": "pending", "amount": None, "currency": None}
            if not _cell_is_usable(product, "web", plan, wcell, cc):
                if wcell.get("status") == "ok" and not wcell.get("manualOverride"):
                    wcell.update(status="pending", amount=None, currency=None, reason="官网月付或不含税/当地依据未通过校验")
                elif wcell.get("status") not in {"ok"}:
                    wcell.update(amount=None, currency=None)
            web_cells[plan] = wcell

        # Apply manual overrides (both channels; Apple loop independent so apple-only plans like plusAnnual work)
        for plan in plans:
            w_ov = override_entries.get(override_key(product, cc, "web", plan))
            if isinstance(w_ov, dict):
                web_cells[plan] = apply_override_to_cell(web_cells[plan], w_ov)
        for plan in apple_plans:
            a_ov = override_entries.get(override_key(product, cc, "apple", plan))
            if isinstance(a_ov, dict):
                apple_cells[plan] = apply_override_to_cell(apple_cells[plan], a_ov)
                if plan == "plusAnnual":
                    apple_cells[plan]["period"] = "year"

        # Apply same-currency cross-channel anomaly guard (< 65% of Web)
        apply_grandfathered_guard(row, apple_plans)

        # Compute counts
        usable_here = 0
        pending_here = False
        for plan in plans:
            wc = web_cells[plan]
            if wc.get("status") == "ok" and wc.get("amount") is not None:
                usable_here += 1
                counts["webValidCells"] += 1
                if wc.get("manualOverride"):
                    counts["overrideCells"] += 1
            else:
                uncertain = wc.get("status") not in {"unavailable"}
                pending_here |= uncertain
                counts["pendingCells"] += int(uncertain)
                counts["errorCells"] += int(wc.get("status") in {"error", "failed"})

        for plan in apple_plans:
            ac = apple_cells[plan]
            if ac.get("status") == "ok" and ac.get("amount") is not None:
                usable_here += 1
                counts["appleValidCells"] += 1
                if ac.get("suspectGrandfathered"):
                    counts["suspectCells"] += 1
                if ac.get("historyRetained"):
                    counts["historyRetainedCells"] += 1
                if ac.get("historyStale"):
                    counts["historyStaleCells"] += 1
                if ac.get("manualOverride"):
                    counts["overrideCells"] += 1
            else:
                uncertain = ac.get("status") not in {"unavailable"}
                pending_here |= uncertain
                counts["pendingCells"] += int(uncertain)
                counts["errorCells"] += int(ac.get("status") in {"error", "failed"})

        absent = (
            row.get("web", {}).get("status") == "unavailable"
            and row.get("web", {}).get("availabilityConfirmed") is True
            and row.get("apple", {}).get("status") == "unavailable"
            and row.get("apple", {}).get("availabilityConfirmed") is True
        )
        row["excluded"] = bool(not usable_here and absent)
        if row["excluded"]:
            row["excludedReason"] = "官网及 App Store 均确认不支持或未上架"
            counts["excludedCount"] += 1
        else:
            row.pop("excludedReason", None)
            counts["displayedCount"] += 1
            counts["validRegions"] += int(bool(usable_here))
            counts["pendingRegions"] += int(pending_here)

    return counts


def _finalize_dynamic_plans(prod: dict[str, Any], fx: dict[str, Any]) -> dict[str, Any]:
    rates = (fx or {}).get("rates") or {}
    rows = prod.get("countries") or []
    counts = {
        "candidateCount": len(rows),
        "displayedCount": 0,
        "excludedCount": 0,
        "validRegions": 0,
        "totalPlans": 0,
        "maxPlansPerRegion": 0,
        "errorRegions": 0,
    }

    def sort_key(plan: dict[str, Any]) -> tuple[float, float, str]:
        amt = float(plan.get("amount") or 0)
        cur = str(plan.get("currency") or "").upper()
        rate_val = (rates.get(cur) or {}).get("rate")
        eur = (amt / float(rate_val)) if (isinstance(rate_val, (int, float)) and rate_val > 0) else float("inf")
        return (eur, amt, str(plan.get("name") or "").lower())

    for row in rows:
        plans = [
            p
            for p in (row.get("plans") or [])
            if isinstance(p, dict)
            and type(p.get("amount")) in (int, float)
            and math.isfinite(p["amount"])
            and p["amount"] > 0
            and re.fullmatch(r"[A-Z]{3}", str(p.get("currency") or ""))
            and p.get("period", "month") == "month"
        ]
        plans.sort(key=sort_key)
        row["plans"] = plans
        row["excluded"] = bool(row.get("excluded"))
        if row["excluded"]:
            counts["excludedCount"] += 1
        else:
            counts["displayedCount"] += 1
            if plans:
                row["status"] = "ok"
                counts["validRegions"] += 1
                counts["totalPlans"] += len(plans)
                if len(plans) > counts["maxPlansPerRegion"]:
                    counts["maxPlansPerRegion"] = len(plans)
            elif row.get("status") == "error":
                counts["errorRegions"] += 1
    return counts


_finalize_disney_plus = _finalize_dynamic_plans

X_SUBSCRIPTION_PLANS = ("plus", "premium", "premiumAnnual", "super", "ultra")
APPLE_WEB_PRODUCT_PLANS = {
    "icloud_plus": ("gb50", "gb200", "tb2", "tb6", "tb12"),
    "apple_music": ("musicFamily", "icloudMusicFamily"),
    "apple_one": ("oneFamily", "onePremier"),
}


def _finalize_apple_web_product(
    product: str,
    prod: dict[str, Any],
    plans: tuple[str, ...],
    overrides: dict[str, Any],
) -> dict[str, Any]:
    rows = prod.get("countries") or []
    override_entries = (overrides or {}).get("entries") or {}
    counts = {
        "candidateCount": len(rows),
        "displayedCount": 0,
        "excludedCount": 0,
        "validRegions": 0,
        "webValidCells": 0,
        "appleValidCells": 0,
        "pendingCells": 0,
        "errorCells": 0,
        "suspectCells": 0,
        "historyRetainedCells": 0,
        "historyStaleCells": 0,
        "overrideCells": 0,
    }
    for row in rows:
        cc = str(row.get("code") or "").upper()
        web_cells = (row.setdefault("web", {"status": "pending", "cells": {}})).setdefault("cells", {})
        for plan in plans:
            ov = override_entries.get(f"{product}:{cc}:web:{plan}")
            if ov:
                web_cells[plan] = apply_override_to_cell(web_cells.get(plan) or {"plan": plan}, ov)
                counts["overrideCells"] += 1
        row["excluded"] = bool(row.get("excluded"))
        if row["excluded"]:
            counts["excludedCount"] += 1
            continue
        counts["displayedCount"] += 1
        any_valid = False
        for plan in plans:
            c = web_cells.get(plan) or {}
            if (
                c.get("status") == "ok"
                and type(c.get("amount")) in (int, float)
                and math.isfinite(c["amount"])
                and c["amount"] > 0
                and re.fullmatch(r"[A-Z]{3}", str(c.get("currency") or ""))
            ):
                counts["webValidCells"] += 1
                any_valid = True
            elif c.get("status") == "error":
                counts["errorCells"] += 1
            elif c.get("status") != "unavailable":
                counts["pendingCells"] += 1
        if any_valid:
            counts["validRegions"] += 1
    return counts


def _finalize_apple_gift_cards(gc_prod: dict[str, Any]) -> dict[str, Any]:
    rows = [
        r
        for r in (gc_prod.get("countries") or [])
        if isinstance(r, dict) and r.get("iapUsable") and r.get("buyUrl")
    ]
    gc_prod["countries"] = rows
    hw_only = [
        r
        for r in (gc_prod.get("hardwareOnlyCountries") or [])
        if isinstance(r, dict) and r.get("code")
    ]
    gc_prod["hardwareOnlyCountries"] = hw_only
    return {
        "candidateCount": len(rows),
        "displayedCount": len(rows),
        "validRegions": len(rows),
        "hardwareOnlyCount": len(hw_only),
    }


def _finalize_apple_refurbished(ref_prod: dict[str, Any], fx: dict[str, Any]) -> dict[str, Any]:
    rates = (fx or {}).get("rates") or {}

    def valid_item(item: Any) -> bool:
        return (
            isinstance(item, dict)
            and type(item.get("amount")) in (int, float)
            and math.isfinite(item["amount"])
            and item["amount"] > 0
            and re.fullmatch(r"[A-Z]{3}", str(item.get("currency") or "")) is not None
        )

    def sort_key(item: dict[str, Any]) -> tuple[float, float, str, str]:
        amt = float(item["amount"])
        cur = str(item["currency"]).upper()
        rate_val = (rates.get(cur) or {}).get("rate")
        eur = (amt / float(rate_val)) if (isinstance(rate_val, (int, float)) and rate_val > 0) else float("inf")
        return (eur, amt, str(item.get("countryCode") or ""), str(item.get("partNumber") or ""))

    mac_mini = ref_prod.setdefault("macMini", {"regions": [], "items": []})
    mini_items = [it for it in (mac_mini.get("items") or []) if valid_item(it)]
    mini_items.sort(key=sort_key)
    mac_mini["items"] = mini_items
    mini_regions = [r for r in (mac_mini.get("regions") or []) if isinstance(r, dict) and r.get("code")]
    mac_mini["regions"] = mini_regions

    iphone_jp = ref_prod.setdefault("iphoneJp", {"region": {}, "items": []})
    ip_items = [it for it in (iphone_jp.get("items") or []) if valid_item(it)]
    ip_items.sort(key=sort_key)
    iphone_jp["items"] = ip_items
    ip_region = iphone_jp.get("region") if isinstance(iphone_jp.get("region"), dict) else {}
    iphone_jp["region"] = ip_region

    in_stock_regions = sum(1 for r in mini_regions if r.get("status") == "in_stock")
    error_regions = sum(1 for r in mini_regions if r.get("status") == "error") + int(ip_region.get("status") == "error")
    return {
        "macMiniRegions": len(mini_regions),
        "macMiniInStockRegions": in_stock_regions,
        "macMiniCount": len(mini_items),
        "iphoneJpCount": len(ip_items),
        "totalItems": len(mini_items) + len(ip_items),
        "errorRegions": error_regions,
    }


def _finalize_surface_refurbished(prod: dict[str, Any], fx: dict[str, Any]) -> dict[str, Any]:
    rates = (fx or {}).get("rates") or {}

    def valid_item(item: Any) -> bool:
        return (
            isinstance(item, dict)
            and type(item.get("amount")) in (int, float)
            and math.isfinite(item["amount"])
            and item["amount"] > 0
            and re.fullmatch(r"[A-Z]{3}", str(item.get("currency") or "")) is not None
        )

    def sort_key(item: dict[str, Any]) -> tuple[float, float, str, str]:
        amt = float(item["amount"])
        cur = str(item["currency"]).upper()
        rate_val = (rates.get(cur) or {}).get("rate")
        eur = (amt / float(rate_val)) if (isinstance(rate_val, (int, float)) and rate_val > 0) else float("inf")
        return (eur, amt, str(item.get("modelLabel") or ""), str(item.get("partNumber") or item.get("skuId") or ""))

    items = [it for it in (prod.get("items") or []) if valid_item(it)]
    items.sort(key=sort_key)
    prod["items"] = items
    lines = [ln for ln in (prod.get("productLines") or []) if isinstance(ln, dict) and ln.get("productId")]
    prod["productLines"] = lines
    in_stock = sum(1 for it in items if it.get("inStock"))
    prev_err = int((prod.get("summary") or {}).get("errorCount") or 0)
    return {
        "productLineCount": len(lines),
        "totalItems": len(items),
        "inStockCount": in_stock,
        "outOfStockCount": len(items) - in_stock,
        "errorCount": prev_err,
    }


def _finalize_pixel_refurbished(prod: dict[str, Any], fx: dict[str, Any]) -> dict[str, Any]:
    rates = (fx or {}).get("rates") or {}

    def valid_item(item: Any) -> bool:
        return (
            isinstance(item, dict)
            and type(item.get("amount")) in (int, float)
            and math.isfinite(item["amount"])
            and item["amount"] > 0
            and re.fullmatch(r"[A-Z]{3}", str(item.get("currency") or "")) is not None
        )

    def sort_key(item: dict[str, Any]) -> tuple[float, float, str, str]:
        amt = float(item["amount"])
        cur = str(item["currency"]).upper()
        rate_val = (rates.get(cur) or {}).get("rate")
        eur = (amt / float(rate_val)) if (isinstance(rate_val, (int, float)) and rate_val > 0) else float("inf")
        return (eur, amt, str(item.get("countryCode") or ""), str(item.get("skuCode") or ""))

    items = [it for it in (prod.get("items") or []) if valid_item(it)]
    items.sort(key=sort_key)
    prod["items"] = items
    regions = [r for r in (prod.get("regions") or []) if isinstance(r, dict) and r.get("code")]
    prod["regions"] = regions
    in_stock = sum(1 for it in items if it.get("inStock"))
    error_regions = sum(1 for r in regions if r.get("status") == "error")
    return {
        "regionCount": len(regions),
        "totalItems": len(items),
        "inStockCount": in_stock,
        "outOfStockCount": len(items) - in_stock,
        "usCount": sum(1 for it in items if it.get("countryCode") == "US"),
        "jpCount": sum(1 for it in items if it.get("countryCode") == "JP"),
        "errorRegions": error_regions,
    }


def _finalize_zhuanzhuan_mcp(prod: dict[str, Any], fx: dict[str, Any]) -> dict[str, Any]:
    rates = (fx or {}).get("rates") or {}

    def valid_item(item: Any) -> bool:
        return (
            isinstance(item, dict)
            and type(item.get("amount")) in (int, float)
            and math.isfinite(item["amount"])
            and item["amount"] > 0
            and re.fullmatch(r"[A-Z]{3}", str(item.get("currency") or "")) is not None
        )

    def sort_key(item: dict[str, Any]) -> tuple[float, float, float, str, str]:
        amt = float(item["amount"])
        promo = item.get("promoPrice")
        eff = float(promo) if (type(promo) in (int, float) and math.isfinite(promo) and 0 < float(promo) < amt) else amt
        cur = str(item["currency"]).upper()
        rate_val = (rates.get(cur) or {}).get("rate")
        eur = (eff / float(rate_val)) if (isinstance(rate_val, (int, float)) and rate_val > 0) else float("inf")
        return (eur, eff, amt, str(item.get("category") or ""), str(item.get("infoId") or ""))

    items = [it for it in (prod.get("items") or []) if valid_item(it)]
    items.sort(key=sort_key)
    prod["items"] = items
    prev_err = int((prod.get("summary") or {}).get("errorCount") or 0)
    return {
        "totalItems": len(items),
        "macMiniCount": sum(1 for it in items if it.get("category") == "mac_mini"),
        "pixelCount": sum(1 for it in items if it.get("category") == "pixel"),
        "surfaceCount": sum(1 for it in items if it.get("category") == "surface"),
        "detailLoadedCount": sum(1 for it in items if it.get("detailLoaded")),
        "errorCount": prev_err,
    }


def _finalize_claude(
    claude_prod: dict[str, Any],
    overrides: dict[str, Any],
) -> dict[str, Any]:
    rows = claude_prod.get("countries") or []
    override_entries = (overrides or {}).get("entries") or {}
    counts = {
        "candidateCount": len(rows),
        "displayedCount": 0,
        "excludedCount": 0,
        "validRegions": 0,
        "webValidCells": 0,
        "appleValidCells": 0,
        "pendingCells": 0,
        "errorCells": 0,
        "suspectCells": 0,
        "historyRetainedCells": 0,
        "historyStaleCells": 0,
        "overrideCells": 0,
    }
    for row in rows:
        cc = str(row.get("code") or "").upper()
        row.setdefault("proxy", {"status": "skipped"})
        apple_ch = row.setdefault("apple", {"status": "pending", "cells": {}})
        apple_cells = apple_ch.setdefault("cells", {})

        for plan in CLAUDE_PLANS:
            cell = apple_cells.get(plan) or {"plan": plan, "status": "pending", "amount": None, "currency": None}
            if isinstance(cell.get("candidates"), list):
                cell["candidates"] = compact_cell_candidates(cell["candidates"])
            apple_cells[plan] = cell

            ov = override_entries.get(f"claude:{cc}:apple:{plan}")
            if isinstance(ov, dict):
                apple_cells[plan] = apply_override_to_cell(apple_cells[plan], ov)
                if plan == "proAnnual":
                    apple_cells[plan]["period"] = "year"
                counts["overrideCells"] += 1

        any_valid = False
        for plan in CLAUDE_PLANS:
            c = apple_cells.get(plan) or {}
            if (
                c.get("status") == "ok"
                and type(c.get("amount")) in (int, float)
                and math.isfinite(c["amount"])
                and c["amount"] > 0
                and re.fullmatch(r"[A-Z]{3}", str(c.get("currency") or ""))
            ):
                any_valid = True

        apple_unavail = (
            apple_ch.get("status") == "unavailable"
            and apple_ch.get("availabilityConfirmed") is True
            and not any_valid
        )
        row["excluded"] = bool(apple_unavail)
        if row["excluded"]:
            row["excludedReason"] = "Apple App Store 确认该地区未上架 Claude（HTTP 404）"
            counts["excludedCount"] += 1
            continue

        row.pop("excludedReason", None)
        counts["displayedCount"] += 1
        for plan in CLAUDE_PLANS:
            c = apple_cells.get(plan) or {}
            if (
                c.get("status") == "ok"
                and type(c.get("amount")) in (int, float)
                and math.isfinite(c["amount"])
                and c["amount"] > 0
                and re.fullmatch(r"[A-Z]{3}", str(c.get("currency") or ""))
            ):
                counts["appleValidCells"] += 1
            elif c.get("status") == "error":
                counts["errorCells"] += 1
            elif c.get("status") != "unavailable":
                counts["pendingCells"] += 1
        if any_valid:
            counts["validRegions"] += 1
    return counts


def _finalize_x_subscription(
    x_prod: dict[str, Any],
    overrides: dict[str, Any],
    now_at: str,
) -> dict[str, Any]:
    rows = x_prod.get("countries") or []
    override_entries = (overrides or {}).get("entries") or {}
    counts = {
        "candidateCount": len(rows),
        "displayedCount": 0,
        "excludedCount": 0,
        "validRegions": 0,
        "webValidCells": 0,
        "appleValidCells": 0,
        "pendingCells": 0,
        "errorCells": 0,
        "suspectCells": 0,
        "historyRetainedCells": 0,
        "historyStaleCells": 0,
        "overrideCells": 0,
    }
    for row in rows:
        cc = str(row.get("code") or "").upper()
        web_cells = (row.setdefault("web", {"status": "pending", "cells": {}})).setdefault("cells", {})
        apple_cells = (row.setdefault("apple", {"status": "pending", "cells": {}})).setdefault("cells", {})

        for plan in X_SUBSCRIPTION_PLANS:
            ov_web = override_entries.get(f"x_subscription:{cc}:web:{plan}")
            if ov_web:
                web_cells[plan] = apply_override_to_cell(web_cells.get(plan) or {"plan": plan}, ov_web)
                if plan == "premiumAnnual":
                    web_cells[plan]["period"] = "year"
                counts["overrideCells"] += 1
            ov_apple = override_entries.get(f"x_subscription:{cc}:apple:{plan}")
            if ov_apple:
                apple_cells[plan] = apply_override_to_cell(apple_cells.get(plan) or {"plan": plan}, ov_apple)
                if plan == "premiumAnnual":
                    apple_cells[plan]["period"] = "year"
                counts["overrideCells"] += 1

        web_unavail = bool(row["web"].get("availabilityConfirmed")) and all(
            (web_cells.get(p) or {}).get("status") == "unavailable" for p in X_SUBSCRIPTION_PLANS
        )
        apple_unavail = bool(row["apple"].get("availabilityConfirmed")) and all(
            (apple_cells.get(p) or {}).get("status") == "unavailable" for p in X_SUBSCRIPTION_PLANS
        )
        row["excluded"] = bool(row.get("excluded") or (web_unavail and apple_unavail))
        if row["excluded"]:
            counts["excludedCount"] += 1
            continue
        counts["displayedCount"] += 1
        any_valid = False
        for ch_name, cells_dict, counter_key in (
            ("web", web_cells, "webValidCells"),
            ("apple", apple_cells, "appleValidCells"),
        ):
            for plan in X_SUBSCRIPTION_PLANS:
                c = cells_dict.get(plan) or {}
                if (
                    c.get("status") == "ok"
                    and type(c.get("amount")) in (int, float)
                    and math.isfinite(c["amount"])
                    and c["amount"] > 0
                    and re.fullmatch(r"[A-Z]{3}", str(c.get("currency") or ""))
                ):
                    counts[counter_key] += 1
                    any_valid = True
                elif c.get("status") == "error":
                    counts["errorCells"] += 1
                elif c.get("status") != "unavailable":
                    counts["pendingCells"] += 1
        if any_valid:
            counts["validRegions"] += 1
    return counts


def build_published_snapshot(
    raw_products: dict[str, dict],
    *,
    ledger: dict[str, Any],
    overrides: dict[str, Any],
    fx: dict[str, Any],
    update_apple_ledger_for: set[str] | None = None,
) -> dict[str, Any]:
    now_at = now_iso()
    update_set = {"chatgpt", "google_ultra"} if update_apple_ledger_for is None else update_apple_ledger_for

    google_prod = copy.deepcopy(raw_products["google_ultra"])
    chatgpt_prod = copy.deepcopy(raw_products["chatgpt"])

    # Determine allowed google apps dynamically from catalog + baseline
    allowed_google = set(google_apple.APPLE_APPS)
    cat = google_prod.get("appleCatalog")
    if isinstance(cat, dict) and isinstance(cat.get("apps"), dict):
        allowed_google.update(str(k) for k in cat["apps"] if re.fullmatch(r"\d+", str(k)))

    google_summary = _finalize_product(
        "google_ultra",
        google_prod["countries"],
        GOOGLE_PLANS,
        GOOGLE_PLANS,
        ledger=ledger,
        overrides=overrides,
        now_at=now_at,
        allowed_google_apps=allowed_google,
        update_ledger_for_apple="google_ultra" in update_set,
    )
    google_prod["summary"] = google_summary
    google_prod.setdefault("plans", list(GOOGLE_PLANS))
    google_prod.setdefault("applePlans", list(GOOGLE_PLANS))
    google_prod["updatedAt"] = now_at

    chatgpt_summary = _finalize_product(
        "chatgpt",
        chatgpt_prod["countries"],
        CHATGPT_PLANS,
        CHATGPT_APPLE_PLANS,
        ledger=ledger,
        overrides=overrides,
        now_at=now_at,
        update_ledger_for_apple="chatgpt" in update_set,
    )
    chatgpt_prod["summary"] = chatgpt_summary
    chatgpt_prod.setdefault("plans", list(CHATGPT_PLANS))
    chatgpt_prod["applePlans"] = list(CHATGPT_APPLE_PLANS)
    chatgpt_prod["updatedAt"] = now_at

    products_payload: dict[str, Any] = {
        "chatgpt": chatgpt_prod,
        "google_ultra": google_prod,
    }
    for dyn_key in ("disney_plus", "netflix", "hbo_max"):
        if isinstance(raw_products.get(dyn_key), dict):
            dyn_prod = copy.deepcopy(raw_products[dyn_key])
            dyn_prod["summary"] = _finalize_dynamic_plans(dyn_prod, fx)
            dyn_prod["updatedAt"] = now_at
            products_payload[dyn_key] = dyn_prod

    if isinstance(raw_products.get("x_subscription"), dict):
        x_prod = copy.deepcopy(raw_products["x_subscription"])
        x_prod["summary"] = _finalize_x_subscription(x_prod, overrides, now_at)
        x_prod.setdefault("plans", list(X_SUBSCRIPTION_PLANS))
        x_prod.setdefault("applePlans", list(X_SUBSCRIPTION_PLANS))
        x_prod["updatedAt"] = now_at
        products_payload["x_subscription"] = x_prod

    if isinstance(raw_products.get("claude"), dict):
        cl_prod = copy.deepcopy(raw_products["claude"])
        cl_prod["summary"] = _finalize_claude(cl_prod, overrides)
        cl_prod.setdefault("plans", list(CLAUDE_PLANS))
        cl_prod.setdefault("applePlans", list(CLAUDE_PLANS))
        cl_prod["appleOnly"] = True
        cl_prod["updatedAt"] = now_at
        products_payload["claude"] = cl_prod

    if isinstance(raw_products.get("apple_gift_cards"), dict):
        gc_prod = copy.deepcopy(raw_products["apple_gift_cards"])
        gc_prod["summary"] = _finalize_apple_gift_cards(gc_prod)
        gc_prod["webOnly"] = True
        gc_prod["updatedAt"] = now_at
        products_payload["apple_gift_cards"] = gc_prod

    if isinstance(raw_products.get("apple_refurbished"), dict):
        ref_prod = copy.deepcopy(raw_products["apple_refurbished"])
        ref_prod["summary"] = _finalize_apple_refurbished(ref_prod, fx)
        ref_prod["webOnly"] = True
        ref_prod["applePlans"] = []
        ref_prod["updatedAt"] = now_at
        products_payload["apple_refurbished"] = ref_prod

    if isinstance(raw_products.get("surface_refurbished"), dict):
        sr_prod = copy.deepcopy(raw_products["surface_refurbished"])
        sr_prod["summary"] = _finalize_surface_refurbished(sr_prod, fx)
        sr_prod["webOnly"] = True
        sr_prod["applePlans"] = []
        sr_prod["updatedAt"] = now_at
        products_payload["surface_refurbished"] = sr_prod

    if isinstance(raw_products.get("pixel_refurbished"), dict):
        px_prod = copy.deepcopy(raw_products["pixel_refurbished"])
        px_prod["summary"] = _finalize_pixel_refurbished(px_prod, fx)
        px_prod["webOnly"] = True
        px_prod["applePlans"] = []
        px_prod["updatedAt"] = now_at
        products_payload["pixel_refurbished"] = px_prod

    if isinstance(raw_products.get("zhuanzhuan_mcp"), dict):
        zz_prod = copy.deepcopy(raw_products["zhuanzhuan_mcp"])
        zz_prod["summary"] = _finalize_zhuanzhuan_mcp(zz_prod, fx)
        zz_prod["webOnly"] = True
        zz_prod["applePlans"] = []
        zz_prod["updatedAt"] = now_at
        products_payload["zhuanzhuan_mcp"] = zz_prod

    for apple_web_key, apple_web_plans in APPLE_WEB_PRODUCT_PLANS.items():
        if isinstance(raw_products.get(apple_web_key), dict):
            ap_prod = copy.deepcopy(raw_products[apple_web_key])
            ap_prod["summary"] = _finalize_apple_web_product(apple_web_key, ap_prod, apple_web_plans, overrides)
            ap_prod.setdefault("plans", list(apple_web_plans))
            ap_prod["applePlans"] = []
            ap_prod["webOnly"] = True
            ap_prod["updatedAt"] = now_at
            products_payload[apple_web_key] = ap_prod

    # Trim fx payload slightly if needed while keeping all rates
    fx_rates = copy.deepcopy(fx.get("rates", {}))
    if "BGN" not in fx_rates:
        fx_rates["BGN"] = {"rate": 1.95583, "date": fx.get("referenceDate")}
    fx_clean = {
        "sourceUrl": fx.get("sourceUrl"),
        "referenceDate": fx.get("referenceDate"),
        "updatedAt": fx.get("updatedAt"),
        "rates": fx_rates,
    }

    return {
        "schemaVersion": 2,
        "updatedAt": now_at,
        "patrolSchedule": "每天北京时间 05:05 自动直连巡检 Apple（含官翻 Mac mini & 日区 iPhone）、Surface 官翻、Pixel 官翻、转转在售、Claude、Disney+、Netflix、HBO Max 与 X Subscription",
        "fx": fx_clean,
        "products": products_payload,
    }


def save_published(snapshot: dict[str, Any], path: str | Path | None = None) -> None:
    write_json(path or PUBLISHED_PATH, snapshot, compact=True)
