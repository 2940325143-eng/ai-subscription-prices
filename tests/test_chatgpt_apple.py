import json
import unittest

from collector import chatgpt_apple


class ChatGPTAppleTests(unittest.TestCase):
    def test_triple_candidate_isolates_annual_and_picks_highest_monthly(self):
        candidates = [
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$19.99", "amount": 19.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$24.99", "amount": 24.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$249.99", "amount": 249.99, "currency": "USD"},
        ]
        cell, annotated = chatgpt_apple.select_plan_candidates(candidates, "plus", currency="USD")
        self.assertEqual(cell["status"], "ok")
        self.assertEqual(cell["amount"], 24.99)
        self.assertEqual(cell["evidence"]["excludedAnnualPrices"], [249.99])
        self.assertEqual(cell["evidence"]["supersededGrandfatheredPrices"], [19.99])
        gf = [c for c in annotated if c["amount"] == 19.99][0]
        self.assertTrue(gf.get("excludedAsGrandfathered"))
        ann = [c for c in annotated if c["amount"] == 249.99][0]
        self.assertTrue(ann.get("excludedAsAnnual"))

    def test_standard_monthly_annual_pair_tj_borderline_8_7x(self):
        # Verified real TJ ratio = 200.0 / 22.99 = 8.699 >= 8.5
        candidates = [
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$22.99", "amount": 22.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$200.00", "amount": 200.0, "currency": "USD"},
        ]
        cell, _ = chatgpt_apple.select_plan_candidates(candidates, "plus", currency="USD")
        self.assertEqual(cell["amount"], 22.99)
        self.assertEqual(cell["evidence"]["excludedAnnualPrices"], [200.0])

    def test_explicit_annual_and_promo_excluded(self):
        candidates = [
            {"sourceProductName": "ChatGPT Plus Intro Offer", "displayPrice": "$9.99", "amount": 9.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$19.99", "amount": 19.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus Annual", "displayPrice": "$199.99", "amount": 199.99, "currency": "USD"},
        ]
        cell, annotated = chatgpt_apple.select_plan_candidates(candidates, "plus", currency="USD")
        self.assertEqual(cell["amount"], 19.99)
        self.assertEqual(sum(1 for c in annotated if c.get("isPromotional")), 1)
        self.assertEqual(sum(1 for c in annotated if c.get("isAnnual")), 1)
        annual_cell, annual_annotated = chatgpt_apple.select_plus_annual_candidate(
            candidates, currency="USD", plus_cell=cell, annotated_plus=annotated
        )
        self.assertEqual(annual_cell["status"], "ok")
        self.assertEqual(annual_cell["period"], "year")
        self.assertEqual(annual_cell["amount"], 199.99)
        self.assertEqual(annual_cell["priceScope"], "apple_public_annual_iap")
        self.assertIsNone(annual_cell.get("isAnnual"))
        self.assertEqual(sum(1 for c in annual_annotated if c.get("excludedAsMonthly")), 1)

    def test_plus_annual_multiple_prefers_highest_new_price(self):
        candidates = [
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$19.99", "amount": 19.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$199.99", "amount": 199.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$229.00", "amount": 229.0, "currency": "USD"},
        ]
        annual_cell, annual_annotated = chatgpt_apple.select_plus_annual_candidate(candidates, currency="USD")
        self.assertEqual(annual_cell["status"], "ok")
        self.assertEqual(annual_cell["amount"], 229.0)
        self.assertEqual(annual_cell["evidence"]["supersededGrandfatheredPrices"], [199.99])
        self.assertEqual(annual_cell["evidence"]["monthlyReferenceAmount"], 19.99)
        gf = [c for c in annual_annotated if c["amount"] == 199.99][0]
        self.assertTrue(gf.get("excludedAsGrandfathered"))
        winner_entry = [c for c in annual_annotated if c["amount"] == 229.0][0]
        self.assertFalse(winner_entry.get("excludedAsAnnual"))

    def test_plus_annual_single_unlabeled_sku_stays_pending(self):
        candidates = [
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$19.99", "amount": 19.99, "currency": "USD"},
        ]
        annual_cell, _ = chatgpt_apple.select_plus_annual_candidate(candidates, currency="USD")
        self.assertEqual(annual_cell["status"], "pending")
        self.assertIsNone(annual_cell["amount"])

    def test_plus_annual_only_explicit_annual_without_monthly(self):
        candidates = [
            {"sourceProductName": "ChatGPT Plus Annual", "displayPrice": "$200.00", "amount": 200.0, "currency": "USD"},
        ]
        plus_cell, plus_ann = chatgpt_apple.select_plan_candidates(candidates, "plus", currency="USD")
        self.assertEqual(plus_cell["status"], "pending")
        annual_cell, _ = chatgpt_apple.select_plus_annual_candidate(
            candidates, currency="USD", plus_cell=plus_cell, annotated_plus=plus_ann
        )
        self.assertEqual(annual_cell["status"], "ok")
        self.assertEqual(annual_cell["amount"], 200.0)
        self.assertEqual(annual_cell["period"], "year")

    def test_plus_annual_ignores_multi_month_other(self):
        candidates = [
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$19.99", "amount": 19.99, "currency": "USD"},
            {"sourceProductName": "ChatGPT Plus", "displayPrice": "$59.99", "amount": 59.99, "currency": "USD", "sourcePeriod": "3 months"},
        ]
        plus_cell, plus_ann = chatgpt_apple.select_plan_candidates(candidates, "plus", currency="USD")
        self.assertEqual(plus_cell["amount"], 19.99)
        annual_cell, _ = chatgpt_apple.select_plus_annual_candidate(
            candidates, currency="USD", plus_cell=plus_cell, annotated_plus=plus_ann
        )
        self.assertEqual(annual_cell["status"], "pending")

    def test_modern_pro_100_preferred_over_legacy_5x(self):
        candidates = [
            {"sourceProductName": "ChatGPT Pro 5x", "displayPrice": "$80.00", "amount": 80.0, "currency": "USD"},
            {"sourceProductName": "ChatGPT Pro 100", "displayPrice": "$100.00", "amount": 100.0, "currency": "USD"},
        ]
        cell, _ = chatgpt_apple.select_plan_candidates(candidates, "pro100", currency="USD")
        self.assertEqual(cell["amount"], 100.0)
        self.assertEqual(cell["sourceProductName"], "ChatGPT Pro 100")

    def test_parse_storefront_serialized_json_tr_currency(self):
        payload = {
            "offers": [
                {"$kind": "textPair", "leadingText": "ChatGPT Go", "trailingText": "₺249,99"},
                {"$kind": "textPair", "leadingText": "ChatGPT Plus", "trailingText": "₺999,99"},
                {"$kind": "textPair", "leadingText": "ChatGPT Plus", "trailingText": "₺9.999,99"},
                {"$kind": "textPair", "leadingText": "ChatGPT Pro 100", "trailingText": "₺5.299,99"},
                {"$kind": "textPair", "leadingText": "ChatGPT Pro 200", "trailingText": "₺9.999,99"},
                {"$kind": "textPair", "leadingText": "ChatGPT Pro 500", "trailingText": "₺26.499,00"},
            ]
        }
        html = f'<script>"priceCurrency":"TRY"</script><script id="serialized-server-data">{json.dumps(payload)}</script>'
        parsed = chatgpt_apple.parse_storefront(
            html, country="TR", source_url="https://apps.apple.com/tr/app/chatgpt/id6448311069"
        )
        self.assertEqual(parsed["currency"], "TRY")
        self.assertEqual(parsed["cells"]["go"]["amount"], 249.99)
        self.assertEqual(parsed["cells"]["plus"]["amount"], 999.99)
        self.assertEqual(parsed["cells"]["plusAnnual"]["status"], "ok")
        self.assertEqual(parsed["cells"]["plusAnnual"]["amount"], 9999.99)
        self.assertEqual(parsed["cells"]["plusAnnual"]["period"], "year")
        self.assertEqual(parsed["cells"]["plusAnnual"]["priceScope"], "apple_public_annual_iap")
        self.assertEqual(parsed["cells"]["pro100"]["amount"], 5299.99)
        self.assertEqual(parsed["cells"]["pro200"]["amount"], 9999.99)
        self.assertEqual(parsed["cells"]["pro500"]["amount"], 26499.0)


if __name__ == "__main__":
    unittest.main()
