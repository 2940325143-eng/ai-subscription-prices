"""Cloud & GitHub Actions CLI entrypoint for daily Apple patrols and web refreshes."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
import sys
import threading

from collector import (
    apple_gift_cards,
    apple_refurbished,
    apple_services_web,
    chatgpt_apple,
    chatgpt_web,
    claude_apple,
    disney_web,
    google_apple,
    google_web,
    hbo_max_web,
    netflix_web,
    pixel_refurbished,
    surface_refurbished,
    x_subscription_direct,
    zhuanzhuan_mcp,
)
from collector.common import (
    DATA_DIR,
    fetch_bank_of_italy_fx,
    now_iso,
    proxy_config_from_env,
    read_json,
    redact_secrets,
)
from collector.google_apps import AppleRateLimiter, discover_google_apps
from collector.history_ledger import load_ledger, save_ledger
from collector.publisher import (
    LEDGER_PATH,
    OVERRIDES_PATH,
    PUBLISHED_PATH,
    build_published_snapshot,
    load_overrides,
    save_published,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect ChatGPT, Google AI Ultra, Claude, Disney+, Netflix, HBO Max, X Subscription & Apple services global prices."
    )
    parser.add_argument(
        "--product",
        choices=(
            "all",
            "chatgpt",
            "google_ultra",
            "claude",
            "disney_plus",
            "netflix",
            "hbo_max",
            "x_subscription",
            "icloud_plus",
            "apple_music",
            "apple_one",
            "apple_services",
            "apple_gift_cards",
            "apple_refurbished",
            "surface_refurbished",
            "pixel_refurbished",
            "zhuanzhuan_mcp",
        ),
        default="all",
    )
    parser.add_argument("--scope", choices=("apple", "web", "all"), default="apple")
    parser.add_argument("--mode", choices=("full", "retry"), default="full")
    parser.add_argument("--countries", default="", help="Comma-separated ISO alpha-2 country codes")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--skip-fx", action="store_true")
    parser.add_argument("--discover-apps", action="store_true", help="Force re-discovery of Google LLC apps")
    return parser.parse_args(argv)


def _needs_retry(channel_obj: dict, plans: tuple[str, ...]) -> bool:
    if not isinstance(channel_obj, dict):
        return True
    if channel_obj.get("status") in {"unavailable"} and channel_obj.get("availabilityConfirmed"):
        return False
    cells = channel_obj.get("cells") or {}
    return any((cells.get(p) or {}).get("status") not in {"ok", "unavailable"} for p in plans)


def run_collection(args: argparse.Namespace) -> int:
    existing = read_json(PUBLISHED_PATH)
    if not isinstance(existing, dict) or not isinstance(existing.get("products"), dict):
        raise SystemExit("Missing public/data/published.json. Run python3 -m collector.migrate_existing first.")

    secrets_tuple: tuple[str, ...] = ()
    proxy_cfg = proxy_config_from_env()
    needs_proxy = args.scope in {"web", "all"} and args.product in {"all", "chatgpt", "google_ultra"}
    if needs_proxy and not proxy_cfg:
        raise SystemExit("Missing IPROYAL_PROXY_USER / IPROYAL_PROXY_PASS / IPROYAL_PROXY_ENDPOINT for web refresh.")
    if proxy_cfg:
        secrets_tuple = (proxy_cfg["proxyUser"], proxy_cfg["proxyPass"], proxy_cfg["proxyEndpoint"])
    zz_token = zhuanzhuan_mcp.load_mcp_token()
    if zz_token:
        secrets_tuple = secrets_tuple + (zz_token,)

    log_lock = threading.Lock()

    def emit(message: str) -> None:
        with log_lock:
            print(redact_secrets(message, secrets_tuple), flush=True)

    target_filter = {
        c.strip().upper()
        for c in str(args.countries or "").split(",")
        if c.strip()
    }

    products_out = {
        "chatgpt": copy.deepcopy(existing["products"]["chatgpt"]),
        "google_ultra": copy.deepcopy(existing["products"]["google_ultra"]),
    }
    for extra_key in ("claude", "disney_plus", "netflix", "hbo_max", "x_subscription", "icloud_plus", "apple_music", "apple_one", "apple_gift_cards", "apple_refurbished", "surface_refurbished", "pixel_refurbished", "zhuanzhuan_mcp"):
        if isinstance(existing["products"].get(extra_key), dict):
            products_out[extra_key] = copy.deepcopy(existing["products"][extra_key])

    do_chatgpt = args.product in {"all", "chatgpt"}
    do_google = args.product in {"all", "google_ultra"}
    do_claude = args.product in {"all", "claude"}
    do_disney = args.product in {"all", "disney_plus"}
    do_netflix = args.product in {"all", "netflix"}
    do_hbo_max = args.product in {"all", "hbo_max"}
    do_x_sub = args.product in {"all", "x_subscription"}
    do_gift_cards = args.product in {"all", "apple_gift_cards"}
    do_refurbished = args.product in {"all", "apple_refurbished"}
    do_surface_refurb = args.product in {"all", "surface_refurbished"}
    do_pixel_refurb = args.product in {"all", "pixel_refurbished"}
    do_zhuanzhuan = args.product in {"all", "zhuanzhuan_mcp"}
    selected_apple_services: set[str] = set()
    if args.product in {"all", "apple_services"}:
        selected_apple_services = {"icloud_plus", "apple_music", "apple_one"}
    elif args.product in {"icloud_plus", "apple_music", "apple_one"}:
        selected_apple_services = {args.product}
    do_apple = args.scope in {"apple", "all"}
    do_web = args.scope in {"web", "all"}

    if args.skip_fx:
        fx = existing.get("fx") or read_json(DATA_DIR / "fx.json") or {"rates": {"EUR": {"rate": 1.0, "date": None}}}
    else:
        emit("正在更新意大利央行欧元汇率...")
        fx = fetch_bank_of_italy_fx()

    # Preflight proxy once if running web
    google_transport = None
    chatgpt_transport = None
    if do_web and proxy_cfg:
        emit("正在对住宅代理网关执行出站预检...")
        spec, detail = google_web.preflight(proxy_cfg, emit=emit)
        if spec is None:
            raise SystemExit(f"Residential proxy preflight failed: {detail.get('reason')}")
        google_transport = spec
        chatgpt_transport = spec

    # Google AI Ultra Web
    if do_google and do_web and google_transport:
        gu_rows = products_out["google_ultra"]["countries"]
        policy = google_web.verify_policy(emit=emit)
        targets = [
            row for row in gu_rows
            if (not target_filter or row["code"] in target_filter)
            and (args.mode == "full" or _needs_retry(row.get("web"), google_web.PLANS))
        ]
        emit(f"Google AI Ultra 官网抓取开始：共 {len(targets)} 个目标地区")

        def run_gu_web(row):
            res = google_web.fetch_country(row["code"], proxy_cfg, google_transport, emit=emit, policy=policy)
            proxy_val = res.pop("proxy", None)
            if proxy_val is not None:
                row["proxy"] = proxy_val
            row["web"] = res

        with ThreadPoolExecutor(max_workers=max(1, min(6, args.workers))) as pool:
            list(pool.map(run_gu_web, targets))
        products_out["google_ultra"]["webUpdatedAt"] = now_iso()

    # ChatGPT Web
    if do_chatgpt and do_web and chatgpt_transport:
        cg_rows = products_out["chatgpt"]["countries"]
        targets = [
            row for row in cg_rows
            if row.get("inProxyCatalog", True)
            and (not target_filter or row["code"] in target_filter)
            and (args.mode == "full" or _needs_retry(row.get("web"), chatgpt_web.PLANS))
        ]
        emit(f"ChatGPT 官网抓取开始：共 {len(targets)} 个目标地区")

        def run_cg_web(row):
            res = chatgpt_web.fetch_country(row["code"], proxy_cfg, chatgpt_transport, emit=emit)
            proxy_val = res.pop("proxy", None)
            if proxy_val is not None:
                row["proxy"] = proxy_val
            row["web"] = res

        with ThreadPoolExecutor(max_workers=max(1, min(6, args.workers))) as pool:
            list(pool.map(run_cg_web, targets))
        products_out["chatgpt"]["webUpdatedAt"] = now_iso()

    # Apple direct patrols (zero residential proxy traffic)
    limiter = AppleRateLimiter(max_concurrency=4, min_interval=0.25)

    if do_google and do_apple:
        gu_rows = products_out["google_ultra"]["countries"]
        catalog = discover_google_apps(emit=emit, force=args.discover_apps, audit_iaps=True)
        products_out["google_ultra"]["appleCatalog"] = catalog
        policy = google_apple.verify_policy(emit=emit)
        targets = [
            row for row in gu_rows
            if (not target_filter or row["code"] in target_filter)
            and (args.mode == "full" or _needs_retry(row.get("apple"), google_apple.PLANS))
        ]
        emit(f"Google AI Ultra App Store 巡检开始：共 {len(targets)} 个地区（{catalog.get('iapAppCount', 16)} 款含内购软件）")

        def run_gu_apple(row):
            row["apple"] = google_apple.fetch_country(
                row["code"], emit=emit, policy=policy, catalog=catalog, limiter=limiter
            )

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(run_gu_apple, targets))
        products_out["google_ultra"]["appleUpdatedAt"] = now_iso()

    if do_chatgpt and do_apple:
        cg_rows = products_out["chatgpt"]["countries"]
        targets = [
            row for row in cg_rows
            if (not target_filter or row["code"] in target_filter)
            and (args.mode == "full" or _needs_retry(row.get("apple"), chatgpt_apple.PLANS))
        ]
        emit(f"ChatGPT App Store 巡检开始：共 {len(targets)} 个商店区")

        def run_cg_apple(row):
            row["apple"] = chatgpt_apple.fetch_country(row["code"], emit=emit, limiter=limiter)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(run_cg_apple, targets))
        products_out["chatgpt"]["appleUpdatedAt"] = now_iso()

    # Claude App Store direct collection (zero residential proxy traffic, 4 IAP plans across 175 Apple storefronts)
    if do_claude and do_apple:
        base_storefronts = (products_out.get("icloud_plus") or {}).get("countries") or products_out["chatgpt"]["countries"]
        claude_entries = [
            {
                "code": r["code"],
                "name": r.get("name") or r["code"],
                "nameEn": r.get("nameEn") or r.get("name") or r["code"],
                "flag": r.get("flag") or "",
            }
            for r in base_storefronts
            if r.get("code")
        ]
        products_out["claude"] = claude_apple.collect_all(
            country_entries=claude_entries,
            existing=products_out.get("claude"),
            target_countries=target_filter or None,
            mode=args.mode,
            workers=max(1, min(6, args.workers)),
            limiter=limiter,
            emit=emit,
        )

    # Disney+ official Help Center direct web collection (zero residential proxy traffic)
    if do_disney:
        name_map: dict[str, tuple[str, str]] = {}
        for pk in ("chatgpt", "google_ultra"):
            for r in products_out[pk].get("countries", []):
                if r.get("code") and r.get("name"):
                    name_map[r["code"]] = (r["name"], r.get("flag") or "")
        products_out["disney_plus"] = disney_web.collect_all(
            existing=products_out.get("disney_plus"),
            name_map=name_map,
            target_countries=target_filter or None,
            mode=args.mode,
            workers=max(1, min(6, args.workers)),
            emit=emit,
        )

    # Netflix official Help Center direct web collection (zero residential proxy traffic)
    if do_netflix:
        merged_entries: dict[str, dict] = {}
        for pk in ("chatgpt", "google_ultra", "disney_plus"):
            prod_doc = products_out.get(pk) or {}
            for r in prod_doc.get("countries", []):
                code = str(r.get("code") or "").upper()
                if not code:
                    continue
                if code not in merged_entries:
                    merged_entries[code] = {
                        "code": code,
                        "name": r.get("name") or code,
                        "nameEn": r.get("nameEn") or r.get("name") or code,
                        "flag": r.get("flag") or "",
                    }
                elif not merged_entries[code].get("nameEn") and r.get("nameEn"):
                    merged_entries[code]["nameEn"] = r["nameEn"]
        products_out["netflix"] = netflix_web.collect_all(
            country_entries=list(merged_entries.values()),
            existing=products_out.get("netflix"),
            target_countries=target_filter or None,
            mode=args.mode,
            workers=max(1, min(8, args.workers)),
            emit=emit,
        )

    # HBO Max official website direct collection (zero residential proxy traffic)
    if do_hbo_max:
        merged_entries_hbo: dict[str, dict] = {}
        for pk in ("chatgpt", "google_ultra", "disney_plus", "netflix"):
            prod_doc = products_out.get(pk) or {}
            for r in prod_doc.get("countries", []):
                code = str(r.get("code") or "").upper()
                if not code:
                    continue
                if code not in merged_entries_hbo:
                    merged_entries_hbo[code] = {
                        "code": code,
                        "name": r.get("name") or code,
                        "nameEn": r.get("nameEn") or r.get("name") or code,
                        "flag": r.get("flag") or "",
                    }
                elif not merged_entries_hbo[code].get("nameEn") and r.get("nameEn"):
                    merged_entries_hbo[code]["nameEn"] = r["nameEn"]
        products_out["hbo_max"] = hbo_max_web.collect_all(
            country_entries=list(merged_entries_hbo.values()),
            existing=products_out.get("hbo_max"),
            target_countries=target_filter or None,
            mode=args.mode,
            workers=max(1, min(8, args.workers)),
            emit=emit,
        )

    # The X Subscription official direct catalog collection (zero residential proxy, no Apple Top-10)
    if do_x_sub:
        merged_entries_x: dict[str, dict] = {}
        for pk in ("chatgpt", "google_ultra", "disney_plus", "netflix"):
            prod_doc = products_out.get(pk) or {}
            for r in prod_doc.get("countries", []):
                code = str(r.get("code") or "").upper()
                if not code:
                    continue
                if code not in merged_entries_x:
                    merged_entries_x[code] = {
                        "code": code,
                        "name": r.get("name") or code,
                        "nameEn": r.get("nameEn") or r.get("name") or code,
                        "flag": r.get("flag") or "",
                    }
                elif not merged_entries_x[code].get("nameEn") and r.get("nameEn"):
                    merged_entries_x[code]["nameEn"] = r["nameEn"]
        products_out["x_subscription"] = x_subscription_direct.collect_all(
            country_entries=list(merged_entries_x.values()),
            existing=products_out.get("x_subscription"),
            target_countries=target_filter or None,
            mode=args.mode,
            workers=max(1, min(8, args.workers)),
            allow_preserve_on_auth_error=(args.product == "all"),
            emit=emit,
        )

    # Apple iCloud+ / Apple Music Family / Apple One direct web collection (zero residential proxy traffic)
    if selected_apple_services:
        merged_entries_ap: dict[str, dict] = {}
        for pk in ("chatgpt", "google_ultra", "disney_plus", "netflix", "x_subscription"):
            prod_doc = products_out.get(pk) or {}
            for r in prod_doc.get("countries", []):
                code = str(r.get("code") or "").upper()
                if not code:
                    continue
                if code not in merged_entries_ap:
                    merged_entries_ap[code] = {
                        "code": code,
                        "name": r.get("name") or code,
                        "nameEn": r.get("nameEn") or r.get("name") or code,
                        "flag": r.get("flag") or "",
                    }
                elif not merged_entries_ap[code].get("nameEn") and r.get("nameEn"):
                    merged_entries_ap[code]["nameEn"] = r["nameEn"]
        collected_ap = apple_services_web.collect_all(
            country_entries=list(merged_entries_ap.values()),
            existing_products={k: products_out.get(k) for k in ("icloud_plus", "apple_music", "apple_one") if products_out.get(k)},
            selected_products=selected_apple_services,
            target_countries=target_filter or None,
            workers=max(1, min(10, args.workers)),
            emit=emit,
        )
        for k, v in collected_ap.items():
            products_out[k] = v

    # Apple official direct-sale IAP-usable Gift Card verification (zero residential proxy)
    if do_gift_cards:
        products_out["apple_gift_cards"] = apple_gift_cards.collect_all(
            existing=products_out.get("apple_gift_cards"),
            workers=max(1, min(10, args.workers)),
            emit=emit,
        )

    # Apple Certified Refurbished Mac mini (JP/KR/SG/TW/HK/US) & JP iPhone (zero residential proxy)
    if do_refurbished:
        products_out["apple_refurbished"] = apple_refurbished.collect_all(
            existing=products_out.get("apple_refurbished"),
            workers=max(1, min(6, args.workers)),
            emit=emit,
        )

    # Microsoft Store Certified Refurbished Surface (US consumer + business, all SKUs, zero proxy)
    if do_surface_refurb:
        products_out["surface_refurbished"] = surface_refurbished.collect_all(
            existing=products_out.get("surface_refurbished"),
            workers=max(1, min(6, args.workers)),
            emit=emit,
        )

    # Google Store Certified Refurbished Pixel (US & JP, all SKUs, zero proxy)
    if do_pixel_refurb:
        products_out["pixel_refurbished"] = pixel_refurbished.collect_all(
            existing=products_out.get("pixel_refurbished"),
            workers=2,
            emit=emit,
        )

    # Zhuanzhuan MCP live listings (Mac mini, Pixel, Surface; direct first with optional CN IP fallback)
    if do_zhuanzhuan:
        products_out["zhuanzhuan_mcp"] = zhuanzhuan_mcp.collect_all(
            existing=products_out.get("zhuanzhuan_mcp"),
            workers=max(1, min(6, args.workers)),
            allow_preserve_on_auth_error=(args.product == "all"),
            emit=emit,
        )

    ledger = load_ledger(LEDGER_PATH)
    overrides = load_overrides(OVERRIDES_PATH)
    update_ledger_for = set()
    if do_apple and do_chatgpt:
        update_ledger_for.add("chatgpt")
    if do_apple and do_google:
        update_ledger_for.add("google_ultra")

    snapshot = build_published_snapshot(
        products_out,
        ledger=ledger,
        overrides=overrides,
        fx=fx,
        update_apple_ledger_for=update_ledger_for,
    )
    save_ledger(LEDGER_PATH, ledger)
    save_published(snapshot, PUBLISHED_PATH)
    claude_summary = (snapshot["products"].get("claude") or {}).get("summary") or {}
    disney_summary = (snapshot["products"].get("disney_plus") or {}).get("summary") or {}
    netflix_summary = (snapshot["products"].get("netflix") or {}).get("summary") or {}
    hbo_summary = (snapshot["products"].get("hbo_max") or {}).get("summary") or {}
    x_summary = (snapshot["products"].get("x_subscription") or {}).get("summary") or {}
    ic_summary = (snapshot["products"].get("icloud_plus") or {}).get("summary") or {}
    am_summary = (snapshot["products"].get("apple_music") or {}).get("summary") or {}
    ao_summary = (snapshot["products"].get("apple_one") or {}).get("summary") or {}
    gc_summary = (snapshot["products"].get("apple_gift_cards") or {}).get("summary") or {}
    rf_summary = (snapshot["products"].get("apple_refurbished") or {}).get("summary") or {}
    sr_summary = (snapshot["products"].get("surface_refurbished") or {}).get("summary") or {}
    px_summary = (snapshot["products"].get("pixel_refurbished") or {}).get("summary") or {}
    zz_summary = (snapshot["products"].get("zhuanzhuan_mcp") or {}).get("summary") or {}
    emit(
        f"发布完成：ChatGPT 有效 {snapshot['products']['chatgpt']['summary']['validRegions']} 区，"
        f"Google Ultra 有效 {snapshot['products']['google_ultra']['summary']['validRegions']} 区，"
        f"Claude 有效 {claude_summary.get('validRegions', 0)} 区（{claude_summary.get('appleValidCells', 0)} 个价格点），"
        f"Disney+ 有效 {disney_summary.get('validRegions', 0)} 区（{disney_summary.get('totalPlans', 0)} 个月付套餐），"
        f"Netflix 有效 {netflix_summary.get('validRegions', 0)} 区（{netflix_summary.get('totalPlans', 0)} 个月付套餐），"
        f"HBO Max 有效 {hbo_summary.get('validRegions', 0)} 区（{hbo_summary.get('totalPlans', 0)} 个月付套餐），"
        f"X Subscription 有效 {x_summary.get('validRegions', 0)} 区，"
        f"iCloud+ 有效 {ic_summary.get('validRegions', 0)} 区，"
        f"Apple Music 家庭有效 {am_summary.get('validRegions', 0)} 区，"
        f"Apple One 有效 {ao_summary.get('validRegions', 0)} 区，"
        f"苹果直售礼品卡 {gc_summary.get('validRegions', 0)} 国，"
        f"苹果官翻 Mac mini {rf_summary.get('macMiniCount', 0)} 款 / 日区 iPhone {rf_summary.get('iphoneJpCount', 0)} 款，"
        f"Surface 官翻 {sr_summary.get('totalItems', 0)} 款（有货 {sr_summary.get('inStockCount', 0)}），"
        f"Pixel 官翻 {px_summary.get('totalItems', 0)} 款（有货 {px_summary.get('inStockCount', 0)}），"
        f"转转在售 {zz_summary.get('totalItems', 0)} 台"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    return run_collection(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
