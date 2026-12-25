import copy
import json
import unittest

from collector.history_ledger import empty_ledger
from collector.publisher import LEDGER_PATH, PUBLISHED_PATH, build_published_snapshot, empty_overrides


class PublisherAndMigrationTests(unittest.TestCase):
    def test_migrated_published_json_integrity_and_tr_flag(self):
        pub = json.loads(PUBLISHED_PATH.read_text(encoding="utf-8"))
        self.assertEqual(pub["schemaVersion"], 2)
        self.assertLess(PUBLISHED_PATH.stat().st_size, 15 * 1024 * 1024)
        self.assertTrue(LEDGER_PATH.is_file())

        cg = pub["products"]["chatgpt"]
        self.assertEqual(len(cg["countries"]), 210)
        tr_cg = next(r for r in cg["countries"] if r["code"] == "TR")
        bs_cg = next(r for r in cg["countries"] if r["code"] == "BS")
        # TR & BS ChatGPT go are tax-inclusive -> included as status=ok with tax='inclusive'
        self.assertEqual(tr_cg["web"]["cells"]["go"]["status"], "ok")
        self.assertEqual(tr_cg["web"]["cells"]["go"]["amount"], 6.0)
        self.assertEqual(tr_cg["web"]["cells"]["go"]["tax"], "inclusive")
        self.assertTrue(tr_cg["web"]["cells"]["go"]["taxInclusive"])
        self.assertEqual(bs_cg["web"]["cells"]["go"]["status"], "ok")
        self.assertEqual(bs_cg["web"]["cells"]["go"]["amount"], 7.25)
        self.assertEqual(bs_cg["web"]["cells"]["go"]["tax"], "inclusive")
        self.assertEqual(bs_cg["web"]["cells"]["plus"]["tax"], "exclusive")
        self.assertEqual(tr_cg["apple"]["cells"]["plus"]["amount"], 999.99)
        self.assertEqual(cg["applePlans"], ["go", "plus", "plusAnnual", "pro100", "pro200", "pro500"])
        self.assertEqual(tr_cg["apple"]["cells"]["plusAnnual"]["status"], "ok")
        self.assertEqual(tr_cg["apple"]["cells"]["plusAnnual"]["amount"], 9999.99)
        self.assertEqual(tr_cg["apple"]["cells"]["plusAnnual"]["period"], "year")
        us_cg = next(r for r in cg["countries"] if r["code"] == "US")
        self.assertEqual(us_cg["apple"]["cells"]["plusAnnual"]["amount"], 200.0)
        self.assertEqual(us_cg["apple"]["cells"]["plusAnnual"]["period"], "year")
        plus_annual_ok = sum(
            1 for r in cg["countries"]
            if (r.get("apple", {}).get("cells", {}).get("plusAnnual") or {}).get("status") == "ok"
        )
        self.assertGreaterEqual(plus_annual_ok, 140)

        gu = pub["products"]["google_ultra"]
        self.assertEqual(len(gu["countries"]), 199)
        # Invariant: every same-currency Apple cell < 65% of web must be flagged suspect & excluded from min cards
        for row in gu["countries"]:
            for plan in ("ultra5x", "ultra20x"):
                w = row.get("web", {}).get("cells", {}).get(plan, {})
                a = row.get("apple", {}).get("cells", {}).get(plan, {})
                if (
                    w.get("status") == "ok"
                    and a.get("status") == "ok"
                    and w.get("currency") == a.get("currency")
                    and w.get("amount")
                    and a.get("amount")
                    and not a.get("manualOverride")
                ):
                    is_suspect = (a["amount"] / w["amount"]) < 0.65
                    self.assertEqual(bool(a.get("suspectGrandfathered")), is_suspect, f"{row['code']} {plan}")
                    if is_suspect:
                        self.assertTrue(a.get("excludeFromMinCard"), f"{row['code']} {plan}")

        # Cross-currency Ghana / Iraq / Kenya remain NOT flagged
        for cc in ("GH", "IQ", "KE"):
            row = next(r for r in gu["countries"] if r["code"] == cc)
            for cell in row["apple"]["cells"].values():
                if cell.get("status") == "ok":
                    self.assertFalse(cell.get("suspectGrandfathered"))

        # Claude App Store snapshot integrity (zero-proxy, 175 Apple storefronts, 4 plans)
        cl = pub["products"]["claude"]
        self.assertTrue(cl.get("appleOnly"))
        self.assertEqual(cl["plans"], ["proMonthly", "proAnnual", "maxMonthly", "ultraMonthly"])
        self.assertEqual(len(cl["countries"]), 175)
        self.assertEqual(cl["summary"]["errorCells"], 0)
        self.assertGreaterEqual(cl["summary"]["validRegions"], 160)
        self.assertGreaterEqual(cl["summary"]["appleValidCells"], 600)
        us_cl = next(r for r in cl["countries"] if r["code"] == "US")
        self.assertEqual(us_cl["proxy"]["status"], "skipped")
        self.assertEqual(us_cl["apple"]["cells"]["proMonthly"]["period"], "month")
        self.assertEqual(us_cl["apple"]["cells"]["proAnnual"]["period"], "year")
        cn_cl = next(r for r in cl["countries"] if r["code"] == "CN")
        self.assertTrue(cn_cl["excluded"])

        # Disney+ snapshot integrity
        dp = pub["products"]["disney_plus"]
        self.assertEqual(len(dp["countries"]), 101)
        self.assertEqual(dp["summary"]["errorRegions"], 0)
        self.assertGreaterEqual(dp["summary"]["totalPlans"], 200)
        for row in dp["countries"]:
            amounts = [p["amount"] for p in row["plans"]]
            self.assertEqual(amounts, sorted(amounts), f"Disney+ {row['code']} not sorted ascending")

        # Netflix snapshot integrity
        nf = pub["products"]["netflix"]
        self.assertEqual(len(nf["countries"]), 212)
        self.assertEqual(nf["summary"]["errorRegions"], 0)
        self.assertGreaterEqual(nf["summary"]["validRegions"], 205)
        self.assertGreaterEqual(nf["summary"]["totalPlans"], 680)
        for row in nf["countries"]:
            if row.get("excluded"):
                continue
            self.assertGreaterEqual(len(row["plans"]), 3, f"Netflix {row['code']} has fewer than 3 plans")
            amounts = [p["amount"] for p in row["plans"]]
            self.assertEqual(amounts, sorted(amounts), f"Netflix {row['code']} not sorted ascending")

        # HBO Max snapshot integrity
        hbo = pub["products"]["hbo_max"]
        self.assertEqual(hbo["summary"]["errorRegions"], 0)
        self.assertGreaterEqual(hbo["summary"]["validRegions"], 120)
        self.assertGreaterEqual(hbo["summary"]["totalPlans"], 300)
        for row in hbo["countries"]:
            if row.get("excluded"):
                continue
            amounts = [p["amount"] for p in row["plans"]]
            self.assertEqual(amounts, sorted(amounts), f"HBO Max {row['code']} not sorted ascending")
        us_hbo = next(r for r in hbo["countries"] if r["code"] == "US")
        self.assertEqual([p["amount"] for p in us_hbo["plans"]], [10.99, 18.49, 21.99, 22.99, 34.99])
        br_hbo = next(r for r in hbo["countries"] if r["code"] == "BR")
        self.assertEqual(br_hbo["plans"][0]["amount"], 36.9)
        gb_hbo = next(r for r in hbo["countries"] if r["code"] == "GB")
        self.assertNotIn(30.99, [p["amount"] for p in gb_hbo["plans"]])
        mm_hbo = next(r for r in hbo["countries"] if r["code"] == "MM")
        self.assertEqual([p["amount"] for p in mm_hbo["plans"]], [4.99, 7.49])

        # The X Subscription snapshot integrity
        xs = pub["products"]["x_subscription"]
        self.assertEqual(len(xs["countries"]), 212)
        self.assertLessEqual(xs["summary"]["errorCells"], 50)
        self.assertGreaterEqual(xs["summary"]["validRegions"], 180)
        self.assertGreaterEqual(xs["summary"]["webValidCells"], 900)
        self.assertGreaterEqual(xs["summary"]["appleValidCells"], 840)
        us_x = next(r for r in xs["countries"] if r["code"] == "US")
        self.assertEqual(us_x["web"]["cells"]["premiumAnnual"]["period"], "year")
        self.assertEqual(us_x["apple"]["cells"]["premiumAnnual"]["period"], "year")

        # iCloud+ snapshot integrity (all 5 tiers, 175 regions)
        ic = pub["products"]["icloud_plus"]
        self.assertEqual(ic["plans"], ["gb50", "gb200", "tb2", "tb6", "tb12"])
        self.assertEqual(len(ic["countries"]), 175)
        self.assertEqual(ic["summary"]["validRegions"], 175)
        self.assertEqual(ic["summary"]["webValidCells"], 875)
        de_ic = next(r for r in ic["countries"] if r["code"] == "DE")
        self.assertEqual(de_ic["web"]["cells"]["gb200"]["amount"], 2.99)
        self.assertEqual(de_ic["web"]["cells"]["gb200"]["currency"], "EUR")
        bg_ic = next(r for r in ic["countries"] if r["code"] == "BG")
        self.assertEqual(bg_ic["web"]["cells"]["gb50"]["currency"], "BGN")
        self.assertIn("BGN", pub["fx"]["rates"])

        # Apple Music Family snapshot integrity (standalone 76 + iCloud+ discount ~94+)
        am = pub["products"]["apple_music"]
        self.assertEqual(am["plans"], ["musicFamily", "icloudMusicFamily"])
        fam_ok = sum(
            1 for r in am["countries"]
            if not r.get("excluded") and r["web"]["cells"]["musicFamily"]["status"] == "ok"
        )
        disc_ok = sum(
            1 for r in am["countries"]
            if not r.get("excluded") and r["web"]["cells"]["icloudMusicFamily"]["status"] == "ok"
        )
        self.assertGreaterEqual(fam_ok, 70)
        self.assertGreaterEqual(disc_ok, 90)
        la_am = next(r for r in am["countries"] if r["code"] == "LA")
        self.assertNotEqual(la_am["web"]["cells"]["musicFamily"]["status"], "ok")

        # Apple One snapshot integrity (30 priced Family, 16 Premier, 13 confirmed no-web-page + 59 existing-only excluded)
        ao = pub["products"]["apple_one"]
        self.assertEqual(ao["plans"], ["oneFamily", "onePremier"])
        ao_disp = [r for r in ao["countries"] if not r.get("excluded")]
        ao_excl = [r for r in ao["countries"] if r.get("excluded")]
        self.assertEqual(len(ao_disp), 30)
        self.assertEqual(
            sum(1 for r in ao_disp if r["web"]["cells"]["oneFamily"]["status"] == "ok"),
            30,
        )
        self.assertEqual(
            sum(1 for r in ao_disp if r["web"]["cells"]["onePremier"]["status"] == "ok"),
            16,
        )
        self.assertEqual(
            sum(1 for r in ao_excl if r.get("excludeCategory") == "no_web_page"),
            13,
        )
        self.assertEqual(
            sum(1 for r in ao_excl if r.get("excludeCategory") == "existing_only"),
            59,
        )

        # Apple official direct-sale IAP-usable Gift Cards integrity (23 countries + 9 hardware-only traps)
        gc = pub["products"]["apple_gift_cards"]
        self.assertTrue(gc.get("webOnly"))
        self.assertEqual(len(gc["countries"]), 23)
        self.assertEqual(len(gc["hardwareOnlyCountries"]), 9)
        gc_codes = {r["code"] for r in gc["countries"]}
        hw_codes = {r["code"] for r in gc["hardwareOnlyCountries"]}
        for must_have in ("US", "CA", "JP", "AU", "GB", "DE", "FR", "CH", "PL", "AE", "SA"):
            self.assertIn(must_have, gc_codes)
        for must_exclude in ("HK", "TW", "NZ", "MY", "TH", "PH", "CZ", "HU", "CL"):
            self.assertNotIn(must_exclude, gc_codes)
            self.assertIn(must_exclude, hw_codes)
        for r in gc["countries"]:
            self.assertTrue(r["buyUrl"].startswith("https://www.apple.com/"))
            self.assertIn("/shop/buy-giftcard/giftcard", r["buyUrl"])

        # Apple Certified Refurbished Mac mini (6 regions) + JP iPhone snapshot integrity
        rf = pub["products"]["apple_refurbished"]
        self.assertTrue(rf.get("webOnly"))
        self.assertEqual([r["code"] for r in rf["macMini"]["regions"]], ["JP", "KR", "SG", "TW", "HK", "US"])
        self.assertEqual(rf["summary"]["macMiniRegions"], 6)
        self.assertEqual(rf["summary"]["errorRegions"], 0)
        rates = pub["fx"]["rates"]
        for bucket in (rf["macMini"]["items"], rf["iphoneJp"]["items"]):
            eurs = [it["amount"] / rates[it["currency"]]["rate"] for it in bucket]
            self.assertEqual(eurs, sorted(eurs), "Refurbished items must be sorted ascending by EUR")

        # Zhuanzhuan MCP live snapshot integrity (Mac mini + Pixel + Surface)
        zz = pub["products"]["zhuanzhuan_mcp"]
        self.assertTrue(zz.get("webOnly"))
        self.assertGreaterEqual(zz["summary"]["totalItems"], 100)
        self.assertGreater(zz["summary"]["macMiniCount"], 0)
        self.assertGreater(zz["summary"]["pixelCount"], 0)
        self.assertGreater(zz["summary"]["surfaceCount"], 0)
        self.assertGreater(zz["summary"]["detailLoadedCount"], 0)
        zz_prices = [
            float(it["promoPrice"])
            if (isinstance(it.get("promoPrice"), (int, float)) and 0 < float(it["promoPrice"]) < float(it["amount"]))
            else float(it["amount"])
            for it in zz["items"]
        ]
        self.assertEqual(zz_prices, sorted(zz_prices), "Zhuanzhuan items must be sorted ascending by post-coupon CNY")

    def test_manual_override_clears_tr_suspect_and_retains_raw_observed(self):
        pub = json.loads(PUBLISHED_PATH.read_text(encoding="utf-8"))
        products = copy.deepcopy(pub["products"])
        # Inject deterministic grandfathered amount while preserving verified cell metadata
        tr_row = next(r for r in products["google_ultra"]["countries"] if r["code"] == "TR")
        tr_row["web"]["cells"]["ultra5x"]["amount"] = 4749.99
        tr_row["web"]["cells"]["ultra5x"]["currency"] = "TRY"
        tr_row["apple"]["cells"]["ultra5x"]["amount"] = 1989.99
        tr_row["apple"]["cells"]["ultra5x"]["currency"] = "TRY"
        tr_row["apple"]["cells"]["ultra5x"].pop("manualOverride", None)
        overrides = empty_overrides()
        overrides["entries"]["google_ultra:TR:apple:ultra5x"] = {
            "product": "google_ultra",
            "country": "TR",
            "channel": "apple",
            "plan": "ultra5x",
            "currency": "TRY",
            "amount": 4749.99,
            "note": "Test manual calibration",
            "updatedAt": "2026-11-21T15:00:00+00:00",
        }
        rebuilt = build_published_snapshot(
            products,
            ledger=empty_ledger(),
            overrides=overrides,
            fx=pub["fx"],
            update_apple_ledger_for=set(),
        )
        tr_apple_5x = next(r for r in rebuilt["products"]["google_ultra"]["countries"] if r["code"] == "TR")["apple"]["cells"]["ultra5x"]
        self.assertTrue(tr_apple_5x["manualOverride"])
        self.assertEqual(tr_apple_5x["amount"], 4749.99)
        self.assertFalse(tr_apple_5x["suspectGrandfathered"])
        self.assertFalse(tr_apple_5x["excludeFromMinCard"])
        self.assertEqual(tr_apple_5x["rawObserved"]["amount"], 1989.99)

        # Claude proAnnual override keeps period == "year"
        cl_overrides = empty_overrides()
        cl_overrides["entries"]["claude:US:apple:proAnnual"] = {
            "product": "claude",
            "country": "US",
            "channel": "apple",
            "plan": "proAnnual",
            "currency": "USD",
            "amount": 219.99,
            "note": "Test Claude annual calibration",
            "updatedAt": "2026-12-16T10:00:00+00:00",
        }
        rebuilt_cl = build_published_snapshot(
            products,
            ledger=empty_ledger(),
            overrides=cl_overrides,
            fx=pub["fx"],
            update_apple_ledger_for=set(),
        )
        us_cl_ann = next(r for r in rebuilt_cl["products"]["claude"]["countries"] if r["code"] == "US")["apple"]["cells"]["proAnnual"]
        self.assertTrue(us_cl_ann["manualOverride"])
        self.assertEqual(us_cl_ann["amount"], 219.99)
        self.assertEqual(us_cl_ann["period"], "year")

        # ChatGPT plusAnnual override keeps period == "year" (even though plusAnnual is apple-only)
        cg_overrides = empty_overrides()
        cg_overrides["entries"]["chatgpt:US:apple:plusAnnual"] = {
            "product": "chatgpt",
            "country": "US",
            "channel": "apple",
            "plan": "plusAnnual",
            "currency": "USD",
            "amount": 199.0,
            "note": "Test ChatGPT Plus annual calibration",
            "updatedAt": "2026-12-21T11:50:00+00:00",
        }
        rebuilt_cg = build_published_snapshot(
            products,
            ledger=empty_ledger(),
            overrides=cg_overrides,
            fx=pub["fx"],
            update_apple_ledger_for=set(),
        )
        us_cg_ann = next(r for r in rebuilt_cg["products"]["chatgpt"]["countries"] if r["code"] == "US")["apple"]["cells"]["plusAnnual"]
        self.assertTrue(us_cg_ann["manualOverride"])
        self.assertEqual(us_cg_ann["amount"], 199.0)
        self.assertEqual(us_cg_ann["period"], "year")


if __name__ == "__main__":
    unittest.main()
