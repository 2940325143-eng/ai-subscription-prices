import json
import unittest

from collector import pixel_refurbished


class PixelRefurbishedTests(unittest.TestCase):
    def test_parse_hub_slugs_extracts_unique_refurbished_paths(self):
        html = """
        <a href="/us/config/refurbished_pixel_8?hl=en-US">P8</a>
        <a href="/us/config/refurbished_pixel_8?hl=en-US">Dup</a>
        <a href="/us/config/refurbished_pixel_9_pro?hl=en-US">P9P</a>
        <a href="/us/config/pixel_10?hl=en-US">New</a>
        """
        self.assertEqual(
            pixel_refurbished.parse_hub_slugs(html),
            ["refurbished_pixel_8", "refurbished_pixel_9_pro"],
        )

    def test_parse_config_page_skus_splits_pro_xl_and_parses_stock(self):
        ds3_data = [
            None,
            [
                [
                    "_pixel_9_pro_xl_hazel_128_unlocked_rc",
                    "Certified Refurbished Pixel 9 Pro XL Hazel 128GB (Unlocked)",
                    [],
                    [2, None, 1, 1, [["USD", 699]], 1, ""],
                    [
                        [[1, 128], "Capacity", "128 GB"],
                        [[2, 3], "Color", "Hazel"],
                        [[4, 1], "Model", "Fi"],
                        [[5, 2], "Style", "Pixel 9 Pro XL"],
                    ],
                ],
                [
                    "_pixel_9_pro_obsidian_128_unlocked_rc",
                    "Certified Refurbished Pixel 9 Pro Obsidian 128GB (Unlocked)",
                    [],
                    [2, None, 1, 1, [["USD", 649]], 0, "Out of stock"],
                    [
                        [[1, 128], "Capacity", "128 GB"],
                        [[2, 1], "Color", "Obsidian"],
                        [[4, 1], "Model", "Unlocked"],
                        [[5, 1], "Style", "Pixel 9 Pro"],
                    ],
                ],
            ],
        ]
        html = (
            "<script>AF_initDataCallback({key: 'ds:3', hash: '5', data:"
            + json.dumps(ds3_data)
            + ", sideChannel: {}});</script>"
        )
        items = pixel_refurbished.parse_config_page_skus(
            html,
            region=pixel_refurbished.REGIONS[0],
            slug="refurbished_pixel_9_pro",
            source_url="https://store.google.com/us/config/refurbished_pixel_9_pro?hl=en-US",
            observed_at="2026-12-23T01:45:00+00:00",
        )
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["modelLabel"], "Pixel 9 Pro XL")
        self.assertEqual(items[0]["color"], "雾灰色")
        self.assertEqual(items[0]["carrier"], "Google Fi")
        self.assertTrue(items[0]["inStock"])
        self.assertEqual(items[0]["amount"], 699.0)
        self.assertEqual(items[1]["modelLabel"], "Pixel 9 Pro")
        self.assertEqual(items[1]["color"], "曜石黑")
        self.assertEqual(items[1]["carrier"], "无锁版")
        self.assertFalse(items[1]["inStock"])


if __name__ == "__main__":
    unittest.main()
