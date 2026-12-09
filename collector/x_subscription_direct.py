"""Direct zero-proxy official collector for The X Subscription (5 plans × 2 channels).

Queries xAI's read-only `PrePurchaseService/MultiGetSkuPricings` gRPC-Web catalog
across all candidate countries WITHOUT residential proxies and WITHOUT relying on
Apple App Store Top-10 lists:
  - Web (STRIPE, platform=1, app=grok): Plus (1M), Premium (1M & 1Y), Super (1M), Ultra (1M)
  - App Store:
      * Plus (1M) via APPLE Advanced Commerce (platform=3, app=grok)
      * Premium (1M & 1Y), Super (1M), Ultra (1M) via APPLE_IAP (platform=6, app=cursor),
        with platform=3 preserved in candidate evidence when present.

Credentials are read ONLY from `X_SUBSCRIPTION_COOKIES_JSON` (GitHub Encrypted Secret)
or an optional local `X_SUBSCRIPTION_AUTH_PATH` file; cookies and bearer tokens are
never logged, persisted into published snapshots, or included in error messages.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import struct
import threading
import time
from typing import Any
from urllib.parse import urlparse

from curl_cffi import requests

from collector.common import now_iso

PLANS = ("plus", "premium", "premiumAnnual", "super", "ultra")
APPLE_PLANS = PLANS

COMMERCE_CREDENTIAL_URL = "https://grok.com/dashboard/api/dashboard/get-xai-commerce-bearer-token"
COMMERCE_RPC_PATH = "/commerce.prepurchase.v1.PrePurchaseService/MultiGetSkuPricings"
PUBLIC_PRICING_URL = "https://grok.com/pricing"
COOKIE_DOMAINS = (".grok.com", "grok.com", ".x.ai", "x.ai", "accounts.x.ai", ".accounts.x.ai")
DEFAULT_LOCAL_AUTH_PATH = Path("/Users/zouchenlong/Downloads/定价/x-subscription-prices/.private/auth.json")

TAX_BEHAVIOR_MAP = {
    1: "inclusive",
    2: "exclusive",
}


class XAuthUnavailableError(RuntimeError):
    """Raised when Grok/x.ai session cookies are missing, expired, or rejected."""


def flag_for_code(code: str) -> str:
    cc = str(code or "").upper()
    if not re.fullmatch(r"[A-Z]{2}", cc):
        return ""
    return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in cc)


def _varint(value: int) -> bytes:
    out = bytearray()
    while value > 127:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def _wire_fields(blob: bytes) -> dict[int, list[Any]]:
    if len(blob) > 4_000_000:
        raise ValueError("Oversized commerce response")
    output: dict[int, list[Any]] = {}
    pos = 0

    def read_varint() -> int:
        nonlocal pos
        val = 0
        for shift in range(0, 70, 7):
            if pos >= len(blob):
                raise ValueError("Truncated commerce response")
            b = blob[pos]
            pos += 1
            val |= (b & 127) << shift
            if not (b & 128):
                return val
        raise ValueError("Invalid commerce varint")

    while pos < len(blob):
        tag = read_varint()
        field, wire = tag >> 3, tag & 7
        if field == 0:
            raise ValueError("Invalid commerce field")
        if wire == 0:
            value: Any = read_varint()
        elif wire in {1, 2, 5}:
            size = read_varint() if wire == 2 else (8 if wire == 1 else 4)
            if pos + size > len(blob):
                raise ValueError("Truncated commerce field")
            value = blob[pos : pos + size]
            pos += size
        else:
            raise ValueError("Unsupported commerce wire format")
        output.setdefault(field, []).append(value)
    return output


def _wire_text(fields: dict[int, list[Any]], field: int) -> str:
    value = fields.get(field, [b""])[0]
    return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else ""


def decode_sku_response(blob: bytes) -> dict[str, Any]:
    """Decode `commerce.prepurchase.v1.MultiGetSkuPricingsResponse`."""
    response = _wire_fields(blob)
    if response.get(4):
        err = _wire_fields(response[4][0])
        return {"skuPricings": [], "error": {"code": _wire_text(err, 1)}}
    records: list[dict[str, Any]] = []
    for raw in response.get(1, [])[:500]:
        sku = _wire_fields(raw)
        pricing = _wire_fields(sku.get(4, [b""])[0])
        details = _wire_fields(pricing.get(3, [b""])[0])
        money = _wire_fields(details.get(1, [b""])[0])
        period = _wire_fields(details.get(2, [b""])[0])
        external: dict[str, dict[str, list[Any]]] = {}
        for raw_entry in details.get(8, []):
            entry = _wire_fields(raw_entry)
            identifiers = _wire_fields(entry.get(2, [b""])[0])
            external[_wire_text(entry, 1)] = {
                str(k): [v.decode("utf-8", errors="replace") if isinstance(v, bytes) else v for v in vals]
                for k, vals in identifiers.items()
            }
        records.append({
            "skuId": _wire_text(sku, 1),
            "skuName": _wire_text(sku, 9),
            "displayOnly": bool(sku.get(8, [0])[0]),
            "pricing": {
                "id": _wire_text(pricing, 1),
                "skuId": _wire_text(pricing, 2),
                "details": {
                    "amount": {
                        "currencyCode": _wire_text(money, 1),
                        "unitMicros": money.get(2, [None])[0],
                    },
                    "interval": {
                        "count": period.get(1, [0])[0],
                        "unit": period.get(2, [0])[0],
                    },
                    "country": _wire_text(details, 3),
                    "billingPlatform": details.get(4, [0])[0],
                    "taxBehavior": details.get(5, [0])[0],
                    "externalIdsByApp": external,
                },
            },
        })
    return {"skuPricings": records}


def decode_rpc_frames(blob: bytes) -> dict[str, Any]:
    result = None
    while blob:
        if len(blob) < 5:
            raise ValueError("Truncated commerce RPC frame")
        flag, size = blob[0], struct.unpack(">I", blob[1:5])[0]
        if size > 4_000_000 or len(blob) < size + 5:
            raise ValueError("Invalid commerce RPC frame size")
        raw, blob = blob[5 : size + 5], blob[size + 5 :]
        if flag & 128:
            trailer = raw.decode("ascii", errors="replace")
            status = re.search(r"(?:^|\r?\n)grpc-status:\s*(\d+)", trailer)
            if status and status[1] != "0":
                raise ValueError("Commerce RPC status " + status[1])
        elif flag != 0:
            raise ValueError("Unsupported compressed commerce RPC response")
        else:
            result = decode_sku_response(raw)
    if result is None:
        raise ValueError("Commerce RPC returned no catalog")
    return result


def build_rpc_body(country: str, platform: int) -> bytes:
    code = str(country).upper().encode("ascii")
    raw = b"\x08\x06\x1a" + _varint(len(code)) + code + b"\x20" + _varint(int(platform))
    return b"\x00" + struct.pack(">I", len(raw)) + raw


def load_cookies_from_env_or_file() -> tuple[list[dict[str, Any]], str]:
    """Load Grok/x.ai cookies from env secret (preferred) or optional local file."""
    raw_env = os.environ.get("X_SUBSCRIPTION_COOKIES_JSON", "").strip()
    if raw_env:
        try:
            parsed = json.loads(raw_env)
        except json.JSONDecodeError as exc:
            raise XAuthUnavailableError("X_SUBSCRIPTION_COOKIES_JSON 不是有效 JSON") from exc
        cookies = parsed.get("cookies") if isinstance(parsed, dict) else parsed
        if not isinstance(cookies, list) or not cookies:
            raise XAuthUnavailableError("X_SUBSCRIPTION_COOKIES_JSON 中没有可用 Cookie")
        return _filter_cookies(cookies), "env_secret"

    path_str = os.environ.get("X_SUBSCRIPTION_AUTH_PATH", "").strip()
    path = Path(path_str) if path_str else DEFAULT_LOCAL_AUTH_PATH
    if path.is_file():
        try:
            parsed = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise XAuthUnavailableError(f"无法读取本地会话文件：{type(exc).__name__}") from exc
        cookies = parsed.get("cookies") if isinstance(parsed, dict) else parsed
        if isinstance(cookies, list) and cookies:
            return _filter_cookies(cookies), "local_auth_file"

    raise XAuthUnavailableError("未配置 X_SUBSCRIPTION_COOKIES_JSON Secret（且本地无可用会话）")


def _filter_cookies(cookies: list[Any]) -> list[dict[str, Any]]:
    out = []
    for c in cookies:
        if (
            isinstance(c, dict)
            and isinstance(c.get("name"), str)
            and isinstance(c.get("value"), str)
            and c.get("domain") in COOKIE_DOMAINS
        ):
            out.append({
                "name": c["name"],
                "value": c["value"],
                "domain": c["domain"],
                "path": c.get("path") or "/",
            })
    if not out:
        raise XAuthUnavailableError("Cookie 列表中没有匹配 grok.com / x.ai 域的有效条目")
    return out


class CommerceCredentialProvider:
    """Thread-safe in-memory Bearer token cache backed by session cookies."""

    def __init__(self, cookies: list[dict[str, Any]], timeout: float = 20.0) -> None:
        self._cookies = cookies
        self._timeout = timeout
        self._lock = threading.Lock()
        self._token: str | None = None
        self._edge_base: str | None = None
        self._expires_at: float = 0.0

    def get(self, *, force_refresh: bool = False) -> tuple[str, str]:
        with self._lock:
            if not force_refresh and self._token and self._edge_base and time.monotonic() < self._expires_at:
                return self._token, self._edge_base
            with requests.Session(impersonate="chrome", trust_env=False) as session:
                for c in self._cookies:
                    session.cookies.set(c["name"], c["value"], domain=c["domain"], path=c["path"])
                try:
                    resp = session.post(
                        COMMERCE_CREDENTIAL_URL,
                        json={"purpose": "XAI_COMMERCE_BEARER_PURPOSE_BROWSER_COMMERCE"},
                        headers={"Origin": "https://grok.com", "Referer": "https://grok.com/dashboard/billing"},
                        timeout=self._timeout,
                    )
                except Exception as exc:
                    raise XAuthUnavailableError(f"兑换只读报价凭证请求失败（{type(exc).__name__}）") from exc
                if resp.status_code in {401, 403}:
                    raise XAuthUnavailableError(
                        f"登录 Cookie 已过期或触发站点校验（HTTP {resp.status_code}），需重新更新 X_SUBSCRIPTION_COOKIES_JSON"
                    )
                if resp.status_code != 200:
                    raise XAuthUnavailableError(f"兑换只读报价凭证失败（HTTP {resp.status_code}）")
                try:
                    data = resp.json()
                except Exception as exc:
                    raise XAuthUnavailableError("兑换只读报价凭证返回非 JSON（可能已失效或被拦截）") from exc
                cred = data.get("credential") if isinstance(data, dict) else None
                token = cred.get("token") if isinstance(cred, dict) else None
                base = cred.get("edgeBaseUrl") if isinstance(cred, dict) else None
                if not isinstance(token, str) or not isinstance(base, str):
                    raise XAuthUnavailableError("登录 Cookie 已失效（未返回只读凭证），需更新 X_SUBSCRIPTION_COOKIES_JSON")
                parsed = urlparse(base)
                if parsed.scheme != "https" or parsed.hostname not in {"grok.com", "commerce.x.ai", "api.x.ai"}:
                    raise XAuthUnavailableError("非官方报价入口域名")
                ttl_raw = cred.get("expiresInSeconds", 60)
                ttl = max(15.0, min(240.0, float(ttl_raw) - 15.0)) if isinstance(ttl_raw, (int, float)) else 45.0
                self._token = token
                self._edge_base = base.rstrip("/")
                self._expires_at = time.monotonic() + ttl
                return self._token, self._edge_base


def extract_catalog_plans(
    payload: dict[str, Any],
    *,
    country: str,
    platform: int,
    source_url: str,
    observed_at: str,
    app_name: str | None = None,
    app_id: str | None = None,
    price_scope: str = "direct_official_catalog",
) -> dict[str, dict[str, Any]]:
    """Convert a decoded MultiGetSkuPricings payload into plan cells keyed by PLANS."""
    out: dict[str, dict[str, Any]] = {}
    for rec in payload.get("skuPricings") or []:
        if not isinstance(rec, dict) or rec.get("displayOnly") is True:
            continue
        sku_name = str(rec.get("skuName") or "").strip()
        low = sku_name.lower()
        pricing = rec.get("pricing") or {}
        details = pricing.get("details") or {}
        if str(details.get("country") or "").upper() != country:
            continue
        if details.get("billingPlatform") != platform:
            continue
        interval = details.get("interval") or {}
        iv_count = interval.get("count")
        iv_unit = interval.get("unit")
        if iv_count != 1:
            continue
        if low == "premium" and iv_unit == 3:
            plan_key = "premiumAnnual"
            period = "year"
        elif low in {"plus", "premium", "super", "ultra"} and iv_unit == 2:
            plan_key = low
            period = "month"
        else:
            continue

        money = details.get("amount") or {}
        micros = money.get("unitMicros")
        currency = str(money.get("currencyCode") or "").upper()
        if type(micros) is not int or micros <= 0 or not re.fullmatch(r"[A-Z]{3}", currency):
            continue
        amount = float(Decimal(micros) / Decimal(1_000_000))
        tax_behavior = TAX_BEHAVIOR_MAP.get(details.get("taxBehavior"))

        ext_ids = []
        ext_map = details.get("externalIdsByApp") or {}
        if isinstance(ext_map, dict):
            for vals in ext_map.values():
                if isinstance(vals, dict):
                    for items in vals.values():
                        if isinstance(items, list):
                            ext_ids.extend(str(x) for x in items if isinstance(x, str))

        platform_label = {1: "STRIPE（官网）", 3: "APPLE（Advanced Commerce）", 6: "APPLE_IAP（App Store）"}.get(platform, str(platform))
        reason = f"官方目录直出（{platform_label} · 计税：{tax_behavior or '未标明'}）"
        cell_obj: dict[str, Any] = {
            "plan": plan_key,
            "status": "ok",
            "amount": amount,
            "currency": currency,
            "period": period,
            "identityVerified": True,
            "periodVerified": True,
            "regionVerified": True,
            "sourceUrl": source_url,
            "observedAt": observed_at,
            "priceScope": price_scope,
            "tax": tax_behavior,
            "taxInclusive": tax_behavior == "inclusive",
            "reason": reason,
            "evidence": {
                "billingPlatformId": platform,
                "billingPlatform": {1: "STRIPE", 3: "APPLE", 6: "APPLE_IAP"}.get(platform),
                "skuId": rec.get("skuId"),
                "pricingId": pricing.get("id"),
                "taxBehavior": tax_behavior,
                "externalProductIds": ext_ids[:4],
                "transport": "direct_official_country_api",
            },
        }
        if app_name:
            cell_obj["appName"] = app_name
        if app_id:
            cell_obj["appId"] = app_id
        if ext_ids:
            cell_obj["sourceProductName"] = ext_ids[0]
        out[plan_key] = cell_obj
    return out


def _blank_cell(plan: str, status: str, reason: str, observed_at: str) -> dict[str, Any]:
    return {
        "plan": plan,
        "status": status,
        "amount": None,
        "currency": None,
        "period": "year" if plan == "premiumAnnual" else "month",
        "identityVerified": False,
        "periodVerified": False,
        "regionVerified": False,
        "sourceUrl": PUBLIC_PRICING_URL,
        "observedAt": observed_at,
        "reason": reason,
    }


def _query_platform(
    session: requests.Session,
    cred_provider: CommerceCredentialProvider,
    *,
    country: str,
    platform: int,
    app: str,
    timeout: float = 18.0,
    retries: int = 3,
) -> tuple[dict[str, Any], str]:
    body = build_rpc_body(country, platform)
    last_err = "request_failed"
    for attempt in range(1, retries + 1):
        token, base = cred_provider.get(force_refresh=(attempt > 1))
        endpoint = base + COMMERCE_RPC_PATH
        try:
            resp = session.post(
                endpoint,
                data=body,
                headers={
                    "Origin": "https://grok.com",
                    "Referer": "https://grok.com/dashboard/billing",
                    "Content-Type": "application/grpc-web+proto",
                    "X-Grpc-Web": "1",
                    "Authorization": "Bearer " + token,
                    "x-xai-app": app,
                },
                timeout=timeout,
            )
            if resp.status_code == 401 and attempt < retries:
                time.sleep(0.3)
                continue
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}"
                if attempt < retries:
                    time.sleep(0.5 * attempt)
                    continue
                raise RuntimeError(last_err)
            return decode_rpc_frames(resp.content), endpoint
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(0.5 * attempt)
    raise RuntimeError(last_err)


def fetch_country(
    entry: dict[str, Any],
    cred_provider: CommerceCredentialProvider,
    *,
    timeout: float = 18.0,
    emit=lambda m: None,
) -> dict[str, Any]:
    code = str(entry["code"]).upper()
    name_zh = str(entry.get("name") or code)
    name_en = str(entry.get("nameEn") or name_zh)
    flag = str(entry.get("flag") or flag_for_code(code))
    observed_at = now_iso()

    web_cells: dict[str, dict[str, Any]] = {}
    apple_cells: dict[str, dict[str, Any]] = {}
    web_status = "pending"
    apple_status = "pending"
    web_source_url = PUBLIC_PRICING_URL
    apple_source_url = PUBLIC_PRICING_URL
    web_unavailable = False
    apple_unavailable = False

    with requests.Session(impersonate="chrome", trust_env=False) as session:
        # 1. Web (STRIPE, platform=1)
        try:
            p1, ep1 = _query_platform(session, cred_provider, country=code, platform=1, app="grok", timeout=timeout)
            web_source_url = ep1
            if p1.get("error"):
                web_unavailable = True
                web_status = "unavailable"
                reason = f"官网目录提示该地区不支持（{p1['error'].get('code') or 'UNSUPPORTED'}）"
                web_cells = {k: _blank_cell(k, "unavailable", reason, observed_at) for k in PLANS}
            else:
                parsed = extract_catalog_plans(
                    p1, country=code, platform=1, source_url=ep1, observed_at=observed_at,
                    price_scope="direct_official_web_catalog",
                )
                if not parsed:
                    web_unavailable = True
                    web_status = "unavailable"
                    web_cells = {k: _blank_cell(k, "unavailable", "官方目录该地区未开放官网套餐", observed_at) for k in PLANS}
                else:
                    web_status = "ok"
                    for k in PLANS:
                        web_cells[k] = parsed.get(k) or _blank_cell(k, "unavailable", "该地区官网未提供此档位", observed_at)
        except Exception as err:
            web_status = "error"
            web_cells = {k: _blank_cell(k, "error", f"官网目录请求失败（{type(err).__name__}）", observed_at) for k in PLANS}

        # 2. Apple (platform=3 for Plus Advanced Commerce; platform=6 for exact APPLE_IAP tiers)
        p3_parsed: dict[str, dict[str, Any]] = {}
        p6_parsed: dict[str, dict[str, Any]] = {}
        p3_err = False
        p6_err = False
        try:
            p3, ep3 = _query_platform(session, cred_provider, country=code, platform=3, app="grok", timeout=timeout)
            apple_source_url = ep3
            if not p3.get("error"):
                p3_parsed = extract_catalog_plans(
                    p3, country=code, platform=3, source_url=ep3, observed_at=observed_at,
                    app_name="Grok", app_id="6670324846", price_scope="apple_advanced_commerce_quote",
                )
        except Exception:
            p3_err = True

        try:
            p6, ep6 = _query_platform(session, cred_provider, country=code, platform=6, app="cursor", timeout=timeout)
            apple_source_url = ep6
            if not p6.get("error"):
                p6_parsed = extract_catalog_plans(
                    p6, country=code, platform=6, source_url=ep6, observed_at=observed_at,
                    app_name="Cursor", app_id="6767085653", price_scope="apple_iap_catalog",
                )
        except Exception:
            p6_err = True

        if not p3_parsed and not p6_parsed:
            if p3_err and p6_err:
                apple_status = "error"
                apple_cells = {k: _blank_cell(k, "error", "Apple 官方目录请求失败", observed_at) for k in PLANS}
            else:
                apple_unavailable = True
                apple_status = "unavailable"
                apple_cells = {k: _blank_cell(k, "unavailable", "官方 Apple 目录该地区未开放订阅", observed_at) for k in PLANS}
        else:
            apple_status = "ok"
            # Plus comes from Grok Advanced Commerce (platform=3)
            apple_cells["plus"] = p3_parsed.get("plus") or _blank_cell("plus", "unavailable", "该地区 Apple 目录未提供 Plus", observed_at)
            # Premium (1M & 1Y), Super, Ultra prefer exact APPLE_IAP (platform=6), falling back to platform=3 if absent
            for k in ("premium", "premiumAnnual", "super", "ultra"):
                chosen = p6_parsed.get(k) or p3_parsed.get(k)
                if chosen:
                    cands = []
                    if k in p6_parsed:
                        cands.append({
                            "appName": "Cursor (APPLE_IAP)",
                            "sourceProductName": p6_parsed[k].get("sourceProductName") or k,
                            "amount": p6_parsed[k]["amount"],
                            "currency": p6_parsed[k]["currency"],
                        })
                    if k in p3_parsed:
                        cands.append({
                            "appName": "Grok (APPLE Advanced Commerce)",
                            "sourceProductName": f"Grok {k}",
                            "amount": p3_parsed[k]["amount"],
                            "currency": p3_parsed[k]["currency"],
                        })
                    if len(cands) > 1:
                        chosen["candidates"] = cands
                    apple_cells[k] = chosen
                else:
                    apple_cells[k] = _blank_cell(k, "unavailable", "该地区 Apple 目录未提供此档位", observed_at)

    both_unavailable = web_unavailable and apple_unavailable
    return {
        "code": code,
        "name": name_zh,
        "nameEn": name_en,
        "flag": flag,
        "inProxyCatalog": False,
        "proxy": {"status": "skipped", "reason": "官方目录直连，无需住宅代理"},
        "web": {
            "status": web_status,
            "availabilityConfirmed": web_unavailable,
            "sourceUrl": web_source_url,
            "observedAt": observed_at,
            "cells": web_cells,
        },
        "apple": {
            "status": apple_status,
            "availabilityConfirmed": apple_unavailable,
            "sourceUrl": apple_source_url,
            "observedAt": observed_at,
            "cells": apple_cells,
        },
        "excluded": both_unavailable,
    }


def collect_all(
    *,
    country_entries: list[dict[str, Any]],
    existing: dict[str, Any] | None = None,
    target_countries: set[str] | None = None,
    mode: str = "full",
    workers: int = 8,
    allow_preserve_on_auth_error: bool = False,
    emit=lambda m: None,
) -> dict[str, Any]:
    try:
        cookies, auth_source = load_cookies_from_env_or_file()
        cred_provider = CommerceCredentialProvider(cookies)
        # Validate credential up-front before spawning workers
        cred_provider.get(force_refresh=True)
    except XAuthUnavailableError as err:
        if allow_preserve_on_auth_error and isinstance(existing, dict) and existing.get("countries"):
            emit(f"The X Subscription 跳过本次刷新（{err}），已保留上次有效云端数据")
            preserved = dict(existing)
            preserved["cookieStatus"] = "expired_or_missing"
            preserved["cookieMessage"] = str(err)
            return preserved
        raise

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
        if mode == "retry" and prev and (
            prev.get("excluded")
            or (prev.get("web", {}).get("status") == "ok" and prev.get("apple", {}).get("status") == "ok")
        ):
            continue
        targets.append(entry)

    emit(f"The X Subscription 官方目录直连采集开始：共 {len(targets)} / {len(catalog)} 个地区（来源：{auth_source}，零住宅代理，不依赖 Apple Top 10）")
    fetched: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, min(8, workers))) as pool:
        for row in pool.map(lambda e: fetch_country(e, cred_provider, emit=emit), targets):
            fetched[row["code"]] = row

    rows = []
    for code in sorted(catalog):
        if code in fetched:
            rows.append(fetched[code])
        elif code in existing_by_code:
            rows.append(existing_by_code[code])

    web_ok = sum(1 for r in rows if not r.get("excluded") and r.get("web", {}).get("status") == "ok")
    apple_ok = sum(1 for r in rows if not r.get("excluded") and r.get("apple", {}).get("status") == "ok")
    excl_cnt = sum(1 for r in rows if r.get("excluded"))
    emit(f"The X Subscription 采集完成：官网有效 {web_ok} 区，Apple 有效 {apple_ok} 区，双渠道不支持 {excl_cnt} 区")

    stamp = now_iso()
    return {
        "product": "x_subscription",
        "title": "The X Subscription",
        "plans": list(PLANS),
        "applePlans": list(APPLE_PLANS),
        "webUpdatedAt": stamp,
        "appleUpdatedAt": stamp,
        "updatedAt": stamp,
        "cookieStatus": "ok",
        "cookieMessage": "",
        "countries": rows,
    }
