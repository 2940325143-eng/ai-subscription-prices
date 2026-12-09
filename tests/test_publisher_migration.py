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

        # The X Subscription snapshot integrity
        xs = pub["products"]["x_subscription"]
        self.assertEqual(len(xs["countries"]), 212)
        self.assertEqual(xs["summary"]["errorCells"], 0)
        self.assertGreaterEqual(xs["summary"]["validRegions"], 180)
        self.assertGreaterEqual(xs["summary"]["webValidCells"], 900)
        self.assertGreaterEqual(xs["summary"]["appleValidCells"], 840)
        us_x = next(r for r in xs["countries"] if r["code"] == "US")
        self.assertEqual(us_x["web"]["cells"]["premiumAnnual"]["period"], "year")
        self.assertEqual(us_x["apple"]["cells"]["premiumAnnual"]["period"], "year")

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


if __name__ == "__main__":
    unittest.main()
