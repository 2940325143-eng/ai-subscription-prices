import unittest

from collector import surface_refurbished


class SurfaceRefurbishedTests(unittest.TestCase):
    def test_parse_collection_links_deduplicates_surface_products(self):
        html = """
        <a href="/en-us/d/surface-pro-13-inch-11th-edition-certified-refurbished/8xjq198x8z59">Pro</a>
        <a href="/en-us/d/surface-pro-13-inch-11th-edition-certified-refurbished/8xjq198x8z59?icid=abc">Dup</a>
        <a href="/en-us/d/surface-go-4-for-business-certified-refurbished/8nxsk4g3hltq">Go 4</a>
        <a href="/en-us/d/xbox-series-x-certified-refurbished/8mzbmmcjznxr">Xbox</a>
        """
        links = surface_refurbished.parse_collection_links(html)
        self.assertEqual(
            links,
            [
                ("surface-pro-13-inch-11th-edition-certified-refurbished", "8xjq198x8z59"),
                ("surface-go-4-for-business-certified-refurbished", "8nxsk4g3hltq"),
            ],
        )

    def test_parse_configurator_rejects_new_business_devices(self):
        payload = {
            "title": "Surface Laptop Ultra for Business",
            "slugTitle": "surface-laptop-ultra-for-business",
            "skus": [
                {
                    "skuId": "AAA1",
                    "title": "Surface Laptop Ultra for Business - Intel Core Ultra 7, 32GB RAM, 1TB SSD",
                    "price": {"listPrice": 2199.0, "msrp": 2199.0, "currencyCode": "USD"},
                    "inventory": {"inStock": True},
                }
            ],
        }
        meta, items = surface_refurbished.parse_configurator_product(
            payload, slug="surface-laptop-ultra-for-business", product_id="8wg5vqp0x4d1"
        )
        self.assertIsNone(meta)
        self.assertEqual(items, [])

    def test_parse_configurator_expands_all_skus_with_specs_and_stock(self):
        payload = {
            "title": "Surface Pro, 13-inch (11th Edition) (Certified Refurbished)",
            "slugTitle": "surface-pro-13-inch-11th-edition-certified-refurbished",
            "skus": [
                {
                    "skuId": "BBJP",
                    "inventoryControlSku": "I6L-00001",
                    "title": "Surface Pro, Copilot+ PC - Snapdragon® X Plus (10 Core), with LCD display, Platinum, WiFi, 16GB RAM, 256GB SSD (Certified Refurbished)",
                    "configuration": {
                        "processor": "SnapdragonXPluswithLCDdisplay",
                        "color": "86888a",
                        "network": "WiFi",
                        "memory": "16GB",
                        "storage": "256GB",
                    },
                    "tileText": [
                        "Snapdragon® X Plus (10 Core), with LCD display",
                        "Platinum",
                        "WiFi",
                        "16GB RAM",
                        "256GB SSD",
                    ],
                    "price": {"listPrice": 855.0, "msrp": 900.0, "currencyCode": "USD"},
                    "badge": {"savingsPrice": "Save $45.00"},
                    "inventory": {"inStock": False, "text": "Out of stock"},
                },
                {
                    "skuId": "JHZL",
                    "inventoryControlSku": "ZIA-00001",
                    "title": "Surface Pro, Copilot+ PC - Snapdragon® X Elite (12 Core), with OLED display, Black, WiFi, 16GB RAM, 512GB SSD (Certified Refurbished)",
                    "configuration": {
                        "color": "000000",
                        "network": "WiFi",
                        "memory": "16GB",
                        "storage": "512GB",
                    },
                    "tileText": [
                        "Snapdragon® X Elite (12 Core), with OLED display",
                        "Black",
                        "WiFi",
                        "16GB RAM",
                        "512GB SSD",
                    ],
                    "price": {"listPrice": 1282.5, "msrp": 1350.0, "currencyCode": "USD"},
                    "badge": {"savingsPrice": "Save $67.50"},
                    "inventory": {"inStock": True, "text": ""},
                },
            ],
        }
        meta, items = surface_refurbished.parse_configurator_product(
            payload,
            slug="surface-pro-13-inch-11th-edition-certified-refurbished",
            product_id="8xjq198x8z59",
            observed_at="2026-12-23T01:45:00+00:00",
        )
        self.assertEqual(meta["skuCount"], 2)
        self.assertEqual(meta["inStockCount"], 1)
        self.assertEqual(items[0]["series"], "Surface Pro")
        self.assertEqual(items[0]["channel"], "consumer")
        self.assertEqual(items[0]["memory"], "16 GB")
        self.assertEqual(items[0]["storage"], "256 GB")
        self.assertEqual(items[0]["display"], "LCD")
        self.assertEqual(items[0]["color"], "铂金灰")
        self.assertEqual(items[0]["network"], "Wi-Fi")
        self.assertEqual(items[0]["chip"], "Snapdragon X Plus (10核)")
        self.assertFalse(items[0]["inStock"])
        self.assertEqual(items[0]["msrp"], 900.0)
        self.assertIn("/store/configure/", items[0]["productUrl"])
        self.assertTrue(items[1]["inStock"])
        self.assertEqual(items[1]["display"], "OLED")
        self.assertEqual(items[1]["color"], "亮铂黑")

    def test_parse_displaycatalog_fallback_extracts_skus_and_rejects_new(self):
        dc_payload = {
            "Products": [
                {
                    "LocalizedProperties": [{"ProductTitle": "Surface Go 4 for Business (Certified Refurbished)"}],
                    "DisplaySkuAvailabilities": [
                        {
                            "Sku": {
                                "SkuId": "0001",
                                "LocalizedProperties": [
                                    {
                                        "SkuTitle": "Surface Go 4 for Business - Intel Processor N200, 8GB LPDDR5 RAM, 128GB UFS (Certified Refurbished)"
                                    }
                                ],
                                "Properties": {"InventoryControlSkuId": "XQF-00001"},
                            },
                            "Availabilities": [
                                {
                                    "Actions": ["Browse", "Details", "Purchase"],
                                    "Properties": {},
                                    "OrderManagementData": {
                                        "Price": {"CurrencyCode": "USD", "ListPrice": 579.0, "MSRP": 679.0}
                                    },
                                }
                            ],
                        }
                    ],
                }
            ]
        }
        meta, items = surface_refurbished.parse_displaycatalog_product(
            dc_payload,
            slug="surface-go-4-for-business-certified-refurbished",
            product_id="8nxsk4g3hltq",
            observed_at="2026-12-23T02:25:00+00:00",
        )
        self.assertEqual(meta["fallbackSource"], "displaycatalog")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["chip"], "Intel Processor N200")
        self.assertEqual(items[0]["memory"], "8 GB")
        self.assertEqual(items[0]["storage"], "128 GB")
        self.assertEqual(items[0]["amount"], 579.0)
        self.assertEqual(items[0]["msrp"], 679.0)
        self.assertTrue(items[0]["inStock"])
        self.assertEqual(items[0]["fallbackSource"], "displaycatalog")


if __name__ == "__main__":
    unittest.main()
