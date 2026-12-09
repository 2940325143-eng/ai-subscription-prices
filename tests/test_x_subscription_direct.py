"""Unit tests for The X Subscription direct official catalog collector."""
from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from collector.x_subscription_direct import (
    build_rpc_body,
    collect_all,
    extract_catalog_plans,
)


class XSubscriptionDirectTests(unittest.TestCase):
    def test_build_rpc_body_frames_protobuf_request(self) -> None:
        frame = build_rpc_body("US", 6)
        self.assertEqual(frame[0], 0)
        self.assertIn(b"US", frame)
        self.assertEqual(frame[-1], 6)

    def test_extract_catalog_plans_handles_monthly_annual_tax_and_country_guard(self) -> None:
        payload = {
            "skuPricings": [
                {
                    "skuId": "sku_plus",
                    "skuName": "Plus",
                    "displayOnly": False,
                    "pricing": {
                        "id": "p_plus",
                        "skuId": "sku_plus",
                        "details": {
                            "amount": {"currencyCode": "USD", "unitMicros": 8_000_000},
                            "interval": {"count": 1, "unit": 2},
                            "country": "US",
                            "billingPlatform": 1,
                            "taxBehavior": 2,
                            "externalIdsByApp": {},
                        },
                    },
                },
                {
                    "skuId": "sku_prem",
                    "skuName": "Premium",
                    "displayOnly": False,
                    "pricing": {
                        "id": "p_prem_y",
                        "skuId": "sku_prem",
                        "details": {
                            "amount": {"currencyCode": "USD", "unitMicros": 300_000_000},
                            "interval": {"count": 1, "unit": 3},
                            "country": "US",
                            "billingPlatform": 1,
                            "taxBehavior": 2,
                            "externalIdsByApp": {},
                        },
                    },
                },
                # Display-only or mismatched country must be skipped
                {
                    "skuId": "sku_wrong",
                    "skuName": "Ultra",
                    "displayOnly": False,
                    "pricing": {
                        "id": "p_wrong",
                        "skuId": "sku_wrong",
                        "details": {
                            "amount": {"currencyCode": "USD", "unitMicros": 200_000_000},
                            "interval": {"count": 1, "unit": 2},
                            "country": "FR",
                            "billingPlatform": 1,
                            "taxBehavior": 1,
                            "externalIdsByApp": {},
                        },
                    },
                },
            ]
        }
        plans = extract_catalog_plans(
            payload,
            country="US",
            platform=1,
            source_url="https://grok.com/commerce.prepurchase.v1.PrePurchaseService/MultiGetSkuPricings",
            observed_at="2026-12-09T09:00:00+00:00",
        )
        self.assertEqual(set(plans.keys()), {"plus", "premiumAnnual"})
        self.assertEqual(plans["plus"]["amount"], 8.0)
        self.assertEqual(plans["plus"]["period"], "month")
        self.assertEqual(plans["plus"]["tax"], "exclusive")
        self.assertEqual(plans["premiumAnnual"]["amount"], 300.0)
        self.assertEqual(plans["premiumAnnual"]["period"], "year")

    def test_collect_all_preserves_existing_snapshot_when_cloud_secret_missing(self) -> None:
        existing = {
            "product": "x_subscription",
            "countries": [{"code": "US", "name": "美国", "web": {"status": "ok", "cells": {}}, "apple": {"status": "ok", "cells": {}}}],
        }
        with patch.dict(os.environ, {"X_SUBSCRIPTION_COOKIES_JSON": "", "X_SUBSCRIPTION_AUTH_PATH": "/nonexistent/path.json"}, clear=False):
            out = collect_all(
                country_entries=[{"code": "US", "name": "美国"}],
                existing=existing,
                allow_preserve_on_auth_error=True,
            )
        self.assertEqual(out["cookieStatus"], "expired_or_missing")
        self.assertEqual(len(out["countries"]), 1)
        self.assertEqual(out["countries"][0]["code"], "US")


if __name__ == "__main__":
    unittest.main()
