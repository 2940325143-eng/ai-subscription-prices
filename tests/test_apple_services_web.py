import unittest

from collector import apple_services_web as asw
from collector.common import normalize_fx


class AppleServicesWebParserTests(unittest.TestCase):
    def test_parse_availability_detects_multiple_existing_only_footnotes(self):
        html = """
        <html><body>
          <h3>United States</h3>
          <ul><li>Apple Music</li><li>Apple One</li></ul>
          <h3>India</h3>
          <ul><li>Apple Music</li><li>Apple One<sup>3</sup></li></ul>
          <h3>Taiwan</h3>
          <ul><li>Apple Music</li><li>Apple One<sup>4</sup></li></ul>
          <h3>China mainland</h3>
          <ul><li>Apple Music</li></ul>
          <ol>
            <li>General note.</li>
            <li>iCloud+ note.</li>
            <li>Apple One is only available in this country or region if you subscribed to the service before September 14, 2026.</li>
            <li>Apple One is only available in this country or region if you subscribed to the service before December 14, 2026.</li>
          </ol>
        </body></html>
        """
        cmap = asw.build_country_code_map()
        avail = asw.parse_availability(html, cmap)
        self.assertTrue(avail["US"]["oneAvailable"])
        self.assertFalse(avail["US"]["oneExistingOnly"])
        self.assertTrue(avail["IN"]["oneExistingOnly"])
        self.assertEqual(avail["IN"]["oneCutoffDate"], "September 14, 2026")
        self.assertTrue(avail["TW"]["oneExistingOnly"])
        self.assertEqual(avail["TW"]["oneCutoffDate"], "December 14, 2026")
        self.assertTrue(avail["CN"]["musicAvailable"])
        self.assertFalse(avail["CN"]["oneAvailable"])

    def test_parse_icloud_all_tiers_handles_breath_mark_russia_bulgaria_and_eurozone(self):
        html = """
        <html><body>
          <table>
            <tr><th>Country (Currency)</th><th>50 GB</th><th>200 GB</th><th>2 TB</th><th>6 TB</th><th>12 TB</th></tr>
            <tr><td>United States 4 (USD)</td><td>$0.99</td><td>$2.99</td><td>$9.99</td><td>$29.99</td><td>$59.99</td></tr>
            <tr><td>Bahamas²𝄒³ (USD)</td><td>$0.99</td><td>$2.99</td><td>$9.99</td><td>$29.99</td><td>$59.99</td></tr>
            <tr><td>Russia³ (RUB)</td><td>59 p.</td><td>149 p.</td><td>599 p.</td><td>3490 p.</td><td>6990 p.</td></tr>
            <tr><td>Bulgaria³ (BGN)</td><td>1.99 лв</td><td>5.99 лв</td><td>20.99 лв</td><td>64.99 лв</td><td>129.99 лв</td></tr>
            <tr><td>Euro³ (Euro)</td><td>0.99 €</td><td>2.99 €</td><td>9.99 €</td><td>29.99 €</td><td>59.99 €</td></tr>
          </table>
        </body></html>
        """
        cmap = asw.build_country_code_map()
        parsed = asw.parse_icloud_all_tiers(html, cmap, "2026-12-15T10:00:00+00:00")
        self.assertEqual(parsed["US"]["gb50"]["amount"], 0.99)
        self.assertEqual(parsed["US"]["tb12"]["amount"], 59.99)
        self.assertIn("脚注 4", parsed["US"]["gb50"]["taxNote"])
        self.assertEqual(parsed["BS"]["gb200"]["amount"], 2.99)
        self.assertIn("脚注 2、3", parsed["BS"]["gb200"]["taxNote"])
        self.assertEqual(parsed["RU"]["gb50"]["amount"], 59.0)
        self.assertEqual(parsed["RU"]["gb50"]["currency"], "RUB")
        self.assertEqual(parsed["BG"]["tb2"]["amount"], 20.99)
        self.assertEqual(parsed["BG"]["tb2"]["currency"], "BGN")
        # Eurozone expansion
        self.assertEqual(parsed["DE"]["gb200"]["amount"], 2.99)
        self.assertEqual(parsed["DE"]["gb200"]["currency"], "EUR")
        self.assertEqual(parsed["FR"]["tb12"]["amount"], 59.99)

    def test_parse_music_family_prefers_renewal_and_supports_regional_reference(self):
        us_html = """
        <div id="plans"><div id="family">
          <p class="tile-headline">3 months for $1.99, then $16.99/month</p>
        </div></div>
        """
        us = asw.parse_music_family(us_html, "US", "USD", "2026-12-15T10:00:00Z", "https://www.apple.com/apple-music/")
        self.assertEqual(us["status"], "ok")
        self.assertEqual(us["amount"], 16.99)
        self.assertEqual(us["currency"], "USD")
        self.assertFalse(us.get("regionalFallback", False))

        lae_html = """
        <section class="ac-gf-sosumi"><ul>
          <li data-footnote="family-plan">Individual plan: $6.99/mo. Family plan from USD 11.49/mo.
          In Argentina, the Family plan costs USD 5.49/mo. In Uruguay, the Family plan costs USD 14.99/mo.</li>
        </ul></section>
        """
        ar = asw.parse_music_family(lae_html, "AR", "USD", "2026-12-15T10:00:00Z", asw.LAE_MUSIC_URL)
        self.assertEqual(ar["status"], "ok")
        self.assertEqual(ar["amount"], 5.49)
        self.assertFalse(ar.get("regionalFallback", False))

        jm = asw.parse_music_family(lae_html, "JM", "USD", "2026-12-15T10:00:00Z", asw.LAE_MUSIC_URL)
        self.assertEqual(jm["status"], "ok")
        self.assertEqual(jm["amount"], 11.49)
        self.assertEqual(jm["currency"], "USD")
        self.assertTrue(jm["regionalFallback"])
        # Laos (ISO LA) must never collide with apple.com/la/ (Latin America)
        self.assertIsNone(asw.page_url("LA", "apple-music"))
        self.assertIsNone(asw.page_url("LA", "apple-one"))

    def test_parse_discount_family_rejects_template_and_hidden_script(self):
        ok_html = """
        <html lang="en-in"><body>
          <div id="feature_apple_music">Apple Music discount</div>
          <li class="footer_apple_music">iCloud+ subscribers can subscribe to Apple Music for a reduced price of ₹119.00/month (Individual plan) or ₹145.00/month (Family plan).</li>
        </body></html>
        """
        ok_cell = asw.parse_discount_family(
            ok_html, "IN", "INR", "2026-12-15T10:00:00Z", "https://www.icloud.com/en-in/info/icloud-plus-tv-arcade"
        )
        self.assertEqual(ok_cell["status"], "ok")
        self.assertEqual(ok_cell["amount"], 145.0)
        self.assertEqual(ok_cell["currency"], "INR")

        tpl_html = """
        <html lang="zh-hk"><body>
          <div id="feature_apple_music">Apple Music</div>
          <li class="footer_apple_music">iCloud+ 訂户訂閱 Apple Music：家庭收費計劃為每月 [LOCAL PRICE]。</li>
        </body></html>
        """
        tpl_cell = asw.parse_discount_family(
            tpl_html, "HK", "HKD", "2026-12-15T10:00:00Z", "https://www.icloud.com/zh-hk/info/icloud-plus-tv-arcade"
        )
        self.assertEqual(tpl_cell["status"], "pending")
        self.assertIsNone(tpl_cell["amount"])

        hidden_html = """
        <html lang="en-ae"><body>
          <div id="feature_apple_music" class="feature countryhide">Apple Music</div>
          <li class="footer_apple_music">iCloud+ subscribers get AED 29.99/month (Family plan).</li>
        </body></html>
        """
        hid_cell = asw.parse_discount_family(
            hidden_html, "AE", "AED", "2026-12-15T10:00:00Z", "https://www.icloud.com/en-ae/info/icloud-plus-tv-arcade"
        )
        self.assertEqual(hid_cell["status"], "unavailable")

    def test_parse_apple_one_family_and_premier(self):
        us_html = """
        <div class="plan-tile plan-family">
          <p class="typography-plan-subhead plan-family">$27.95 /mo.</p>
          <span class="logo-music">Apple Music</span><span>200GB iCloud+</span>
        </div>
        <div class="plan-tile plan-premier">
          <p class="typography-plan-subhead plan-premier">$39.95 /mo.</p>
          <span class="logo-music">Apple Music</span><span>2TB iCloud+</span>
        </div>
        """
        fam, prem = asw.parse_apple_one_tiers(us_html, "US", "USD", "2026-12-15T10:00:00Z", "https://www.apple.com/apple-one/")
        self.assertEqual((fam["status"], fam["amount"], fam["currency"]), ("ok", 27.95, "USD"))
        self.assertEqual((prem["status"], prem["amount"], prem["currency"]), ("ok", 39.95, "USD"))

        jp_html = """
        <div class="plan-tile plan-family">
          <p class="typography-plan-subhead plan-family">月額 2,500円 /月</p>
          <span class="logo-music">Apple Music</span><span>iCloud+ 200GB</span>
        </div>
        """
        jp_fam, jp_prem = asw.parse_apple_one_tiers(jp_html, "JP", "JPY", "2026-12-15T10:00:00Z", "https://www.apple.com/jp/apple-one/")
        self.assertEqual((jp_fam["status"], jp_fam["amount"], jp_fam["currency"]), ("ok", 2500.0, "JPY"))
        self.assertEqual(jp_prem["status"], "unavailable")

    def test_normalize_fx_includes_bgn_irrevocable_euro_rate(self):
        codes = [f"{chr(65 + i // 26)}{chr(65 + i % 26)}X" for i in range(110)]
        payload = {
            "latestRates": [
                {"isoCode": code, "referenceDate": "2026-12-14", "eurRate": str(1.0 + idx * 0.1)}
                for idx, code in enumerate(codes)
            ]
        }
        fx = normalize_fx(payload)
        self.assertIn("BGN", fx["rates"])
        self.assertAlmostEqual(fx["rates"]["BGN"]["rate"], 1.95583, places=5)


if __name__ == "__main__":
    unittest.main()
