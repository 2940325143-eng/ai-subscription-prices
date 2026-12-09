"""Unit tests for Netflix official Help Center monthly pricing parser."""
from __future__ import annotations

import unittest

from collector.netflix_web import (
    parse_netflix_amount,
    parse_netflix_help_html,
    resolve_netflix_currency,
)


class NetflixWebParserTests(unittest.TestCase):
    def test_parse_netflix_amount_and_currency_formats(self) -> None:
        self.assertEqual(parse_netflix_amount("54.000 IDR", "IDR"), 54000.0)
        self.assertEqual(parse_netflix_amount("259.99 TRY", "TRY"), 259.99)
        self.assertEqual(parse_netflix_amount("25,90 BRL", "BRL"), 25.9)
        self.assertEqual(parse_netflix_amount("7.49€", "EUR"), 7.49)
        self.assertEqual(parse_netflix_amount("₹149 INR", "INR"), 149.0)
        self.assertEqual(parse_netflix_amount("Rs 250", "PKR"), 250.0)
        self.assertEqual(resolve_netflix_currency("$8.99", "Pricing (US Dollar)", "US"), "USD")
        self.assertEqual(resolve_netflix_currency("R$ 25,90", "Pricing (Brazilian Reais)", "BR"), "BRL")
        self.assertEqual(resolve_netflix_currency("189 kr", "Pricing (Danish Kroner)", "DK"), "DKK")

    def test_inline_extra_member_suffix_does_not_drop_standard_or_premium(self) -> None:
        html = """
        <script>window.__DATA__ = {"selectedCountry":"TW","specifiedCountry":"TW"};</script>
        <article>
          <p>Basic</p><ul><li>720p HD</li></ul>
          <p>Standard</p><ul><li>1080p Full HD</li></ul>
          <p>Premium</p><ul><li>4K + HDR</li></ul>
          <h3>Pricing (New Taiwan Dollar)</h3>
          <p>Premium: 460 TWD / month (extra member slots* can be added for 100 TWD each / month)</p>
          <p>Basic: 290 TWD / month</p>
          <p>Standard: 380 TWD / month (extra member slots* can be added for 100 TWD each / month)</p>
        </article>
        """
        parsed = parse_netflix_help_html(html, country_code="TW", source_url="https://help.netflix.com/en/node/24926/tw")
        self.assertEqual(parsed["status"], "ok")
        self.assertFalse(parsed["excluded"])
        self.assertEqual([(p["name"], p["amount"], p["currency"]) for p in parsed["plans"]], [
            ("Basic", 290.0, "TWD"),
            ("Standard", 380.0, "TWD"),
            ("Premium", 460.0, "TWD"),
        ])
        self.assertIn("1080p", parsed["plans"][1]["features"])

    def test_us_standalone_extra_member_and_discontinued_basic_excluded(self) -> None:
        html = """
        <script>window.__DATA__ = {"selectedCountry":"US","specifiedCountry":"US"};</script>
        <article>
          <h3>Pricing (US Dollar)</h3>
          <p>Standard with ads : $8.99 / month</p>
          <p>Standard : $19.99 / month</p>
          <p>Add 1 extra member for $7.99 / month with ads or $9.99 / month without ads</p>
          <p>Premium : $26.99 / month</p>
          <p>The Basic plan has been discontinued.</p>
        </article>
        """
        parsed = parse_netflix_help_html(html, country_code="US")
        self.assertEqual([(p["name"], p["amount"]) for p in parsed["plans"]], [
            ("Standard with ads", 8.99),
            ("Standard", 19.99),
            ("Premium", 26.99),
        ])
        reasons = [x["reason"] for x in parsed["excludedPlans"]]
        self.assertIn("extra_member", reasons)
        self.assertIn("discontinued_or_legacy", reasons)

    def test_unavailable_country_marked_excluded(self) -> None:
        html = "<article><p>We're sorry, this information is not available for China.</p></article>"
        parsed = parse_netflix_help_html(html, country_code="CN")
        self.assertTrue(parsed["excluded"])
        self.assertEqual(parsed["status"], "unavailable")
        self.assertEqual(parsed["plans"], [])


if __name__ == "__main__":
    unittest.main()
