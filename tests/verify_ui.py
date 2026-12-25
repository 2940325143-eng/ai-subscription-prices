#!/usr/bin/env python3
"""Playwright browser UI & responsive verification across desktop, 903px, and mobile."""
from __future__ import annotations

import re
import shutil
import socket
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / ".pricing-python"))
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(ROOT))
from dev_server import start_server


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    port = free_port()
    tmpdir = Path(tempfile.mkdtemp(prefix="ai-prices-ui-"))
    ov_path = tmpdir / "overrides.json"
    srv = start_server(port, admin_password="qa-password-123", overrides_path=ov_path)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    console_errors = []
    page_errors = []

    try:
        with sync_playwright() as p:
            chrome_path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            launch_opts = {"headless": True}
            if Path(chrome_path).exists():
                launch_opts["executable_path"] = chrome_path
            browser = p.chromium.launch(**launch_opts)
            for vp in (
                {"width": 1440, "height": 900},
                {"width": 903, "height": 900},
                {"width": 390, "height": 844},
            ):
                page = browser.new_page(viewport=vp)
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(f"{base_url}/#chatgpt", wait_until="networkidle")
                page.wait_for_selector("tbody tr td.country-cell")

                overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow, f"ChatGPT viewport {vp} horizontal overflow detected"

                # Verify display currency switcher defaults to CNY (¥) and toggles cleanly to HKD / EUR / CNY
                assert page.locator("#currencyCnyBtn").get_attribute("aria-pressed") == "true", f"Default currency must be CNY at {vp}"
                assert "¥" in page.locator("#minimumGrid").inner_text(), f"Default CNY symbol ¥ missing in #minimumGrid at {vp}"
                assert "按人民币" in page.locator("#minimumSubtle").inner_text()
                page.locator("#currencyHkdBtn").click()
                assert page.locator("#currencyHkdBtn").get_attribute("aria-pressed") == "true"
                assert "HK$" in page.locator("#minimumGrid").inner_text(), f"HKD symbol HK$ missing after toggle at {vp}"
                assert "按港币" in page.locator("#minimumSubtle").inner_text()
                page.locator("#currencyEurBtn").click()
                assert page.locator("#currencyEurBtn").get_attribute("aria-pressed") == "true"
                assert "€" in page.locator("#minimumGrid").inner_text(), f"EUR symbol € missing after toggle at {vp}"
                assert "按欧元" in page.locator("#minimumSubtle").inner_text()
                page.locator("#currencyCnyBtn").click()
                assert page.locator("#currencyCnyBtn").get_attribute("aria-pressed") == "true"
                assert "¥" in page.locator("#minimumGrid").inner_text()

                # Verify unified freshness card across desktop and mobile
                card = page.locator("#freshnessCard")
                assert card.is_visible(), f"#freshnessCard not visible at {vp}"
                card_text = card.inner_text()
                for lbl in ("官网数据最新时间", "AppStore 数据最新时间", "银行汇率最新时间"):
                    assert lbl in card_text, f"Missing freshness label {lbl} at {vp}"
                web_val = page.locator("#webUpdatedTime").inner_text().strip()
                apple_val = page.locator("#appleUpdatedTime").inner_text().strip()
                fx_val = page.locator("#fxUpdatedTime").inner_text().strip()
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", web_val), f"Unexpected webUpdatedTime {web_val!r} at {vp}"
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", apple_val), f"Unexpected appleUpdatedTime {apple_val!r} at {vp}"
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", fx_val), f"Unexpected fxUpdatedTime {fx_val!r} at {vp}"
                card_box = card.bounding_box()
                assert card_box and card_box["x"] >= 0 and card_box["x"] + card_box["width"] <= vp["width"] + 1, f"#freshnessCard overflows viewport at {vp}: {card_box}"
                item_heights = page.eval_on_selector_all(".freshness-item", "els => els.map(e => e.getBoundingClientRect().height)")
                assert item_heights and all(h <= 36 for h in item_heights), f"Wrapped freshness item detected at {vp}: {item_heights}"
                body_text = page.locator("body").inner_text()
                assert "快照更新" not in body_text, f"Stale label '快照更新' still visible at {vp}"
                assert "参考汇率日期" not in body_text, f"Duplicate '参考汇率日期' still visible at {vp}"
                assert not page.locator("#channelCoverage").is_visible(), f"#channelCoverage should be hidden without overrides at {vp}"

                # Check all 8 tiers visible in ChatGPT tab header (including App Store Plus Annual)
                header_text = page.locator("#tableHead").inner_text()
                for label in ("ChatGPT GO", "ChatGPT Plus", "Plus 年付", "Business Std", "Pro 100", "Business Prem", "Pro 200", "Pro 500"):
                    assert label in header_text, f"Missing ChatGPT tier {label} in header at {vp}"
                assert "/ 年" in page.locator("#minimumGrid").inner_text(), f"Expected '/ 年' on ChatGPT Plus Annual min card at {vp}"

                # Switch to team filter -> only 2 columns + rank/country/proxy
                page.get_by_role("button", name="团队 2 档").click()
                assert page.locator("#tableHead th.channel-head").count() == 2

                # Restore all 8 tiers (13 columns = 7 web + 6 apple)
                page.get_by_role("button", name="全部 8 档").click()
                assert page.locator("#tableHead th.channel-head").count() == 13

                # Check sticky left country column + horizontal scroll assist when table overflows (e.g. 903px & 390px)
                if vp["width"] <= 950:
                    assist_visible = page.locator("#tableScrollAssist").is_visible()
                    assert assist_visible, f"Expected #tableScrollAssist visible at {vp}"
                    country_cell = page.locator("tbody tr td.country-cell").first
                    before_box = country_cell.bounding_box()
                    assert page.evaluate("getComputedStyle(document.querySelector('td.country-cell')).position") == "sticky"
                    page.locator("#scrollRightBtn").click()
                    page.wait_for_timeout(350)
                    scroll_left = page.evaluate("document.getElementById('priceTableScroll').scrollLeft")
                    assert scroll_left > 50, f"Horizontal scroll button did not scroll table at {vp}: {scroll_left}"
                    after_box = country_cell.bounding_box()
                    assert abs(before_box["x"] - after_box["x"]) < 2.0, f"Sticky country column shifted horizontally at {vp}"
                    page.locator("#scrollLeftBtn").click()
                    page.wait_for_timeout(350)

                if vp["width"] == 1440:
                    # Verify BS tax-inclusive cell renders directly with 含税 badge
                    page.locator("#searchInput").fill("巴哈马")
                    bs_text = page.locator("#tableBody").inner_text()
                    assert "7.25" in bs_text and "含税" in bs_text, "BS tax-inclusive ChatGPT GO missing 7.25 / 含税 badge"
                    page.locator("#searchInput").fill("")

                # Switch to Google AI Ultra tab
                page.locator("#tabGoogleUltra").click()
                page.wait_for_selector("text=Ultra 5× (20 TB)")
                overflow_gu = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow_gu, f"Google AI Ultra viewport {vp} horizontal overflow detected"
                gu_web_val = page.locator("#webUpdatedTime").inner_text().strip()
                gu_apple_val = page.locator("#appleUpdatedTime").inner_text().strip()
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", gu_web_val), f"Unexpected Google webUpdatedTime {gu_web_val!r} at {vp}"
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", gu_apple_val), f"Unexpected Google appleUpdatedTime {gu_apple_val!r} at {vp}"
                gu_card_box = page.locator("#freshnessCard").bounding_box()
                assert gu_card_box and gu_card_box["x"] >= 0 and gu_card_box["x"] + gu_card_box["width"] <= vp["width"] + 1, f"Google #freshnessCard overflows viewport at {vp}"

                # Verify Google Ultra minimum cards do NOT pick known suspect grandfathered prices
                min_text = page.locator("#minimumGrid").inner_text()
                assert "1,989.99" not in min_text, f"Minimum card leaked TR 1,989.99 at {vp}"
                assert "2,949.99" not in min_text, f"Minimum card leaked grandfathered 2,949.99 at {vp}"

                if vp["width"] == 1440:
                    # Verify suspect filter button shows suspect amber badges dynamically
                    if page.locator("#jumpSuspectBtn").is_visible():
                        page.locator("#jumpSuspectBtn").click()
                        row_text = page.locator("#tableBody").inner_text()
                        assert "疑似旧续订价" in row_text, "Suspect filter view missing amber suspect badge"
                        page.locator("#jumpSuspectBtn").click()

                    # Search TR and open TR ultra5x Apple detail modal
                    page.locator("#searchInput").fill("土耳其")
                    page.locator('button.price-button[data-country="TR"][data-channel="apple"][data-plan="ultra5x"]').click()
                    detail_text = page.locator("#detailBody").inner_text()
                    assert "TRY" in detail_text
                    assert "App Store 历史价格轨迹" in detail_text
                    page.locator("#closeDetailsBtn").click()

                    # Test Admin wrong password -> toast error, right password -> unlock & override save/delete
                    page.locator("#openAdminBtn").click()
                    page.locator("#adminPasswordInput").fill("wrong-pass")
                    page.get_by_role("button", name="登录管理员").click()
                    page.wait_for_selector("#toast:not([hidden])")
                    assert "不正确" in page.locator("#toast").inner_text()

                    page.locator("#adminPasswordInput").fill("qa-password-123")
                    page.get_by_role("button", name="登录管理员").click()
                    page.wait_for_selector("#dispatchRefreshForm")
                    page.locator("#closeAdminBtn").click()

                    # Now open TR ultra5x Apple detail modal as admin and save + clear an override
                    page.locator('button.price-button[data-country="TR"][data-channel="apple"][data-plan="ultra5x"]').click()
                    page.wait_for_selector("#cellOverrideForm")
                    page.locator('#cellOverrideForm input[name="currency"]').fill("TRY")
                    page.locator('#cellOverrideForm input[name="amount"]').fill("4749.99")
                    page.locator('#cellOverrideForm input[name="note"]').fill("QA iOS live price")
                    page.get_by_role("button", name="保存实测校准价").click()
                    page.wait_for_selector("#deleteCellOverrideBtn")
                    assert "实测校准" in page.locator("#tableBody").inner_text()
                    page.locator("#deleteCellOverrideBtn").click()
                    page.wait_for_selector("#cellOverrideForm")
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to Claude tab (Apple Store 4 tiers, zero-proxy, webUpdatedItem hidden)
                page.locator("#tabClaude").click()
                page.wait_for_selector("text=Claude App Store 各地区 4 档价格")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Claude viewport {vp} horizontal overflow detected"
                assert page.locator("#minimumSection").is_visible(), f"#minimumSection must be visible on Claude at {vp}"
                assert not page.locator("#webUpdatedItem").is_visible(), f"#webUpdatedItem must be hidden on Claude at {vp}"
                assert page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be visible on Claude at {vp}"
                cl_apple_val = page.locator("#appleUpdatedTime").inner_text().strip()
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", cl_apple_val), f"Unexpected Claude appleUpdatedTime {cl_apple_val!r} at {vp}"
                assert page.locator("#minimumGrid .minimum-card").count() == 4, f"Expected 4 Claude min cards at {vp}"
                assert "/ 年" in page.locator("#minimumGrid").inner_text(), f"Claude Pro Annual min card missing '/ 年' suffix at {vp}"
                assert page.locator("#tableHead th.channel-head").count() == 4, f"Expected 4 Claude columns at {vp}"
                assert "无需代理" in page.locator("#tableBody").inner_text(), f"Claude proxy badge should show 无需代理 at {vp}"

                page.get_by_role("button", name="月付 3 档").click()
                assert page.locator("#tableHead th.channel-head").count() == 3
                page.get_by_role("button", name="仅 Pro 年付").click()
                assert page.locator("#tableHead th.channel-head").count() == 1
                page.get_by_role("button", name="全部 4 档").click()
                assert page.locator("#tableHead th.channel-head").count() == 4

                cl_ex_summary = page.locator("#excludedSummary").inner_text()
                assert "未上架 Claude" in cl_ex_summary and "9" in cl_ex_summary, f"Unexpected Claude excluded summary: {cl_ex_summary}"

                if vp["width"] == 1440:
                    page.locator("#searchInput").fill("巴基斯坦")
                    page.locator('button.price-button[data-country="PK"][data-channel="apple"][data-plan="proMonthly"]').click()
                    cl_detail = page.locator("#detailBody").inner_text()
                    assert "PKR" in cl_detail and "Claude by Anthropic" in cl_detail and "id6473753684" in cl_detail, f"Unexpected Claude detail modal: {cl_detail[:200]}"
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to Disney+ tab and verify all 5 user rules across all viewports
                page.locator("#tabDisneyPlus").click()
                page.wait_for_selector("#tableHead th.disney-tier-head")
                overflow_dp = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow_dp, f"Disney+ by_region viewport {vp} horizontal overflow detected"

                # Rule 5: NO minimum price cards section at top, NO Apple timestamp or Apple toggle filters
                assert not page.locator("#minimumSection").is_visible(), f"#minimumSection must be hidden on Disney+ at {vp}"
                assert not page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be hidden on Disney+ at {vp}"
                assert not page.locator("#verifiedOnlyLabel").is_visible(), f"#verifiedOnlyLabel must be hidden on Disney+ at {vp}"
                assert not page.locator("#suspectOnlyLabel").is_visible(), f"#suspectOnlyLabel must be hidden on Disney+ at {vp}"
                dp_web_val = page.locator("#webUpdatedTime").inner_text().strip()
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", dp_web_val), f"Unexpected Disney+ webUpdatedTime {dp_web_val!r} at {vp}"

                # Rule 5: Generic non-fixed tier headers (档位 1, 档位 2, ...), not fixed plan names
                dp_headers = page.locator("#tableHead th.disney-tier-head").all_inner_texts()
                assert len(dp_headers) >= 10, f"Expected >= 10 dynamic tier columns for Disney+ at {vp}, got {len(dp_headers)}"
                assert dp_headers[0].strip() == "档位 1" and dp_headers[1].strip() == "档位 2", f"Unexpected Disney+ headers: {dp_headers[:4]}"
                joined_headers = " ".join(dp_headers)
                assert "Standard" not in joined_headers and "Premium" not in joined_headers, f"Fixed plan name leaked into Disney+ table header: {joined_headers}"

                # Accessibility: responsive-table region role + tabindex
                assert page.locator("#priceTableScroll").get_attribute("role") == "region"
                assert page.locator("#priceTableScroll").get_attribute("tabindex") == "0"

                # Verify US row has per-region prices ordered ascending (Rule 4)
                page.locator("#searchInput").fill("美国")
                us_euros = page.eval_on_selector_all(
                    "#tableBody tr:first-child td.disney-plan-cell .eur-price",
                    "els => els.map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(us_euros) == 15, f"Expected 15 US Disney+ plans at {vp}, got {len(us_euros)}"
                assert us_euros == sorted(us_euros), f"US Disney+ tiers not ascending at {vp}: {us_euros}"
                page.locator("#searchInput").fill("")

                # Switch to Global Ascending Filter view (全部套餐升序)
                page.get_by_role("button", name="全部套餐升序（低→高）").click()
                page.wait_for_selector("table.disney-flat tbody tr.disney-flat-row")
                overflow_flat = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow_flat, f"Disney+ all_asc viewport {vp} horizontal overflow detected"
                assert "折算人民币 ↑" in page.locator("#tableHead").inner_text(), f"Expected 折算人民币 ↑ header at {vp}"

                flat_count = page.locator("tbody tr.disney-flat-row").count()
                assert flat_count >= 200, f"Expected >= 200 Disney+ monthly plans in global ascending view, got {flat_count}"
                top20_euros = page.eval_on_selector_all(
                    "tbody tr.disney-flat-row td:last-child",
                    "els => els.slice(0, 20).map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(top20_euros) == 20 and all(x > 0 for x in top20_euros), f"Invalid converted values in global ascending view: {top20_euros}"
                assert top20_euros == sorted(top20_euros), f"Global ascending list not sorted at {vp}: {top20_euros}"

                if vp["width"] == 1440:
                    # Search bundle keyword in global ascending list and open detail modal
                    page.locator("#searchInput").fill("Hulu")
                    hulu_rows = page.locator("tbody tr.disney-flat-row").count()
                    assert hulu_rows >= 5, f"Expected >= 5 Hulu+Disney+ bundle rows, got {hulu_rows}"
                    page.locator("tbody tr.disney-flat-row").first.click()
                    dp_detail_text = page.locator("#detailBody").inner_text()
                    assert "help.disneyplus.com" in dp_detail_text, "Disney+ detail modal missing official help.disneyplus.com link"
                    assert "Disney+" in dp_detail_text
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to Netflix tab and verify dynamic tiers + hidden min cards + global ascending filter
                page.locator("#tabNetflix").click()
                page.wait_for_selector("#tableHead th.disney-tier-head")
                overflow_nf = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow_nf, f"Netflix by_region viewport {vp} horizontal overflow detected"

                assert not page.locator("#minimumSection").is_visible(), f"#minimumSection must be hidden on Netflix at {vp}"
                assert not page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be hidden on Netflix at {vp}"
                assert not page.locator("#verifiedOnlyLabel").is_visible(), f"#verifiedOnlyLabel must be hidden on Netflix at {vp}"
                assert not page.locator("#suspectOnlyLabel").is_visible(), f"#suspectOnlyLabel must be hidden on Netflix at {vp}"

                nf_headers = page.locator("#tableHead th.disney-tier-head").all_inner_texts()
                assert nf_headers == ["档位 1", "档位 2", "档位 3", "档位 4"], f"Unexpected Netflix headers at {vp}: {nf_headers}"

                # Verify PK has 4 ascending tiers (Mobile -> Basic -> Standard -> Premium)
                page.locator("#searchInput").fill("巴基斯坦")
                pk_euros = page.eval_on_selector_all(
                    "#tableBody tr:first-child td.disney-plan-cell .eur-price",
                    "els => els.map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(pk_euros) == 4 and pk_euros == sorted(pk_euros), f"PK Netflix tiers invalid at {vp}: {pk_euros}"
                page.locator("#searchInput").fill("")

                # Switch to Netflix global ascending filter view
                page.get_by_role("button", name="全部套餐升序（低→高）").click()
                page.wait_for_selector("table.disney-flat tbody tr.disney-flat-row")
                overflow_nf_flat = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow_nf_flat, f"Netflix all_asc viewport {vp} horizontal overflow detected"
                nf_flat_count = page.locator("tbody tr.disney-flat-row").count()
                assert nf_flat_count >= 680, f"Expected >= 680 Netflix monthly plans in global ascending view, got {nf_flat_count}"
                nf_top20 = page.eval_on_selector_all(
                    "tbody tr.disney-flat-row td:last-child",
                    "els => els.slice(0, 20).map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(nf_top20) == 20 and nf_top20 == sorted(nf_top20), f"Netflix global ascending list not sorted at {vp}: {nf_top20}"

                if vp["width"] == 1440:
                    page.locator("tbody tr.disney-flat-row").first.click()
                    nf_detail = page.locator("#detailBody").inner_text()
                    assert "help.netflix.com" in nf_detail, "Netflix detail modal missing official help.netflix.com link"
                    page.locator("#closeDetailsBtn").click()

                # Switch to HBO Max tab (dynamic tiers, zero-proxy hbomax.com, hidden min cards + global ascending filter)
                page.locator("#tabHboMax").click()
                page.wait_for_selector("#tableHead th.disney-tier-head")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"HBO Max by_region overflow at {vp}"
                assert not page.locator("#minimumSection").is_visible(), f"#minimumSection must be hidden on HBO Max at {vp}"
                assert not page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be hidden on HBO Max at {vp}"
                hbo_headers = page.locator("#tableHead th.disney-tier-head").all_inner_texts()
                assert len(hbo_headers) >= 5 and hbo_headers[0].strip() == "档位 1", f"Unexpected HBO Max headers at {vp}: {hbo_headers}"

                page.locator("#searchInput").fill("美国")
                us_hbo_vals = page.eval_on_selector_all(
                    "#tableBody tr:first-child td.disney-plan-cell .eur-price",
                    "els => els.map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(us_hbo_vals) == 5 and us_hbo_vals == sorted(us_hbo_vals), f"US HBO Max tiers invalid at {vp}: {us_hbo_vals}"
                page.locator("#searchInput").fill("")

                page.get_by_role("button", name="全部套餐升序（低→高）").click()
                page.wait_for_selector("table.disney-flat tbody tr.disney-flat-row")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"HBO Max all_asc overflow at {vp}"
                hbo_flat_count = page.locator("tbody tr.disney-flat-row").count()
                assert hbo_flat_count >= 300, f"Expected >= 300 HBO Max monthly plans, got {hbo_flat_count}"
                hbo_top20 = page.eval_on_selector_all(
                    "tbody tr.disney-flat-row td:last-child",
                    "els => els.slice(0, 20).map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(hbo_top20) == 20 and hbo_top20 == sorted(hbo_top20), f"HBO Max global ascending list not sorted at {vp}: {hbo_top20}"

                if vp["width"] == 1440:
                    page.locator("tbody tr.disney-flat-row").first.click()
                    hbo_detail = page.locator("#detailBody").inner_text()
                    assert "hbomax.com" in hbo_detail, "HBO Max detail modal missing official hbomax.com link"
                    assert "已自动排除项" in hbo_detail, "HBO Max detail modal missing excluded plans section"
                    page.locator("#closeDetailsBtn").click()

                # Switch to The X Subscription tab (5 plans x 2 channels = 10 columns, incl. Premium Annual)
                page.locator("#tabXSubscription").click()
                page.wait_for_selector("text=Premium 年付")
                overflow_x = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow_x, f"X Subscription viewport {vp} horizontal overflow detected"
                assert page.locator("#minimumSection").is_visible(), f"#minimumSection must be visible on X Subscription at {vp}"
                assert page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be visible on X Subscription at {vp}"
                assert page.locator("#minimumGrid .minimum-card").count() == 10, f"Expected 10 X Subscription min cards at {vp}"
                assert "/ 年" in page.locator("#minimumGrid").inner_text(), f"Premium Annual min card missing '/ 年' suffix at {vp}"
                assert page.locator("#tableHead th.channel-head").count() == 10, f"Expected 10 X Subscription columns at {vp}"

                page.get_by_role("button", name="仅 Premium 年付").click()
                assert page.locator("#tableHead th.channel-head").count() == 2
                page.get_by_role("button", name="全部 5 档").click()
                assert page.locator("#tableHead th.channel-head").count() == 10

                if vp["width"] == 1440:
                    page.locator("#searchInput").fill("美国")
                    page.locator('button.price-button[data-country="US"][data-channel="apple"][data-plan="premiumAnnual"]').click()
                    x_detail = page.locator("#detailBody").inner_text()
                    assert "300.00" in x_detail and "/ 年" in x_detail and "APPLE_IAP" in x_detail, f"Unexpected X Subscription detail modal: {x_detail[:200]}"
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to iCloud+ tab (5 tiers, webOnly -> AppStore freshness hidden)
                page.locator("#tabIcloudPlus").click()
                page.wait_for_selector("text=iCloud+ 各地区全容量月费（5 档）")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"iCloud+ overflow at {vp}"
                assert page.locator("#minimumSection").is_visible(), f"#minimumSection must be visible on iCloud+ at {vp}"
                assert not page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be hidden on iCloud+ at {vp}"
                assert page.locator("#minimumGrid .minimum-card").count() == 5, f"Expected 5 iCloud+ min cards at {vp}"
                assert page.locator("#tableHead th.channel-head").count() == 5, f"Expected 5 iCloud+ columns at {vp}"
                page.get_by_role("button", name="大容量（6TB / 12TB）").click()
                assert page.locator("#tableHead th.channel-head").count() == 2
                page.get_by_role("button", name="全部 5 档").click()
                assert page.locator("#tableHead th.channel-head").count() == 5
                if vp["width"] == 1440:
                    page.locator("#searchInput").fill("德国")
                    page.locator('button.price-button[data-country="DE"][data-channel="web"][data-plan="gb200"]').click()
                    ic_detail = page.locator("#detailBody").inner_text()
                    assert "2.99" in ic_detail and "108047" in ic_detail and "计税与官方说明" in ic_detail
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to Apple Music Family tab (standalone 76 + iCloud+ discount 96)
                page.locator("#tabAppleMusic").click()
                page.wait_for_selector("text=Apple Music 独立家庭 vs iCloud+ 优惠加购月费")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Apple Music overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert not page.locator("#appleUpdatedItem").is_visible()
                assert page.locator("#minimumGrid .minimum-card").count() == 2
                assert page.locator("#tableHead th.channel-head").count() == 2
                if vp["width"] == 1440:
                    page.locator("#searchInput").fill("牙买加")
                    jm_text = page.locator("#tableBody").inner_text()
                    assert "11.49" in jm_text and "区域参考" in jm_text, f"JM regional reference badge missing: {jm_text}"
                    page.locator("#searchInput").fill("印度")
                    page.locator('button.price-button[data-country="IN"][data-channel="web"][data-plan="icloudMusicFamily"]').click()
                    am_detail = page.locator("#detailBody").inner_text()
                    assert "145.00" in am_detail and "iCloud+" in am_detail
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to Apple One tab (30 priced open regions, 16 Premier, 13 confirmed no-page + 59 existing-only excluded)
                page.locator("#tabAppleOne").click()
                page.wait_for_selector("text=Apple One 家庭（Family）与高级（Premier）各地区月费")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Apple One overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert not page.locator("#appleUpdatedItem").is_visible()
                assert page.locator("#minimumGrid .minimum-card").count() == 2
                assert page.locator("#tableHead th.channel-head").count() == 2
                assert page.locator("#tableBody tr").count() == 30, f"Expected 30 Apple One rows at {vp}"
                ex_summary = page.locator("#excludedSummary").inner_text()
                assert "13" in ex_summary and "59" in ex_summary, f"Unexpected Apple One excluded summary: {ex_summary}"
                if vp["width"] == 1440:
                    page.locator("#searchInput").fill("日本")
                    jp_text = page.locator("#tableBody").inner_text()
                    assert "2,500" in jp_text and "不支持" in jp_text, f"JP Apple One row unexpected: {jp_text}"
                    page.locator("#searchInput").fill("美国")
                    page.locator('button.price-button[data-country="US"][data-channel="web"][data-plan="onePremier"]').click()
                    ao_detail = page.locator("#detailBody").inner_text()
                    assert "39.95" in ao_detail and "2 TB" in ao_detail
                    page.locator("#closeDetailsBtn").click()
                    page.locator("#searchInput").fill("")

                # Switch to Apple Combo 5-column ascending brute-force explorer tab (dynamic combo count)
                page.locator("#tabAppleCombo").click()
                page.wait_for_selector("table.combo-matrix tbody tr td.combo-cell")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Apple Combo overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert not page.locator("#appleUpdatedItem").is_visible()
                assert page.locator("#minimumGrid .minimum-card").count() == 5, f"Expected 5 Apple Combo min cards at {vp}"
                assert page.locator("#tableHead th.combo-tier-head").count() == 5, f"Expected 5 Apple Combo columns at {vp}"
                assert page.locator("#tableBody tr").count() == 100, f"Expected 100 paginated rows on page 1 at {vp}"
                total_combos = int(page.locator("#candidateCount").inner_text().strip().replace(",", ""))
                per_tier_combos = int(page.locator("#validCount").inner_text().strip().replace(",", ""))
                assert per_tier_combos > 20000 and total_combos == per_tier_combos * 5, f"Unexpected combo counts {total_combos} / {per_tier_combos} at {vp}"
                note_text = page.locator("#sectionNote").inner_text()
                assert f"{total_combos:,}" in note_text and f"#{per_tier_combos:,}" in note_text, f"Stale Apple Combo copy at {vp}: {note_text}"
                assert page.locator("#comboPager").is_visible(), f"#comboPager must be visible at {vp}"

                # Verify first 15 rows of the 2TB column (col index 3) are strictly ascending
                tb2_prices = page.eval_on_selector_all(
                    "#tableBody tr td:nth-child(4) .combo-total-price",
                    "els => els.slice(0, 15).map(e => parseFloat(((e.textContent.match(/(?:¥|HK\\$|€)([0-9,]+(?:\\.[0-9]+)?)/) || [])[1] || '').replace(/,/g, '')))",
                )
                assert len(tb2_prices) == 15 and tb2_prices == sorted(tb2_prices), f"2TB combo column not ascending at {vp}: {tb2_prices}"

                if vp["width"] == 1440:
                    # Pagination & jump to last rank
                    page.locator("#comboNextBtn").click()
                    assert page.locator("#tableBody tr:first-child td.rank-cell").inner_text().strip() == "101"
                    page.locator("#comboJumpInput").fill(str(per_tier_combos))
                    page.locator("#comboJumpForm button[type='submit']").click()
                    assert page.locator("#tableBody tr:last-child td.rank-cell").inner_text().strip() == str(per_tier_combos)
                    page.locator("#comboFirstBtn").click()
                    assert page.locator("#tableBody tr:first-child td.rank-cell").inner_text().strip() == "1"

                    # Filter: CN music only -> 174 combos per tier
                    page.get_by_role("button", name="音乐留国区（CN）").click()
                    assert "174 种" in page.locator("#tableHead").inner_text()
                    page.get_by_role("button", name="全部 4 种方式").click()
                    assert f"{per_tier_combos:,} 种" in page.locator("#tableHead").inner_text()

                    # Open itemized detail dialog for 2TB #1
                    page.locator('button.combo-cell-btn[data-combo-tier="tb2"][data-combo-pos="0"]').click()
                    combo_detail = page.locator("#detailBody").inner_text()
                    assert "印度" in combo_detail and "三币种参考" in combo_detail and "费用分项明细" in combo_detail
                    page.locator("#closeDetailsBtn").click()

                # Switch to Apple Direct-Sale IAP Gift Cards tab (23 countries, country + clickable buy link)
                page.locator("#tabAppleGiftCards").click()
                page.wait_for_selector("table.giftcard-table tbody tr a.giftcard-link")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Apple Gift Cards overflow at {vp}"
                assert not page.locator("#minimumSection").is_visible(), f"#minimumSection must be hidden on Apple Gift Cards at {vp}"
                assert not page.locator("#appleUpdatedItem").is_visible(), f"#appleUpdatedItem must be hidden on Apple Gift Cards at {vp}"
                assert page.locator("table.giftcard-table tbody tr").count() == 23, f"Expected 23 Apple Gift Card rows at {vp}"
                assert page.locator("table.giftcard-table a.giftcard-link[target='_blank']").count() == 23, f"Expected 23 clickable external links at {vp}"
                gc_ex = page.locator("#excludedSummary").inner_text()
                assert "9" in gc_ex and "硬件" in gc_ex, f"Unexpected Apple Gift Cards excluded summary: {gc_ex}"

                page.get_by_role("button", name="北美 (2)").click()
                assert page.locator("table.giftcard-table tbody tr").count() == 2
                page.get_by_role("button", name="全部 23 国").click()
                assert page.locator("table.giftcard-table tbody tr").count() == 23

                if vp["width"] == 1440:
                    page.locator("#searchInput").fill("日本")
                    assert page.locator("table.giftcard-table tbody tr").count() == 1
                    jp_href = page.locator("table.giftcard-table a.giftcard-link").first.get_attribute("href")
                    assert jp_href == "https://www.apple.com/jp/shop/buy-giftcard/giftcard", f"Unexpected JP link: {jp_href}"
                    page.locator("#searchInput").fill("")

                # Switch to Apple Refurbished tab (Mac mini 5 regions + JP iPhone ascending + 3-currency toggle)
                page.locator("#tabAppleRefurbished").click()
                page.wait_for_selector("table.refurb-table tbody tr.refurb-section-row")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Apple Refurbished overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert not page.locator("#appleUpdatedItem").is_visible()
                assert not page.locator("#searchField").is_visible(), f"Search box should be hidden on Apple Refurbished at {vp}"
                assert not page.locator("#refurbSpecFilters").is_visible(), f"Spec filters must be hidden on '全部' view at {vp}"
                assert page.locator("#refurbRegionStrip").count() == 0
                assert page.locator("#minimumGrid .minimum-card").count() == 2
                ref_min_text = page.locator("#minimumGrid").inner_text()
                assert "¥" in ref_min_text and "/ 月" not in ref_min_text, f"Refurbished min cards must show CNY one-time price at {vp}: {ref_min_text}"

                # Verify 3-currency switch on Apple Refurbished tab
                page.locator("#currencyHkdBtn").click()
                assert "HK$" in page.locator("#minimumGrid").inner_text()
                assert "折合港币" in page.locator("#tableHead").inner_text()
                page.locator("#currencyEurBtn").click()
                assert "€" in page.locator("#minimumGrid").inner_text()
                assert "折合欧元" in page.locator("#tableHead").inner_text()
                page.locator("#currencyCnyBtn").click()
                assert "¥" in page.locator("#minimumGrid").inner_text()

                if vp["width"] <= 760:
                    # On mobile, converted price + local price + buy link must be directly visible with no horizontal table scroll
                    scroll_overflow = page.evaluate("(() => { const el = document.getElementById('priceTableScroll'); return el.scrollWidth > el.clientWidth + 1; })()")
                    assert not scroll_overflow, f"Apple Refurbished table still overflows horizontally on mobile {vp}"
                    price_box = page.locator("table.refurb-table td.refurb-num-cell.sorted").first.bounding_box()
                    assert price_box and price_box["x"] + price_box["width"] <= vp["width"] + 1, f"Converted price cut off on mobile {vp}: {price_box}"
                    assert page.locator("table.refurb-table .refurb-mobile-local").first.is_visible()
                    assert page.locator("table.refurb-table .refurb-mobile-buy").first.is_visible()

                if vp["width"] == 1440:
                    # Mac mini view shows 芯片 / 内存 dropdowns
                    page.get_by_role("button", name="官翻 Mac mini（6 地）").click()
                    assert page.locator("#refurbSpecFilters").is_visible(), "Mac mini filter must show chip/memory dropdowns"
                    assert page.locator("#refurbPrimaryLabel").inner_text().strip() == "芯片"
                    assert page.locator("#refurbSecondaryLabel").inner_text().strip() == "内存"
                    page.locator("#refurbChipSelect").select_option("M4 Pro")
                    assert "日区官翻 iPhone" not in page.locator("#tableBody").inner_text()
                    assert "M4 Pro" in page.locator("#tableBody").inner_text()
                    page.locator("#refurbMemorySelect").select_option("48 GB")
                    assert "24 GB" not in page.locator("#tableBody").inner_text()
                    # Switch to iPhone view -> dropdowns switch to 机型 / 容量
                    page.get_by_role("button", name="日区官翻 iPhone", exact=True).click()
                    assert page.locator("#refurbSpecFilters").is_visible(), "iPhone filter must also show model/storage dropdowns"
                    assert page.locator("#refurbPrimaryLabel").inner_text().strip() == "机型"
                    assert page.locator("#refurbSecondaryLabel").inner_text().strip() == "容量"
                    page.locator("#refurbMemorySelect").select_option("1 TB")
                    assert "128 GB" not in page.locator("#tableBody").inner_text()
                    assert "1 TB" in page.locator("#tableBody").inner_text()
                    # Switching to a country pill also hides dropdowns and resets active filters
                    page.get_by_role("button", name="🇺🇸 美国", exact=True).click()
                    assert not page.locator("#refurbSpecFilters").is_visible(), "Spec filters must hide on US country pill"
                    page.get_by_role("button", name="🇰🇷 韩国", exact=True).click()
                    assert not page.locator("#refurbSpecFilters").is_visible(), "Spec filters must hide on country pills"
                    assert "M4" in page.locator("#tableBody").inner_text()
                    # Switching back to 全部 hides dropdowns and resets active filters
                    page.get_by_role("button", name="全部（Mac mini + iPhone）").click()
                    assert not page.locator("#refurbSpecFilters").is_visible(), "Spec filters must hide when returning to 全部"
                    assert "M4" in page.locator("#tableBody").inner_text() and "128 GB" in page.locator("#tableBody").inner_text()
                    page.locator("table.refurb-table .refurb-model-btn").first.click()
                    rf_detail = page.locator("#detailBody").inner_text()
                    assert "官方型号" in rf_detail and "三币种参考" in rf_detail and "一次买断" in rf_detail
                    page.locator("#closeDetailsBtn").click()

                # Switch to Surface Refurbished tab (US consumer + business, all SKUs expanded)
                page.locator("#tabSurfaceRefurbished").click()
                page.wait_for_selector("table.refurb-table tbody tr")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Surface Refurbished overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert not page.locator("#searchField").is_visible()
                assert page.locator("#refurbSpecFilters").is_visible()
                assert page.locator("#refurbTertiaryField").is_visible()
                surface_rows = page.locator("table.refurb-table tbody tr").count()
                assert surface_rows >= 80, f"Expected >= 80 Surface SKUs (all consumer + business configs), got {surface_rows}"
                assert "Surface" in page.locator("#tableBody").inner_text()
                if vp["width"] <= 760:
                    sf_overflow = page.evaluate("(() => { const el = document.getElementById('priceTableScroll'); return el.scrollWidth > el.clientWidth + 1; })()")
                    assert not sf_overflow, f"Surface Refurbished table overflows horizontally on mobile {vp}"
                    assert page.locator("table.refurb-table .refurb-mobile-local").first.is_visible()
                    assert page.locator("table.refurb-table .refurb-mobile-buy").first.is_visible()
                if vp["width"] == 1440:
                    page.get_by_role("button", name="仅看有货", exact=True).click()
                    in_stock_rows = page.locator("table.refurb-table tbody tr").count()
                    assert 0 < in_stock_rows <= surface_rows
                    page.get_by_role("button", name="全部全系", exact=True).click()
                    page.locator("table.refurb-table .refurb-model-btn").first.click()
                    sf_detail = page.locator("#detailBody").inner_text()
                    assert "微软 MPN" in sf_detail and "三币种参考" in sf_detail
                    page.locator("#closeDetailsBtn").click()

                # Switch to Pixel Refurbished tab (US + JP)
                page.locator("#tabPixelRefurbished").click()
                page.wait_for_selector("table.refurb-table tbody tr")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Pixel Refurbished overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert not page.locator("#searchField").is_visible()
                assert page.locator("#refurbSpecFilters").is_visible()
                assert not page.locator("#refurbTertiaryField").is_visible()
                pixel_rows = page.locator("table.refurb-table tbody tr").count()
                assert pixel_rows >= 15, f"Expected >= 15 Pixel refurbished SKUs, got {pixel_rows}"
                if vp["width"] <= 760:
                    px_overflow = page.evaluate("(() => { const el = document.getElementById('priceTableScroll'); return el.scrollWidth > el.clientWidth + 1; })()")
                    assert not px_overflow, f"Pixel Refurbished table overflows horizontally on mobile {vp}"
                if vp["width"] == 1440:
                    page.get_by_role("button", name="🇯🇵 日本", exact=True).click()
                    jp_text = page.locator("#tableBody").inner_text()
                    assert "JPY" in jp_text and "USD" not in jp_text
                    page.get_by_role("button", name="全部（美 + 日）", exact=True).click()
                    page.locator("table.refurb-table .refurb-model-btn").first.click()
                    px_detail = page.locator("#detailBody").inner_text()
                    assert "官方 SKU" in px_detail and "三币种参考" in px_detail
                    page.locator("#closeDetailsBtn").click()

                # Switch to Zhuanzhuan MCP tab (Mac mini + Pixel + Surface)
                page.locator("#tabZhuanzhuan").click()
                page.wait_for_selector("table.refurb-table tbody tr")
                assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth"), f"Zhuanzhuan tab overflow at {vp}"
                assert page.locator("#minimumSection").is_visible()
                assert page.locator("#minimumGrid .minimum-card").count() == 3
                assert not page.locator("#searchField").is_visible()
                assert not page.locator("#refurbSpecFilters").is_visible(), f"Zhuanzhuan spec filters must hide on 全部 view at {vp}"
                zz_rows = page.locator("table.refurb-table tbody tr").count()
                assert zz_rows >= 50, f"Expected >= 50 Zhuanzhuan rows across 3 categories, got {zz_rows}"
                if vp["width"] <= 760:
                    zz_overflow = page.evaluate("(() => { const el = document.getElementById('priceTableScroll'); return el.scrollWidth > el.clientWidth + 1; })()")
                    assert not zz_overflow, f"Zhuanzhuan table overflows horizontally on mobile {vp}"
                    assert page.locator("table.refurb-table .refurb-mobile-local").first.is_visible()
                    assert page.locator("table.refurb-table .refurb-mobile-buy").first.is_visible()
                if vp["width"] == 1440:
                    # Verify '#' rank header stays sticky when scrolling vertically
                    rank_style = page.evaluate("(() => { const th = document.querySelector('table.refurb-table th.rank-head'); const cs = getComputedStyle(th); return { position: cs.position, top: cs.top }; })()")
                    assert rank_style["position"] == "sticky" and rank_style["top"] == "0px", f"Expected sticky rank header on #zhuanzhuan, got {rank_style}"
                    th_before = page.locator("table.refurb-table th.rank-head").bounding_box()
                    page.evaluate("document.getElementById('priceTableScroll').scrollTop = 300")
                    page.wait_for_timeout(150)
                    th_after = page.locator("table.refurb-table th.rank-head").bounding_box()
                    assert th_before and th_after and abs(th_before["y"] - th_after["y"]) < 2.0, f"Rank header moved on vertical scroll: {th_before} -> {th_after}"
                    page.evaluate("document.getElementById('priceTableScroll').scrollTop = 0")

                    page.get_by_role("button", name="💻 Mac mini", exact=True).click()
                    assert page.locator("#refurbSpecFilters").is_visible()
                    assert page.locator("#refurbPrimaryLabel").inner_text().strip() == "芯片"
                    page.get_by_role("button", name="📱 Pixel 手机", exact=True).click()
                    assert page.locator("#refurbPrimaryLabel").inner_text().strip() == "机型"
                    assert page.locator("#refurbSecondaryLabel").inner_text().strip() == "容量"
                    page.get_by_role("button", name="🖥️ 微软 Surface", exact=True).click()
                    assert page.locator("#refurbPrimaryLabel").inner_text().strip() == "机型"
                    page.get_by_role("button", name="全部（Mac mini + Pixel + Surface）", exact=True).click()
                    assert not page.locator("#refurbSpecFilters").is_visible()
                    page.locator("table.refurb-table .refurb-model-btn").first.click()
                    zz_detail = page.locator("#detailBody").inner_text()
                    assert "商品 ID" in zz_detail and "三币种参考" in zz_detail
                    page.locator("#closeDetailsBtn").click()

                page.close()
            browser.close()
    finally:
        srv.shutdown()
        shutil.rmtree(tmpdir, ignore_errors=True)

    # Filter expected intentional 401 console error from wrong password test
    unexpected_console = [m for m in console_errors if "401" not in m]
    assert not unexpected_console, f"Unexpected console errors: {unexpected_console}"
    assert not page_errors, f"Uncaught page errors: {page_errors}"
    print("PLAYWRIGHT QA PASSED: 1440px, 903px, 390px viewports across all 16 tabs (incl. Zhuanzhuan MCP, Apple/Surface/Pixel Refurbished, HBO Max, Claude & 23-country Apple Gift Cards).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
