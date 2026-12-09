"""Unit tests for Disney+ global monthly pricing collector & HTML parser."""
from __future__ import annotations

import unittest

from collector.disney_web import (
    extract_monthly_price,
    parse_disney_amount,
    parse_disney_price_html,
)


class DisneyWebParserTests(unittest.TestCase):
    def test_parse_disney_amount_handles_international_formats(self) -> None:
        self.assertEqual(parse_disney_amount("9,999", "IQD", "en-IQ"), 9999.0)
        self.assertEqual(parse_disney_amount("4.990", "JOD", "en-JO"), 4.99)
        self.assertEqual(parse_disney_amount("11.999", "ARS", "es-AR"), 11999.0)
        self.assertEqual(parse_disney_amount("59.000", "IDR", "en-ID"), 59000.0)
        self.assertEqual(parse_disney_amount("8.490", "CLP", "es-CL"), 8490.0)
        self.assertEqual(parse_disney_amount("25.900", "COP", "es-CO"), 25900.0)
        self.assertEqual(parse_disney_amount("29,90", "BRL", "pt-BR"), 29.9)
        self.assertEqual(parse_disney_amount("15,99", "USD", "fr-HT"), 15.99)
        self.assertEqual(parse_disney_amount("1,250", "JPY", "en-JP"), 1250.0)
        self.assertEqual(parse_disney_amount("7,000", "KRW", "en-KR"), 7000.0)

    def test_extract_monthly_price_strips_annual_and_resolves_currencies(self) -> None:
        cases = [
            ("Monthly: $12.49 Annual: $124.99", "US", "en-US", 12.49, "USD"),
            ("Monthly: $9.99 / month Annual: $99.99 / year", "AU", "en-AU", 9.99, "AUD"),
            ("Monthly: $9.99/month Annual: $99.99/year", "NZ", "en-NZ", 9.99, "NZD"),
            ("Monthly: R179 Annual: R1,790", "ZA", "en-ZA", 179.0, "ZAR"),
            ("Monthly: 249.90 TL Annual: 2,499 TL", "TR", "en-TR", 249.9, "TRY"),
            ("Monthly: HK$88/month Annual: HK$880/year", "HK", "en-HK", 88.0, "HKD"),
            ("Monthly: NTD 285/month Annual: NTD 2,850/year", "TW", "en-TW", 285.0, "TWD"),
            ("Monthly: Rp 59.000/month Annual: Rp 590.000/year", "ID", "en-ID", 59000.0, "IDR"),
            ("Mensal: R$ 29,90 Anual: R$ 299,00", "BR", "pt-BR", 29.9, "BRL"),
            ("Mensuel : 15,99 USD Annuel : 159,90 USD", "HT", "fr-HT", 15.99, "USD"),
            ("Monthly: IQD 9,999 Annual: IQD 99,990", "IQ", "en-IQ", 9999.0, "IQD"),
            ("Monthly: JOD 4.990 Annual: JOD 49.900", "JO", "en-JO", 4.99, "JOD"),
            ("Monthly: ₱199/month", "PH", "en-PH", 199.0, "PHP"),
            ("Monthly: £5.99", "GB", "en-GB", 5.99, "GBP"),
        ]
        for text, cc, loc, expected_amt, expected_cur in cases:
            with self.subTest(cc=cc, text=text):
                parsed = extract_monthly_price(text, country_code=cc, locale=loc)
                self.assertIsNotNone(parsed)
                self.assertEqual(parsed["amount"], expected_amt)
                self.assertEqual(parsed["currency"], expected_cur)

        # Annual-only price must return None
        self.assertIsNone(extract_monthly_price("Annual: $139.99/year", country_code="US", locale="en-US"))

    def test_parse_html_filters_exclusions_includes_bundles_and_sorts_ascending(self) -> None:
        sample_html = """
        <table>
          <tr><th>Plan</th><th>Features</th><th>Price</th></tr>
          <tr><td>Disney+ Premium</td><td>No Ads 4K</td><td>Monthly: $21.49 Annual: $214.99</td></tr>
          <tr><td>Disney+</td><td>With Ads</td><td>Monthly: $12.49</td></tr>
          <tr><td>Disney+, Hulu Bundle</td><td>Bundle with Ads</td><td>Monthly: $12.99</td></tr>
          <tr><td>Live TV Only</td><td>Does not include Hulu or Disney+</td><td>Monthly: $98.99</td></tr>
          <tr><td>Disney+ Basic</td><td>No longer available to new subscribers</td><td>Monthly: $4.99</td></tr>
          <tr><td>Disney+ Legacy Bundle</td><td>Legacy plan</td><td>Monthly: $18.99</td></tr>
          <tr><td>Extra Member</td><td>Share your subscription</td><td>Monthly: $6.99</td></tr>
        </table>
        <table>
          <tr><th>Add to your plan</th><th>Features</th><th>Price</th></tr>
          <tr><td>ESPN Select Add-on</td><td>Sports</td><td>Monthly: $11.99</td></tr>
        </table>
        """
        result = parse_disney_price_html(
            sample_html,
            country_code="US",
            locale="en-US",
            source_url="https://help.disneyplus.com/article/disneyplus-en-us-price",
            observed_at="2026-12-09T08:00:00+00:00",
        )
        plans = result["plans"]
        self.assertEqual([p["name"] for p in plans], ["Disney+", "Disney+, Hulu Bundle", "Disney+ Premium"])
        self.assertEqual([p["amount"] for p in plans], [12.49, 12.99, 21.49])
        self.assertEqual([p["isBundle"] for p in plans], [False, True, False])

        excluded_reasons = {item["name"]: item["reason"] for item in result["excludedPlans"]}
        self.assertEqual(excluded_reasons.get("Live TV Only"), "no_disney_plus")
        self.assertEqual(excluded_reasons.get("Disney+ Basic"), "discontinued_or_legacy")
        self.assertEqual(excluded_reasons.get("Disney+ Legacy Bundle"), "discontinued_or_legacy")
        self.assertEqual(excluded_reasons.get("Extra Member"), "extra_member")
        self.assertEqual(excluded_reasons.get("ESPN Select Add-on"), "addon_table")

    def test_uk_country_code_normalizes_to_gb(self) -> None:
        html = """
        <table>
          <tr><th>Plan</th><th>Details</th><th>Price</th></tr>
          <tr><td>Disney+ Standard with Ads</td><td>1080p</td><td>Monthly: £5.99</td></tr>
        </table>
        """
        parsed = parse_disney_price_html(html, country_code="UK", locale="en-GB")
        self.assertEqual(len(parsed["plans"]), 1)
        self.assertEqual(parsed["plans"][0]["currency"], "GBP")
        self.assertEqual(parsed["plans"][0]["amount"], 5.99)


if __name__ == "__main__":
    unittest.main()
