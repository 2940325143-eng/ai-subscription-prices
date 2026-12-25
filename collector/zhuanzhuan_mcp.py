"""Zhuanzhuan Open Platform MCP collector (`search` + `product_detail`).

Monitors live Zhuanzhuan listings via official Streamable HTTP MCP gateway
(`https://mcp.zhuanzhuan.com/zai/zai-transfer`) across three device categories:
  - Mac mini (`mac_mini`)
  - Google Pixel phones (`pixel`)
  - Microsoft Surface PCs & tablets (`surface`)

Network & credential safety:
  - Reads `ZHUANZHUAN_MCP_TOKEN` from environment or optional gitignored `.env.local`.
  - Strictly zero-proxy direct connection with automatic exponential-backoff retries
    on transient network, HTTP, or `-32029` rate-limit errors (never consumes
    residential proxy bandwidth).
  - Never logs or persists tokens/credentials; preserves previous valid snapshot
    gracefully when token is missing or expired (`HTTP 401` / `-31999`).
"""
from __future__ import annotations

import copy
import json
import math
import os
from pathlib import Path
import re
import threading
import time
from typing import Any

from curl_cffi import requests

from collector.common import ROOT, now_iso

MCP_ENDPOINT = "https://mcp.zhuanzhuan.com/zai/zai-transfer"
ENV_LOCAL_PATH = ROOT / ".env.local"

SEARCH_PLAN: tuple[dict[str, Any], ...] = (
    # Mac mini (split by chip so Apple Silicon M4/M4 Pro aren't crowded out by 100-item cap on 2018 Intel)
    {"category": "mac_mini", "keyword": "Mac mini M4", "intent": "查询转转在售的苹果 Mac mini M4 主机", "maxPages": 6, "priceOrder": 2},
    {"category": "mac_mini", "keyword": "Mac mini M4 Pro", "intent": "查询转转在售的苹果 Mac mini M4 Pro 主机", "maxPages": 3, "priceOrder": 2},
    {"category": "mac_mini", "keyword": "Mac mini M2 Pro", "intent": "查询转转在售的苹果 Mac mini M2 Pro 主机", "maxPages": 3, "priceOrder": 2},
    {"category": "mac_mini", "keyword": "Mac mini M2", "intent": "查询转转在售的苹果 Mac mini M2 主机", "maxPages": 4, "priceOrder": 2},
    {"category": "mac_mini", "keyword": "Mac mini M1", "intent": "查询转转在售的苹果 Mac mini M1 主机", "maxPages": 3, "priceOrder": 2},
    {"category": "mac_mini", "keyword": "Mac mini", "intent": "查询转转在售的苹果 Mac mini 主机", "maxPages": 3, "priceOrder": 2},
    # Google Pixel phones (`Pixel` returns the full Pixel phone catalog cleanly)
    {"category": "pixel", "keyword": "Pixel", "intent": "查询转转在售的谷歌 Pixel 手机", "maxPages": 5, "priceOrder": 2},
    # Microsoft Surface computers (`微软 Surface` covers Pro/Laptop/Go/Laptop Go/Studio completely)
    {"category": "surface", "keyword": "微软 Surface", "intent": "查询转转在售的微软 Surface 笔记本和平板电脑", "maxPages": 10, "priceOrder": 2},
)

CATEGORY_META: dict[str, dict[str, str]] = {
    "mac_mini": {"label": "Mac mini", "icon": "💻"},
    "pixel": {"label": "Pixel 手机", "icon": "📱"},
    "surface": {"label": "微软 Surface", "icon": "🖥️"},
}

ACCESSORY_RE = re.compile(
    r"键盘|手写笔|触控笔|电容笔|鼠标|电源|充电器|充电头|数据线|适配器|拓展坞|扩展坞|保护套|保护壳|手机壳|内胆包|贴膜|钢化膜|转接头|支架|底座|收纳包|屏幕总成|手表|耳机|\bwatch\b|\bbuds\b|\btablet\b|平板电脑套",
    re.I,
)
PROMO_RE = re.compile(r"满\s*(\d+(?:\.\d+)?)\s*减\s*(\d+(?:\.\d+)?)")


class ZhuanzhuanAuthError(RuntimeError):
    """Raised when ZHUANZHUAN_MCP_TOKEN is missing, invalid, or expired."""


class ZhuanzhuanNetworkError(RuntimeError):
    """Raised when MCP endpoint is unreachable or geo-blocked."""


class ZhuanzhuanRateLimitError(ZhuanzhuanNetworkError):
    """Raised when Zhuanzhuan MCP returns -32029 rate-limit."""


def load_mcp_token(environ: dict[str, str] | None = None, env_file: Path | None = None) -> str:
    env = os.environ if environ is None else environ
    token = str(env.get("ZHUANZHUAN_MCP_TOKEN") or "").strip()
    if token:
        return token
    target = env_file or ENV_LOCAL_PATH
    try:
        if target.exists():
            for raw_line in target.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == "ZHUANZHUAN_MCP_TOKEN":
                    cleaned = v.strip().strip('"').strip("'")
                    if cleaned:
                        return cleaned
    except OSError:
        pass
    return ""


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\xa0", " ")).strip()


def _parse_price(raw: Any) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        val = float(raw)
        return val if (math.isfinite(val) and val > 0) else None
    m = re.search(r"([0-9][0-9,]*(?:\.[0-9]+)?)", str(raw))
    if not m:
        return None
    try:
        val = float(m.group(1).replace(",", ""))
        return val if (math.isfinite(val) and val > 0) else None
    except ValueError:
        return None


def _format_size(raw: Any) -> str:
    s = _clean_text(raw)
    if not s:
        return ""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(TB|T|GB|G)\b", s, re.I)
    if not m:
        return ""
    num = m.group(1)
    unit = "TB" if m.group(2).upper().startswith("T") else "GB"
    return f"{num} {unit}"


def _normalize_condition_group(cheng_se: str) -> str:
    s = _clean_text(cheng_se).upper()
    if not s:
        return ""
    if s.startswith("99"):
        return "99新"
    if s.startswith("95"):
        return "95新"
    if s.startswith("9"):
        return "9成新"
    if s.startswith("8"):
        return "8成新"
    if s.startswith("7"):
        return "7成新"
    return s


def is_matching_device(category: str, title: str) -> bool:
    """Ensure item belongs to target device category and reject accessories/peripherals."""
    t = _clean_text(title)
    if not t:
        return False
    if ACCESSORY_RE.search(t):
        return False
    tl = t.lower()
    if category == "mac_mini":
        return bool(re.search(r"\bmac\s*mini\b", tl))
    if category == "pixel":
        if "平板" in t or "fold" in tl and "pixel" not in tl:
            return False
        return "pixel" in tl
    if category == "surface":
        return "surface" in tl
    return False


def parse_product_detail_text(raw_text: str) -> dict[str, Any]:
    """Parse Zhuanzhuan MCP `product_detail` structured key=value text response."""
    result: dict[str, Any] = {
        "title": "",
        "chengSe": "",
        "price": None,
        "jumpUrl": "",
        "image": "",
        "sellingPoint": "",
        "promotion": "",
        "disclaimer": "",
        "specs": {},
        "benefits": [],
        "inspections": [],
    }
    if not raw_text:
        return result

    current_insp: dict[str, Any] | None = None
    pending_defect_name: str | None = None

    for raw_line in str(raw_text).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # Strip escaped markdown pipe prefix `\| ` used inside inspection blocks
        if line.startswith("\\|"):
            line = line[2:].strip()
        elif line.startswith("|"):
            # Explanatory tooltip line under `spec=...` — skip verbose glossary text
            continue

        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if val.lower() == "null":
            val = ""

        if key == "title" and val:
            result["title"] = _clean_text(val)
        elif key == "chengSe" and val:
            result["chengSe"] = _clean_text(val)
        elif key == "price" and val:
            result["price"] = _parse_price(val)
        elif key == "jumpUrl" and val:
            result["jumpUrl"] = val
        elif key == "img" and val:
            result["image"] = val
        elif key == "sellingPoint" and val:
            result["sellingPoint"] = _clean_text(val)
        elif key == "promotion" and val:
            result["promotion"] = _clean_text(val)
        elif key == "disclaimer" and val:
            result["disclaimer"] = _clean_text(val)
        elif key == "spec" and "|" in val:
            sk, sv = val.split("|", 1)
            sk_clean = _clean_text(sk)
            sv_clean = _clean_text(sv)
            if sk_clean and sv_clean and sv_clean not in {"无", "未公布"}:
                result["specs"].setdefault(sk_clean, sv_clean)
        elif key == "benefit" and val:
            b = _clean_text(val)
            if b and b not in result["benefits"]:
                result["benefits"].append(b)
        elif key == "inspection" and val:
            current_insp = {"name": _clean_text(val), "passedCount": 0, "defectCount": 0, "defects": []}
            result["inspections"].append(current_insp)
            pending_defect_name = None
        elif key == "passedCount" and current_insp is not None:
            try:
                current_insp["passedCount"] = int(val)
            except ValueError:
                pass
        elif key == "defectCount" and current_insp is not None:
            try:
                current_insp["defectCount"] = int(val)
            except ValueError:
                pass
        elif key == "defectName" and current_insp is not None:
            pending_defect_name = _clean_text(val)
        elif key == "defectContent" and current_insp is not None:
            content = _clean_text(val)
            if pending_defect_name or content:
                label = f"{pending_defect_name}：{content}" if (pending_defect_name and content) else (pending_defect_name or content)
                if label not in current_insp["defects"]:
                    current_insp["defects"].append(label)
            pending_defect_name = None

    return result


def compute_promo_price(price: float, promotion: str) -> float | None:
    if not promotion or not price or price <= 0:
        return None
    m = PROMO_RE.search(promotion)
    if not m:
        return None
    try:
        threshold = float(m.group(1))
        discount = float(m.group(2))
    except ValueError:
        return None
    if discount > 0 and price >= threshold and price - discount > 0:
        return round(price - discount, 2)
    return None


def effective_price_cny(item: dict[str, Any]) -> float:
    """Return post-coupon price if a lower valid promoPrice exists, else listed amount."""
    amt = float(item.get("amount") or 0)
    promo = item.get("promoPrice")
    if isinstance(promo, (int, float)) and math.isfinite(promo) and 0 < float(promo) < amt:
        return float(promo)
    return amt


def _extract_model_and_specs(category: str, title: str, specs: dict[str, str]) -> dict[str, str]:
    t = _clean_text(title)
    # Strip leading condition code like "95A " or "9C "
    clean_title = re.sub(r"^(?:99|95|9|8|7)[A-Z]\s+", "", t)

    cpu_raw = specs.get("CPU型号") or ""
    mem_raw = specs.get("运行内存") or ""
    stor_raw = specs.get("硬盘容量") or specs.get("存储容量") or ""
    color = specs.get("颜色") or ""
    battery = specs.get("电池健康值") or ""
    channel = specs.get("购买渠道") or ""
    screen = specs.get("屏幕尺寸") or ""

    chip = ""
    model_label = ""

    if category == "mac_mini":
        m = re.search(r"\b(M\d+(?:\s+(?:Pro|Max|Ultra))?)\b", f"{cpu_raw} {clean_title}", re.I)
        if m:
            parts = m.group(1).split()
            chip = " ".join(p.upper() if p.lower().startswith("m") and p[1:].isdigit() else p.title() for p in parts)
        elif re.search(r"Intel\s+Core\s+i[3579]", f"{cpu_raw} {clean_title}", re.I):
            im = re.search(r"Intel\s+Core\s+(i[3579])", f"{cpu_raw} {clean_title}", re.I)
            chip = f"Intel {im.group(1)}" if im else "Intel"
        elif cpu_raw:
            chip = cpu_raw
        year_m = re.search(r"\b(201\d|202\d)\b", clean_title)
        model_label = f"Mac mini {chip}".strip() if chip else (f"Mac mini ({year_m.group(1)})" if year_m else "Mac mini")
    elif category == "pixel":
        m = re.search(r"(Pixel\s+\d+a?(?:\s+(?:Pro\s+XL|Pro\s+Fold|Pro|XL|Fold))?)", clean_title, re.I)
        if m:
            raw_m = _clean_text(m.group(1))
            raw_m = re.sub(r"(\d+)A\b", r"\1a", raw_m)
            raw_m = re.sub(r"\bxl\b", "XL", raw_m, flags=re.I)
            raw_m = re.sub(r"\bpro\b", "Pro", raw_m, flags=re.I)
            raw_m = re.sub(r"\bfold\b", "Fold", raw_m, flags=re.I)
            model_label = raw_m
        else:
            model_label = "Google Pixel"
        chip = re.sub(r"^谷歌\s*", "", cpu_raw).strip() if cpu_raw else ""
        # Fallback RAM/Storage from "12G+128G"
        pair_m = re.search(r"(\d+)\s*G\s*\+\s*(\d+\s*[GT]B?)", clean_title, re.I)
        if pair_m:
            if not mem_raw:
                mem_raw = f"{pair_m.group(1)}GB"
            if not stor_raw:
                stor_raw = pair_m.group(2)
    else:
        # Surface
        m = re.search(
            r"(Surface\s+(?:Laptop\s+Studio(?:\s+\d+)?|Laptop\s+Go(?:\s+\d+)?|Laptop(?:\s+\d+)?(?:\s+(?:13\.8|13\.5|13|15))?|Pro\s*(?:（\d+代）|\(\d+代\)|\d+\+?|X)?(?:\s*(?:12|13)(?:\.\d)?(?:英寸)?)?|Go(?:\s+\d+)?|Book(?:\s+\d+)?|Studio(?:\s+\d+)?))",
            clean_title,
            re.I,
        )
        model_label = _clean_text(m.group(1)) if m else "Microsoft Surface"
        chip = cpu_raw
        if not chip:
            cm = re.search(r"(骁龙\s*X\s*(?:Elite|Plus)[^\s]*|Core\s+Ultra\s+\d+|i[3579]-\d+[A-Za-z0-9]*|奔腾[^\s]*)", clean_title, re.I)
            if cm:
                chip = _clean_text(cm.group(1))

    memory = _format_size(mem_raw)
    if not memory:
        mm = re.search(r"(\d+\s*GB?)\s*(?:内存|RAM|\+)", clean_title, re.I)
        if mm:
            memory = _format_size(mm.group(1))
        elif category == "surface":
            mm2 = re.search(r"\b(4|8|16|32|64)\s*GB\b", clean_title, re.I)
            if mm2:
                memory = f"{mm2.group(1)} GB"

    storage = _format_size(stor_raw)
    if not storage:
        sm = re.search(r"(\d+(?:\.\d+)?\s*(?:TB|T|GB|G))\s*(?:SSD|UFS|eMMC)?", re.sub(r"\d+\s*GB?\s*(?:内存|RAM)", "", clean_title, flags=re.I), re.I)
        if sm:
            cand = _format_size(sm.group(1))
            if cand and cand != memory:
                storage = cand

    return {
        "modelLabel": model_label,
        "chip": chip,
        "memory": memory,
        "storage": storage,
        "color": color,
        "battery": battery,
        "channel": channel,
        "screen": screen,
    }


def build_item_record(
    category: str,
    search_item: dict[str, Any],
    detail: dict[str, Any] | None = None,
    *,
    observed_at: str | None = None,
) -> dict[str, Any] | None:
    """Merge a `search` item with optional `product_detail` enrichment into a clean record."""
    info_id = _clean_text(search_item.get("infoId"))
    if not info_id:
        return None
    det = detail or {}
    raw_title = det.get("title") or _clean_text(search_item.get("title"))
    if not is_matching_device(category, raw_title):
        return None
    amount = det.get("price") or _parse_price(search_item.get("price"))
    if amount is None:
        return None

    cheng_se = det.get("chengSe") or _clean_text(search_item.get("chengSe"))
    cond_group = _normalize_condition_group(cheng_se)
    specs = det.get("specs") if isinstance(det.get("specs"), dict) else {}
    extracted = _extract_model_and_specs(category, raw_title, specs)
    promotion = det.get("promotion") or ""
    promo_price = compute_promo_price(amount, promotion)
    jump_url = det.get("jumpUrl") or _clean_text(search_item.get("jumpUrl"))
    inspections = det.get("inspections") if isinstance(det.get("inspections"), list) else []
    total_passed = sum(int(x.get("passedCount") or 0) for x in inspections)
    total_defects = sum(int(x.get("defectCount") or 0) for x in inspections)
    defect_notes = [d for x in inspections for d in (x.get("defects") or [])]

    return {
        "id": f"ZZ:{info_id}",
        "infoId": info_id,
        "category": category,
        "categoryLabel": CATEGORY_META[category]["label"],
        "businessType": _clean_text(search_item.get("businessType") or "CONSUMER_ELECTRONICS"),
        "title": raw_title,
        "modelLabel": extracted["modelLabel"],
        "chip": extracted["chip"],
        "memory": extracted["memory"],
        "storage": extracted["storage"],
        "color": extracted["color"],
        "battery": extracted["battery"],
        "channel": extracted["channel"],
        "screen": extracted["screen"],
        "condition": cheng_se,
        "conditionGroup": cond_group,
        "amount": amount,
        "currency": "CNY",
        "promotion": promotion,
        "promoPrice": promo_price,
        "sellingPoint": det.get("sellingPoint") or "",
        "serviceLabels": [
            _clean_text(x) for x in (search_item.get("serviceLabelsInfo") or []) if _clean_text(x)
        ][:3],
        "benefits": det.get("benefits") or [],
        "specs": specs,
        "inspections": inspections,
        "inspectionSummary": {
            "passedCount": total_passed,
            "defectCount": total_defects,
            "defectNotes": defect_notes[:6],
        },
        "disclaimer": det.get("disclaimer") or "",
        "image": det.get("image") or _clean_text(search_item.get("infoImage")),
        "productUrl": jump_url,
        "detailLoaded": bool(det.get("title") or specs or inspections),
        "observedAt": observed_at or now_iso(),
    }


class _McpClient:
    """Thread-safe direct Streamable HTTP JSON-RPC client with automatic retry/backoff (zero proxy)."""

    def __init__(self, token: str):
        self._token = token
        self._tls = threading.local()
        self._sessions: list[requests.Session] = []
        self._lock = threading.Lock()
        self._req_id = 0

    def _next_id(self) -> int:
        with self._lock:
            self._req_id += 1
            return self._req_id

    def _session(self, *, reset: bool = False) -> requests.Session:
        sess = getattr(self._tls, "session", None)
        if reset and sess is not None:
            try:
                sess.close()
            except Exception:
                pass
            sess = None
            self._tls.session = None
        if sess is None:
            sess = requests.Session(impersonate="chrome", trust_env=False)
            self._tls.session = sess
            with self._lock:
                self._sessions.append(sess)
        return sess

    def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        timeout: int = 25,
        max_attempts: int = 4,
    ) -> str:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self._token}",
        }
        last_err: Exception | None = None
        network_backoffs = (1.5, 3.5, 7.0)
        rate_limit_backoffs = (8.0, 20.0, 45.0)
        for attempt in range(1, max(1, int(max_attempts)) + 1):
            payload = {
                "jsonrpc": "2.0",
                "id": self._next_id(),
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            }
            try:
                resp = self._session(reset=(attempt > 1)).post(
                    MCP_ENDPOINT,
                    headers=headers,
                    json=payload,
                    timeout=timeout,
                )
            except Exception as err:
                last_err = ZhuanzhuanNetworkError(type(err).__name__)
                if attempt < max_attempts:
                    time.sleep(network_backoffs[min(attempt - 1, len(network_backoffs) - 1)])
                continue
            if resp.status_code == 401:
                raise ZhuanzhuanAuthError("HTTP 401 token invalid or expired")
            if resp.status_code in {403, 429, 451, 500, 502, 503, 504}:
                last_err = ZhuanzhuanNetworkError(f"HTTP {resp.status_code}")
                if attempt < max_attempts:
                    time.sleep(network_backoffs[min(attempt - 1, len(network_backoffs) - 1)])
                continue
            if resp.status_code != 200:
                raise ZhuanzhuanNetworkError(f"HTTP {resp.status_code}")
            try:
                body = resp.json()
            except ValueError as err:
                last_err = ZhuanzhuanNetworkError("invalid_json")
                if attempt < max_attempts:
                    time.sleep(network_backoffs[min(attempt - 1, len(network_backoffs) - 1)])
                    continue
                raise last_err from err
            if isinstance(body.get("error"), dict):
                code = body["error"].get("code")
                if code == -31999:
                    raise ZhuanzhuanAuthError("MCP -31999 token invalid or expired")
                if code == -32029:
                    last_err = ZhuanzhuanRateLimitError("MCP -32029 rate_limited")
                    if attempt < max_attempts:
                        retry_after = None
                        err_data = body["error"].get("data")
                        if isinstance(err_data, dict):
                            try:
                                retry_after = float(err_data.get("retry_after"))
                            except (TypeError, ValueError):
                                retry_after = None
                        delay = retry_after if (retry_after and retry_after > 0) else rate_limit_backoffs[min(attempt - 1, len(rate_limit_backoffs) - 1)]
                        time.sleep(min(delay, 60.0))
                        continue
                    raise last_err
                raise ZhuanzhuanNetworkError(f"MCP error {code}")
            result = body.get("result") or {}
            if result.get("isError"):
                last_err = ZhuanzhuanNetworkError("MCP tool returned isError")
                if attempt < max_attempts:
                    time.sleep(network_backoffs[min(attempt - 1, len(network_backoffs) - 1)])
                    continue
                raise last_err
            content = result.get("content") or []
            if content and isinstance(content[0], dict):
                return str(content[0].get("text") or "")
            return ""
        raise last_err or ZhuanzhuanNetworkError("request_failed")

    def close(self) -> None:
        for sess in self._sessions:
            try:
                sess.close()
            except Exception:
                pass
        self._sessions.clear()


def _create_working_client(token: str, *, emit=lambda m: None) -> tuple[_McpClient, str]:
    """Connect directly to Zhuanzhuan MCP with automatic retries (zero residential proxy)."""
    last_err: Exception | None = None
    for round_no in range(1, 4):
        direct = _McpClient(token)
        try:
            raw = direct.call_tool(
                "search",
                {"keyword": "Mac mini", "priceOrder": 2, "userIntent": "连通性检测"},
                timeout=20,
                max_attempts=3,
            )
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
                return direct, "direct"
            last_err = ZhuanzhuanNetworkError("unexpected_probe_response")
        except (ZhuanzhuanAuthError, ZhuanzhuanRateLimitError):
            direct.close()
            raise
        except Exception as err:
            last_err = err
            emit(f"转转 MCP 直连第 {round_no}/3 轮失败（{type(err).__name__}: {err}），等待自动重试（零住宅代理）")
        direct.close()
        if round_no < 3:
            time.sleep(3.0 * round_no)

    raise ZhuanzhuanNetworkError(f"direct_retry_exhausted:{last_err}")


def _preserve_existing(
    existing: dict[str, Any] | None,
    *,
    token_status: str,
    reason: str,
    observed: str,
) -> dict[str, Any]:
    prev = copy.deepcopy(existing) if isinstance(existing, dict) else {}
    items = prev.get("items") if isinstance(prev.get("items"), list) else []
    by_cat = {c: sum(1 for it in items if it.get("category") == c) for c in CATEGORY_META}
    return {
        "product": "zhuanzhuan_mcp",
        "title": "转转在售",
        "webOnly": True,
        "webUpdatedAt": prev.get("webUpdatedAt") or observed,
        "updatedAt": observed,
        "lastCheckedAt": observed,
        "applePlans": [],
        "tokenStatus": token_status,
        "transportMode": prev.get("transportMode") or "preserved",
        "statusReason": reason,
        "items": items,
        "summary": {
            "totalItems": len(items),
            "macMiniCount": by_cat["mac_mini"],
            "pixelCount": by_cat["pixel"],
            "surfaceCount": by_cat["surface"],
            "detailLoadedCount": sum(1 for it in items if it.get("detailLoaded")),
            "errorCount": 1,
        },
    }


def _round_robin_entries(raw_by_id: dict[str, tuple[str, dict[str, Any]]]) -> list[tuple[str, tuple[str, dict[str, Any]]]]:
    """Order candidates lowest-price-first within each category, interleaved across categories."""
    buckets: dict[str, list[tuple[str, tuple[str, dict[str, Any]]]]] = {"pixel": [], "surface": [], "mac_mini": []}
    for iid, pair in raw_by_id.items():
        cat = pair[0]
        buckets.setdefault(cat, []).append((iid, pair))
    for cat in buckets:
        buckets[cat].sort(key=lambda e: (_parse_price(e[1][1].get("price")) or float("inf"), e[0]))
    ordered: list[tuple[str, tuple[str, dict[str, Any]]]] = []
    idx = 0
    while True:
        added = False
        for cat in ("pixel", "surface", "mac_mini"):
            b = buckets.get(cat) or []
            if idx < len(b):
                ordered.append(b[idx])
                added = True
        if not added:
            break
        idx += 1
    return ordered


def _cached_detail_from_item(prev_item: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(prev_item, dict) or not prev_item.get("detailLoaded"):
        return None
    return {
        "title": prev_item.get("title") or "",
        "chengSe": prev_item.get("condition") or "",
        "price": prev_item.get("amount"),
        "jumpUrl": prev_item.get("productUrl") or "",
        "image": prev_item.get("image") or "",
        "sellingPoint": prev_item.get("sellingPoint") or "",
        "promotion": prev_item.get("promotion") or "",
        "disclaimer": prev_item.get("disclaimer") or "",
        "specs": copy.deepcopy(prev_item.get("specs") or {}),
        "benefits": list(prev_item.get("benefits") or []),
        "inspections": copy.deepcopy(prev_item.get("inspections") or []),
    }


def collect_all(
    *,
    existing: dict[str, Any] | None = None,
    workers: int = 2,
    enrich_details: bool = True,
    max_new_details: int | None = None,
    allow_preserve_on_auth_error: bool = True,
    emit=lambda m: None,
) -> dict[str, Any]:
    """Collect live Zhuanzhuan listings for Mac mini, Pixel, and Surface via MCP."""
    observed = now_iso()
    token = load_mcp_token()
    if not token:
        msg = "未配置 ZHUANZHUAN_MCP_TOKEN，暂保留上次转转在售快照"
        emit(msg)
        if allow_preserve_on_auth_error:
            return _preserve_existing(existing, token_status="expired_or_missing", reason=msg, observed=observed)
        raise ZhuanzhuanAuthError(msg)

    emit("转转 MCP 巡检开始：调用 search + product_detail 采集 Mac mini、Pixel 手机、微软 Surface")
    try:
        client, transport_mode = _create_working_client(token, emit=emit)
    except ZhuanzhuanAuthError:
        msg = "ZHUANZHUAN_MCP_TOKEN 已过期或无效（HTTP 401），暂保留上次快照"
        emit(msg)
        if allow_preserve_on_auth_error:
            return _preserve_existing(existing, token_status="expired_or_missing", reason=msg, observed=observed)
        raise
    except ZhuanzhuanRateLimitError:
        msg = "转转 MCP 触发限流（-32029），暂保留上次快照"
        emit(msg)
        return _preserve_existing(existing, token_status="rate_limited", reason=msg, observed=observed)
    except Exception as err:
        msg = f"转转 MCP 暂不可达（{err}），暂保留上次快照"
        emit(msg)
        return _preserve_existing(existing, token_status="network_error", reason=msg, observed=observed)

    prev_by_id = {
        str(it.get("infoId")): it
        for it in ((existing or {}).get("items") or [])
        if isinstance(it, dict) and it.get("infoId")
    }
    raw_by_id: dict[str, tuple[str, dict[str, Any]]] = {}
    search_errors = 0
    rate_limited = False
    try:
        for plan in SEARCH_PLAN:
            if rate_limited:
                break
            cat = plan["category"]
            kw = plan["keyword"]
            next_token = None
            fetched_for_kw = 0
            for page_no in range(1, int(plan["maxPages"]) + 1):
                args: dict[str, Any] = {
                    "keyword": kw,
                    "priceOrder": int(plan["priceOrder"]),
                    "userIntent": plan["intent"],
                }
                if next_token:
                    args["pageToken"] = next_token
                try:
                    time.sleep(0.35)
                    raw_text = client.call_tool("search", args, timeout=25)
                    inner = json.loads(raw_text)
                except ZhuanzhuanAuthError:
                    raise
                except ZhuanzhuanRateLimitError:
                    rate_limited = True
                    search_errors += 1
                    emit("转转 MCP search 触发限流（-32029），提前结束分页以保护配额")
                    break
                except Exception:
                    search_errors += 1
                    break
                items = inner.get("items") or []
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    iid = _clean_text(it.get("infoId"))
                    title = _clean_text(it.get("title"))
                    if not iid or not is_matching_device(cat, title):
                        continue
                    if iid not in raw_by_id:
                        raw_by_id[iid] = (cat, it)
                        fetched_for_kw += 1
                next_token = inner.get("nextPageToken")
                if not inner.get("hasNext") or not next_token or not items:
                    break
            emit(f"转转 search「{kw}」({cat})：新增有效在售 {fetched_for_kw} 台（累计去重 {len(raw_by_id)}）")

        if not raw_by_id:
            msg = "转转 MCP search 返回为空，暂保留上次快照"
            emit(msg)
            return _preserve_existing(existing, token_status="empty_result", reason=msg, observed=observed)

        details_map: dict[str, dict[str, Any]] = {}
        detail_errors = 0
        # Reuse cached product_detail for unchanged existing infoIds to conserve MCP quota
        need_detail: list[tuple[str, tuple[str, dict[str, Any]]]] = []
        for entry in _round_robin_entries(raw_by_id):
            iid, (_cat, sit) = entry
            prev_it = prev_by_id.get(iid)
            cached = _cached_detail_from_item(prev_it) if prev_it else None
            if cached and cached.get("price") == _parse_price(sit.get("price")):
                # Keep refreshed jumpUrl from latest search if present
                if sit.get("jumpUrl"):
                    cached["jumpUrl"] = _clean_text(sit["jumpUrl"])
                details_map[iid] = cached
            else:
                need_detail.append(entry)

        if enrich_details and need_detail and not rate_limited:
            batch = need_detail if max_new_details is None else need_detail[: max(0, int(max_new_details))]
            emit(
                f"转转 product_detail：复用缓存 {len(details_map)} 台，"
                f"本次三品类低价轮询全量补全 {len(batch)}/{len(need_detail)} 台验机详情"
            )
            for iid, (_cat, sit) in batch:
                args = {
                    "infoId": iid,
                    "businessType": _clean_text(sit.get("businessType") or "CONSUMER_ELECTRONICS"),
                    "metric": _clean_text(sit.get("metric") or ""),
                }
                try:
                    time.sleep(0.75)
                    txt = client.call_tool("product_detail", args, timeout=22, max_attempts=4)
                    details_map[iid] = parse_product_detail_text(txt)
                except ZhuanzhuanAuthError:
                    raise
                except ZhuanzhuanRateLimitError:
                    detail_errors += 1
                    emit("转转 product_detail 重试后仍触发限流（-32029），保留已补全结果并停止继续拉取详情")
                    break
                except Exception:
                    detail_errors += 1
                    continue
    except ZhuanzhuanAuthError:
        msg = "转转 MCP 采集过程中 Token 失效，暂保留上次快照"
        emit(msg)
        if allow_preserve_on_auth_error:
            return _preserve_existing(existing, token_status="expired_or_missing", reason=msg, observed=observed)
        raise
    finally:
        client.close()

    records: list[dict[str, Any]] = []
    for iid, (cat, sit) in raw_by_id.items():
        rec = build_item_record(cat, sit, details_map.get(iid), observed_at=observed)
        if rec is not None:
            records.append(rec)

    records.sort(key=lambda r: (effective_price_cny(r), float(r["amount"]), r["category"], r["infoId"]))
    by_cat = {c: sum(1 for it in records if it["category"] == c) for c in CATEGORY_META}
    detail_loaded = sum(1 for it in records if it["detailLoaded"])
    emit(
        f"转转 MCP 完成（通道：{transport_mode}）：共 {len(records)} 台在售"
        f"（Mac mini {by_cat['mac_mini']} / Pixel {by_cat['pixel']} / Surface {by_cat['surface']}，"
        f"详情补全 {detail_loaded}/{len(records)}）"
    )

    return {
        "product": "zhuanzhuan_mcp",
        "title": "转转在售",
        "webOnly": True,
        "webUpdatedAt": observed,
        "updatedAt": observed,
        "applePlans": [],
        "tokenStatus": "ok",
        "transportMode": transport_mode,
        "items": records,
        "summary": {
            "totalItems": len(records),
            "macMiniCount": by_cat["mac_mini"],
            "pixelCount": by_cat["pixel"],
            "surfaceCount": by_cat["surface"],
            "detailLoadedCount": detail_loaded,
            "errorCount": search_errors + detail_errors,
        },
    }
