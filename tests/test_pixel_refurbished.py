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

    def test_hub_slugs_accepts_suffix_and_skips_generic_hubs(self):
        html = """
        <a href="/us/product/pixel_10_refurbished?hl=en-US">P10</a>
        <a href="/us/collection/refurbished_devices?hl=en-US">Hub</a>
        <a href="/us/config/refurbished_devices?hl=en-US">Ignored</a>
        """
        self.assertEqual(pixel_refurbished.parse_hub_slugs(html), ["pixel_10_refurbished"])

    def test_parse_falls_back_from_ds3_to_other_ds_blocks_with_refurb_guard(self):
        # Empty ds:3, non-refurbished recommendation inside ds:4 (must be ignored),
        # real refurbished SKU inside ds:5 (must be recovered!).
        ds4 = [
            [
                "_pixel_10_obsidian_128_unlocked",
                "Google Pixel 10 Obsidian 128GB",
                [],
                [2, None, 1, 1, [["USD", 799]], 1, ""],
                [[[1, 128], "Capacity", "128 GB"]],
            ]
        ]
        ds5 = [
            [
                "_pixel_9_pro_hazel_128_unlocked_rc",
                "Certified Refurbished Pixel 9 Pro Hazel 128GB (Unlocked)",
                [],
                [2, None, 1, 1, [["USD", 649]], 1, ""],
                [
                    [[1, 128], "Capacity", "128 GB"],
                    [[2, 3], "Color", "Hazel"],
                    [[5, 1], "Style", "Pixel 9 Pro"],
                ],
            ]
        ]
        html = (
            "<script>AF_initDataCallback({key: 'ds:3', hash: '1', data: [], sideChannel: {}});</script>"
            "<script>AF_initDataCallback({key: 'ds:4', hash: '2', data:" + json.dumps(ds4) + ", sideChannel: {}});</script>"
            "<script>AF_initDataCallback({key: 'ds:5', hash: '3', data:" + json.dumps(ds5) + ", sideChannel: {}});</script>"
        )
        items, matched_key = pixel_refurbished.parse_config_page_skus_with_meta(
            html,
            region=pixel_refurbished.REGIONS[0],
            slug="refurbished_pixel_9_pro",
            source_url="https://store.google.com/us/config/refurbished_pixel_9_pro?hl=en-US",
        )
        self.assertEqual(matched_key, "ds:5")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["skuCode"], "_pixel_9_pro_hazel_128_unlocked_rc")

    def test_fetch_region_falls_back_to_collection_hub_and_preserves_empty_parse(self):
        from unittest.mock import patch

        class FakeResp:
            def __init__(self, status_code, text):
                self.status_code = status_code
                self.text = text

        class FakeSession:
            def __init__(self, **_kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                pass

            def get(self, url, **_kwargs):
                if "/magazine/refurbished_devices" in url:
                    return FakeResp(200, "<html>no links here</html>")
                if "/collection/refurbished_devices" in url:
                    return FakeResp(200, '<a href="/us/config/refurbished_pixel_8?hl=en-US">P8</a>')
                # Simulate HTTP 200 layout change returning 0 SKUs
                return FakeResp(200, "<html>changed layout</html>")

        prev_items = [{"id": "US:_p8", "slug": "refurbished_pixel_8", "inStock": True, "amount": 389.0}]
        with patch.object(pixel_refurbished.requests, "Session", FakeSession):
            meta, items = pixel_refurbished._fetch_region(
                pixel_refurbished.REGIONS[0],
                previous_items=prev_items,
            )
        self.assertEqual(meta["hubKind"], "collection")
        self.assertIn("hub:collection", meta["fallbackUsed"])
        self.assertIn("preserved:1", meta["fallbackUsed"])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], "US:_p8")


if __name__ == "__main__":
    unittest.main()
