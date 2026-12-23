import json
import unittest

from collector import apple_refurbished


class AppleRefurbishedTests(unittest.TestCase):
    def test_parse_mac_mini_filters_non_mini_and_extracts_specs(self):
        payload = {
            "tiles": [
                {
                    "lob": "mac",
                    "partNumber": "MU9D3KH/A",
                    "title": "리퍼비쉬 Mac mini Apple M4 칩 모델(10코어 CPU 및 10코어 GPU), 기가비트 이더넷",
                    "productDetailsUrl": "/kr/shop/product/mu9d3kh/a/mac-mini?fnode=secret123",
                    "filters": {
                        "dimensions": {
                            "refurbClearModel": "macmini",
                            "tsMemorySize": "16gb",
                            "dimensionCapacity": "256gb",
                            "dimensionColor": "silver",
                            "dimensionRelYear": "2024",
                        }
                    },
                    "price": {
                        "priceCurrency": "KRW",
                        "currentPrice": {"amount": "₩1,159,000", "raw_amount": "1159000.00"},
                    },
                },
                {
                    "lob": "mac",
                    "partNumber": "G1JV8ZP/A",
                    "title": "翻新產品 Mac mini Apple M4 Pro 晶片配備 14 核心 CPU 及 20 核心 GPU、10Gb Ethernet",
                    "productDetailsUrl": "/hk-zh/shop/product/g1jv8zp/a/mac-mini?fnode=abc",
                    "filters": {
                        "dimensions": {
                            "refurbClearModel": "macmini",
                            "tsMemorySize": "48gb",
                            "dimensionCapacity": "1tb",
                            "dimensionColor": "silver",
                        }
                    },
                    "price": {
                        "priceCurrency": "HKD",
                        "currentPrice": {"amount": "HK$18,599", "raw_amount": "18599.00"},
                    },
                },
                {
                    "lob": "mac",
                    "partNumber": "FAKE1/A",
                    "title": "Refurbished 15-inch MacBook Air M4",
                    "productDetailsUrl": "/sg/shop/product/fake1/a/mba",
                    "filters": {"dimensions": {"refurbClearModel": "macbookair"}},
                    "price": {
                        "priceCurrency": "SGD",
                        "currentPrice": {"amount": "S$1,800.00", "raw_amount": "1800.00"},
                    },
                },
            ]
        }
        html = f"<script>window.REFURB_GRID_BOOTSTRAP = {json.dumps(payload, ensure_ascii=False)};</script>"
        items = apple_refurbished.parse_refurb_tiles(
            html,
            category="mac_mini",
            region=apple_refurbished.MAC_MINI_REGIONS[1],
            source_url="https://www.apple.com/kr/shop/refurbished/mac/mac-mini",
            observed_at="2026-12-22T14:00:00+00:00",
        )
        self.assertEqual(len(items), 2)
        kr_item = items[0]
        self.assertEqual(kr_item["partNumber"], "MU9D3KH/A")
        self.assertEqual(kr_item["chip"], "M4")
        self.assertEqual(kr_item["cores"], "10C/10G")
        self.assertEqual(kr_item["memory"], "16 GB")
        self.assertEqual(kr_item["storage"], "256 GB")
        self.assertEqual(kr_item["ethernet"], "千兆以太网")
        self.assertEqual(kr_item["color"], "银色")
        self.assertEqual(kr_item["amount"], 1159000.0)
        self.assertEqual(kr_item["productUrl"], "https://www.apple.com/kr/shop/product/mu9d3kh/a/mac-mini")
        self.assertNotIn("fnode=", kr_item["productUrl"])

        hk_item = items[1]
        self.assertEqual(hk_item["chip"], "M4 Pro")
        self.assertEqual(hk_item["cores"], "14C/20G")
        self.assertEqual(hk_item["memory"], "48 GB")
        self.assertEqual(hk_item["storage"], "1 TB")
        self.assertEqual(hk_item["ethernet"], "10Gb 以太网")

    def test_parse_jp_iphone_strips_fnode_and_formats_model(self):
        payload = {
            "tiles": [
                {
                    "lob": "iphone",
                    "partNumber": "FU6P3J/A",
                    "title": "iPhone\xa015 Pro\xa0Max 256GB - ブラックチタニウム（SIMフリー）[整備済製品]",
                    "productDetailsUrl": "/jp/shop/product/fu6p3j/a/iphone-15-pro-max?fnode=xyz",
                    "filters": {
                        "dimensions": {
                            "refurbClearModel": "iphone15promax",
                            "dimensionCapacity": "256gb",
                            "dimensionColor": "blacktitanium",
                        }
                    },
                    "price": {
                        "priceCurrency": "JPY",
                        "currentPrice": {"amount": "151,800円", "raw_amount": "151800.00"},
                    },
                }
            ]
        }
        html = f"<script>window.REFURB_GRID_BOOTSTRAP = {json.dumps(payload, ensure_ascii=False)};</script>"
        items = apple_refurbished.parse_refurb_tiles(
            html,
            category="iphone_jp",
            region=apple_refurbished.JP_IPHONE_REGION,
            source_url="https://www.apple.com/jp/shop/refurbished/iphone",
            observed_at="2026-12-22T14:00:00+00:00",
        )
        self.assertEqual(len(items), 1)
        it = items[0]
        self.assertEqual(it["modelLabel"], "iPhone 15 Pro Max")
        self.assertEqual(it["storage"], "256 GB")
        self.assertEqual(it["color"], "黑色钛金属")
        self.assertEqual(it["amount"], 151800.0)
        self.assertEqual(it["currency"], "JPY")
        self.assertEqual(it["productUrl"], "https://www.apple.com/jp/shop/product/fu6p3j/a/iphone-15-pro-max")

    def test_fetch_one_region_uses_fallback_mac_url_on_missing_bootstrap(self):
        from unittest.mock import patch

        payload = {
            "tiles": [
                {
                    "partNumber": "FCYT4LL/A",
                    "title": "Refurbished Mac mini Apple M4 Chip with 10-Core CPU and 10-Core GPU",
                    "productDetailsUrl": "/shop/product/fcyt4ll/a/mac-mini",
                    "filters": {
                        "dimensions": {
                            "refurbClearModel": "macmini",
                            "tsMemorySize": "16gb",
                            "dimensionCapacity": "256gb",
                        }
                    },
                    "price": {
                        "priceCurrency": "USD",
                        "currentPrice": {"amount": "$499.00", "raw_amount": "499.00"},
                    },
                }
            ]
        }

        class FakeResp:
            def __init__(self, status_code, text, url):
                self.status_code = status_code
                self.text = text
                self.url = url

        class FakeSession:
            def __init__(self, **_kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                pass

            def get(self, url, **_kwargs):
                if url.endswith("/mac/mac-mini"):
                    return FakeResp(200, "<html>layout changed</html>", url)
                return FakeResp(200, f"<script>window.REFURB_GRID_BOOTSTRAP = {json.dumps(payload)};</script>", url)

        us_reg = next(r for r in apple_refurbished.MAC_MINI_REGIONS if r["code"] == "US")
        with patch.object(apple_refurbished.requests, "Session", FakeSession):
            meta, items = apple_refurbished._fetch_one_region("mac_mini", us_reg)
        self.assertEqual(meta["status"], "in_stock")
        self.assertEqual(meta["fallbackUsed"], "fallback_mac")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["partNumber"], "FCYT4LL/A")


if __name__ == "__main__":
    unittest.main()
