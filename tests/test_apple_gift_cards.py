import unittest

from collector import apple_gift_cards


class AppleGiftCardsTests(unittest.TestCase):
    def test_parse_unified_apple_gift_card(self):
        html = """
        <html><body>
          <h1>Buy Apple Gift Card</h1>
          <p>Use it to shop the App Store, Apple TV, Apple Music, iTunes, Apple Arcade, and apple.com.</p>
          <span class="giftcard-amount visuallyhidden">25</span>
          <span class="giftcard-amount visuallyhidden">50</span>
          <script>{"partNumber":"D7981LL/A","currencyCode":"USD","minAmt":10,"maxAmt":2000}</script>
        </body></html>
        """
        res = apple_gift_cards.parse_buy_page(
            html,
            final_url="https://www.apple.com/shop/buy-giftcard/giftcard",
        )
        self.assertTrue(res["iapUsable"])
        self.assertFalse(res["hardwareOnly"])
        self.assertEqual(res["cardKind"], "apple_gift_card")
        self.assertEqual(res["currency"], "USD")
        self.assertEqual(res["minAmount"], 10)
        self.assertEqual(res["maxAmount"], 2000)
        self.assertEqual(res["presets"], [25, 50])

    def test_parse_hardware_only_apple_store_gift_card_rejected(self):
        html = """
        <html><body>
          <h1>Buy Apple Store Gift Card by Email</h1>
          <p>Note that Apple Store Gift Cards can be redeemed on the Apple Online Store and not on the iTunes Music Store or the App Store.</p>
          <script>{"partNumber":"ME067HK/A","currencyCode":"HKD"}</script>
        </body></html>
        """
        res = apple_gift_cards.parse_buy_page(
            html,
            final_url="https://www.apple.com/hk/shop/buy-giftcard/giftcard",
        )
        self.assertFalse(res["iapUsable"])
        self.assertTrue(res["hardwareOnly"])
        self.assertEqual(res["cardKind"], "apple_store_hardware_only")


if __name__ == "__main__":
    unittest.main()
