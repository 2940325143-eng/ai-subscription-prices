"""Unit tests for HBO Max official website monthly pricing parser."""
from __future__ import annotations

import json
import unittest

from collector.hbo_max_web import parse_hbomax_html


def _wrap_next_data(items: dict) -> str:
    payload = {"props": {"pageProps": {"mappedData": {"picker": {"items": items}}}}}
    return f'<html><body><script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script></body></html>'


def _make_card(
    name: str,
    currency: str,
    amount: str,
    period: str,
    periodicity: str,
    attrs: list[str] | None = None,
) -> dict:
    return {
        "content": {
            "planCard": {
                "productName": {"plainText": name},
                "periodicityText": periodicity,
                "price": {
                    "currencyCode": currency,
                    "amount": {"plainText": amount},
                    "period": {"plainText": period},
                },
                "productAttributes": [{"text": {"plainText": a}} for a in (attrs or [])],
            }
        }
    }


class HboMaxWebParserTests(unittest.TestCase):
    def test_parses_monthly_and_bundles_and_sorts_ascending(self) -> None:
        html = _wrap_next_data({
            "Monthly": [
                _make_card("Premium", "EUR", "16,99", "month", "Monthly", ["4K UHD"]),
                _make_card("Standard", "EUR", "11,99", "month", "Monthly", ["Full HD"]),
                _make_card("Basic With Ads", "EUR", "5,99", "month", "Monthly", ["With ads"]),
            ],
            "Bundles": [
                _make_card("HBO Max Basic with Ads & Videoland Basic", "EUR", "9,99", "month", "Monthly", ["Bundle"]),
            ],
            "Yearly": [
                _make_card("Standard", "EUR", "119,00", "year", "Yearly"),
            ],
        })
        parsed = parse_hbomax_html(html, country_code="NL", source_url="https://www.hbomax.com/nl/en")
        self.assertEqual(parsed["status"], "ok")
        self.assertEqual(
            [(p["name"], p["amount"], p["currency"], p["isBundle"]) for p in parsed["plans"]],
            [
                ("Basic With Ads", 5.99, "EUR", False),
                ("HBO Max Basic with Ads & Videoland Basic", 9.99, "EUR", True),
                ("Standard", 11.99, "EUR", False),
                ("Premium", 16.99, "EUR", False),
            ],
        )
        self.assertEqual([e["reason"] for e in parsed["excludedPlans"]], ["non_monthly_plan"])

    def test_excludes_installment_saver_quarterly_and_sports_only(self) -> None:
        gb_html = _wrap_next_data({
            "Monthly": [
                _make_card("Standard With Ads", "GBP", "5.99", "month", "Monthly"),
                _make_card("TNT Sports", "GBP", "30.99", "month", "Monthly", ["Sports only, live and on demand"]),
                _make_card("Standard With Ads & TNT Sports", "GBP", "36.98", "month", "Monthly"),
            ],
            "Saver Plans": [
                _make_card("Standard & TNT Sports", "GBP", "30.99", "month", "12–month minimum term."),
            ],
        })
        gb = parse_hbomax_html(gb_html, country_code="GB")
        self.assertEqual([(p["name"], p["amount"], p["isBundle"]) for p in gb["plans"]], [
            ("Standard With Ads", 5.99, False),
            ("Standard With Ads & TNT Sports", 36.98, True),
        ])
        gb_reasons = {e["reason"] for e in gb["excludedPlans"]}
        self.assertIn("no_hbo_max", gb_reasons)
        self.assertIn("annual_installment_plan", gb_reasons)

        br_html = _wrap_next_data({
            "Anual parcelado": [
                _make_card("Básico com anúncios", "BRL", "27,90", "mês", "Compromisso de 12 meses."),
            ],
            "Mensal": [
                _make_card("Básico com anúncios", "BRL", "36,90", "mês", "Por mês"),
            ],
            "Quarterly": [
                _make_card("Standard", "BRL", "120,00", "3 months", "Quarterly"),
            ],
        })
        br = parse_hbomax_html(br_html, country_code="BR")
        self.assertEqual([p["amount"] for p in br["plans"]], [36.9])
        br_reasons = {e["reason"] for e in br["excludedPlans"]}
        self.assertIn("annual_installment_plan", br_reasons)
        self.assertIn("non_monthly_plan", br_reasons)

    def test_parses_us_and_mm_ssr_picker_using_visible_h4_not_stale_aria(self) -> None:
        us_html = """
        <html><body>
          <section class="max-plan-picker-group" data-plan-group="bundle">
            <div class="max-plan-picker-group__card">
              <h3>With Ads</h3>
              <h4><sup>$</sup>21.99<em>/month</em></h4>
              <a class="select-plan-button" aria-label="Select the With Ads Bundle for $19.99 a month">Select</a>
              <ul><li>HBO Max Basic With Ads, Disney+, and Hulu</li></ul>
            </div>
            <div class="max-plan-picker-group__card">
              <h3>No Ads</h3>
              <h4><sup>$</sup>34.99<em>/month</em></h4>
              <a class="select-plan-button" aria-label="Select the No Ads Bundle for $32.99 a month">Select</a>
            </div>
          </section>
          <section class="max-plan-picker-group" data-plan-group="monthly">
            <div class="max-plan-picker-group__card">
              <h3>Basic With Ads</h3>
              <h4><sup>$</sup>10.99<em>/month</em></h4>
            </div>
          </section>
          <section class="max-plan-picker-group" data-plan-group="yearly">
            <div class="max-plan-picker-group__card">
              <h3>Basic With Ads</h3>
              <h4><sup>$</sup>109.99<em>/year</em></h4>
            </div>
          </section>
        </body></html>
        """
        us = parse_hbomax_html(us_html, country_code="US", source_url="https://www.hbomax.com/")
        self.assertEqual(
            [(p["name"], p["amount"], p["currency"], p["isBundle"]) for p in us["plans"]],
            [
                ("Basic With Ads", 10.99, "USD", False),
                ("Disney+, Hulu, HBO Max Bundle (With Ads)", 21.99, "USD", True),
                ("Disney+, Hulu, HBO Max Bundle (No Ads)", 34.99, "USD", True),
            ],
        )
        self.assertEqual([e["reason"] for e in us["excludedPlans"]], ["non_monthly_plan"])

        mm_html = """
        <html><body>
          <section class="max-plan-picker-group" data-plan-group="monthly">
            <div class="max-plan-picker-group__card">
              <h3>Standard</h3>
              <h4><sup>USD</sup>4.99<em>/month</em></h4>
            </div>
            <div class="max-plan-picker-group__card">
              <h3>Premium</h3>
              <h4><sup>USD</sup>7.49<em>/month</em></h4>
            </div>
          </section>
          <section class="max-plan-picker-group" data-plan-group="yearly">
            <div class="max-plan-picker-group__card">
              <h3>Standard</h3>
              <h4><sup>$</sup>34.99<em>/year</em></h4>
            </div>
          </section>
        </body></html>
        """
        mm = parse_hbomax_html(mm_html, country_code="MM", source_url="https://www.hbomax.com/mm/en")
        self.assertEqual(
            [(p["name"], p["amount"], p["currency"]) for p in mm["plans"]],
            [("Standard", 4.99, "USD"), ("Premium", 7.49, "USD")],
        )
        self.assertEqual([e["reason"] for e in mm["excludedPlans"]], ["non_monthly_plan"])


if __name__ == "__main__":
    unittest.main()
