import json
import unittest

from collector import claude_apple


def _make_app_store_html(currency: str, pairs: list[dict]) -> str:
    payload = {
        "data": [
            {
                "$kind": "textPair",
                "leadingText": p["name"],
                "trailingText": p["price"],
                **({"subscriptionPeriod": p["period"]} if "period" in p else {}),
                **({"productId": p["productId"]} if "productId" in p else {}),
            }
            for p in pairs
        ]
    }
    return (
        f'<html><head><script type="application/ld+json">{{"priceCurrency":"{currency}"}}</script></head>'
        f'<body><script id="serialized-server-data" type="application/json">{json.dumps(payload)}</script></body></html>'
    )


class ClaudeAppleCollectorTests(unittest.TestCase):
    def test_identifies_all_four_plans(self):
        self.assertEqual(claude_apple.identify_product_plan("Claude Pro - Monthly"), "proMonthly")
        self.assertEqual(claude_apple.identify_product_plan("Claude Pro - Annual"), "proAnnual")
        self.assertEqual(claude_apple.identify_product_plan("Claude Max - Monthly"), "maxMonthly")
        self.assertEqual(claude_apple.identify_product_plan("Claude Ultra - Monthly"), "ultraMonthly")
        self.assertEqual(claude_apple.identify_product_plan("Claude Max 20x - Monthly"), "ultraMonthly")
        self.assertEqual(claude_apple.identify_product_plan("Claude Pro (Yearly)"), "proAnnual")
        self.assertIsNone(claude_apple.identify_product_plan("Seller"))
        self.assertIsNone(claude_apple.identify_product_plan("Claude Team"))

    def test_parses_all_four_tiers_and_preserves_annual_period(self):
        html = _make_app_store_html(
            "USD",
            [
                {"name": "Claude Pro - Monthly", "price": "$20.00"},
                {"name": "Claude Pro - Annual", "price": "$214.99"},
                {"name": "Claude Max - Monthly", "price": "$124.99"},
                {"name": "Claude Ultra - Monthly", "price": "$249.99"},
            ],
        )
        parsed = claude_apple.parse_storefront(
            html,
            country="US",
            source_url="https://apps.apple.com/us/app/claude-by-anthropic/id6473753684",
        )
        self.assertEqual(parsed["currency"], "USD")
        self.assertEqual(parsed["cells"]["proMonthly"]["amount"], 20.0)
        self.assertEqual(parsed["cells"]["proMonthly"]["period"], "month")
        self.assertEqual(parsed["cells"]["proAnnual"]["amount"], 214.99)
        self.assertEqual(parsed["cells"]["proAnnual"]["period"], "year")
        self.assertEqual(parsed["cells"]["maxMonthly"]["amount"], 124.99)
        self.assertEqual(parsed["cells"]["maxMonthly"]["period"], "month")
        self.assertEqual(parsed["cells"]["ultraMonthly"]["amount"], 249.99)
        self.assertEqual(parsed["cells"]["ultraMonthly"]["period"], "month")
        self.assertEqual(parsed["unmatchedClaudePairs"], [])

    def test_duplicate_same_name_picks_highest_new_price_and_marks_grandfathered(self):
        html = _make_app_store_html(
            "TRY",
            [
                {"name": "Claude Pro - Monthly", "price": "₺699,99"},
                {"name": "Claude Pro - Monthly", "price": "₺999,99"},
                {"name": "Claude Pro - Monthly (Intro Offer)", "price": "₺299,99"},
                {"name": "Claude Pro - Annual", "price": "₺8.999,99"},
                {"name": "Claude Pro - Annual", "price": "₺11.999,99"},
                {"name": "Claude Max - Monthly", "price": "₺6.999,99"},
                {"name": "Claude Ultra - Monthly", "price": "₺12.999,99"},
            ],
        )
        parsed = claude_apple.parse_storefront(
            html,
            country="TR",
            source_url="https://apps.apple.com/tr/app/claude-by-anthropic/id6473753684",
        )
        pro_m = parsed["cells"]["proMonthly"]
        self.assertEqual(pro_m["amount"], 999.99)
        self.assertEqual(pro_m["evidence"]["supersededGrandfatheredPrices"], [699.99])
        grandfathered = [c for c in pro_m["candidates"] if c.get("excludedAsGrandfathered")]
        promos = [c for c in pro_m["candidates"] if c.get("isPromotional")]
        self.assertEqual(len(grandfathered), 1)
        self.assertEqual(grandfathered[0]["amount"], 699.99)
        self.assertEqual(len(promos), 1)

        pro_a = parsed["cells"]["proAnnual"]
        self.assertEqual(pro_a["amount"], 11999.99)
        self.assertEqual(pro_a["period"], "year")
        self.assertEqual(pro_a["evidence"]["supersededGrandfatheredPrices"], [8999.99])

    def test_isolates_unlabeled_annual_on_monthly_tier(self):
        html = _make_app_store_html(
            "USD",
            [
                {"name": "Claude Pro", "price": "$20.00"},
                {"name": "Claude Pro", "price": "$214.99"},
            ],
        )
        parsed = claude_apple.parse_storefront(
            html,
            country="US",
            source_url="https://apps.apple.com/us/app/claude-by-anthropic/id6473753684",
        )
        pro_m = parsed["cells"]["proMonthly"]
        self.assertEqual(pro_m["amount"], 20.0)
        self.assertEqual(pro_m["evidence"]["excludedAnnualPrices"], [214.99])

    def test_fetch_country_handles_404_and_cross_region_redirect(self):
        class FakeResp:
            def __init__(self, status_code, url, text=""):
                self.status_code = status_code
                self.url = url
                self.text = text
                self.headers = {}

        class FakeSession404:
            def get(self, url, **kwargs):
                return FakeResp(404, url)

        res_404 = claude_apple.fetch_country("CN", session=FakeSession404())
        self.assertEqual(res_404["status"], "unavailable")
        self.assertTrue(res_404["availabilityConfirmed"])
        self.assertEqual(res_404["cells"]["proMonthly"]["status"], "unavailable")

        class FakeSessionRedirect:
            def get(self, url, **kwargs):
                return FakeResp(200, "https://apps.apple.com/us/app/claude-by-anthropic/id6473753684", "<html></html>")

        res_redir = claude_apple.fetch_country("BD", session=FakeSessionRedirect())
        self.assertEqual(res_redir["status"], "pending")
        self.assertEqual(res_redir["finalStorefront"], "US")
        self.assertEqual(res_redir["cells"]["proMonthly"]["status"], "pending")


if __name__ == "__main__":
    unittest.main()
