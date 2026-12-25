import unittest
from unittest.mock import patch

from collector import zhuanzhuan_mcp


class ZhuanzhuanMcpTests(unittest.TestCase):
    def test_is_matching_device_rejects_accessories_and_keeps_core_devices(self):
        self.assertTrue(zhuanzhuan_mcp.is_matching_device("mac_mini", "95A 苹果 Mac Mini 2024 Apple M4 16GB内存 256G SSD"))
        self.assertFalse(zhuanzhuan_mcp.is_matching_device("mac_mini", "苹果 Mac Mini M4 铝合金属拓展坞底座支架"))
        self.assertTrue(zhuanzhuan_mcp.is_matching_device("pixel", "9C 谷歌 Pixel 9 12G+128G 嫩芽绿 全网通"))
        self.assertFalse(zhuanzhuan_mcp.is_matching_device("pixel", "谷歌 Pixel Watch 2 智能手表"))
        self.assertFalse(zhuanzhuan_mcp.is_matching_device("pixel", "谷歌 Pixel Buds Pro 耳机"))
        self.assertTrue(zhuanzhuan_mcp.is_matching_device("surface", "95A 微软 Surface Laptop 7 13.8 16GB 256G SSD 亮铂金"))
        self.assertFalse(zhuanzhuan_mcp.is_matching_device("surface", "8A 微软 Surface Pro 键盘 磁吸 薄膜键盘 典雅黑"))
        self.assertFalse(zhuanzhuan_mcp.is_matching_device("surface", "微软 Surface 触控笔 手写笔"))

    def test_parse_product_detail_text_and_promo_price(self):
        sample = """
title=苹果 Mac Mini 2024 Apple M4 10核图形处理器 16GB内存 256G SSD
chengSe=95A
img=https://pic1.zhuanstatic.com/zhuanzh/sample.jpg
price=4488
jumpUrl=https://zz3.cn/1idLI8
sellingPoint=台式电脑·第1名
promotion=满3598减500
disclaimer=
spec=运行内存|16GB
|运行内存解释文本
spec=硬盘容量|256G SSD
spec=CPU型号|Apple M4
benefit=退货包邮
benefit=一年质保
inspection=外观检测
\\| passedCount=0
\\| defectCount=1
defectName=外观情况
\\| defectContent=轻微使用痕迹
inspection=设备功能
\\| passedCount=11
\\| defectCount=0
"""
        det = zhuanzhuan_mcp.parse_product_detail_text(sample)
        self.assertEqual(det["price"], 4488.0)
        self.assertEqual(det["promotion"], "满3598减500")
        self.assertEqual(det["specs"]["运行内存"], "16GB")
        self.assertEqual(det["specs"]["CPU型号"], "Apple M4")
        self.assertEqual(det["benefits"], ["退货包邮", "一年质保"])
        self.assertEqual(len(det["inspections"]), 2)
        self.assertEqual(det["inspections"][0]["defects"], ["外观情况：轻微使用痕迹"])

        rec = zhuanzhuan_mcp.build_item_record(
            "mac_mini",
            {"infoId": "2132837250147127296", "price": "4488", "chengSe": "95A", "jumpUrl": "https://zz3.cn/1idLI8"},
            det,
            observed_at="2026-12-25T05:00:00+00:00",
        )
        self.assertEqual(rec["modelLabel"], "Mac mini M4")
        self.assertEqual(rec["chip"], "M4")
        self.assertEqual(rec["memory"], "16 GB")
        self.assertEqual(rec["storage"], "256 GB")
        self.assertEqual(rec["conditionGroup"], "95新")
        self.assertEqual(rec["promoPrice"], 3988.0)
        self.assertTrue(rec["detailLoaded"])
        self.assertEqual(rec["inspectionSummary"]["passedCount"], 11)
        self.assertEqual(rec["inspectionSummary"]["defectCount"], 1)

    def test_collect_all_preserves_existing_snapshot_when_token_missing(self):
        existing = {
            "webUpdatedAt": "2026-12-25T04:00:00+00:00",
            "transportMode": "direct",
            "items": [
                {"id": "ZZ:1", "infoId": "1", "category": "pixel", "amount": 2928.0, "currency": "CNY", "detailLoaded": True}
            ],
        }
        with patch.object(zhuanzhuan_mcp, "load_mcp_token", return_value=""):
            res = zhuanzhuan_mcp.collect_all(existing=existing, allow_preserve_on_auth_error=True)
        self.assertEqual(res["tokenStatus"], "expired_or_missing")
        self.assertEqual(len(res["items"]), 1)
        self.assertEqual(res["summary"]["pixelCount"], 1)

    def test_rate_limit_and_direct_retry_never_use_proxy_and_preserve_snapshot(self):
        existing = {
            "webUpdatedAt": "2026-12-25T05:05:00+00:00",
            "transportMode": "direct",
            "items": [
                {"id": "ZZ:2", "infoId": "2", "category": "surface", "amount": 1898.0, "currency": "CNY", "detailLoaded": True}
            ],
        }
        with (
            patch.object(zhuanzhuan_mcp, "load_mcp_token", return_value="dummy-token"),
            patch.object(zhuanzhuan_mcp._McpClient, "call_tool", side_effect=zhuanzhuan_mcp.ZhuanzhuanRateLimitError("MCP -32029")),
        ):
            res = zhuanzhuan_mcp.collect_all(existing=existing, allow_preserve_on_auth_error=True)
        self.assertEqual(res["tokenStatus"], "rate_limited")
        self.assertEqual(res["transportMode"], "direct")
        self.assertEqual(len(res["items"]), 1)
        self.assertEqual(res["summary"]["surfaceCount"], 1)

        # Direct network failure retries 3 rounds automatically without touching residential proxy
        calls = {"n": 0}

        def _flaky_call(self_client, name, args, **kwargs):
            calls["n"] += 1
            if calls["n"] < 3:
                raise zhuanzhuan_mcp.ZhuanzhuanNetworkError("timeout")
            return '{"items": []}'

        with (
            patch.object(zhuanzhuan_mcp._McpClient, "call_tool", new=_flaky_call),
            patch.object(zhuanzhuan_mcp.time, "sleep", return_value=None),
        ):
            client, mode = zhuanzhuan_mcp._create_working_client("dummy-token")
            client.close()
        self.assertEqual(mode, "direct")
        self.assertEqual(calls["n"], 3)


if __name__ == "__main__":
    unittest.main()
