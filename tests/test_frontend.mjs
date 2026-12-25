import test from 'node:test';
import assert from 'node:assert/strict';

import {
  APPLE_COMBO_TIERS,
  DEFAULT_DISPLAY_CURRENCY,
  PRODUCT_CONFIG,
  applyOverridesAndGuardToProduct,
  buildAppleComboIndex,
  buildColumns,
  comboEntryConvertedTotal,
  convertedAmountFromPrice,
  filterAppleComboEntries,
  filterAppleGiftCards,
  filterAppleRefurbished,
  filterPixelRefurbished,
  filterSurfaceRefurbished,
  filterZhuanzhuanItems,
  flattenDisneyPlansAscending,
  formatConverted,
  formatDisneyMoney,
  formatEuro,
  formatFxUpdatedDisplay,
  formatOneTimeConverted,
  formatProductFreshness,
  formatTime,
  getAppleRefurbishedSpecOptions,
  getPixelRefurbishedSpecOptions,
  getSurfaceRefurbishedSpecOptions,
  getZhuanzhuanSpecOptions,
  minimumPricesForProduct,
  normalizeDisplayCurrency,
  productFromHash,
  sortDisneyCountriesByTier,
  sortRefurbishedItemsAscending,
} from '../public/app.js';

test('ChatGPT 8-tier column filters produce expected column counts', () => {
  assert.equal(PRODUCT_CONFIG.chatgpt.plans.length, 8);
  assert.equal(buildColumns('chatgpt', 'all').length, 13); // 5*2 + 1 plusAnnual apple-only + 2 team web-only
  assert.equal(buildColumns('chatgpt', 'personal').length, 11); // 5*2 + 1 plusAnnual
  assert.equal(buildColumns('chatgpt', 'team').length, 2);
  assert.equal(buildColumns('chatgpt', 'web').length, 7);
  assert.equal(buildColumns('chatgpt', 'apple').length, 6);
  const plusAnnualCol = buildColumns('chatgpt', 'apple').find((c) => c.plan === 'plusAnnual');
  assert.equal(plusAnnualCol.period, 'year');
  assert.equal(buildColumns('google_ultra', 'all').length, 4);
});

test('minimumPricesForProduct excludes suspectGrandfathered and historyStale cells', () => {
  const fx = { rates: { EUR: { rate: 1 }, TRY: { rate: 55.5 }, USD: { rate: 1.1 }, NGN: { rate: 1600 } } };
  const rawProd = {
    applePlans: ['ultra5x', 'ultra20x'],
    countries: [
      {
        code: 'TR',
        name: '土耳其',
        excluded: false,
        web: {
          cells: {
            ultra5x: { status: 'ok', currency: 'TRY', amount: 4749.99 },
            ultra20x: { status: 'ok', currency: 'TRY', amount: 8999.99 },
          },
        },
        apple: {
          cells: {
            // 1989.99 / 4749.99 = 0.4189 (< 0.65 -> suspectGrandfathered)
            ultra5x: { status: 'ok', currency: 'TRY', amount: 1989.99 },
            ultra20x: { status: 'ok', currency: 'TRY', amount: 2949.99 },
          },
        },
      },
      {
        code: 'NG',
        name: '尼日利亚',
        excluded: false,
        web: {
          cells: {
            ultra5x: { status: 'ok', currency: 'NGN', amount: 140000 }, // €87.50
            ultra20x: { status: 'pending', amount: null, currency: null },
          },
        },
        apple: {
          cells: {
            ultra5x: { status: 'ok', currency: 'NGN', amount: 150000, historyRetained: true, historyStale: true },
            ultra20x: { status: 'ok', currency: 'USD', amount: 199.99 },
          },
        },
      },
      {
        code: 'US',
        name: '美国',
        excluded: false,
        web: {
          cells: {
            ultra5x: { status: 'ok', currency: 'USD', amount: 124.99 },
            ultra20x: { status: 'ok', currency: 'USD', amount: 249.99 },
          },
        },
        apple: {
          cells: {
            ultra5x: { status: 'ok', currency: 'USD', amount: 124.99 },
            ultra20x: { status: 'ok', currency: 'USD', amount: 249.99 },
          },
        },
      },
    ],
  };

  const processed = applyOverridesAndGuardToProduct('google_ultra', rawProd, { entries: {} });
  const trRow = processed.countries.find((c) => c.code === 'TR');
  assert.equal(trRow.apple.cells.ultra5x.suspectGrandfathered, true);
  assert.equal(trRow.apple.cells.ultra5x.excludeFromMinCard, true);

  const cols = buildColumns('google_ultra', 'all');
  const mins = Object.fromEntries(minimumPricesForProduct(processed, cols, fx).map((m) => [m.column.key, m.winner]));

  // ultra5x-apple: TR excluded (suspect) and NG excluded (stale) -> must pick US!
  assert.equal(mins['ultra5x-apple'].country.code, 'US');
  // ultra20x-apple: TR excluded (suspect) -> must pick NG (USD 199.99)!
  assert.equal(mins['ultra20x-apple'].country.code, 'NG');
});

test('applyOverridesAndGuardToProduct promotes manual override and clears suspect flag', () => {
  const fx = { rates: { EUR: { rate: 1 }, TRY: { rate: 55.5 }, USD: { rate: 1.1 } } };
  const rawProd = {
    applePlans: ['ultra5x', 'ultra20x'],
    countries: [
      {
        code: 'TR',
        name: '土耳其',
        excluded: false,
        web: {
          cells: {
            ultra5x: { status: 'ok', currency: 'TRY', amount: 4749.99 },
            ultra20x: { status: 'ok', currency: 'TRY', amount: 8999.99 },
          },
        },
        apple: {
          cells: {
            ultra5x: { status: 'ok', currency: 'TRY', amount: 1989.99 },
            ultra20x: { status: 'ok', currency: 'TRY', amount: 2949.99 },
          },
        },
      },
    ],
  };
  const overrides = {
    entries: {
      'google_ultra:TR:apple:ultra5x': {
        product: 'google_ultra',
        country: 'TR',
        channel: 'apple',
        plan: 'ultra5x',
        currency: 'TRY',
        amount: 4749.99,
        note: 'Manual iOS verify',
      },
    },
  };
  const processed = applyOverridesAndGuardToProduct('google_ultra', rawProd, overrides);
  const tr5x = processed.countries[0].apple.cells.ultra5x;
  assert.equal(tr5x.manualOverride, true);
  assert.equal(tr5x.amount, 4749.99);
  assert.equal(tr5x.suspectGrandfathered, false);
  const mins = minimumPricesForProduct(processed, buildColumns('google_ultra', 'all'), fx);
  const a5 = mins.find((m) => m.column.key === 'ultra5x-apple');
  assert.equal(a5.winner.country.code, 'TR');
});

test('minimumPricesForProduct includes tax-inclusive ChatGPT web cells in ranking', () => {
  const fx = { rates: { EUR: { rate: 1 }, USD: { rate: 1.1 } } };
  const rawProd = {
    applePlans: ['go', 'plus', 'plusAnnual', 'pro100', 'pro200', 'pro500'],
    countries: [
      {
        code: 'BS',
        name: '巴哈马',
        excluded: false,
        web: { cells: { go: { status: 'ok', currency: 'USD', amount: 7.25, tax: 'inclusive', taxInclusive: true } } },
        apple: { cells: {} },
      },
      {
        code: 'US',
        name: '美国',
        excluded: false,
        web: { cells: { go: { status: 'ok', currency: 'USD', amount: 8.0, tax: 'exclusive', taxInclusive: false } } },
        apple: { cells: {} },
      },
    ],
  };
  const mins = minimumPricesForProduct(rawProd, buildColumns('chatgpt', 'web'), fx);
  const goMin = mins.find((m) => m.column.key === 'go-web');
  assert.equal(goMin.winner.country.code, 'BS');
  assert.equal(goMin.winner.cell.tax, 'inclusive');
});

test('formatTime formats ISO timestamps as YYYY-MM-DD HH:mm and handles empty/invalid input', () => {
  assert.match(formatTime('2026-11-13T05:03:13+00:00'), /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/);
  assert.equal(formatTime(null), '—');
  assert.equal(formatTime(''), '—');
  assert.equal(formatTime('not-a-date'), 'not-a-date');
});

test('formatFxUpdatedDisplay prefers official referenceDate and falls back to updatedAt', () => {
  const withRef = formatFxUpdatedDisplay({
    referenceDate: '2026-11-20',
    updatedAt: '2026-11-21T15:15:53+00:00',
  });
  assert.equal(withRef.text, '2026-11-20');
  assert.equal(withRef.datetime, '2026-11-20');

  const withoutRef = formatFxUpdatedDisplay({
    updatedAt: '2026-11-21T15:15:53+00:00',
  });
  assert.match(withoutRef.text, /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/);

  const empty = formatFxUpdatedDisplay(null);
  assert.equal(empty.text, '—');
});

test('formatProductFreshness uses webUpdatedAt and appleUpdatedAt instead of snapshot updatedAt', () => {
  const prod = {
    webUpdatedAt: '2026-11-13T05:03:13+00:00',
    appleUpdatedAt: '2026-11-13T05:04:48+00:00',
    updatedAt: '2026-11-21T16:48:02+00:00',
  };
  const fx = { referenceDate: '2026-11-20', updatedAt: '2026-11-21T15:15:53+00:00' };
  const expectedWeb = formatTime(prod.webUpdatedAt);
  const expectedApple = formatTime(prod.appleUpdatedAt);
  const snapshotTime = formatTime(prod.updatedAt);

  const freshness = formatProductFreshness(prod, fx);
  assert.equal(freshness.web.text, expectedWeb);
  assert.equal(freshness.apple.text, expectedApple);
  assert.notEqual(freshness.web.text, snapshotTime);
  assert.notEqual(freshness.apple.text, snapshotTime);
  assert.equal(freshness.fx.text, '2026-11-20');
});

test('productFromHash resolves all 16 products and Claude / Apple service / Gift Card / Refurbished / Zhuanzhuan filters', () => {
  assert.equal(productFromHash('#zhuanzhuan'), 'zhuanzhuan_mcp');
  assert.equal(productFromHash('#zz'), 'zhuanzhuan_mcp');
  assert.equal(productFromHash('#surface-refurbished'), 'surface_refurbished');
  assert.equal(productFromHash('#pixel-refurbished'), 'pixel_refurbished');
  assert.equal(productFromHash('#apple-refurbished'), 'apple_refurbished');
  assert.equal(productFromHash('#mac-mini'), 'apple_refurbished');
  assert.equal(productFromHash('#apple-gift-cards'), 'apple_gift_cards');
  assert.equal(productFromHash('#apple-combo'), 'apple_combo');
  assert.equal(productFromHash('#icloud-plus'), 'icloud_plus');
  assert.equal(productFromHash('#apple-music'), 'apple_music');
  assert.equal(productFromHash('#apple-one'), 'apple_one');
  assert.equal(productFromHash('#x-subscription'), 'x_subscription');
  assert.equal(productFromHash('#hbo-max'), 'hbo_max');
  assert.equal(productFromHash('#max'), 'hbo_max');
  assert.equal(productFromHash('#netflix'), 'netflix');
  assert.equal(productFromHash('#disney-plus'), 'disney_plus');
  assert.equal(productFromHash('#disney'), 'disney_plus');
  assert.equal(productFromHash('#claude'), 'claude');
  assert.equal(productFromHash('#google-ultra'), 'google_ultra');
  assert.equal(productFromHash('#chatgpt'), 'chatgpt');
  assert.equal(productFromHash(''), 'chatgpt');

  assert.equal(PRODUCT_CONFIG.claude.appleOnly, true);
  assert.equal(buildColumns('claude', 'all').length, 4);
  assert.equal(buildColumns('claude', 'monthly').length, 3);
  assert.equal(buildColumns('claude', 'annual').length, 1);
  assert.equal(buildColumns('claude', 'annual')[0].period, 'year');

  const clProcessed = applyOverridesAndGuardToProduct(
    'claude',
    {
      applePlans: ['proMonthly', 'proAnnual', 'maxMonthly', 'ultraMonthly'],
      countries: [{ code: 'US', name: '美国', excluded: false, apple: { cells: { proAnnual: { status: 'ok', amount: 214.99, currency: 'USD', period: 'year' } } } }],
    },
    {
      entries: {
        'claude:US:apple:proAnnual': { currency: 'USD', amount: 219.99, note: 'Annual test' },
      },
    },
  );
  assert.equal(clProcessed.countries[0].apple.cells.proAnnual.period, 'year');
  assert.equal(clProcessed.countries[0].apple.cells.proAnnual.amount, 219.99);

  assert.equal(buildColumns('x_subscription', 'all').length, 10);
  assert.equal(buildColumns('x_subscription', 'monthly').length, 8);
  assert.equal(buildColumns('x_subscription', 'annual').length, 2);
  assert.equal(buildColumns('x_subscription', 'web').length, 5);
  assert.equal(buildColumns('x_subscription', 'apple').length, 5);
  assert.equal(formatEuro(247.79, 'year'), '≈ €247.79 / 年');
  assert.equal(formatEuro(5.98, 'month'), '≈ €5.98 / 月');

  assert.equal(PRODUCT_CONFIG.icloud_plus.webOnly, true);
  assert.equal(buildColumns('icloud_plus', 'all').length, 5);
  assert.equal(buildColumns('icloud_plus', 'standard').length, 3);
  assert.equal(buildColumns('icloud_plus', 'large').length, 2);

  assert.equal(PRODUCT_CONFIG.apple_music.webOnly, true);
  assert.equal(buildColumns('apple_music', 'all').length, 2);
  assert.equal(buildColumns('apple_music', 'standalone').length, 1);
  assert.equal(buildColumns('apple_music', 'discount').length, 1);

  assert.equal(PRODUCT_CONFIG.apple_one.webOnly, true);
  assert.equal(buildColumns('apple_one', 'all').length, 2);
  assert.equal(buildColumns('apple_one', 'family').length, 1);
  assert.equal(buildColumns('apple_one', 'premier').length, 1);

  const gcSample = {
    countries: [
      { code: 'US', name: '美国', nameEn: 'United States', currency: 'USD', regionGroup: 'north_america', regionLabel: '北美', buyUrl: 'https://www.apple.com/shop/buy-giftcard/giftcard' },
      { code: 'JP', name: '日本', nameEn: 'Japan', currency: 'JPY', regionGroup: 'apac', regionLabel: '亚太', buyUrl: 'https://www.apple.com/jp/shop/buy-giftcard/giftcard' },
    ],
  };
  assert.equal(filterAppleGiftCards(gcSample, 'all', '').length, 2);
  assert.equal(filterAppleGiftCards(gcSample, 'apac', '').length, 1);
  assert.equal(filterAppleGiftCards(gcSample, 'all', 'jpy')[0].code, 'JP');
});

test('flattenDisneyPlansAscending and sortDisneyCountriesByTier sort strictly by EUR ascending', () => {
  const fx = {
    rates: {
      EUR: { rate: 1 },
      PHP: { rate: 69.5 },
      USD: { rate: 1.1 },
      IDR: { rate: 19900 },
    },
  };
  const prod = {
    countries: [
      {
        code: 'US',
        name: '美国',
        nameEn: 'United States',
        excluded: false,
        plans: [
          { name: 'Disney+', amount: 12.49, currency: 'USD', isBundle: false },
          { name: 'Disney+, Hulu Bundle', amount: 12.99, currency: 'USD', isBundle: true },
        ],
      },
      {
        code: 'PH',
        name: '菲律宾',
        nameEn: 'Philippines',
        excluded: false,
        plans: [
          { name: 'Disney+ Standard with Ads', amount: 199, currency: 'PHP', isBundle: false },
          { name: 'Disney+ Standard', amount: 289, currency: 'PHP', isBundle: false },
        ],
      },
      {
        code: 'ID',
        name: '印度尼西亚',
        nameEn: 'Indonesia',
        excluded: false,
        plans: [
          { name: 'Disney+ Standard with Ads', amount: 59000, currency: 'IDR', isBundle: false },
        ],
      },
    ],
  };

  const flat = flattenDisneyPlansAscending(prod, fx, '');
  assert.equal(flat.length, 5);
  assert.deepEqual(
    flat.map((r) => `${r.country.code}:${r.plan.name}`),
    [
      'PH:Disney+ Standard with Ads',
      'ID:Disney+ Standard with Ads',
      'PH:Disney+ Standard',
      'US:Disney+',
      'US:Disney+, Hulu Bundle',
    ],
  );
  for (let i = 1; i < flat.length; i += 1) {
    assert.ok(flat[i - 1].euro <= flat[i].euro);
  }

  const huluOnly = flattenDisneyPlansAscending(prod, fx, 'hulu');
  assert.equal(huluOnly.length, 1);
  assert.equal(huluOnly[0].country.code, 'US');

  const byTier0 = sortDisneyCountriesByTier(prod.countries, 0, fx);
  assert.deepEqual(byTier0.map((c) => c.code), ['PH', 'ID', 'US']);

  const byTier1 = sortDisneyCountriesByTier(prod.countries, 1, fx);
  assert.deepEqual(byTier1.map((c) => c.code), ['PH', 'US', 'ID']);

  assert.equal(formatDisneyMoney(59000, 'IDR'), 'IDR 59,000');
  assert.equal(formatDisneyMoney(9999, 'IQD'), 'IQD 9,999');
  assert.equal(formatDisneyMoney(12.49, 'USD'), 'USD 12.49');
});

test('display currency defaults to CNY and converts accurately across CNY, HKD, and EUR', () => {
  assert.equal(DEFAULT_DISPLAY_CURRENCY, 'CNY');
  assert.equal(normalizeDisplayCurrency(''), 'CNY');
  assert.equal(normalizeDisplayCurrency('unknown'), 'CNY');
  assert.equal(normalizeDisplayCurrency('hkd'), 'HKD');
  assert.equal(normalizeDisplayCurrency('EUR'), 'EUR');

  const fx = {
    rates: {
      EUR: { rate: 1 },
      CNY: { rate: 7.2 },
      HKD: { rate: 8.4 },
      USD: { rate: 1.08 },
    },
  };
  // Exact identity when source === target (no float rounding drift)
  assert.equal(convertedAmountFromPrice(20, 'CNY', fx, 'CNY'), 20);
  assert.equal(convertedAmountFromPrice(128, 'HKD', fx, 'HKD'), 128);
  assert.equal(convertedAmountFromPrice(2.99, 'EUR', fx, 'EUR'), 2.99);

  // Cross-currency via EUR pivot: USD 10.80 -> EUR 10.00 -> CNY 72.00 / HKD 84.00
  assert.ok(Math.abs(convertedAmountFromPrice(10.8, 'USD', fx, 'EUR') - 10) < 1e-9);
  assert.ok(Math.abs(convertedAmountFromPrice(10.8, 'USD', fx, 'CNY') - 72) < 1e-9);
  assert.ok(Math.abs(convertedAmountFromPrice(10.8, 'USD', fx, 'HKD') - 84) < 1e-9);

  assert.equal(formatConverted(64.9, 'month', 'CNY'), '≈ ¥64.90 / 月');
  assert.equal(formatConverted(1234.5, 'year', 'HKD'), '≈ HK$1,234.50 / 年');
  assert.equal(formatConverted(9.02, 'month', 'EUR'), '≈ €9.02 / 月');
  assert.equal(formatConverted(null, 'month', 'CNY'), '待更新汇率');
});

test('buildAppleComboIndex enumerates all 4 ways across 5 tiers in ascending order and syncs on updates', () => {
  const fx = {
    rates: {
      EUR: { rate: 1 },
      CNY: { rate: 7.2 },
      HKD: { rate: 8.4 },
      INR: { rate: 100 },
      MXN: { rate: 20 },
      EGP: { rate: 60 },
    },
  };
  const makeIcRow = (code, name, cur, p50, p200, p2t, p6t, p12t) => ({
    code,
    name,
    nameEn: code,
    flag: '',
    excluded: false,
    web: {
      cells: {
        gb50: { status: 'ok', amount: p50, currency: cur },
        gb200: { status: 'ok', amount: p200, currency: cur },
        tb2: { status: 'ok', amount: p2t, currency: cur },
        tb6: { status: 'ok', amount: p6t, currency: cur },
        tb12: { status: 'ok', amount: p12t, currency: cur },
      },
    },
  });
  const icProd = {
    webUpdatedAt: '2026-12-16T05:05:00Z',
    countries: [
      makeIcRow('IN', '印度', 'INR', 75, 219, 749, 2999, 5900),
      makeIcRow('MX', '墨西哥', 'MXN', 17, 49, 179, 499, 999),
      makeIcRow('CN', '中国', 'CNY', 6, 21, 68, 198, 398),
      makeIcRow('EG', '埃及', 'EGP', 49.99, 149.99, 599.99, 1799.99, 3499.99),
    ],
  };
  const amProd = {
    webUpdatedAt: '2026-12-16T05:06:00Z',
    countries: [
      {
        code: 'IN',
        name: '印度',
        excluded: false,
        web: {
          cells: {
            musicFamily: { status: 'ok', amount: 229, currency: 'INR' },
            icloudMusicFamily: { status: 'ok', amount: 145, currency: 'INR' },
          },
        },
      },
      {
        code: 'CN',
        name: '中国',
        excluded: false,
        web: {
          cells: {
            musicFamily: { status: 'ok', amount: 20, currency: 'CNY' },
            icloudMusicFamily: { status: 'unavailable', amount: null, currency: null },
          },
        },
      },
      {
        code: 'EG',
        name: '埃及',
        excluded: false,
        web: {
          cells: {
            musicFamily: { status: 'pending', amount: null, currency: null },
            icloudMusicFamily: { status: 'ok', amount: 69.99, currency: 'EGP' },
          },
        },
      },
    ],
  };

  const idx = buildAppleComboIndex(icProd, amProd, fx);
  // 4 storage x (2 standalone + 2 discount) = 16 per tier, 80 across 5 tiers
  assert.equal(idx.perTierCounts.tb2, 16);
  assert.equal(idx.totalCount, 80);
  assert.equal(idx.webUpdatedAt, '2026-12-16T05:06:00Z');

  for (const tier of APPLE_COMBO_TIERS) {
    const arr = idx.byTier[tier.key];
    for (let i = 1; i < arr.length; i += 1) {
      assert.ok(arr[i - 1].totalEur <= arr[i].totalEur, `${tier.key} not sorted ascending at ${i}`);
    }
  }

  // Cheapest 2TB: IN same-region way 2 (749 + 145 = 894 INR -> 8.94 EUR -> ¥64.368)
  const best2tb = idx.byTier.tb2[0];
  assert.equal(best2tb.way, 2);
  assert.equal(idx.storageList[best2tb.sIdx].code, 'IN');

  // Cheapest 6TB: MX 6TB (499/20=24.95) + EG 50GB+disc ((49.99+69.99)/60=1.9996) -> way 5!
  const best6tb = idx.byTier.tb6[0];
  assert.equal(best6tb.way, 5);
  assert.equal(idx.storageList[best6tb.sIdx].code, 'MX');
  assert.equal(idx.musicDiscount[best6tb.mIdx].code, 'EG');

  // CN-only music filter picks exact China standalone combos (CN 68 + CN 20 = exact ¥88.00)
  const cn2tb = filterAppleComboEntries(idx, 'tb2', 'cn_music', '');
  assert.equal(cn2tb.length, 4);
  const cnSame = cn2tb.find((e) => e.way === 1);
  assert.equal(comboEntryConvertedTotal(idx, 'tb2', cnSame, fx, 'CNY'), 88);

  // Sync check 1: when iCloud+ CN 2TB drops to CNY 10, CN 2TB + EG 50GB+disc (way 5) becomes #1 immediately
  const updatedIc = structuredClone(icProd);
  updatedIc.webUpdatedAt = '2026-12-16T08:00:00Z';
  updatedIc.countries.find((c) => c.code === 'CN').web.cells.tb2.amount = 10;
  const idx2 = buildAppleComboIndex(updatedIc, amProd, fx);
  assert.equal(idx2.webUpdatedAt, '2026-12-16T08:00:00Z');
  assert.equal(idx2.storageList[idx2.byTier.tb2[0].sIdx].code, 'CN');
  assert.equal(idx2.byTier.tb2[0].way, 5);
  assert.equal(idx2.musicDiscount[idx2.byTier.tb2[0].mIdx].code, 'EG');

  // Sync check 2: when Apple Music CN drops to CNY 1, CN same-region (way 1) becomes #1 immediately
  const updatedAm = structuredClone(amProd);
  updatedAm.webUpdatedAt = '2026-12-16T09:00:00Z';
  updatedAm.countries.find((c) => c.code === 'CN').web.cells.musicFamily.amount = 1;
  const idx3 = buildAppleComboIndex(updatedIc, updatedAm, fx);
  assert.equal(idx3.webUpdatedAt, '2026-12-16T09:00:00Z');
  assert.equal(idx3.storageList[idx3.byTier.tb2[0].sIdx].code, 'CN');
  assert.equal(idx3.byTier.tb2[0].way, 1);
  assert.equal(comboEntryConvertedTotal(idx3, 'tb2', idx3.byTier.tb2[0], fx, 'CNY'), 11);
});

test('apple_refurbished sorts ascending by converted price and formats one-time totals without / 月', () => {
  const fx = { rates: { EUR: { rate: 1 }, CNY: { rate: 8 }, HKD: { rate: 9 }, JPY: { rate: 180 }, KRW: { rate: 1600 } } };
  const prod = {
    macMini: {
      regions: [{ code: 'JP', name: '日本', status: 'out_of_stock', count: 0 }],
      items: [
        { id: 'HK:2', category: 'mac_mini', countryCode: 'HK', countryName: '香港', modelLabel: 'Mac mini M4 Pro', chip: 'M4 Pro', memory: '48 GB', storage: '1 TB', amount: 18000, currency: 'HKD' },
        { id: 'KR:1', category: 'mac_mini', countryCode: 'KR', countryName: '韩国', modelLabel: 'Mac mini M4', chip: 'M4', memory: '16 GB', storage: '256 GB', amount: 1600000, currency: 'KRW' },
      ],
    },
    iphoneJp: {
      region: { code: 'JP', name: '日本', status: 'in_stock', count: 1 },
      items: [
        { id: 'JP:1', category: 'iphone_jp', countryCode: 'JP', countryName: '日本', modelLabel: 'iPhone 15', storage: '128 GB', amount: 90000, currency: 'JPY' },
      ],
    },
  };
  const sorted = sortRefurbishedItemsAscending(prod.macMini.items, fx, 'CNY');
  assert.deepEqual(sorted.map((x) => x.item.countryCode), ['KR', 'HK']);
  assert.equal(sorted[0].converted, 8000);
  assert.equal(formatOneTimeConverted(sorted[0].converted, 'CNY'), '≈ ¥8,000.00');
  assert.equal(formatOneTimeConverted(sorted[0].converted, 'CNY').includes('/ 月'), false);

  const fJp = filterAppleRefurbished(prod, 'JP', '', fx, 'HKD');
  assert.equal(fJp.includeMini, true);
  assert.equal(fJp.includeIphone, true);
  assert.equal(fJp.macMini.length, 0);
  assert.equal(fJp.iphoneJp.length, 1);

  const fSearch = filterAppleRefurbished(prod, 'all', '48 gb', fx, 'EUR');
  assert.equal(fSearch.macMini.length, 1);
  assert.equal(fSearch.iphoneJp.length, 0);

  const specOpts = getAppleRefurbishedSpecOptions(prod);
  assert.deepEqual(specOpts.chips, ['M4', 'M4 Pro']);
  assert.deepEqual(specOpts.memories, ['16 GB', '48 GB']);
  assert.deepEqual(specOpts.iphoneModels, ['iPhone 15']);
  assert.deepEqual(specOpts.iphoneStorages, ['128 GB']);

  const fChip = filterAppleRefurbished(prod, 'all', '', fx, 'CNY', { chip: 'M4 Pro' });
  assert.equal(fChip.macMini.length, 1);
  assert.equal(fChip.macMini[0].item.countryCode, 'HK');
  assert.equal(fChip.includeIphone, false);

  const fMem = filterAppleRefurbished(prod, 'all', '', fx, 'CNY', { memory: '16 GB' });
  assert.equal(fMem.macMini.length, 1);
  assert.equal(fMem.macMini[0].item.countryCode, 'KR');
  assert.equal(fMem.includeIphone, false);

  const fIpStorage = filterAppleRefurbished(prod, 'iphone_jp', '', fx, 'CNY', { iphoneStorage: '128 GB' });
  assert.equal(fIpStorage.includeMini, false);
  assert.equal(fIpStorage.iphoneJp.length, 1);
  const fIpMiss = filterAppleRefurbished(prod, 'iphone_jp', '', fx, 'CNY', { iphoneStorage: '1 TB' });
  assert.equal(fIpMiss.iphoneJp.length, 0);
});

test('surface_refurbished and pixel_refurbished filter and sort ascending cleanly', () => {
  const fx = { rates: { EUR: { rate: 1 }, CNY: { rate: 8 }, USD: { rate: 1 }, JPY: { rate: 160 } } };
  const surfaceProd = {
    items: [
      { id: 'US:1', series: 'Surface Pro', channel: 'consumer', modelLabel: 'Surface Pro 13" (11 代)', memory: '16 GB', storage: '256 GB', inStock: true, amount: 855, currency: 'USD' },
      { id: 'US:2', series: 'Surface Go', channel: 'business', modelLabel: 'Surface Go 4 商用版', memory: '8 GB', storage: '128 GB', inStock: false, amount: 499, currency: 'USD' },
    ],
  };
  const sOpts = getSurfaceRefurbishedSpecOptions(surfaceProd, 'all');
  assert.deepEqual(sOpts.memories, ['8 GB', '16 GB']);
  assert.deepEqual(sOpts.storages, ['128 GB', '256 GB']);
  const sAll = filterSurfaceRefurbished(surfaceProd, 'all', fx, 'CNY');
  assert.deepEqual(sAll.items.map((x) => x.item.id), ['US:2', 'US:1']);
  const sStock = filterSurfaceRefurbished(surfaceProd, 'in_stock', fx, 'CNY');
  assert.deepEqual(sStock.items.map((x) => x.item.id), ['US:1']);
  const sSeries = filterSurfaceRefurbished(surfaceProd, 'Surface Go', fx, 'CNY');
  assert.deepEqual(sSeries.items.map((x) => x.item.id), ['US:2']);

  const pixelProd = {
    items: [
      { id: 'US:1', countryCode: 'US', modelLabel: 'Pixel 8a', storage: '128 GB', inStock: true, amount: 339, currency: 'USD' },
      { id: 'JP:1', countryCode: 'JP', modelLabel: 'Pixel 9a', storage: '128 GB', inStock: false, amount: 48000, currency: 'JPY' },
    ],
  };
  const pOpts = getPixelRefurbishedSpecOptions(pixelProd, 'all');
  assert.deepEqual(pOpts.models, ['Pixel 8a', 'Pixel 9a']);
  const pAll = filterPixelRefurbished(pixelProd, 'all', fx, 'CNY');
  assert.deepEqual(pAll.items.map((x) => x.item.countryCode), ['JP', 'US']);
  const pInStock = filterPixelRefurbished(pixelProd, 'in_stock', fx, 'CNY');
  assert.deepEqual(pInStock.items.map((x) => x.item.countryCode), ['US']);

  const zzProd = {
    items: [
      { id: 'ZZ:1', category: 'mac_mini', modelLabel: 'Mac mini M4', chip: 'M4', memory: '16 GB', conditionGroup: '95新', amount: 4488, promoPrice: 3988, promotion: '满3598减500', currency: 'CNY' },
      { id: 'ZZ:1B', category: 'mac_mini', modelLabel: 'Mac mini M4', chip: 'M4', memory: '16 GB', conditionGroup: '95新', amount: 4188, currency: 'CNY' },
      { id: 'ZZ:2', category: 'pixel', modelLabel: 'Pixel 9', storage: '128 GB', conditionGroup: '9成新', amount: 2928, promoPrice: 2688, promotion: '满2598减240', currency: 'CNY' },
      { id: 'ZZ:3', category: 'surface', modelLabel: 'Surface Laptop 7', memory: '16 GB', conditionGroup: '95新', amount: 4558, currency: 'CNY' },
    ],
  };
  const zOpts = getZhuanzhuanSpecOptions(zzProd, 'mac_mini');
  assert.deepEqual(zOpts.primaries, ['M4']);
  assert.deepEqual(zOpts.secondaries, ['16 GB']);
  assert.deepEqual(zOpts.conditions, ['95新']);
  const zAll = filterZhuanzhuanItems(zzProd, 'all', fx, 'CNY');
  // ZZ:1 (amount 4488, promoPrice 3988) must sort BEFORE ZZ:1B (amount 4188, no promo)
  assert.deepEqual(zAll.items.map((x) => x.item.id), ['ZZ:2', 'ZZ:1', 'ZZ:1B', 'ZZ:3']);
  assert.equal(zAll.items[1].effectiveAmount, 3988);
  assert.equal(zAll.items[1].hasPromo, true);
  assert.equal(zAll.items[1].converted, 3988);
  const zMini = filterZhuanzhuanItems(zzProd, 'mac_mini', fx, 'CNY', { primary: 'M4', condition: '95新' });
  assert.deepEqual(zMini.items.map((x) => x.item.id), ['ZZ:1', 'ZZ:1B']);
});
