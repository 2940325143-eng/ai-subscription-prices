/* Unified global cloud subscription & refurbished/secondhand hardware explorer (16 products / views) */

export const PRODUCT_CONFIG = Object.freeze({
  chatgpt: Object.freeze({
    key: 'chatgpt',
    mode: 'fixed_channels',
    title: 'ChatGPT',
    eyebrow: 'OFFICIAL WEB + APP STORE · MONTHLY + PLUS ANNUAL',
    description: '个人月付 5 档（GO / Plus / Pro 100 / Pro 200 / Pro 500）、App Store Plus 年付（全年总额）与团队 2 档（Business Standard / Premium）。官网优先采用不含税直出月付，官方仅提供含税价时标注「含税」直接入表并参与排名；App Store 单独提取 Plus 年付，月付档自动隔离年付并按新开用户取最高价。',
    note: 'ChatGPT 官网优先取 tax="exclusive" 不含税直出月付字段；若某国某档官方仅返回 tax="inclusive"，则贴「含税」标签入表参与排名（绝不推算扣税）。App Store「Plus 年付」为全年一次扣款总额（按 / 年 展示），不与官网月付做 65% 交叉标疑。',
    plans: Object.freeze([
      { key: 'go', label: 'ChatGPT GO', badge: 'GO', badgeClass: '', channels: ['web', 'apple'], group: 'personal' },
      { key: 'plus', label: 'ChatGPT Plus', badge: 'Plus', badgeClass: '', channels: ['web', 'apple'], group: 'personal' },
      { key: 'plusAnnual', label: 'Plus 年付', badge: 'Plus 年付', badgeClass: 'tier-team', channels: ['apple'], group: 'personal', period: 'year' },
      { key: 'businessStandard', label: 'Business Std', badge: '团队标准', badgeClass: 'tier-team', channels: ['web'], group: 'team' },
      { key: 'pro100', label: 'Pro 100', badge: 'Pro 100', badgeClass: 'tier-purple', channels: ['web', 'apple'], group: 'personal' },
      { key: 'businessPremium', label: 'Business Prem', badge: '团队高级', badgeClass: 'tier-team', channels: ['web'], group: 'team' },
      { key: 'pro200', label: 'Pro 200', badge: 'Pro 200', badgeClass: 'tier-purple', channels: ['web', 'apple'], group: 'personal' },
      { key: 'pro500', label: 'Pro 500', badge: 'Pro 500', badgeClass: 'tier-purple', channels: ['web', 'apple'], group: 'personal' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 8 档' },
      { key: 'personal', label: '个人 6 档' },
      { key: 'team', label: '团队 2 档' },
      { key: 'web', label: '仅官网' },
      { key: 'apple', label: '仅 App Store' },
    ]),
  }),
  google_ultra: Object.freeze({
    key: 'google_ultra',
    mode: 'fixed_channels',
    title: 'Google AI Ultra',
    eyebrow: 'OFFICIAL WEB + APP STORE · MONTHLY ONLY',
    description: 'Google AI Ultra 5×（20 TB）与 20×（30 TB）全球月价。官网通过住宅代理同会话核验当地 IP、本币与数字；App Store 扫描 Google 全部含内购软件并按涨价后新开用户取最高有效月价。',
    note: '官网仅采用 Google 官方地区正常月付标价（确系仅收美元地区按美元折算）。App Store 每日 05:05 直连巡检，同币种低于官网 65%（如仅老用户旧续订价进 Top 10）将标黄并移出最低价看板。',
    plans: Object.freeze([
      { key: 'ultra5x', label: 'Ultra 5× (20 TB)', badge: '5×', badgeClass: '', channels: ['web', 'apple'], group: 'personal' },
      { key: 'ultra20x', label: 'Ultra 20× (30 TB)', badge: '20×', badgeClass: 'tier-purple', channels: ['web', 'apple'], group: 'personal' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 2 档' },
      { key: 'web', label: '仅官网' },
      { key: 'apple', label: '仅 App Store' },
    ]),
  }),
  claude: Object.freeze({
    key: 'claude',
    mode: 'fixed_channels',
    appleOnly: true,
    disableSuspectGuard: true,
    title: 'Claude',
    eyebrow: 'OFFICIAL APPLE APP STORE · ZERO PROXY · 4 TIERS',
    description: '零住宅代理直连苹果全球 175 个官方 App Store 商店区采集 Claude by Anthropic 全部 4 档内购订阅：Pro 月付、Pro 年付（全年总额）、Max 月付（5×）与 Ultra 月付（20×），自动隔离促销试用项并按新开用户取同名最高价。',
    note: 'Claude 仅上架 4 档 App Store 内购（远低于苹果 Top 10 展示上限），各上架区均可直连拿齐；若未来某区涨价并保留老用户低价续订 SKU，采集器自动取同名最高新开价。官网网页端不设低价区且全球锚定 $20 / $200(年) / $100 / $200 美元基准。',
    footnote: '点击任意价格格查看 App Store 商品原名、候选明细与官方商店直达链接。极少数体量极小商店区因暂无购买记录苹果暂未露出对应档位（标「待核实」）；确认未上架 Claude 的地区（HTTP 404）已归入表底折叠区。每日 05:05 零代理自动巡检。',
    plans: Object.freeze([
      { key: 'proMonthly', label: 'Pro 月付', badge: 'Pro 月', badgeClass: '', channels: ['apple'], group: 'monthly', period: 'month' },
      { key: 'proAnnual', label: 'Pro 年付', badge: 'Pro 年付', badgeClass: 'tier-team', channels: ['apple'], group: 'annual', period: 'year' },
      { key: 'maxMonthly', label: 'Max 月付 (5×)', badge: 'Max', badgeClass: 'tier-purple', channels: ['apple'], group: 'monthly', period: 'month' },
      { key: 'ultraMonthly', label: 'Ultra 月付 (20×)', badge: 'Ultra', badgeClass: 'tier-purple', channels: ['apple'], group: 'monthly', period: 'month' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 4 档' },
      { key: 'monthly', label: '月付 3 档' },
      { key: 'annual', label: '仅 Pro 年付' },
    ]),
  }),
  disney_plus: Object.freeze({
    key: 'disney_plus',
    mode: 'dynamic_plans',
    title: 'Disney+',
    eyebrow: 'OFFICIAL DISNEYPLUS.COM · MONTHLY ONLY',
    description: '直连 disneyplus.com 官方定价帮助接口采集全球 101 个官方国家/地区含 Disney+ 月付套餐（含独立套餐与含 Disney+ 捆绑包），展示本地月付金额并按各区价格由低到高排列，支持全部套餐折算升序筛选。',
    footnote: '点击任意套餐查看官方说明、原始月付文本与已排除项（如 Extra Member、独立附加包、停售旧套餐与非 Disney+ 套餐）。所有价格直接采集自 disneyplus.com 官方定价帮助接口，零住宅代理消耗，每日 05:05 自动同步。',
    note: '',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'by_region', label: '按地区分档（由低到高）' },
      { key: 'all_asc', label: '全部套餐升序（低→高）' },
    ]),
  }),
  netflix: Object.freeze({
    key: 'netflix',
    mode: 'dynamic_plans',
    title: 'Netflix',
    eyebrow: 'OFFICIAL NETFLIX.COM · MONTHLY ONLY',
    description: '直连 help.netflix.com 官方定价页采集全球 208 个有效国家/地区月付套餐（自动隔离 Extra Member 额外成员费与停售旧档），展示本地月付金额并按各区价格由低到高排列，支持全部套餐折算升序筛选。',
    footnote: '点击任意套餐查看官方权益说明、原始月付文本与已排除项（如 Extra Member 额外成员费、已停售 Basic 档）。所有价格直接采集自 help.netflix.com 官方定价页，零住宅代理消耗，每日 05:05 自动同步。',
    note: '',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'by_region', label: '按地区分档（由低到高）' },
      { key: 'all_asc', label: '全部套餐升序（低→高）' },
    ]),
  }),
  hbo_max: Object.freeze({
    key: 'hbo_max',
    mode: 'dynamic_plans',
    title: 'HBO Max',
    eyebrow: 'OFFICIAL HBOMAX.COM · MONTHLY ONLY',
    description: '零住宅代理直连 www.hbomax.com 各地区官网采集全球有效月付套餐（含独立套餐与含 HBO Max 月付捆绑包，自动剔除 12 期年付合约、季付/年付与纯体育包），展示本地月付金额并按各区价格由低到高排列，支持全部套餐折算升序筛选。',
    footnote: '点击任意套餐查看官方权益说明、原始月付文本与已排除项（如 Anual en cuotas / Saver 12 期合约价、季付/年付、以及不含 HBO Max 的纯 TNT Sports 体育包）。所有价格直接采集自 www.hbomax.com 官方页面，零住宅代理消耗，每日 05:05 自动同步。',
    note: '',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'by_region', label: '按地区分档（由低到高）' },
      { key: 'all_asc', label: '全部套餐升序（低→高）' },
    ]),
  }),
  x_subscription: Object.freeze({
    key: 'x_subscription',
    mode: 'fixed_channels',
    disableSuspectGuard: true,
    title: 'The X Subscription',
    eyebrow: 'OFFICIAL DIRECT CATALOG · WEB + APP STORE · NO TOP-10 LIMIT',
    description: '免住宅代理直连 xAI 官方计费目录（不依赖 Apple Top 10）采集全球 5 档订阅：Plus 月付、Premium 月付、Premium 年付（全年一次扣款总额）、Super 月付、Ultra 月付，官网与 App Store 共 10 列对比。',
    note: '官网直连 STRIPE 目录（platform=1）；App Store 端 Plus 走 Grok Advanced Commerce（platform=3），Premium（月/年）、Super、Ultra 采用精确 APPLE_IAP（platform=6）目录价。Premium 年付为全年总价（按全年总额折算 / 年），不按月折算。',
    footnote: '点击任意价格格查看官方计费平台、计税口径与候选对比。云端通过 GitHub Encrypted Secret（X_SUBSCRIPTION_COOKIES_JSON）每日 05:05 零代理自动同步；若会话到期将自动保留上次有效数据。',
    plans: Object.freeze([
      { key: 'plus', label: 'Plus 月付', badge: 'Plus', badgeClass: '', channels: ['web', 'apple'], group: 'monthly', period: 'month' },
      { key: 'premium', label: 'Premium 月付', badge: 'Premium', badgeClass: '', channels: ['web', 'apple'], group: 'monthly', period: 'month' },
      { key: 'premiumAnnual', label: 'Premium 年付', badge: '年付', badgeClass: 'tier-team', channels: ['web', 'apple'], group: 'annual', period: 'year' },
      { key: 'super', label: 'Super 月付', badge: 'Super', badgeClass: 'tier-purple', channels: ['web', 'apple'], group: 'monthly', period: 'month' },
      { key: 'ultra', label: 'Ultra 月付', badge: 'Ultra', badgeClass: 'tier-purple', channels: ['web', 'apple'], group: 'monthly', period: 'month' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 5 档' },
      { key: 'monthly', label: '月付 4 档' },
      { key: 'annual', label: '仅 Premium 年付' },
      { key: 'web', label: '仅官网' },
      { key: 'apple', label: '仅 App Store' },
    ]),
  }),
  icloud_plus: Object.freeze({
    key: 'icloud_plus',
    mode: 'fixed_channels',
    webOnly: true,
    disableSuspectGuard: true,
    title: 'iCloud+',
    eyebrow: 'OFFICIAL APPLE SUPPORT 108047 · ZERO PROXY · MONTHLY ONLY',
    description: '零住宅代理直连苹果官方支持页（support.apple.com/en-us/108047）采集全球 175 个国家/地区独立 iCloud+ 全部 5 个容量档位月费（50 GB / 200 GB / 2 TB / 6 TB / 12 TB），欧元区 20 国同步展开并支持人民币 / 港币 / 欧元实时折算。',
    note: '所有标价源自苹果官方 iCloud+ 全球定价表（含欧元区统一价），点击任意价格格可查看该国计税脚注（含税 / VAT / 美国州税）。每日北京时间 05:05 自动直连同步。',
    footnote: '点击任意价格格查看官方计税脚注（脚注 2/3/4/5）与来源原文。保加利亚 BGN 按欧盟不可撤销固定汇率（1 EUR = 1.95583 BGN）换算；俄罗斯 RUB 因意大利央行暂停挂牌，保留原始卢布标价。',
    plans: Object.freeze([
      { key: 'gb50', label: '50 GB', badge: '50GB', badgeClass: '', channels: ['web'], group: 'standard' },
      { key: 'gb200', label: '200 GB', badge: '200GB', badgeClass: '', channels: ['web'], group: 'standard' },
      { key: 'tb2', label: '2 TB', badge: '2TB', badgeClass: 'tier-team', channels: ['web'], group: 'standard' },
      { key: 'tb6', label: '6 TB', badge: '6TB', badgeClass: 'tier-purple', channels: ['web'], group: 'large' },
      { key: 'tb12', label: '12 TB', badge: '12TB', badgeClass: 'tier-purple', channels: ['web'], group: 'large' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 5 档' },
      { key: 'standard', label: '常用 3 档（50GB–2TB）' },
      { key: 'large', label: '大容量（6TB / 12TB）' },
    ]),
  }),
  apple_music: Object.freeze({
    key: 'apple_music',
    mode: 'fixed_channels',
    webOnly: true,
    disableSuspectGuard: true,
    title: 'Apple Music 家庭',
    eyebrow: 'OFFICIAL APPLE.COM + ICLOUD+ OFFER · ZERO PROXY · FAMILY (6 PEOPLE)',
    description: '零住宅代理直连对比全球各地区「独立 Apple Music 家庭方案（6 人）月费」（76 区含单国精确价与拉美/加勒比区域参考价）与「官方 iCloud+ 专属权益加购完整版 Apple Music 家庭优惠月费」（96 区）。',
    note: '左列「独立家庭」源自 apple.com 各区官网及 /la/・/lae/ 区域页（无单国脚注的拉美/加勒比 26 国标注「区域参考」）；右列「iCloud+ 优惠加购」源自 icloud.com 官方专属权益页与 Apple Newsroom，需同账号持有 Apple 直付 iCloud+ 套餐。',
    footnote: '点击任意价格格查看官方原文摘录、适用条件与直达链接。独立家庭未建官网页的中小国家显示「待核实」；未上线新版 iCloud+ 优惠的地区在右列显示「不支持」。勾选「只看有有效月价」可隐藏双列均无价地区。',
    plans: Object.freeze([
      { key: 'musicFamily', label: '独立家庭（6 人）', badge: '独立', badgeClass: '', channels: ['web'], group: 'standalone' },
      { key: 'icloudMusicFamily', label: 'iCloud+ 加购家庭（6 人）', badge: 'iCloud+ 优惠', badgeClass: 'tier-team', channels: ['web'], group: 'discount' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 2 项对比' },
      { key: 'standalone', label: '仅独立家庭' },
      { key: 'discount', label: '仅 iCloud+ 加购优惠' },
    ]),
  }),
  apple_one: Object.freeze({
    key: 'apple_one',
    mode: 'fixed_channels',
    webOnly: true,
    disableSuspectGuard: true,
    title: 'Apple One',
    eyebrow: 'OFFICIAL APPLE.COM · ZERO PROXY · FAMILY & PREMIER',
    description: '零住宅代理直连采集目前仍对新用户开放且官网公开标价的 Apple One 家庭（Family · 6 人 + 200 GB，30 区）与高级（Premier · 6 人 + 2 TB + Fitness+，16 区）各地区月费。',
    note: '主表仅展示官方支持页 118205 确认仍对新用户开放且苹果官网有公开标价的 30 个地区（仅支持 Family 的地区在高级列标「不支持」）。经 3 轮重试确认无官网价格页的 13 个地区与已停售新开仅限老用户续订的 59 个地区均分类收录于表底折叠区。',
    footnote: '点击任意价格格查看官方套餐权益与直达链接。系统每次自动解析 support.apple.com/en-us/118205 全部停售脚注（如 2026-09-14 与 2026-12-14 批次），未来若苹果继续扩大停售范围将自动同步隔离。',
    plans: Object.freeze([
      { key: 'oneFamily', label: 'Apple One 家庭（200GB）', badge: 'Family', badgeClass: '', channels: ['web'], group: 'family' },
      { key: 'onePremier', label: 'Apple One 高级（2TB）', badge: 'Premier', badgeClass: 'tier-purple', channels: ['web'], group: 'premier' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 2 档' },
      { key: 'family', label: '仅家庭（Family）' },
      { key: 'premier', label: '仅高级（Premier）' },
    ]),
  }),
  apple_combo: Object.freeze({
    key: 'apple_combo',
    mode: 'apple_combo',
    webOnly: true,
    disableSuspectGuard: true,
    title: 'iCloud+ × Apple Music 组合穷举',
    eyebrow: 'LIVE COMBINATORIAL EXPLORER · 5 TIERS × 4 WAYS · AUTO-SYNCED',
    description: '实时联动 iCloud+（5 档全地区）与 Apple Music 家庭（独立 + iCloud+ 加购），穷举除 Apple One 外的全部 4 种组合方式（同区双独购、同区加购、跨区独立、跨区 50GB 撬动加购），按 50 GB / 200 GB / 2 TB / 6 TB / 12 TB 五列各自升序排列。',
    note: '每当 iCloud+、Apple Music 家庭、汇率或人工校准更新时自动同步重算全部组合。点击顶部最低价卡片或任意表格单元查看分项账单、官方直达链接与 Apple 家庭共享跨区规则；支持底部翻页或跳至任意名次。',
    footnote: '4 种组合方式：方式 1 同区双独购、方式 2 同区加购（附赠 Apple TV+ & Arcade）、方式 4 跨区空间+独立音乐、方式 5 跨区空间+50GB 撬动加购（附赠 B 区 TV+ & Arcade）。数据 100% 实时派生自本站 iCloud+ 与 Apple Music 家庭最新数据。',
    plans: Object.freeze([
      { key: 'gb50', label: '50 GB', badge: '50GB', badgeClass: '' },
      { key: 'gb200', label: '200 GB', badge: '200GB', badgeClass: '' },
      { key: 'tb2', label: '2 TB', badge: '2TB', badgeClass: 'tier-team' },
      { key: 'tb6', label: '6 TB', badge: '6TB', badgeClass: 'tier-purple' },
      { key: 'tb12', label: '12 TB', badge: '12TB', badgeClass: 'tier-purple' },
    ]),
    filters: Object.freeze([
      { key: 'all', label: '全部 4 种方式' },
      { key: 'same_region', label: '仅同区（方式 1+2）' },
      { key: 'way2', label: '仅同区加购（方式 2）' },
      { key: 'cross_region', label: '仅跨区（方式 4+5）' },
      { key: 'cn_music', label: '音乐留国区（CN）' },
    ]),
  }),
  apple_gift_cards: Object.freeze({
    key: 'apple_gift_cards',
    mode: 'gift_cards',
    webOnly: true,
    disableSuspectGuard: true,
    title: '苹果官网直售礼品卡',
    eyebrow: 'OFFICIAL APPLE.COM DIRECT · APP STORE & IAP USABLE · 23 COUNTRIES',
    description: '全球实测支持「苹果官网直售 Email 电子卡 + 可兑换至 App Store 应用内购与订阅」的全部 23 个国家/地区官网直购链接，点击链接即可直接跳转对应国家 Apple 官网下单。',
    note: '',
    footnote: '仅收录官网直售统一版 Apple Gift Card（明文支持 App Store 应用内购、iCloud+、Apple Music 及各类订阅）的 23 个国家/地区；每日 05:05 零代理自动核验苹果全球站点。表底折叠区另附 9 个官网直售但仅限买硬件、不可用于 App Store 内购的避坑地区。',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'all', label: '全部 23 国' },
      { key: 'north_america', label: '北美 (2)' },
      { key: 'apac', label: '亚太 (2)' },
      { key: 'middle_east', label: '中东 (2)' },
      { key: 'europe_eur', label: '欧洲 · 欧元区 (11)' },
      { key: 'europe_non_eur', label: '欧洲 · 非欧元区 (6)' },
    ]),
  }),
  apple_refurbished: Object.freeze({
    key: 'apple_refurbished',
    mode: 'apple_refurbished',
    webOnly: true,
    disableSuspectGuard: true,
    title: '苹果官翻',
    eyebrow: 'OFFICIAL APPLE CERTIFIED REFURBISHED · ZERO PROXY · DAILY 05:05',
    description: '零住宅代理每日 05:05 自动直连苹果官网翻新专区，追踪日本、韩国、新加坡、台湾、香港、美国 6 地官翻 Mac mini 与日本官网官翻 iPhone 实时库存与官网标价，全部按当前所选币种（人民币 / 港币 / 欧元）升序排列。',
    note: '仅收录 Apple 官方认证翻新直售库存（含一年官方保修与直达链接）；价格为一次性买断总价，随顶部「人民币 / 港币 / 欧元」切换实时重算。注意美区标价不含州消费税，其余 5 地为含税或免税价。',
    footnote: '澳门（MO）无苹果官方线上商店；韩国、新加坡、台湾、香港官网未开放官翻 iPhone 服务，仅日本官网直售官翻 iPhone。美区 Mac mini 标价不含州消费税。库存实时变动，某地显示「暂时缺货（0 款）」表示已开放该服务但当前暂无上架；每日北京时间 05:05 自动复查补货。',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'all', label: '全部（Mac mini + iPhone）' },
      { key: 'mac_mini', label: '官翻 Mac mini（6 地）' },
      { key: 'iphone_jp', label: '日区官翻 iPhone' },
      { key: 'JP', label: '🇯🇵 日本' },
      { key: 'KR', label: '🇰🇷 韩国' },
      { key: 'SG', label: '🇸🇬 新加坡' },
      { key: 'TW', label: '🇹🇼 台湾' },
      { key: 'HK', label: '🇭🇰 香港' },
      { key: 'US', label: '🇺🇸 美国' },
    ]),
  }),
  surface_refurbished: Object.freeze({
    key: 'surface_refurbished',
    mode: 'surface_refurbished',
    webOnly: true,
    disableSuspectGuard: true,
    title: 'Microsoft Surface 官翻',
    eyebrow: 'OFFICIAL MICROSOFT STORE US · CERTIFIED REFURBISHED · CONSUMER + BUSINESS',
    description: '零住宅代理遍历美国微软官网个人版、总集合与商用版全部 3 个官方翻新集合，并调用微软官方配置器接口展开全部型号与配置（处理器 / 屏幕 / 内存 / 硬盘 / 颜色 / 网络 / 实时库存），按当前所选币种升序排列。',
    note: '仅美区微软官网直售面向个人消费者的 Certified Refurbished Surface（日/韩/新/台/港同名集合为空，仅作售后换机；澳门 404）。本页同时收录个人版与商用版（含 Surface Go 4、Laptop Go 2、Laptop 5/6 等仅在商用线出现的官翻机型），标价不含州消费税。',
    footnote: '旧款型号（如 Surface Pro 7+/8/X/10、Surface Go 2/3、Surface Laptop 4、Surface Laptop Studio 2 等）当前在微软美区官方翻新商城未在售；若微软日后重新上架，每日北京时间 05:05 的自动巡检会自动抓取并展开全部配置。点击任意配置可查看微软官方 MPN、原价 MSRP 与直达链接。',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'all', label: '全部全系' },
      { key: 'in_stock', label: '仅看有货' },
      { key: 'Surface Pro', label: 'Surface Pro' },
      { key: 'Surface Laptop', label: 'Surface Laptop' },
      { key: 'Surface Go', label: 'Surface Go' },
      { key: 'Surface Laptop Go', label: 'Laptop Go' },
      { key: 'consumer', label: '个人版' },
      { key: 'business', label: '商用版' },
    ]),
  }),
  pixel_refurbished: Object.freeze({
    key: 'pixel_refurbished',
    mode: 'pixel_refurbished',
    webOnly: true,
    disableSuspectGuard: true,
    title: 'Google Pixel 官翻',
    eyebrow: 'OFFICIAL GOOGLE STORE · US & JP CERTIFIED REFURBISHED · ZERO PROXY',
    description: '零住宅代理每日 05:05 自动直连美国与日本 Google 商店官方认证翻新专区，实时解析全部上架机型的容量、配色、制式与有货/缺货状态，按当前所选币种（人民币 / 港币 / 欧元）升序排列。',
    note: '全球仅美国与日本 Google 商店开放官方 Certified Refurbished Pixel 直售（新加坡/台湾仅售新机，韩国/香港/澳门无官方商店）。美区标价不含州消费税，日区标价含消费税；均含 Google 1 年官方限定保修。',
    footnote: 'Google 商店会同时展示暂缺货（Out of stock / 在庫なし）的官翻 SKU 及官方定价，本表保留全部 SKU 并标注「有货 / 缺货」方便盯补货，点击「仅看有货」可过滤缺货项。每日北京时间 05:05 自动复查。',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'all', label: '全部（美 + 日）' },
      { key: 'in_stock', label: '仅看有货' },
      { key: 'US', label: '🇺🇸 美国' },
      { key: 'JP', label: '🇯🇵 日本' },
    ]),
  }),
  zhuanzhuan_mcp: Object.freeze({
    key: 'zhuanzhuan_mcp',
    mode: 'zhuanzhuan_mcp',
    webOnly: true,
    disableSuspectGuard: true,
    title: '转转在售',
    eyebrow: 'OFFICIAL ZHUANZHUAN OPEN PLATFORM MCP · SEARCH + PRODUCT_DETAIL',
    description: '通过转转开放平台官方 MCP（search + product_detail）实时监控转转在售的苹果 Mac mini、谷歌 Pixel 手机与微软 Surface 电脑，自动去重并过滤键盘/保护壳等配件，展示成色、配置、满减券与官方验质检详情。',
    note: '三个品类均按券后价（无券时按标价）实时折算升序排列，原价以小字角标展示；点击任意条目可展开 product_detail 拉取的官方验质检项、瑕疵明细、服务权益与转转直达链接。零住宅代理直连采集，异常自动退避重试，每日 05:05 自动同步。',
    footnote: '商品为转转平台官方验/二手优品实时在售库存，标价为人民币标价（部分支持满减券，已标出券后参考价）。点击「购买 ↗」直接跳转转转商品页；切换顶部分类可开启对应芯片/机型、内存/容量与成色动态下拉筛选。',
    plans: Object.freeze([]),
    filters: Object.freeze([
      { key: 'all', label: '全部（Mac mini + Pixel + Surface）' },
      { key: 'mac_mini', label: '💻 Mac mini' },
      { key: 'pixel', label: '📱 Pixel 手机' },
      { key: 'surface', label: '🖥️ 微软 Surface' },
    ]),
  }),
});

export const DISPLAY_CURRENCIES = Object.freeze({
  CNY: Object.freeze({ code: 'CNY', symbol: '¥', label: '人民币', shortLabel: '¥ 人民币' }),
  HKD: Object.freeze({ code: 'HKD', symbol: 'HK$', label: '港币', shortLabel: 'HK$ 港币' }),
  EUR: Object.freeze({ code: 'EUR', symbol: '€', label: '欧元', shortLabel: '€ 欧元' }),
});
export const DEFAULT_DISPLAY_CURRENCY = 'CNY';
const DISPLAY_CURRENCY_STORAGE_KEY = 'ai_prices_display_currency';

export function normalizeDisplayCurrency(code) {
  const upper = String(code || '').trim().toUpperCase();
  return Object.prototype.hasOwnProperty.call(DISPLAY_CURRENCIES, upper) ? upper : DEFAULT_DISPLAY_CURRENCY;
}

export function displayCurrencyMeta(code = state.displayCurrency) {
  return DISPLAY_CURRENCIES[normalizeDisplayCurrency(code)];
}

export const state = {
  published: null,
  overrides: { schemaVersion: 1, updatedAt: null, entries: {} },
  fx: null,
  displayCurrency: DEFAULT_DISPLAY_CURRENCY,
  activeProduct: 'chatgpt',
  tierFilter: 'all',
  sort: null,
  search: '',
  refurbChip: '',
  refurbMemory: '',
  refurbStorage: '',
  refurbIphoneModel: '',
  refurbIphoneStorage: '',
  surfaceModel: '',
  surfaceMemory: '',
  surfaceStorage: '',
  pixelModel: '',
  pixelStorage: '',
  zzPrimary: '',
  zzSecondary: '',
  zzCondition: '',
  comboPage: 1,
  comboPageSize: 100,
  verifiedOnly: false,
  suspectOnly: false,
  admin: { authenticated: false, adminConfigured: false, githubConfigured: false, repo: null, branch: 'main', status: null, jobs: [] },
  toastTimer: null,
};

export function escapeHTML(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
}

export function safeSourceUrl(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password) return null;
    return url.href;
  } catch {
    return null;
  }
}

export function productFromHash(hash = typeof location !== 'undefined' ? location.hash : '') {
  const h = String(hash || '').toLowerCase();
  if (h.includes('zhuanzhuan') || h === '#zz') return 'zhuanzhuan_mcp';
  if (h.includes('surface')) return 'surface_refurbished';
  if (h.includes('pixel')) return 'pixel_refurbished';
  if (h.includes('refurb') || h.includes('mac-mini') || h.includes('macmini')) return 'apple_refurbished';
  if (h.includes('gift-card') || h.includes('gift_card') || h.includes('giftcard')) return 'apple_gift_cards';
  if (h.includes('apple-combo') || h.includes('apple_combo') || h.includes('combo')) return 'apple_combo';
  if (h.includes('icloud')) return 'icloud_plus';
  if (h.includes('apple-music') || h.includes('apple_music') || h === '#music') return 'apple_music';
  if (h.includes('apple-one') || h.includes('apple_one')) return 'apple_one';
  if (h.includes('x-sub') || h.includes('x_sub') || h === '#x') return 'x_subscription';
  if (h.includes('hbo') || h === '#max') return 'hbo_max';
  if (h.includes('netflix')) return 'netflix';
  if (h.includes('disney')) return 'disney_plus';
  if (h.includes('claude')) return 'claude';
  if (h.includes('google') || h.includes('ultra')) return 'google_ultra';
  return 'chatgpt';
}

export function isDynamicPlansProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'dynamic_plans';
}

export function isAppleComboProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'apple_combo';
}

export function isGiftCardsProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'gift_cards';
}

export function isRefurbishedProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'apple_refurbished';
}

export function isSurfaceRefurbishedProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'surface_refurbished';
}

export function isPixelRefurbishedProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'pixel_refurbished';
}

export function isZhuanzhuanProduct(productKey) {
  return PRODUCT_CONFIG[productKey]?.mode === 'zhuanzhuan_mcp';
}

export function isAnyRefurbishedProduct(productKey) {
  return (
    isRefurbishedProduct(productKey) ||
    isSurfaceRefurbishedProduct(productKey) ||
    isPixelRefurbishedProduct(productKey) ||
    isZhuanzhuanProduct(productKey)
  );
}

export function getZhuanzhuanSpecOptions(prod, categoryKey = 'all') {
  const primaries = new Set();
  const secondaries = new Set();
  const conditions = new Set();
  for (const item of prod?.items || []) {
    if (categoryKey && categoryKey !== 'all' && item.category !== categoryKey) continue;
    if (categoryKey === 'mac_mini') {
      if (item.chip) primaries.add(item.chip);
      if (item.memory) secondaries.add(item.memory);
    } else if (categoryKey === 'pixel') {
      if (item.modelLabel) primaries.add(item.modelLabel);
      if (item.storage) secondaries.add(item.storage);
    } else if (categoryKey === 'surface') {
      if (item.modelLabel) primaries.add(item.modelLabel);
      if (item.memory) secondaries.add(item.memory);
    }
    if (item.conditionGroup) conditions.add(item.conditionGroup);
  }
  const condRank = { '99新': 0, '95新': 1, '9成新': 2, '8成新': 3, '7成新': 4 };
  return {
    primaries: [...primaries].sort((a, b) => a.localeCompare(b)),
    secondaries: [...secondaries].sort((a, b) => parseSpecSizeGb(a) - parseSpecSizeGb(b)),
    conditions: [...conditions].sort((a, b) => (condRank[a] ?? 9) - (condRank[b] ?? 9) || a.localeCompare(b)),
  };
}

export function zhuanzhuanEffectiveAmount(item) {
  const orig = Number(item?.amount);
  const promo = Number(item?.promoPrice);
  if (Number.isFinite(promo) && promo > 0 && (!Number.isFinite(orig) || promo < orig)) {
    return promo;
  }
  return Number.isFinite(orig) && orig > 0 ? orig : null;
}

export function sortZhuanzhuanItemsAscending(items, fx = state.fx, targetCurrency = state.displayCurrency) {
  return (items || [])
    .map((item) => {
      const effectiveAmount = zhuanzhuanEffectiveAmount(item);
      const hasPromo =
        Number.isFinite(Number(item?.promoPrice)) &&
        Number(item.promoPrice) > 0 &&
        Number.isFinite(Number(item?.amount)) &&
        Number(item.promoPrice) < Number(item.amount);
      return {
        item,
        effectiveAmount,
        hasPromo,
        eur: convertedAmountFromPrice(effectiveAmount, item.currency, fx, 'EUR'),
        converted: convertedAmountFromPrice(effectiveAmount, item.currency, fx, targetCurrency),
        originalConverted: hasPromo
          ? convertedAmountFromPrice(item.amount, item.currency, fx, targetCurrency)
          : null,
      };
    })
    .filter((entry) => entry.effectiveAmount != null)
    .sort(
      (a, b) =>
        (a.eur ?? Number.POSITIVE_INFINITY) - (b.eur ?? Number.POSITIVE_INFINITY) ||
        (a.effectiveAmount ?? Number.POSITIVE_INFINITY) - (b.effectiveAmount ?? Number.POSITIVE_INFINITY) ||
        (Number(a.item.amount) || Number.POSITIVE_INFINITY) - (Number(b.item.amount) || Number.POSITIVE_INFINITY) ||
        String(a.item.category || '').localeCompare(String(b.item.category || '')) ||
        String(a.item.id || '').localeCompare(String(b.item.id || '')),
    );
}

export function filterZhuanzhuanItems(
  prod,
  categoryKey = 'all',
  fx = state.fx,
  targetCurrency = state.displayCurrency,
  specFilter = {},
) {
  const pVal = String(specFilter?.primary || '').trim();
  const sVal = String(specFilter?.secondary || '').trim();
  const cVal = String(specFilter?.condition || '').trim();
  const items = (prod?.items || []).filter((it) => {
    if (categoryKey && categoryKey !== 'all' && it.category !== categoryKey) return false;
    if (categoryKey === 'mac_mini') {
      if (pVal && it.chip !== pVal) return false;
      if (sVal && it.memory !== sVal) return false;
    } else if (categoryKey === 'pixel') {
      if (pVal && it.modelLabel !== pVal) return false;
      if (sVal && it.storage !== sVal) return false;
    } else if (categoryKey === 'surface') {
      if (pVal && it.modelLabel !== pVal) return false;
      if (sVal && it.memory !== sVal) return false;
    }
    if (cVal && it.conditionGroup !== cVal) return false;
    return true;
  });
  return {
    items: sortZhuanzhuanItemsAscending(items, fx, targetCurrency),
    hasSpecFilter: Boolean(pVal || sVal || cVal),
  };
}

export function getSurfaceRefurbishedSpecOptions(prod, filterKey = 'all') {
  const models = new Set();
  const memories = new Set();
  const storages = new Set();
  for (const item of prod?.items || []) {
    if (filterKey === 'in_stock' && !item.inStock) continue;
    if ((filterKey === 'consumer' || filterKey === 'business') && item.channel !== filterKey) continue;
    if (filterKey.startsWith('Surface') && item.series !== filterKey) continue;
    if (item.modelLabel) models.add(item.modelLabel);
    if (item.memory) memories.add(item.memory);
    if (item.storage) storages.add(item.storage);
  }
  return {
    models: [...models].sort((a, b) => a.localeCompare(b)),
    memories: [...memories].sort((a, b) => parseSpecSizeGb(a) - parseSpecSizeGb(b)),
    storages: [...storages].sort((a, b) => parseSpecSizeGb(a) - parseSpecSizeGb(b)),
  };
}

export function filterSurfaceRefurbished(
  prod,
  filterKey = 'all',
  fx = state.fx,
  targetCurrency = state.displayCurrency,
  specFilter = {},
) {
  const modelFilter = String(specFilter?.model || '').trim();
  const memFilter = String(specFilter?.memory || '').trim();
  const storageFilter = String(specFilter?.storage || '').trim();
  const items = (prod?.items || []).filter((it) => {
    if (filterKey === 'in_stock' && !it.inStock) return false;
    if ((filterKey === 'consumer' || filterKey === 'business') && it.channel !== filterKey) return false;
    if (filterKey.startsWith('Surface') && it.series !== filterKey) return false;
    if (modelFilter && it.modelLabel !== modelFilter) return false;
    if (memFilter && it.memory !== memFilter) return false;
    if (storageFilter && it.storage !== storageFilter) return false;
    return true;
  });
  return {
    items: sortRefurbishedItemsAscending(items, fx, targetCurrency),
    hasSpecFilter: Boolean(modelFilter || memFilter || storageFilter),
  };
}

export function getPixelRefurbishedSpecOptions(prod, filterKey = 'all') {
  const models = new Set();
  const storages = new Set();
  for (const item of prod?.items || []) {
    if (filterKey === 'in_stock' && !item.inStock) continue;
    if ((filterKey === 'US' || filterKey === 'JP') && item.countryCode !== filterKey) continue;
    if (item.modelLabel) models.add(item.modelLabel);
    if (item.storage) storages.add(item.storage);
  }
  const pixelRank = (label) => {
    const m = /Pixel\s+(\d+)(a)?(?:\s+(Pro\s+XL|Pro\s+Fold|Pro|XL|Fold))?/i.exec(String(label || ''));
    if (!m) return [999, 999, String(label)];
    const suf = m[2] ? 0 : (m[3] || '').toLowerCase() === 'pro' ? 2 : (m[3] || '').toLowerCase() === 'pro xl' ? 3 : 1;
    return [Number(m[1]), suf, String(label)];
  };
  return {
    models: [...models].sort((a, b) => {
      const ra = pixelRank(a);
      const rb = pixelRank(b);
      if (ra[0] !== rb[0]) return ra[0] - rb[0];
      if (ra[1] !== rb[1]) return ra[1] - rb[1];
      return ra[2].localeCompare(rb[2]);
    }),
    storages: [...storages].sort((a, b) => parseSpecSizeGb(a) - parseSpecSizeGb(b)),
  };
}

export function filterPixelRefurbished(
  prod,
  filterKey = 'all',
  fx = state.fx,
  targetCurrency = state.displayCurrency,
  specFilter = {},
) {
  const modelFilter = String(specFilter?.model || '').trim();
  const storageFilter = String(specFilter?.storage || '').trim();
  const items = (prod?.items || []).filter((it) => {
    if (filterKey === 'in_stock' && !it.inStock) return false;
    if ((filterKey === 'US' || filterKey === 'JP') && it.countryCode !== filterKey) return false;
    if (modelFilter && it.modelLabel !== modelFilter) return false;
    if (storageFilter && it.storage !== storageFilter) return false;
    return true;
  });
  return {
    items: sortRefurbishedItemsAscending(items, fx, targetCurrency),
    hasSpecFilter: Boolean(modelFilter || storageFilter),
  };
}

export function sortRefurbishedItemsAscending(items, fx, targetCurrency = state.displayCurrency) {
  return [...(items || [])]
    .map((item) => ({
      item,
      converted: convertedAmountFromPrice(item.amount, item.currency, fx, targetCurrency),
      eur: convertedAmountFromPrice(item.amount, item.currency, fx, 'EUR'),
    }))
    .sort((a, b) => {
      const ae = typeof a.eur === 'number' ? a.eur : Number.POSITIVE_INFINITY;
      const be = typeof b.eur === 'number' ? b.eur : Number.POSITIVE_INFINITY;
      if (ae !== be) return ae - be;
      if (a.item.amount !== b.item.amount) return a.item.amount - b.item.amount;
      return String(a.item.partNumber || '').localeCompare(String(b.item.partNumber || ''));
    });
}

export function parseSpecSizeGb(raw) {
  const m = /^(\d+(?:\.\d+)?)\s*(gb|tb|mb)$/i.exec(String(raw || '').trim());
  if (!m) return Number.POSITIVE_INFINITY;
  const val = Number(m[1]);
  const unit = m[2].toLowerCase();
  if (unit === 'tb') return val * 1024;
  if (unit === 'mb') return val / 1024;
  return val;
}

export function getAppleRefurbishedSpecOptions(prod) {
  const chips = new Set();
  const memories = new Set();
  const iphoneModels = new Set();
  const iphoneStorages = new Set();
  for (const item of prod?.macMini?.items || []) {
    if (item.chip) chips.add(item.chip);
    if (item.memory) memories.add(item.memory);
  }
  for (const item of prod?.iphoneJp?.items || []) {
    if (item.modelLabel) iphoneModels.add(item.modelLabel);
    if (item.storage) iphoneStorages.add(item.storage);
  }
  const chipRank = (c) => {
    const m = /^M(\d+)(?:\s+(Pro|Max|Ultra))?$/i.exec(String(c || '').trim());
    if (!m) return [999, 999, String(c)];
    const tierOrder = { '': 0, pro: 1, max: 2, ultra: 3 };
    return [Number(m[1]), tierOrder[(m[2] || '').toLowerCase()] ?? 9, String(c)];
  };
  const iphoneModelRank = (label) => {
    const m = /^iPhone\s+(SE|\d+)(?:\s+(mini|Air|Plus|Pro|Pro Max))?/i.exec(String(label || '').trim());
    if (!m) return [999, 999, String(label)];
    const gen = m[1].toUpperCase() === 'SE' ? 0 : Number(m[1]);
    const suffixOrder = { '': 0, mini: 1, air: 2, plus: 3, pro: 4, 'pro max': 5 };
    return [gen, suffixOrder[(m[2] || '').toLowerCase()] ?? 9, String(label)];
  };
  return {
    chips: [...chips].sort((a, b) => {
      const ra = chipRank(a);
      const rb = chipRank(b);
      if (ra[0] !== rb[0]) return ra[0] - rb[0];
      if (ra[1] !== rb[1]) return ra[1] - rb[1];
      return ra[2].localeCompare(rb[2]);
    }),
    memories: [...memories].sort((a, b) => parseSpecSizeGb(a) - parseSpecSizeGb(b)),
    iphoneModels: [...iphoneModels].sort((a, b) => {
      const ra = iphoneModelRank(a);
      const rb = iphoneModelRank(b);
      if (ra[0] !== rb[0]) return ra[0] - rb[0];
      if (ra[1] !== rb[1]) return ra[1] - rb[1];
      return ra[2].localeCompare(rb[2]);
    }),
    iphoneStorages: [...iphoneStorages].sort((a, b) => parseSpecSizeGb(a) - parseSpecSizeGb(b)),
  };
}

export function filterAppleRefurbished(
  prod,
  filterKey = 'all',
  searchQuery = '',
  fx = state.fx,
  targetCurrency = state.displayCurrency,
  specFilter = {},
) {
  const q = String(searchQuery || '').trim().toLowerCase();
  const chipFilter = String(specFilter?.chip || '').trim();
  const memoryFilter = String(specFilter?.memory || '').trim();
  const iphoneModelFilter = String(specFilter?.iphoneModel || '').trim();
  const iphoneStorageFilter = String(specFilter?.iphoneStorage || '').trim();
  const hasMiniSpecFilter = Boolean(chipFilter || memoryFilter);
  const hasIphoneSpecFilter = Boolean(iphoneModelFilter || iphoneStorageFilter);
  const hasSpecFilter = hasMiniSpecFilter || hasIphoneSpecFilter;
  const matches = (item) => {
    if (item.category === 'mac_mini') {
      if (chipFilter && item.chip !== chipFilter) return false;
      if (memoryFilter && item.memory !== memoryFilter) return false;
    } else if (item.category === 'iphone_jp') {
      if (iphoneModelFilter && item.modelLabel !== iphoneModelFilter) return false;
      if (iphoneStorageFilter && item.storage !== iphoneStorageFilter) return false;
    }
    if (!q) return true;
    const hay = [
      item.countryCode,
      item.countryName,
      item.modelLabel,
      item.title,
      item.chip,
      item.cores,
      item.memory,
      item.storage,
      item.ethernet,
      item.color,
      item.partNumber,
      item.currency,
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase();
    return hay.includes(q);
  };
  const regionCodes = new Set(['JP', 'KR', 'SG', 'TW', 'HK', 'US']);
  const includeMini = !hasIphoneSpecFilter && (filterKey === 'all' || filterKey === 'mac_mini' || regionCodes.has(filterKey));
  const includeIphone = !hasMiniSpecFilter && (filterKey === 'all' || filterKey === 'iphone_jp' || filterKey === 'JP');

  const miniRaw = includeMini
    ? (prod?.macMini?.items || []).filter((it) => (!regionCodes.has(filterKey) || it.countryCode === filterKey) && matches(it))
    : [];
  const iphoneRaw = includeIphone
    ? (prod?.iphoneJp?.items || []).filter((it) => matches(it))
    : [];

  return {
    macMini: sortRefurbishedItemsAscending(miniRaw, fx, targetCurrency),
    iphoneJp: sortRefurbishedItemsAscending(iphoneRaw, fx, targetCurrency),
    includeMini,
    includeIphone,
    hasSpecFilter,
  };
}

export function filterAppleGiftCards(prod, filterKey = 'all', searchQuery = '') {
  const rows = prod?.countries || [];
  const q = String(searchQuery || '').trim().toLowerCase();
  return rows.filter((r) => {
    if (filterKey && filterKey !== 'all' && r.regionGroup !== filterKey) return false;
    if (!q) return true;
    return (
      String(r.code || '').toLowerCase().includes(q) ||
      String(r.name || '').toLowerCase().includes(q) ||
      String(r.nameEn || '').toLowerCase().includes(q) ||
      String(r.currency || '').toLowerCase().includes(q) ||
      String(r.regionLabel || '').toLowerCase().includes(q) ||
      String(r.buyUrl || '').toLowerCase().includes(q)
    );
  });
}

export function buildColumns(productKey, filterKey = 'all') {
  const cfg = PRODUCT_CONFIG[productKey];
  if (
    !cfg ||
    cfg.mode === 'dynamic_plans' ||
    cfg.mode === 'apple_combo' ||
    cfg.mode === 'gift_cards' ||
    cfg.mode === 'apple_refurbished' ||
    cfg.mode === 'surface_refurbished' ||
    cfg.mode === 'pixel_refurbished' ||
    cfg.mode === 'zhuanzhuan_mcp'
  ) return [];
  const groupFilters = new Set(['personal', 'team', 'monthly', 'annual', 'standard', 'large', 'standalone', 'discount', 'family', 'premier']);
  const cols = [];
  for (const plan of cfg.plans) {
    if (groupFilters.has(filterKey) && plan.group !== filterKey) continue;
    for (const ch of plan.channels) {
      if (filterKey === 'web' && ch !== 'web') continue;
      if (filterKey === 'apple' && ch !== 'apple') continue;
      cols.push({
        key: `${plan.key}-${ch}`,
        plan: plan.key,
        planLabel: plan.label,
        badge: plan.badge,
        badgeClass: plan.badgeClass,
        period: plan.period || 'month',
        source: ch,
        sourceLabel: cfg.webOnly ? '官网月付' : ch === 'web' ? '官网' : 'App Store',
      });
    }
  }
  return cols;
}

export function applyOverridesAndGuardToProduct(productKey, rawProd, overridesDoc) {
  const prod = structuredClone(rawProd);
  const cfg = PRODUCT_CONFIG[productKey];
  if (!cfg || cfg.mode === 'dynamic_plans') return prod;
  const entries = overridesDoc?.entries || {};
  const applePlans = prod.applePlans || cfg.plans.filter((p) => p.channels.includes('apple')).map((p) => p.key);

  for (const row of prod.countries || []) {
    const cc = row.code;
    for (const plan of cfg.plans) {
      const ovWeb = entries[`${productKey}:${cc}:web:${plan.key}`];
      if (ovWeb && row.web?.cells) {
        row.web.cells[plan.key] = applyOverrideToCell(row.web.cells[plan.key], ovWeb, plan.period);
      }
      if (plan.channels.includes('apple') && row.apple?.cells) {
        const ovApple = entries[`${productKey}:${cc}:apple:${plan.key}`];
        if (ovApple) {
          row.apple.cells[plan.key] = applyOverrideToCell(row.apple.cells[plan.key], ovApple, plan.period);
        }
      }
    }
    if (!cfg.disableSuspectGuard) {
      applySameCurrencyGuard(row, applePlans);
    }
  }
  return prod;
}

function applyOverrideToCell(cell, entry, defaultPeriod = 'month') {
  const base = cell ? structuredClone(cell) : {};
  const amount = Number(entry?.amount);
  const currency = String(entry?.currency || '').toUpperCase();
  if (!Number.isFinite(amount) || amount <= 0 || !/^[A-Z]{3}$/.test(currency)) return base;
  if (base.amount != null && !base.manualOverride) {
    base.rawObserved = {
      amount: base.amount,
      currency: base.currency,
      displayPrice: base.displayPrice,
      observedAt: base.observedAt,
      reason: base.reason,
    };
  }
  return {
    ...base,
    status: 'ok',
    amount,
    currency,
    period: defaultPeriod || 'month',
    identityVerified: true,
    periodVerified: true,
    regionVerified: true,
    manualOverride: true,
    manualOverrideNote: entry.note || '管理员实测校准价',
    manualOverrideAt: entry.updatedAt || base.observedAt,
    observedAt: entry.updatedAt || base.observedAt,
    suspectGrandfathered: false,
    excludeFromMinCard: false,
    reason: `实测校准价：${entry.note || '已人工核验新开月付价'}`,
  };
}

export function applySameCurrencyGuard(row, applePlans, ratioThreshold = 0.65) {
  for (const planKey of applePlans) {
    const w = row.web?.cells?.[planKey];
    const a = row.apple?.cells?.[planKey];
    if (!a || typeof a !== 'object') continue;
    const staleExcluded = Boolean(a.historyStale);
    if (a.manualOverride) {
      a.suspectGrandfathered = false;
      a.excludeFromMinCard = false;
      delete a.suspectRatio;
      delete a.suspectReason;
      continue;
    }
    const wOk = w?.status === 'ok' && Number.isFinite(w.amount) && w.amount > 0 && /^[A-Z]{3}$/.test(w.currency || '');
    const aOk = a.status === 'ok' && Number.isFinite(a.amount) && a.amount > 0 && /^[A-Z]{3}$/.test(a.currency || '');
    if (!wOk || !aOk || w.currency !== a.currency) {
      a.suspectGrandfathered = false;
      a.excludeFromMinCard = staleExcluded;
      delete a.suspectRatio;
      delete a.suspectReason;
      continue;
    }
    const ratio = a.amount / w.amount;
    if (ratio < ratioThreshold) {
      const pct = Math.round(ratio * 100);
      a.suspectGrandfathered = true;
      a.suspectRatio = Number(ratio.toFixed(4));
      a.excludeFromMinCard = true;
      a.suspectReason = `同币种（${a.currency}）下 App Store 公开价仅约为官网价的 ${pct}%（< 65%），疑似老用户旧续订价霸榜，已移出最低价看板`;
    } else {
      a.suspectGrandfathered = false;
      a.excludeFromMinCard = staleExcluded;
      delete a.suspectRatio;
      delete a.suspectReason;
    }
  }
}

export function cellIsDisplayValid(cell) {
  return Boolean(
    cell &&
    cell.status === 'ok' &&
    typeof cell.amount === 'number' &&
    Number.isFinite(cell.amount) &&
    cell.amount > 0 &&
    /^[A-Z]{3}$/.test(cell.currency || ''),
  );
}

export function cellEligibleForMinCard(cell) {
  return (
    cellIsDisplayValid(cell) &&
    !cell.excludeFromMinCard &&
    !cell.suspectGrandfathered &&
    !cell.historyStale
  );
}

export function convertedAmountFromPrice(amount, sourceCurrency, fx, targetCurrency = state.displayCurrency) {
  if (typeof amount !== 'number' || !Number.isFinite(amount) || amount <= 0) return null;
  const src = String(sourceCurrency || '').toUpperCase();
  if (!/^[A-Z]{3}$/.test(src)) return null;
  const target = normalizeDisplayCurrency(targetCurrency);
  if (src === target) return amount;
  const srcRate = fx?.rates?.[src]?.rate;
  const dstRate = target === 'EUR' ? 1 : fx?.rates?.[target]?.rate;
  if (
    typeof srcRate !== 'number' ||
    !Number.isFinite(srcRate) ||
    srcRate <= 0 ||
    typeof dstRate !== 'number' ||
    !Number.isFinite(dstRate) ||
    dstRate <= 0
  ) {
    return null;
  }
  return (amount / srcRate) * dstRate;
}

export function euroAmount(cell, fx) {
  if (!cellIsDisplayValid(cell)) return null;
  return convertedAmountFromPrice(cell.amount, cell.currency, fx, 'EUR');
}

export function convertedAmount(cell, fx, targetCurrency = state.displayCurrency) {
  if (!cellIsDisplayValid(cell)) return null;
  return convertedAmountFromPrice(cell.amount, cell.currency, fx, targetCurrency);
}

export function minimumPricesForProduct(prod, columns, fx, targetCurrency = state.displayCurrency) {
  return columns.map((column) => {
    let winner = null;
    for (const country of prod?.countries || []) {
      if (country.excluded) continue;
      const cell = country[column.source]?.cells?.[column.plan];
      if (!cellEligibleForMinCard(cell)) continue;
      const euro = euroAmount(cell, fx);
      if (euro !== null && (!winner || euro < winner.euro || (euro === winner.euro && country.code < winner.country.code))) {
        winner = { country, cell, euro, converted: convertedAmount(cell, fx, targetCurrency) };
      }
    }
    return { column, winner };
  });
}

export function sortCountriesForColumn(countries, column, fx) {
  return [...countries].sort((a, b) => {
    if (column) {
      const ac = a[column.source]?.cells?.[column.plan];
      const bc = b[column.source]?.cells?.[column.plan];
      const av = euroAmount(ac, fx);
      const bv = euroAmount(bc, fx);
      if (av === null && bv !== null) return 1;
      if (av !== null && bv === null) return -1;
      if (av !== null && bv !== null && av !== bv) return av - bv;
    }
    return String(a.code).localeCompare(String(b.code));
  });
}

export function disneyPlanEuroAmount(plan, fx) {
  if (!plan || typeof plan.amount !== 'number' || !Number.isFinite(plan.amount) || plan.amount <= 0) return null;
  return convertedAmountFromPrice(plan.amount, plan.currency, fx, 'EUR');
}

export function disneyPlanConvertedAmount(plan, fx, targetCurrency = state.displayCurrency) {
  if (!plan || typeof plan.amount !== 'number' || !Number.isFinite(plan.amount) || plan.amount <= 0) return null;
  return convertedAmountFromPrice(plan.amount, plan.currency, fx, targetCurrency);
}

export function sortDisneyCountriesByTier(countries, tierIndex, fx) {
  return [...countries].sort((a, b) => {
    if (typeof tierIndex === 'number' && tierIndex >= 0) {
      const av = disneyPlanEuroAmount(a.plans?.[tierIndex], fx);
      const bv = disneyPlanEuroAmount(b.plans?.[tierIndex], fx);
      if (av === null && bv !== null) return 1;
      if (av !== null && bv === null) return -1;
      if (av !== null && bv !== null && av !== bv) return av - bv;
    }
    return String(a.code).localeCompare(String(b.code));
  });
}

export function disneyCountryMatchesQuery(country, query) {
  const q = String(query || '').trim().toLowerCase();
  if (!q) return true;
  if (
    String(country.code || '').toLowerCase().includes(q) ||
    String(country.name || '').toLowerCase().includes(q) ||
    String(country.nameEn || '').toLowerCase().includes(q)
  ) {
    return true;
  }
  return (country.plans || []).some((p) => String(p.name || '').toLowerCase().includes(q));
}

export function flattenDisneyPlansAscending(prod, fx, searchQuery = '') {
  const q = String(searchQuery || '').trim().toLowerCase();
  const rows = [];
  for (const country of prod?.countries || []) {
    if (country.excluded) continue;
    const countryHit =
      !q ||
      String(country.code || '').toLowerCase().includes(q) ||
      String(country.name || '').toLowerCase().includes(q) ||
      String(country.nameEn || '').toLowerCase().includes(q);
    (country.plans || []).forEach((plan, tierIndex) => {
      if (!countryHit && !String(plan.name || '').toLowerCase().includes(q)) return;
      rows.push({
        country,
        plan,
        tierIndex,
        euro: disneyPlanEuroAmount(plan, fx),
        converted: disneyPlanConvertedAmount(plan, fx),
      });
    });
  }
  rows.sort((a, b) => {
    if (a.euro === null && b.euro !== null) return 1;
    if (a.euro !== null && b.euro === null) return -1;
    if (a.euro !== null && b.euro !== null && a.euro !== b.euro) return a.euro - b.euro;
    const codeCmp = String(a.country.code).localeCompare(String(b.country.code));
    if (codeCmp !== 0) return codeCmp;
    if (a.plan.amount !== b.plan.amount) return a.plan.amount - b.plan.amount;
    return String(a.plan.name || '').localeCompare(String(b.plan.name || ''));
  });
  return rows;
}

export const APPLE_COMBO_TIERS = Object.freeze([
  { key: 'gb50', label: '50 GB', badge: '50GB', badgeClass: '' },
  { key: 'gb200', label: '200 GB', badge: '200GB', badgeClass: '' },
  { key: 'tb2', label: '2 TB', badge: '2TB', badgeClass: 'tier-team' },
  { key: 'tb6', label: '6 TB', badge: '6TB', badgeClass: 'tier-purple' },
  { key: 'tb12', label: '12 TB', badge: '12TB', badgeClass: 'tier-purple' },
]);

export const COMBO_WAY_META = Object.freeze({
  1: Object.freeze({
    way: 1,
    shortLabel: '同区双独购',
    fullLabel: '方式 1 · 同区双独购（独立 iCloud+ ＋ 独立 Apple Music 家庭）',
    badgeClass: 'badge-way1',
    sameRegion: true,
    ruleNote: '同一账号同区分别订阅 iCloud+ 与独立 Apple Music 家庭（最多 6 人），听歌家庭成员需与该区同区。',
  }),
  2: Object.freeze({
    way: 2,
    shortLabel: '同区加购',
    fullLabel: '方式 2 · 同区加购（新版 iCloud+ ＋ 专属优惠加购 Apple Music 家庭）',
    badgeClass: 'badge-way2',
    sameRegion: true,
    ruleNote: '同一账号同区直接通过 Apple 订阅 iCloud+ 并享受优惠加购完整版 Apple Music 家庭（最多 6 人），额外附赠全家庭共享 Apple TV+ 与 Apple Arcade。',
  }),
  4: Object.freeze({
    way: 4,
    shortLabel: '跨区独立',
    fullLabel: '方式 4 · 跨区拆单（A 区 iCloud+ 空间 ＋ B 区独立 Apple Music 家庭）',
    badgeClass: 'badge-way4',
    sameRegion: false,
    ruleNote: '利用 Apple 家庭共享规则：A 区账号开大空间跨区共享给全家，B 区账号开独立 Apple Music 家庭（听歌成员的媒体账号需与 B 区同区）。',
  }),
  5: Object.freeze({
    way: 5,
    shortLabel: '跨区50G加购',
    fullLabel: '方式 5 · 跨区拆单（A 区 iCloud+ 空间 ＋ B 区 50 GB 撬动 B 区优惠加购）',
    badgeClass: 'badge-way5',
    sameRegion: false,
    ruleNote: 'A 区账号负责跨区共享大空间，B 区账号买最小档 50 GB iCloud+ 解锁 B 区优惠加购 Apple Music 家庭（并附赠 B 区 Apple TV+ & Arcade；听歌成员需与 B 区同区）。',
  }),
});

export function buildAppleComboIndex(icProd, amProd, fx) {
  const storageList = [];
  const storageByCode = new Map();
  for (const row of icProd?.countries || []) {
    if (row.excluded) continue;
    const cells = row.web?.cells || {};
    const eurByTier = {};
    let anyValid = false;
    for (const tier of APPLE_COMBO_TIERS) {
      const eur = euroAmount(cells[tier.key], fx);
      eurByTier[tier.key] = eur;
      if (eur !== null) anyValid = true;
    }
    if (!anyValid) continue;
    const idx = storageList.length;
    const item = {
      code: row.code,
      name: row.name || row.code,
      nameEn: row.nameEn || row.name || row.code,
      flag: row.flag || '',
      searchKey: `${row.code} ${row.name || ''} ${row.nameEn || ''}`.toLowerCase(),
      cells,
      eurByTier,
    };
    storageList.push(item);
    storageByCode.set(row.code, idx);
  }

  const musicStandalone = [];
  const musicDiscount = [];
  for (const row of amProd?.countries || []) {
    if (row.excluded) continue;
    const famCell = row.web?.cells?.musicFamily;
    const famEur = euroAmount(famCell, fx);
    if (famEur !== null) {
      musicStandalone.push({
        code: row.code,
        name: row.name || row.code,
        nameEn: row.nameEn || row.name || row.code,
        flag: row.flag || '',
        searchKey: `${row.code} ${row.name || ''} ${row.nameEn || ''}`.toLowerCase(),
        cell: famCell,
        eur: famEur,
      });
    }
    const discCell = row.web?.cells?.icloudMusicFamily;
    const discEur = euroAmount(discCell, fx);
    const sIdx = storageByCode.get(row.code);
    if (discEur !== null && sIdx !== undefined) {
      const sItem = storageList[sIdx];
      const gb50Eur = sItem.eurByTier.gb50;
      if (gb50Eur !== null) {
        musicDiscount.push({
          code: row.code,
          name: row.name || row.code,
          nameEn: row.nameEn || row.name || row.code,
          flag: row.flag || '',
          searchKey: `${row.code} ${row.name || ''} ${row.nameEn || ''}`.toLowerCase(),
          discCell,
          discEur,
          gb50Cell: sItem.cells.gb50,
          gb50Eur,
        });
      }
    }
  }

  const byTier = {};
  const perTierCounts = {};
  let totalCount = 0;

  for (const tier of APPLE_COMBO_TIERS) {
    const tk = tier.key;
    const entries = [];
    for (let sIdx = 0; sIdx < storageList.length; sIdx += 1) {
      const s = storageList[sIdx];
      const sEur = s.eurByTier[tk];
      if (sEur === null) continue;
      for (let mIdx = 0; mIdx < musicStandalone.length; mIdx += 1) {
        const m = musicStandalone[mIdx];
        const same = s.code === m.code;
        entries.push({
          way: same ? 1 : 4,
          totalEur: sEur + m.eur,
          sIdx,
          mIdx,
        });
      }
      for (let dIdx = 0; dIdx < musicDiscount.length; dIdx += 1) {
        const d = musicDiscount[dIdx];
        const same = s.code === d.code;
        entries.push({
          way: same ? 2 : 5,
          totalEur: same ? sEur + d.discEur : sEur + d.gb50Eur + d.discEur,
          sIdx,
          mIdx: dIdx,
        });
      }
    }
    entries.sort((a, b) => {
      if (a.totalEur !== b.totalEur) return a.totalEur - b.totalEur;
      if (a.way !== b.way) return a.way - b.way;
      const sa = storageList[a.sIdx].code;
      const sb = storageList[b.sIdx].code;
      if (sa !== sb) return sa < sb ? -1 : 1;
      const ma = (a.way === 1 || a.way === 4 ? musicStandalone[a.mIdx] : musicDiscount[a.mIdx]).code;
      const mb = (b.way === 1 || b.way === 4 ? musicStandalone[b.mIdx] : musicDiscount[b.mIdx]).code;
      return ma < mb ? -1 : ma > mb ? 1 : 0;
    });
    byTier[tk] = entries;
    perTierCounts[tk] = entries.length;
    totalCount += entries.length;
  }

  const t1 = icProd?.webUpdatedAt || '';
  const t2 = amProd?.webUpdatedAt || '';
  const webUpdatedAt = t1 && t2 ? (t1 >= t2 ? t1 : t2) : t1 || t2 || null;

  const wayCounts = { 1: 0, 2: 0, 4: 0, 5: 0 };
  for (const entry of byTier.gb50 || []) {
    wayCounts[entry.way] = (wayCounts[entry.way] || 0) + 1;
  }

  return {
    storageList,
    musicStandalone,
    musicDiscount,
    byTier,
    perTierCounts,
    wayCounts,
    totalCount,
    webUpdatedAt,
    icUpdatedAt: icProd?.webUpdatedAt || null,
    amUpdatedAt: amProd?.webUpdatedAt || null,
  };
}

export function formatAppleComboCopy(idx) {
  if (!idx) {
    return {
      description: PRODUCT_CONFIG.apple_combo.description,
      note: PRODUCT_CONFIG.apple_combo.note,
      footnote: PRODUCT_CONFIG.apple_combo.footnote,
    };
  }
  const icCount = (idx.storageList || []).length;
  const famCount = (idx.musicStandalone || []).length;
  const discCount = (idx.musicDiscount || []).length;
  const totalText = Number(idx.totalCount || 0).toLocaleString('en-US');
  const perTierText = Number(idx.perTierCounts?.gb50 || 0).toLocaleString('en-US');
  const wc = idx.wayCounts || {};
  const w1 = Number(wc[1] || 0).toLocaleString('en-US');
  const w2 = Number(wc[2] || 0).toLocaleString('en-US');
  const w4 = Number(wc[4] || 0).toLocaleString('en-US');
  const w5 = Number(wc[5] || 0).toLocaleString('en-US');
  return {
    description: `实时联动 iCloud+（5 档全 ${icCount} 区）与 Apple Music 家庭（独立 ${famCount} 区 + iCloud+ 加购 ${discCount} 区），穷举除 Apple One 外的全部 4 种组合方式（同区双独购、同区加购、跨区独立、跨区 50GB 撬动加购），按 50 GB / 200 GB / 2 TB / 6 TB / 12 TB 五列各自升序排列。`,
    note: `每当 iCloud+、Apple Music 家庭、汇率或人工校准更新时自动同步重算全部 ${totalText} 种组合。点击顶部最低价卡片或任意表格单元查看分项账单、官方直达链接与 Apple 家庭共享跨区规则；支持底部翻页或跳至任意名次（#1 – #${perTierText}）。`,
    footnote: `4 种组合方式：方式 1 同区双独购（${w1}/档）、方式 2 同区加购（${w2}/档，附赠 Apple TV+ & Arcade）、方式 4 跨区空间+独立音乐（${w4}/档）、方式 5 跨区空间+50GB 撬动加购（${w5}/档，附赠 B 区 TV+ & Arcade）。数据 100% 实时派生自本站 iCloud+ 与 Apple Music 家庭最新数据。`,
  };
}

export function comboEntryConvertedTotal(index, tierKey, entry, fx, targetCurrency = state.displayCurrency) {
  const s = index.storageList[entry.sIdx];
  const sVal = convertedAmount(s.cells[tierKey], fx, targetCurrency);
  if (sVal === null) return null;
  if (entry.way === 1 || entry.way === 4) {
    const m = index.musicStandalone[entry.mIdx];
    const mVal = convertedAmount(m.cell, fx, targetCurrency);
    return mVal === null ? null : sVal + mVal;
  }
  const d = index.musicDiscount[entry.mIdx];
  const dVal = convertedAmount(d.discCell, fx, targetCurrency);
  if (dVal === null) return null;
  if (entry.way === 2) return sVal + dVal;
  const g50Val = convertedAmount(d.gb50Cell, fx, targetCurrency);
  return g50Val === null ? null : sVal + g50Val + dVal;
}

export function filterAppleComboEntries(index, tierKey, filterKey = 'all', searchQuery = '') {
  const list = index?.byTier?.[tierKey] || [];
  const q = String(searchQuery || '').trim().toLowerCase();
  if (filterKey === 'all' && !q) return list;
  const out = [];
  for (let i = 0; i < list.length; i += 1) {
    const entry = list[i];
    if (filterKey === 'same_region' && entry.way !== 1 && entry.way !== 2) continue;
    if (filterKey === 'way2' && entry.way !== 2) continue;
    if (filterKey === 'cross_region' && entry.way !== 4 && entry.way !== 5) continue;
    const mObj = entry.way === 1 || entry.way === 4 ? index.musicStandalone[entry.mIdx] : index.musicDiscount[entry.mIdx];
    if (filterKey === 'cn_music' && mObj.code !== 'CN') continue;
    if (q) {
      const sObj = index.storageList[entry.sIdx];
      const wayMeta = COMBO_WAY_META[entry.way];
      if (
        !sObj.searchKey.includes(q) &&
        !mObj.searchKey.includes(q) &&
        !wayMeta.shortLabel.toLowerCase().includes(q)
      ) {
        continue;
      }
    }
    out.push(entry);
  }
  return out;
}

let appleComboCache = null;

function getAppleComboIndex() {
  const rawIc = state.published?.products?.icloud_plus;
  const rawAm = state.published?.products?.apple_music;
  const fx = state.fx || state.published?.fx;
  if (!rawIc || !rawAm || !fx?.rates) return null;
  const ovEntries = state.overrides?.entries || {};
  const relevantOvKeys = Object.keys(ovEntries)
    .filter((k) => k.startsWith('icloud_plus:') || k.startsWith('apple_music:'))
    .sort()
    .map((k) => `${k}=${ovEntries[k]?.currency}:${ovEntries[k]?.amount}:${ovEntries[k]?.updatedAt}`)
    .join('|');
  const cacheKey = [
    rawIc.webUpdatedAt || rawIc.updatedAt || '',
    rawAm.webUpdatedAt || rawAm.updatedAt || '',
    fx.referenceDate || '',
    fx.updatedAt || '',
    fx.rates.CNY?.rate || '',
    fx.rates.HKD?.rate || '',
    relevantOvKeys,
  ].join('::');
  if (appleComboCache && appleComboCache.key === cacheKey) {
    return appleComboCache.index;
  }
  const icProd = applyOverridesAndGuardToProduct('icloud_plus', rawIc, state.overrides);
  const amProd = applyOverridesAndGuardToProduct('apple_music', rawAm, state.overrides);
  const index = buildAppleComboIndex(icProd, amProd, fx);
  appleComboCache = { key: cacheKey, index };
  return index;
}

const ZERO_DECIMAL_CURRENCIES = new Set([
  'BIF', 'CLP', 'DJF', 'GNF', 'ISK', 'JPY', 'KMF', 'KRW',
  'PYG', 'RWF', 'UGX', 'VND', 'VUV', 'XAF', 'XOF', 'XPF',
]);
const THREE_DECIMAL_CURRENCIES = new Set(['BHD', 'IQD', 'JOD', 'KWD', 'LYD', 'OMR', 'TND']);
const INTEGER_FRIENDLY_CURRENCIES = new Set([
  'ARS', 'COP', 'CZK', 'DKK', 'EGP', 'HKD', 'HUF', 'IDR', 'INR',
  'IQD', 'KES', 'NGN', 'NOK', 'PHP', 'PKR', 'SEK', 'THB', 'TWD', 'ZAR',
]);

export function formatMoney(amount, currency) {
  if (typeof amount !== 'number' || !Number.isFinite(amount)) return '—';
  const digits = ZERO_DECIMAL_CURRENCIES.has(currency) ? 0 : THREE_DECIMAL_CURRENCIES.has(currency) ? 3 : 2;
  return `${currency} ${amount.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
}

export function formatDisneyMoney(amount, currency) {
  if (typeof amount !== 'number' || !Number.isFinite(amount)) return '—';
  const cur = String(currency || '').toUpperCase();
  if (INTEGER_FRIENDLY_CURRENCIES.has(cur) && Math.abs(amount - Math.round(amount)) < 1e-9) {
    return `${cur} ${Math.round(amount).toLocaleString('en-US')}`;
  }
  return formatMoney(amount, cur);
}

export function formatEuro(eur, period = 'month') {
  if (typeof eur !== 'number' || !Number.isFinite(eur)) return '待更新汇率';
  return `≈ €${eur.toFixed(2)} / ${period === 'year' ? '年' : '月'}`;
}

export function formatConverted(val, period = 'month', targetCurrency = state.displayCurrency) {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '待更新汇率';
  const meta = displayCurrencyMeta(targetCurrency);
  const formatted = val.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `≈ ${meta.symbol}${formatted} / ${period === 'year' ? '年' : '月'}`;
}

export function formatOneTimeConverted(val, targetCurrency = state.displayCurrency) {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '待更新汇率';
  const meta = displayCurrencyMeta(targetCurrency);
  const formatted = val.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `≈ ${meta.symbol}${formatted}`;
}

export function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function formatDateOnly(iso) {
  if (!iso) return '—';
  return String(iso).slice(0, 10);
}

export function formatFxUpdatedDisplay(fx) {
  const refDate = fx?.referenceDate ? String(fx.referenceDate).trim() : '';
  if (refDate) {
    return {
      text: refDate,
      datetime: refDate,
      title: '意大利央行官方参考汇率日期（按欧洲央行工作日更新）',
    };
  }
  if (fx?.updatedAt) {
    return {
      text: formatTime(fx.updatedAt),
      datetime: String(fx.updatedAt),
      title: '意大利央行官方参考汇率',
    };
  }
  return {
    text: '—',
    datetime: '',
    title: '等待读取意大利央行官方参考汇率',
  };
}

export function formatProductFreshness(prod, fx) {
  const webIso = prod?.webUpdatedAt || null;
  const appleIso = prod?.appleUpdatedAt || null;
  return {
    web: {
      text: webIso ? formatTime(webIso) : '—',
      datetime: webIso ? String(webIso) : '',
    },
    apple: {
      text: appleIso ? formatTime(appleIso) : '—',
      datetime: appleIso ? String(appleIso) : '',
    },
    fx: formatFxUpdatedDisplay(fx),
  };
}

function showToast(msg) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => { el.hidden = true; }, 4200);
}

function activeProductRaw() {
  if (isAppleComboProduct(state.activeProduct)) {
    const idx = getAppleComboIndex();
    if (!idx) return null;
    return {
      webUpdatedAt: idx.webUpdatedAt,
      appleUpdatedAt: null,
      countries: [],
      comboIndex: idx,
    };
  }
  const raw = state.published?.products?.[state.activeProduct];
  if (!raw) return null;
  return applyOverridesAndGuardToProduct(state.activeProduct, raw, state.overrides);
}

function visibleColumns() {
  return buildColumns(state.activeProduct, state.tierFilter);
}

const DEFAULT_FOOTNOTE =
  '点击任意价格格查看原始来源、候选明细与 90 天历史新价轨迹。同币种下若 App Store 公开价低于官网 65%，自动标黄为「疑似旧续订价」并移出最低价看板；公开页面未露出时由每日 05:05 直连巡检账本保留近 90 天最高有效新价。';

function renderHeaderAndStats(prod) {
  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const isDynamic = isDynamicPlansProduct(state.activeProduct);
  const isCombo = isAppleComboProduct(state.activeProduct);
  const isGiftCards = isGiftCardsProduct(state.activeProduct);
  const isRefurb = isRefurbishedProduct(state.activeProduct);
  const isSurface = isSurfaceRefurbishedProduct(state.activeProduct);
  const isPixel = isPixelRefurbishedProduct(state.activeProduct);
  const isZz = isZhuanzhuanProduct(state.activeProduct);
  const isAnyRefurb = isRefurb || isSurface || isPixel || isZz;

  const comboCopy = isCombo ? formatAppleComboCopy(prod?.comboIndex) : null;
  const eyebrowEl = document.getElementById('heroEyebrow');
  if (eyebrowEl) eyebrowEl.textContent = cfg.eyebrow || 'OFFICIAL WEB + APP STORE · MONTHLY ONLY';
  document.getElementById('heroDescription').textContent = comboCopy ? comboCopy.description : cfg.description;
  document.getElementById('sectionNote').textContent = comboCopy ? comboCopy.note : cfg.note;

  document.querySelectorAll('.product-tab').forEach((btn) => {
    const active = btn.dataset.product === state.activeProduct;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-pressed', String(active));
  });

  document.querySelectorAll('.currency-btn').forEach((btn) => {
    const active = btn.dataset.currency === state.displayCurrency;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-pressed', String(active));
  });

  const isWebOnly = Boolean(cfg.webOnly);
  const isAppleOnly = Boolean(cfg.appleOnly);
  const minSec = document.getElementById('minimumSection');
  if (minSec) minSec.hidden = isDynamic || isGiftCards;
  const webItem = document.getElementById('webUpdatedItem');
  if (webItem) webItem.hidden = isAppleOnly;
  const appleItem = document.getElementById('appleUpdatedItem');
  if (appleItem) appleItem.hidden = isDynamic || isWebOnly;
  const hideSuspectUi = isDynamic || isGiftCards || isAnyRefurb || Boolean(cfg.disableSuspectGuard);
  const suspectStat = document.getElementById('suspectStatItem');
  if (suspectStat) suspectStat.hidden = hideSuspectUi;
  const historyStat = document.getElementById('historyStatItem');
  if (historyStat) historyStat.hidden = hideSuspectUi;
  const totalPlansStat = document.getElementById('totalPlansStatItem');
  if (totalPlansStat) totalPlansStat.hidden = !isDynamic;
  const maxTiersStat = document.getElementById('maxTiersStatItem');
  if (maxTiersStat) maxTiersStat.hidden = !isDynamic;
  const verifiedOnlyLabel = document.getElementById('verifiedOnlyLabel');
  if (verifiedOnlyLabel) verifiedOnlyLabel.hidden = isDynamic || isCombo || isGiftCards || isAnyRefurb;
  const suspectOnlyLabel = document.getElementById('suspectOnlyLabel');
  if (suspectOnlyLabel) suspectOnlyLabel.hidden = hideSuspectUi;
  const candidateLabel = document.querySelector('#candidateStatItem span');
  if (candidateLabel) {
    candidateLabel.textContent = isZz
      ? '转转在售总数'
      : isSurface
      ? '收录全部配置'
      : isPixel
      ? '收录全部 SKU'
      : isRefurb
      ? '在售官翻总数'
      : isGiftCards
      ? '官网直售支持内购国家'
      : isCombo
      ? '5 档穷举总组合数'
      : '覆盖地区';
  }
  const validStatLabel = document.getElementById('validStatLabel');
  if (validStatLabel) {
    validStatLabel.textContent = isZz
      ? '含官方验质检详情'
      : isSurface
      ? '当前有货配置'
      : isPixel
      ? '当前有货 SKU'
      : isRefurb
      ? 'Mac mini 有货地区'
      : isGiftCards
      ? '官网仅硬件专卡（已隔离）'
      : isCombo
      ? '每档升序组合数'
      : isDynamic
      ? '含月付地区'
      : cfg.key === 'apple_one'
      ? '主表有效开放地区'
      : cfg.disableSuspectGuard
      ? '含有效价格地区'
      : '含有效月价地区';
  }
  const searchField = document.getElementById('searchField');
  if (searchField) searchField.hidden = isAnyRefurb;
  const showRefurbSpecFilters =
    isSurface ||
    isPixel ||
    (isZz && state.tierFilter !== 'all') ||
    (isRefurb && (state.tierFilter === 'mac_mini' || state.tierFilter === 'iphone_jp'));
  const refurbSpecFilters = document.getElementById('refurbSpecFilters');
  if (refurbSpecFilters) {
    refurbSpecFilters.hidden = !showRefurbSpecFilters;
  }
  const refurbTertiaryField = document.getElementById('refurbTertiaryField');
  if (refurbTertiaryField) {
    refurbTertiaryField.hidden = !(isSurface || (isZz && state.tierFilter !== 'all'));
  }
  const searchInput = document.getElementById('searchInput');
  if (searchInput) {
    searchInput.placeholder = isGiftCards
      ? '搜索国家 / 代码 / 币种'
      : isCombo
      ? '搜索空间 / 音乐区'
      : isDynamic
      ? '搜索国家 / 代码 / 套餐'
      : '搜索国家 / 代码';
  }
  const footnoteEl = document.getElementById('tableFootnote');
  if (footnoteEl) footnoteEl.textContent = comboCopy ? comboCopy.footnote : (cfg.footnote || DEFAULT_FOOTNOTE);
  const minTitleEl = document.getElementById('minimumTitle');
  if (minTitleEl) {
    minTitleEl.textContent = isZz
      ? '转转在售最低价看板（Mac mini / Pixel / Surface）'
      : isSurface
      ? 'Surface 官翻最低价看板（个人 / 商用）'
      : isPixel
      ? 'Pixel 官翻最低价看板（美区 / 日区）'
      : isRefurb
      ? '官翻最低价看板（一次买断）'
      : isCombo
      ? '5 档云空间最低组合看板'
      : (cfg.key === 'x_subscription' || cfg.key === 'claude' || cfg.key === 'chatgpt')
      ? '最低价看板（含年付总额）'
      : '最低月价看板';
  }
  const tableTitleEl = document.getElementById('tableTitle');
  if (tableTitleEl) {
    tableTitleEl.textContent = isZz
      ? '转转在售 Mac mini / Pixel 手机 / 微软 Surface 升序列表'
      : isSurface
      ? 'Microsoft Surface 美区官翻全系配置升序列表'
      : isPixel
      ? 'Google Pixel 美 / 日官方认证翻新全系 SKU 升序列表'
      : isRefurb
      ? '苹果官翻 Mac mini（6 地）与日区 iPhone 升序列表'
      : isGiftCards
      ? '苹果官网直售礼品卡（支持 App Store 应用内购）'
      : isCombo
      ? 'iCloud+ 5 档 × Apple Music 家庭五列升序穷举表'
      : isDynamic
      ? state.tierFilter === 'all_asc'
        ? `${cfg.title} 全部月付套餐升序`
        : `${cfg.title} 各地区月付分档（由低到高）`
      : cfg.key === 'claude'
      ? 'Claude App Store 各地区 4 档价格'
      : cfg.key === 'x_subscription'
      ? 'The X Subscription 各地区 5 档价格'
      : cfg.key === 'icloud_plus'
      ? 'iCloud+ 各地区全容量月费（5 档）'
      : cfg.key === 'apple_music'
      ? 'Apple Music 独立家庭 vs iCloud+ 优惠加购月费'
      : cfg.key === 'apple_one'
      ? 'Apple One 家庭（Family）与高级（Premier）各地区月费'
      : '各地区订阅月价';
  }

  const countries = prod?.countries || [];
  let validRegions = 0;
  let suspectCells = 0;
  let historyRetainedCells = 0;
  let overrideCells = 0;
  let totalPlans = 0;
  let maxTiers = 0;

  if (isZz) {
    const s = prod?.summary || {};
    const allItems = prod?.items || [];
    document.getElementById('candidateCount').textContent = String(s.totalItems ?? allItems.length);
    document.getElementById('validCount').textContent = String(s.detailLoadedCount ?? allItems.filter((it) => it.detailLoaded).length);
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else if (isSurface) {
    const s = prod?.summary || {};
    const allItems = prod?.items || [];
    document.getElementById('candidateCount').textContent = String(s.totalItems ?? allItems.length);
    document.getElementById('validCount').textContent = String(s.inStockCount ?? allItems.filter((it) => it.inStock).length);
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else if (isPixel) {
    const s = prod?.summary || {};
    const allItems = prod?.items || [];
    document.getElementById('candidateCount').textContent = String(s.totalItems ?? allItems.length);
    document.getElementById('validCount').textContent = String(s.inStockCount ?? allItems.filter((it) => it.inStock).length);
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else if (isRefurb) {
    const s = prod?.summary || {};
    document.getElementById('candidateCount').textContent = String(s.totalItems ?? ((prod?.macMini?.items?.length || 0) + (prod?.iphoneJp?.items?.length || 0)));
    document.getElementById('validCount').textContent = `${s.macMiniInStockRegions ?? 0} / ${s.macMiniRegions ?? 6}`;
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else if (isGiftCards) {
    document.getElementById('candidateCount').textContent = String(countries.length);
    document.getElementById('validCount').textContent = String((prod?.hardwareOnlyCountries || []).length);
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else if (isCombo && prod?.comboIndex) {
    const idx = prod.comboIndex;
    document.getElementById('candidateCount').textContent = idx.totalCount.toLocaleString('en-US');
    document.getElementById('validCount').textContent = (idx.perTierCounts.gb50 || 0).toLocaleString('en-US');
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else if (isDynamic) {
    for (const row of countries) {
      if (row.excluded) continue;
      const n = (row.plans || []).length;
      if (n > 0) validRegions += 1;
      totalPlans += n;
      if (n > maxTiers) maxTiers = n;
    }
    document.getElementById('candidateCount').textContent = String(countries.length);
    document.getElementById('validCount').textContent = String(validRegions);
    document.getElementById('suspectCount').textContent = '0';
    document.getElementById('historyRetainedCount').textContent = '0';
  } else {
    for (const row of countries) {
      if (row.excluded) continue;
      let hasValid = false;
      for (const plan of cfg.plans) {
        if (cellIsDisplayValid(row.web?.cells?.[plan.key])) hasValid = true;
        const ac = row.apple?.cells?.[plan.key];
        if (cellIsDisplayValid(ac)) {
          hasValid = true;
          if (ac.suspectGrandfathered) suspectCells += 1;
          if (ac.historyRetained) historyRetainedCells += 1;
          if (ac.manualOverride) overrideCells += 1;
        }
      }
      if (hasValid) validRegions += 1;
    }
    document.getElementById('candidateCount').textContent = String(countries.length);
    document.getElementById('validCount').textContent = String(validRegions);
    document.getElementById('suspectCount').textContent = String(suspectCells);
    document.getElementById('historyRetainedCount').textContent = String(historyRetainedCells);
  }
  const totalPlansEl = document.getElementById('totalPlansCount');
  if (totalPlansEl) totalPlansEl.textContent = String(totalPlans);
  const maxTiersEl = document.getElementById('maxTiersCount');
  if (maxTiersEl) maxTiersEl.textContent = String(maxTiers);

  const freshness = formatProductFreshness(prod, state.fx || state.published?.fx);
  const webTimeEl = document.getElementById('webUpdatedTime');
  if (webTimeEl) {
    webTimeEl.textContent = freshness.web.text;
    if (freshness.web.datetime) {
      webTimeEl.setAttribute('datetime', freshness.web.datetime);
    } else {
      webTimeEl.removeAttribute('datetime');
    }
  }
  const appleTimeEl = document.getElementById('appleUpdatedTime');
  if (appleTimeEl) {
    appleTimeEl.textContent = freshness.apple.text;
    if (freshness.apple.datetime) {
      appleTimeEl.setAttribute('datetime', freshness.apple.datetime);
    } else {
      appleTimeEl.removeAttribute('datetime');
    }
  }
  const coverageEl = document.getElementById('channelCoverage');
  if (coverageEl) {
    if (!isDynamic && overrideCells > 0) {
      coverageEl.textContent = `已实测校准 ${overrideCells} 项`;
      coverageEl.hidden = false;
    } else {
      coverageEl.textContent = '';
      coverageEl.hidden = true;
    }
  }

  const guardNotice = document.getElementById('guardNotice');
  if (!isDynamic && !cfg.disableSuspectGuard && suspectCells > 0) {
    guardNotice.innerHTML = `<span>检测到 <strong>${suspectCells}</strong> 个同币种 App Store 公开价明显低于官网（&lt; 65%，疑似老用户旧续订价占住 Top 10），已标黄警示并自动排除出最低价看板。</span><button id="jumpSuspectBtn" type="button" class="guard-link-btn">${state.suspectOnly ? '恢复查看全部地区' : '仅看这些标疑地区'}</button>`;
    guardNotice.hidden = false;
    document.getElementById('jumpSuspectBtn').addEventListener('click', () => {
      state.suspectOnly = !state.suspectOnly;
      document.getElementById('suspectOnlyInput').checked = state.suspectOnly;
      renderAll();
    });
  } else if (cfg.key === 'x_subscription' && prod?.cookieStatus === 'expired_or_missing') {
    guardNotice.innerHTML = `<span>云端会话 Secret（<code>X_SUBSCRIPTION_COOKIES_JSON</code>）当前未配置或已过期，页面已自动保留最近一次核验价格。更新 GitHub Secret 后下次刷新即可恢复同步。</span>`;
    guardNotice.hidden = false;
  } else if (cfg.key === 'zhuanzhuan_mcp' && prod?.tokenStatus && prod.tokenStatus !== 'ok') {
    guardNotice.innerHTML = `<span>转转 MCP 凭证（<code>ZHUANZHUAN_MCP_TOKEN</code>）或连接状态异常（${escapeHTML(prod.statusReason || prod.tokenStatus)}），当前展示最近一次成功采集的在售快照。</span>`;
    guardNotice.hidden = false;
  } else {
    guardNotice.hidden = true;
  }
}

function renderFilterPills() {
  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const isDynamic = isDynamicPlansProduct(state.activeProduct);
  const isCombo = isAppleComboProduct(state.activeProduct);
  const isGiftCards = isGiftCardsProduct(state.activeProduct);
  const isRefurb = isRefurbishedProduct(state.activeProduct);
  const isSurface = isSurfaceRefurbishedProduct(state.activeProduct);
  const isPixel = isPixelRefurbishedProduct(state.activeProduct);
  const isZz = isZhuanzhuanProduct(state.activeProduct);
  const host = document.getElementById('tierFilters');
  host.innerHTML = cfg.filters
    .map((f) => `<button type="button" class="tier-pill ${state.tierFilter === f.key ? 'active' : ''}" data-filter="${f.key}">${escapeHTML(f.label)}</button>`)
    .join('');
  host.querySelectorAll('.tier-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.tierFilter = btn.dataset.filter;
      if (isCombo) {
        state.comboPage = 1;
      } else if (isRefurb) {
        if (state.tierFilter !== 'mac_mini' && state.tierFilter !== 'iphone_jp') {
          state.refurbChip = '';
          state.refurbMemory = '';
          state.refurbIphoneModel = '';
          state.refurbIphoneStorage = '';
        }
        const scrollBox = document.getElementById('priceTableScroll');
        if (scrollBox) scrollBox.scrollLeft = 0;
      } else if (isSurface) {
        state.surfaceModel = '';
        state.surfaceMemory = '';
        state.surfaceStorage = '';
        const scrollBox = document.getElementById('priceTableScroll');
        if (scrollBox) scrollBox.scrollLeft = 0;
      } else if (isPixel) {
        state.pixelModel = '';
        state.pixelStorage = '';
        const scrollBox = document.getElementById('priceTableScroll');
        if (scrollBox) scrollBox.scrollLeft = 0;
      } else if (isZz) {
        state.zzPrimary = '';
        state.zzSecondary = '';
        state.zzCondition = '';
        const scrollBox = document.getElementById('priceTableScroll');
        if (scrollBox) scrollBox.scrollLeft = 0;
      } else if (isDynamic) {
        if (state.tierFilter === 'by_region' && !state.sort) {
          state.sort = 'tier-0';
        }
        const scrollBox = document.getElementById('priceTableScroll');
        if (scrollBox) scrollBox.scrollLeft = 0;
      } else {
        const visibleCols = visibleColumns();
        if (state.sort && !visibleCols.some((c) => c.key === state.sort)) {
          state.sort = null;
        }
      }
      renderAll();
    });
  });
}

function renderMinimumGrid(prod, cols) {
  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const grid = document.getElementById('minimumGrid');
  grid.classList.toggle('cols-5', cols.length === 5);
  grid.classList.toggle('cols-2', cols.length === 2);
  const mins = minimumPricesForProduct(prod, cols, state.fx, state.displayCurrency);
  grid.innerHTML = mins.map(({ column, winner }) => {
    const toneClass = column.badgeClass === 'tier-purple' ? 'purple' : column.badgeClass === 'tier-team' ? 'teal' : '';
    const selected = state.sort === column.key ? 'selected' : '';
    if (!winner) {
      return `<button type="button" class="minimum-card ${toneClass} ${selected}" data-sort-col="${column.key}"><div class="card-heading"><span>${escapeHTML(column.planLabel)}</span><span class="source-label">${escapeHTML(column.sourceLabel)}</span></div><div class="empty-minimum">暂无有效合格低价</div></button>`;
    }
    const { country, cell, converted } = winner;
    const tags = [];
    if (cell.manualOverride) {
      tags.push(`<span class="card-tag teal">实测校准</span>`);
    } else if (cell.historyRetained) {
      tags.push(`<span class="card-tag">历史新价 · ${escapeHTML(formatDateOnly(cell.historyLastSeen || cell.observedAt))}</span>`);
    }
    if (state.activeProduct === 'chatgpt' && column.source === 'web' && (cell.tax === 'inclusive' || cell.taxInclusive)) {
      tags.push(`<span class="card-tag tax">含税</span>`);
    }
    if (cell.regionalFallback) {
      tags.push(`<span class="card-tag">区域参考</span>`);
    }
    return `<button type="button" class="minimum-card ${toneClass} ${selected}" data-sort-col="${column.key}">
      <div class="card-heading"><span>${escapeHTML(column.planLabel)}</span><span class="source-label">${escapeHTML(column.sourceLabel)}</span></div>
      <div class="minimum-country">${escapeHTML(country.flag || '')} ${escapeHTML(country.name)} (${escapeHTML(country.code)})</div>
      <div class="minimum-local">${escapeHTML(formatMoney(cell.amount, cell.currency))}</div>
      <div class="minimum-eur">${escapeHTML(formatConverted(converted, column.period || cell.period || 'month'))}</div>
      ${tags.join('')}
    </button>`;
  }).join('');

  grid.querySelectorAll('[data-sort-col]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const col = btn.dataset.sortCol;
      state.sort = state.sort === col ? null : col;
      renderAll();
    });
  });
  document.getElementById('minimumSubtle').textContent = (cfg.webOnly || cfg.appleOnly)
    ? `按${curMeta.label}升序 · 共 ${cols.length} 个档位，点击卡片直接排序`
    : `按${curMeta.label}比较 · 当前显示 ${cols.length} 个购买渠道卡片`;
}

function buildTableHeader(cols) {
  const thead = document.getElementById('tableHead');
  const table = document.getElementById('priceTable');
  table.className = state.activeProduct === 'chatgpt' && cols.length >= 9
    ? 'wide-chatgpt'
    : state.activeProduct === 'x_subscription' && cols.length >= 8
    ? 'wide-xsub'
    : state.activeProduct === 'icloud_plus' && cols.length >= 5
    ? 'compact-icloud'
    : (state.activeProduct === 'google_ultra' || state.activeProduct === 'claude') && cols.length === 4
    ? 'compact-ultra'
    : cols.length <= 2
    ? 'compact-two'
    : 'filtered-narrow';

  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const groups = [];
  for (const plan of cfg.plans) {
    const planCols = cols.filter((c) => c.plan === plan.key);
    if (planCols.length) groups.push({ plan, cols: planCols });
  }

  const row1 = `
    <tr class="plan-head">
      <th scope="col" rowspan="2" class="rank-head">#</th>
      <th scope="col" rowspan="2" class="country-head">国家 / 地区</th>
      ${groups.map((g) => `<th scope="colgroup" data-plan-group="${escapeHTML(g.plan.key)}" colspan="${g.cols.length}"><span class="tier-badge ${escapeHTML(g.plan.badgeClass)}">${escapeHTML(g.plan.badge)}</span>${escapeHTML(g.plan.label)}</th>`).join('')}
    </tr>
  `;
  const row2 = `
    <tr class="sub-head">
      ${cols.map((c, idx) => {
        const isGroupStart = idx === 0 || cols[idx - 1].plan !== c.plan;
        const sorted = state.sort === c.key ? 'sorted' : '';
        return `<th scope="col" class="channel-head ${isGroupStart ? 'group-start' : 'sub-col'} ${sorted}" data-col-key="${c.key}">
          <button type="button" data-sort-btn="${c.key}">${escapeHTML(c.sourceLabel)}</button>
        </th>`;
      }).join('')}
    </tr>
  `;
  thead.innerHTML = row1 + row2;
  thead.querySelectorAll('[data-sort-btn]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const k = btn.dataset.sortBtn;
      state.sort = state.sort === k ? null : k;
      renderAll();
    });
  });

  const jumpsHost = document.getElementById('tierJumpPills');
  if (jumpsHost) {
    jumpsHost.innerHTML = groups
      .map((g) => `<button type="button" class="jump-pill" data-jump-plan="${escapeHTML(g.plan.key)}">${escapeHTML(g.plan.badge || g.plan.label)}</button>`)
      .join('');
    jumpsHost.querySelectorAll('[data-jump-plan]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const scrollBox = document.getElementById('priceTableScroll');
        const targetTh = document.querySelector(`#tableHead th[data-plan-group="${btn.dataset.jumpPlan}"]`);
        const countryTh = document.querySelector('#tableHead th.country-head');
        const rankTh = document.querySelector('#tableHead th.rank-head');
        if (scrollBox && targetTh) {
          const stickyWidth = (rankTh?.offsetWidth || 34) + (countryTh?.offsetWidth || 124);
          scrollBox.scrollTo({ left: Math.max(0, targetTh.offsetLeft - stickyWidth), behavior: 'smooth' });
        }
      });
    });
  }
}

function renderCellHtml(row, col, idx, cols) {
  const isGroupStart = idx === 0 || cols[idx - 1].plan !== col.plan;
  const sorted = state.sort === col.key ? 'sorted' : '';
  const cell = row[col.source]?.cells?.[col.plan];
  const valid = cellIsDisplayValid(cell);
  const converted = valid ? convertedAmount(cell, state.fx) : null;

  let inner = '';
  let extraBtnClass = '';
  if (valid) {
    const badges = [];
    if (cell.manualOverride) {
      badges.push(`<span class="cell-badge badge-override">实测校准</span>`);
    } else if (cell.suspectGrandfathered) {
      extraBtnClass += ' cell-suspect';
      const pct = typeof cell.suspectRatio === 'number' ? ` · 官网 ${Math.round(cell.suspectRatio * 100)}%` : '';
      badges.push(`<span class="cell-badge badge-suspect">疑似旧续订价${pct}</span>`);
    } else if (cell.historyRetained && cell.historyStale) {
      extraBtnClass += ' cell-stale';
      badges.push(`<span class="cell-badge badge-stale">历史待复核 &gt;90天</span>`);
    } else if (cell.historyRetained) {
      badges.push(`<span class="cell-badge badge-history">历史新价 ${escapeHTML(formatDateOnly(cell.historyLastSeen || cell.observedAt))}</span>`);
    }
    if (state.activeProduct === 'chatgpt' && col.source === 'web' && (cell.tax === 'inclusive' || cell.taxInclusive)) {
      badges.push(`<span class="cell-badge badge-tax">含税</span>`);
    }
    if (cell.regionalFallback) {
      badges.push(`<span class="cell-badge badge-regional">区域参考</span>`);
    }

    let sourceTag = '';
    if (col.source === 'apple' && cell.appName && state.activeProduct !== 'claude') {
      sourceTag = `<div class="price-source">${escapeHTML(cell.appName)}</div>`;
    } else if (col.source === 'web' && cell.evidence?.currencyMode === 'usd_regional_billing') {
      sourceTag = `<div class="price-source">该区仅收 USD</div>`;
    }

    inner = `
      <div class="local-price">${escapeHTML(formatMoney(cell.amount, cell.currency))}</div>
      <div class="eur-price">${escapeHTML(formatConverted(converted, col.period || cell.period || 'month'))}</div>
      ${sourceTag}
      ${badges.join('')}
    `;
  } else {
    const st = cell?.status || 'pending';
    const label = st === 'unavailable'
      ? '不支持'
      : st === 'pending_basis'
      ? '含税/待核'
      : st === 'error' || st === 'failed'
      ? '失败'
      : '待核实';
    inner = `<span class="unverified-label">${label}</span>`;
  }

  return `<td class="price-cell ${isGroupStart ? 'group-start' : 'sub-col'} ${sorted}">
    <button type="button" class="price-button${extraBtnClass}" data-status="${escapeHTML(cell?.status || 'pending')}" data-country="${escapeHTML(row.code)}" data-channel="${escapeHTML(col.source)}" data-plan="${escapeHTML(col.plan)}">
      ${inner}
    </button>
  </td>`;
}

function renderTable(prod, cols) {
  buildTableHeader(cols);
  const tbody = document.getElementById('tableBody');
  const excluded = [];
  const allRows = (prod?.countries || []).filter((r) => {
    if (r.excluded) {
      excluded.push(r);
      return false;
    }
    return true;
  });

  const q = state.search.trim().toLowerCase();
  const filtered = allRows.filter((row) => {
    if (q && !String(row.code).toLowerCase().includes(q) && !String(row.name || '').toLowerCase().includes(q)) {
      return false;
    }
    if (state.verifiedOnly) {
      const anyOk = cols.some((c) => cellIsDisplayValid(row[c.source]?.cells?.[c.plan]));
      if (!anyOk) return false;
    }
    if (state.suspectOnly) {
      const anySuspect = cols.some((c) => row[c.source]?.cells?.[c.plan]?.suspectGrandfathered);
      if (!anySuspect) return false;
    }
    return true;
  });

  const sortCol = cols.find((c) => c.key === state.sort) || null;
  const sortedRows = sortCountriesForColumn(filtered, sortCol, state.fx);

  if (!sortedRows.length) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="${2 + cols.length}">没有匹配当前筛选条件的地区。</td></tr>`;
  } else {
    tbody.innerHTML = sortedRows.map((row, idx) => {
      const pst = row.proxy?.status || 'pending';
      const proxyText = pst === 'ok'
        ? (row.proxy?.googleIpCountry && row.proxy.googleIpCountry !== row.code ? `代理·${row.proxy.googleIpCountry}` : '代理✓')
        : pst === 'not_in_proxy_catalog'
        ? '仅Apple'
        : pst === 'skipped'
        ? '无需代理'
        : pst === 'error' || pst === 'unreachable' || pst === 'mismatch'
        ? '代理失败'
        : '待测';
      return `<tr>
        <td class="rank-cell">${idx + 1}</td>
        <td class="country-cell"><div class="country-name" title="${escapeHTML(row.name)}"><span class="country-flag">${escapeHTML(row.flag || '')}</span>${escapeHTML(row.name)}</div><div class="country-meta"><span class="country-code">${escapeHTML(row.code)}</span><span class="proxy-badge" data-status="${escapeHTML(pst)}">${escapeHTML(proxyText)}</span></div></td>
        ${cols.map((c, i) => renderCellHtml(row, c, i, cols)).join('')}
      </tr>`;
    }).join('');
  }

  const curMeta = displayCurrencyMeta(state.displayCurrency);
  document.getElementById('tableStats').textContent =
    `显示 ${sortedRows.length} / ${allRows.length} 个地区（${PRODUCT_CONFIG[state.activeProduct].title}` +
    `${sortCol ? ` · 已按「${sortCol.planLabel} · ${sortCol.sourceLabel}」${curMeta.label}升序` : ' · 按地区代码排序'}）`;

  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const excludedPanel = document.getElementById('excludedPanel');
  const excludedSummaryEl = document.getElementById('excludedSummary');
  const excludedListEl = document.getElementById('excludedList');
  if (cfg.key === 'apple_one') {
    const noPage = excluded.filter((r) => r.excludeCategory === 'no_web_page');
    const existingOnly = excluded.filter((r) => r.excludeCategory === 'existing_only');
    const others = excluded.filter((r) => r.excludeCategory !== 'no_web_page' && r.excludeCategory !== 'existing_only');
    excludedSummaryEl.textContent = `未入主表地区（${excluded.length}：3 轮重试确认无官网页 ${noPage.length} + 已停售新开仅限老用户续订 ${existingOnly.length}）`;
    const parts = [];
    if (noPage.length) {
      parts.push(`<div class="excluded-group"><strong>经 3 轮直连重试确认无官网价格页（${noPage.length} 区，404 / 跳转支持页）：</strong>${escapeHTML(noPage.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、'))}</div>`);
    }
    if (existingOnly.length) {
      parts.push(`<div class="excluded-group"><strong>官方已对新用户停售 Apple One、仅限老用户续订（${existingOnly.length} 区）：</strong>${escapeHTML(existingOnly.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、'))}</div>`);
    }
    if (others.length) {
      parts.push(`<div class="excluded-group"><strong>其他未纳入地区（${others.length}）：</strong>${escapeHTML(others.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、'))}</div>`);
    }
    excludedListEl.innerHTML = parts.join('') || '暂无未纳入主表的地区。';
    if (excludedPanel) excludedPanel.hidden = excluded.length === 0;
  } else if (cfg.appleOnly) {
    excludedSummaryEl.textContent = `App Store 确认未上架 ${cfg.title} 的地区（${excluded.length}）`;
    excludedListEl.textContent = excluded.length
      ? excluded.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、')
      : '全部官方 App Store 商店区均已上架。';
    if (excludedPanel) excludedPanel.hidden = excluded.length === 0;
  } else if (cfg.webOnly) {
    excludedSummaryEl.textContent = `${cfg.title} 官方暂不支持的地区（${excluded.length}）`;
    excludedListEl.textContent = excluded.length
      ? excluded.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、')
      : '全部官方地区均已收录。';
    if (excludedPanel) excludedPanel.hidden = excluded.length === 0;
  } else {
    excludedSummaryEl.textContent = `双渠道均确认不支持的地区（${excluded.length}）`;
    excludedListEl.textContent = excluded.length
      ? excluded.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、')
      : '暂无确认双渠道均不支持的地区。';
    if (excludedPanel) excludedPanel.hidden = false;
  }

  tbody.querySelectorAll('.price-button').forEach((btn) => {
    btn.addEventListener('click', () => {
      openDetailDialog(btn.dataset.country, btn.dataset.channel, btn.dataset.plan);
    });
  });

  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(syncScrollAssist);
  }
}

function renderDisneyTable(prod) {
  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const table = document.getElementById('priceTable');
  const jumpsHost = document.getElementById('tierJumpPills');
  const excludedPanel = document.getElementById('excludedPanel');

  const excluded = [];
  const allRows = (prod?.countries || []).filter((r) => {
    if (r.excluded) {
      excluded.push(r);
      return false;
    }
    return true;
  });

  if (excludedPanel) {
    excludedPanel.hidden = excluded.length === 0;
    document.getElementById('excludedSummary').textContent = `${cfg.title} 官方暂不支持的地区（${excluded.length}）`;
    document.getElementById('excludedList').textContent = excluded.length
      ? excluded.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、')
      : '全部官方地区均已收录月付套餐。';
  }

  if (state.tierFilter === 'all_asc') {
    const curMeta = displayCurrencyMeta(state.displayCurrency);
    const items = flattenDisneyPlansAscending(prod, state.fx, state.search);
    const regionSet = new Set(items.map((it) => it.country.code));
    table.className = 'disney-flat';
    thead.innerHTML = `
      <tr class="disney-head">
        <th scope="col" class="rank-head">#</th>
        <th scope="col" class="country-head">国家 / 地区</th>
        <th scope="col" class="disney-flat-head">套餐名称</th>
        <th scope="col" class="disney-flat-head num-col">本地月付</th>
        <th scope="col" class="disney-flat-head num-col sorted">折算${escapeHTML(curMeta.label)} ↑</th>
      </tr>
    `;
    if (jumpsHost) jumpsHost.innerHTML = '';

    if (!items.length) {
      tbody.innerHTML = `<tr class="empty-table"><td colspan="5">没有匹配当前搜索条件的 ${escapeHTML(cfg.title)} 月付套餐。</td></tr>`;
    } else {
      tbody.innerHTML = items.map((it, idx) => `
        <tr class="disney-flat-row" data-country="${escapeHTML(it.country.code)}" data-plan-idx="${it.tierIndex}">
          <td class="rank-cell">${idx + 1}</td>
          <td class="country-cell"><div class="country-name" title="${escapeHTML(it.country.name)}"><span class="country-flag">${escapeHTML(it.country.flag || '')}</span>${escapeHTML(it.country.name)}</div><div class="country-meta"><span class="country-code">${escapeHTML(it.country.code)}</span><span class="disney-count-pill">档位 ${it.tierIndex + 1}</span></div></td>
          <td class="disney-flat-name-cell">
            <button type="button" class="disney-flat-plan-btn" data-country="${escapeHTML(it.country.code)}" data-plan-idx="${it.tierIndex}">
              <span>${escapeHTML(it.plan.name)}</span>
              ${it.plan.isBundle ? '<span class="cell-badge badge-bundle">捆绑</span>' : ''}
            </button>
          </td>
          <td class="disney-flat-num-cell">${escapeHTML(formatDisneyMoney(it.plan.amount, it.plan.currency))}</td>
          <td class="disney-flat-num-cell sorted">${escapeHTML(formatConverted(it.converted))}</td>
        </tr>
      `).join('');
    }

    document.getElementById('tableStats').textContent =
      `共 ${items.length} 个 ${cfg.title} 月付套餐（覆盖 ${regionSet.size} / ${allRows.length} 个地区 · 全部套餐按${curMeta.label}升序）`;

    tbody.querySelectorAll('.disney-flat-row').forEach((tr) => {
      tr.addEventListener('click', () => {
        openDisneyDetailDialog(tr.dataset.country, Number(tr.dataset.planIdx));
      });
    });

    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(syncScrollAssist);
    }
    return;
  }

  // Default: by_region matrix with non-fixed generic headers (档位 1, 档位 2, ...)
  const filtered = allRows.filter((row) => disneyCountryMatchesQuery(row, state.search));
  const maxTiers = Math.max(1, ...filtered.map((r) => (r.plans || []).length));
  let tierIndex = null;
  if (typeof state.sort === 'string') {
    const m = /^tier-(\d+)$/.exec(state.sort);
    if (m) {
      const parsed = Number(m[1]);
      tierIndex = parsed < maxTiers ? parsed : 0;
    }
  }
  const sortedRows = sortDisneyCountriesByTier(filtered, tierIndex, state.fx);
  const filteredPlansCount = sortedRows.reduce((acc, r) => acc + (r.plans || []).length, 0);

  table.className = maxTiers <= 6 ? 'disney-matrix compact-dynamic' : 'disney-matrix';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      <th scope="col" class="country-head">国家 / 地区</th>
      ${Array.from({ length: maxTiers }, (_, i) => `
        <th scope="col" class="disney-tier-head ${tierIndex === i ? 'sorted' : ''}" data-disney-tier="${i}">
          <button type="button" data-disney-sort="tier-${i}">档位 ${i + 1}</button>
        </th>
      `).join('')}
    </tr>
  `;

  thead.querySelectorAll('[data-disney-sort]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const k = btn.dataset.disneySort;
      state.sort = state.sort === k ? null : k;
      renderAll();
    });
  });

  if (jumpsHost) {
    jumpsHost.innerHTML = Array.from({ length: maxTiers }, (_, i) => `
      <button type="button" class="jump-pill" data-jump-tier="${i}">档位 ${i + 1}</button>
    `).join('');
    jumpsHost.querySelectorAll('[data-jump-tier]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const scrollBox = document.getElementById('priceTableScroll');
        const targetTh = document.querySelector(`#tableHead th[data-disney-tier="${btn.dataset.jumpTier}"]`);
        const countryTh = document.querySelector('#tableHead th.country-head');
        const rankTh = document.querySelector('#tableHead th.rank-head');
        if (scrollBox && targetTh) {
          const stickyWidth = (rankTh?.offsetWidth || 34) + (countryTh?.offsetWidth || 124);
          scrollBox.scrollTo({ left: Math.max(0, targetTh.offsetLeft - stickyWidth), behavior: 'smooth' });
        }
      });
    });
  }

  if (!sortedRows.length) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="${2 + maxTiers}">没有匹配当前搜索条件的地区或套餐。</td></tr>`;
  } else {
    tbody.innerHTML = sortedRows.map((row, idx) => {
      const plans = row.plans || [];
      const cellsHtml = Array.from({ length: maxTiers }, (_, i) => {
        const plan = plans[i];
        const sortedCls = tierIndex === i ? 'sorted' : '';
        if (!plan) {
          return `<td class="disney-plan-cell empty-slot ${sortedCls}">—</td>`;
        }
        const converted = disneyPlanConvertedAmount(plan, state.fx);
        return `
          <td class="disney-plan-cell ${sortedCls}">
            <button type="button" class="disney-plan-btn" data-country="${escapeHTML(row.code)}" data-plan-idx="${i}">
              <div class="disney-plan-name" title="${escapeHTML(plan.name)}">${escapeHTML(plan.name)}</div>
              <div class="local-price">${escapeHTML(formatDisneyMoney(plan.amount, plan.currency))}</div>
              <div class="disney-plan-meta">
                <span class="eur-price">${escapeHTML(formatConverted(converted))}</span>
                ${plan.isBundle ? '<span class="cell-badge badge-bundle">捆绑</span>' : ''}
              </div>
            </button>
          </td>
        `;
      }).join('');
      return `
        <tr>
          <td class="rank-cell">${idx + 1}</td>
          <td class="country-cell"><div class="country-name" title="${escapeHTML(row.name)}"><span class="country-flag">${escapeHTML(row.flag || '')}</span>${escapeHTML(row.name)}</div><div class="country-meta"><span class="country-code">${escapeHTML(row.code)}</span><span class="disney-count-pill">${plans.length} 档</span></div></td>
          ${cellsHtml}
        </tr>
      `;
    }).join('');
  }

  const curMeta = displayCurrencyMeta(state.displayCurrency);
  document.getElementById('tableStats').textContent =
    `显示 ${sortedRows.length} / ${allRows.length} 个地区（共 ${filteredPlansCount} 个 ${cfg.title} 月付套餐 · 各区按价格由低到高排列` +
    `${tierIndex !== null ? ` · 已按「档位 ${tierIndex + 1}」${curMeta.label}升序` : ' · 按地区代码排序'}）`;

  tbody.querySelectorAll('.disney-plan-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      openDisneyDetailDialog(btn.dataset.country, Number(btn.dataset.planIdx));
    });
  });

  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(syncScrollAssist);
  }
}

const EXCLUDED_REASON_LABELS = {
  addon_table: '独立附加项 / Extra Member（非基础套餐）',
  extra_member: 'Extra Member 额外成员费',
  discontinued_or_legacy: '官方已停售 / Legacy 旧套餐',
  no_disney_plus: '不含 Disney+ 服务',
  no_hbo_max: '不含 HBO Max 服务（如纯体育附加包）',
  annual_installment_plan: '12 期年付合约（按月扣款，非真月付）',
  non_monthly_plan: '季付 / 年付（非月付）',
  no_monthly_price: '无月付标价',
};

function openDisneyDetailDialog(countryCode, planIndex) {
  const cfg = PRODUCT_CONFIG[state.activeProduct];
  const prod = activeProductRaw();
  const row = (prod?.countries || []).find((r) => r.code === countryCode);
  const plan = row?.plans?.[planIndex];
  if (!row || !plan) return;
  const converted = disneyPlanConvertedAmount(plan, state.fx);
  const srcUrl = safeSourceUrl(plan.sourceUrl || row.sourceUrl);
  const srcLink = srcUrl
    ? `<a href="${escapeHTML(srcUrl)}" target="_blank" rel="noreferrer">${escapeHTML(srcUrl)} ↗</a>`
    : '—';

  document.getElementById('detailTitle').textContent =
    `${row.flag || ''} ${row.name} (${row.code}) · 档位 ${planIndex + 1} · ${cfg.title} 官网`;

  const otherPlansHtml = (row.plans || []).length
    ? `<div class="evidence-section"><h3>该地区全部 ${escapeHTML(cfg.title)} 月付档位（由低到高共 ${row.plans.length} 档）</h3><ul class="candidate-list">${row.plans.map((p, i) => {
      const pVal = disneyPlanConvertedAmount(p, state.fx);
      const marker = i === planIndex ? ' [当前查看]' : '';
      const bTag = p.isBundle ? ' [捆绑]' : '';
      return `<li><strong>档位 ${i + 1} · ${escapeHTML(p.name)}</strong>${escapeHTML(bTag)}${escapeHTML(marker)}：${escapeHTML(formatDisneyMoney(p.amount, p.currency))} <span class="subtle">${escapeHTML(formatConverted(pVal))}</span></li>`;
    }).join('')}</ul></div>`
    : '';

  const excludedHtml = Array.isArray(row.excludedPlans) && row.excludedPlans.length
    ? `<div class="evidence-section"><h3>该地区已自动排除项（${row.excludedPlans.length}）</h3><ul class="candidate-list">${row.excludedPlans.map((ex) => `<li><strong>${escapeHTML(ex.name)}</strong> · ${escapeHTML(EXCLUDED_REASON_LABELS[ex.reason] || ex.reason)}</li>`).join('')}</ul></div>`
    : '';

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${escapeHTML(formatDisneyMoney(plan.amount, plan.currency))}</div>
    <div class="detail-eur">${escapeHTML(formatConverted(converted))} · ${escapeHTML(plan.name)}${plan.isBundle ? '（含捆绑包）' : ''}</div>
    ${plan.features ? `<div class="detail-reason">${escapeHTML(plan.features)}</div>` : ''}
    <dl class="detail-grid">
      <dt>官方套餐名</dt><dd>${escapeHTML(plan.name)}</dd>
      <dt>原始月付文本</dt><dd>${escapeHTML(plan.rawPriceText || '—')}</dd>
      <dt>采集时间</dt><dd>${escapeHTML(formatTime(plan.observedAt || row.observedAt))}</dd>
      <dt>官方语言区</dt><dd>${escapeHTML(row.locale || '—')}</dd>
      <dt>官方来源链接</dt><dd>${srcLink}</dd>
    </dl>
    ${otherPlansHtml}
    ${excludedHtml}
  `;

  document.getElementById('priceDetails').showModal();
}

export function syncScrollAssist() {
  const scrollBox = document.getElementById('priceTableScroll');
  const assist = document.getElementById('tableScrollAssist');
  const slider = document.getElementById('tableScrollSlider');
  const leftBtn = document.getElementById('scrollLeftBtn');
  const rightBtn = document.getElementById('scrollRightBtn');
  if (!scrollBox || !assist) return;
  const maxScroll = Math.max(0, scrollBox.scrollWidth - scrollBox.clientWidth);
  assist.hidden = maxScroll <= 4;
  if (assist.hidden) return;
  if (slider) {
    slider.max = String(maxScroll);
    slider.value = String(Math.round(scrollBox.scrollLeft));
  }
  if (leftBtn) leftBtn.disabled = scrollBox.scrollLeft <= 2;
  if (rightBtn) rightBtn.disabled = scrollBox.scrollLeft >= maxScroll - 2;
}

function openDetailDialog(countryCode, channel, planKey) {
  const prod = activeProductRaw();
  const row = (prod?.countries || []).find((r) => r.code === countryCode);
  if (!row) return;
  const colCfg = PRODUCT_CONFIG[state.activeProduct].plans.find((p) => p.key === planKey);
  const cell = row[channel]?.cells?.[planKey] || {};
  const valid = cellIsDisplayValid(cell);
  const converted = valid ? convertedAmount(cell, state.fx) : null;

  document.getElementById('detailTitle').textContent =
    `${row.flag || ''} ${row.name} (${row.code}) · ${colCfg?.label || planKey} · ${channel === 'web' ? '官网' : 'App Store'}`;

  const srcUrl = safeSourceUrl(cell.sourceUrl || row[channel]?.sourceUrl);
  const srcLink = srcUrl
    ? `<a href="${escapeHTML(srcUrl)}" target="_blank" rel="noreferrer">${escapeHTML(srcUrl)} ↗</a>`
    : '—';

  const suspectHtml = cell.suspectGrandfathered
    ? `<div class="detail-reason warning">${escapeHTML(cell.suspectReason)}</div>`
    : `<div class="detail-reason">${escapeHTML(cell.reason || '暂无额外说明')}</div>`;

  let rawObsHtml = '';
  if (cell.manualOverride && cell.rawObserved) {
    rawObsHtml = `<dt>原始公开观测</dt><dd>${escapeHTML(formatMoney(cell.rawObserved.amount, cell.rawObserved.currency))}（${escapeHTML(formatTime(cell.rawObserved.observedAt))}）</dd>`;
  }

  let extraFieldsHtml = '';
  if (channel === 'web' && state.activeProduct === 'chatgpt' && (cell.tax === 'exclusive' || cell.tax === 'inclusive' || cell.taxInclusive)) {
    const isInc = cell.tax === 'inclusive' || cell.taxInclusive;
    extraFieldsHtml += `<dt>计税口径</dt><dd>${isInc ? '含税直出（tax: inclusive，官方该地区未提供不含税节点，已标「含税」纳入排名）' : '不含税直出（tax: exclusive）'}</dd>`;
  } else if (state.activeProduct === 'x_subscription') {
    if (cell.tax === 'exclusive' || cell.tax === 'inclusive') {
      extraFieldsHtml += `<dt>计税口径</dt><dd>${cell.tax === 'inclusive' ? '含税（INCLUSIVE）' : '不含税（EXCLUSIVE）'}</dd>`;
    }
    if (cell.evidence?.billingPlatform) {
      extraFieldsHtml += `<dt>官方计费平台</dt><dd>${escapeHTML(cell.evidence.billingPlatform)} (platform=${escapeHTML(cell.evidence.billingPlatformId)})</dd>`;
    }
    if (cell.evidence?.skuId) {
      extraFieldsHtml += `<dt>官方 SKU</dt><dd>${escapeHTML(cell.evidence.skuId)}</dd>`;
    }
  }
  if (cell.taxNote) {
    extraFieldsHtml += `<dt>计税与官方说明</dt><dd>${escapeHTML(cell.taxNote)}</dd>`;
  }
  if (cell.regionalFallback) {
    extraFieldsHtml += `<dt>价格口径</dt><dd>拉美/加勒比区域页起步参考价（脚注未单独点名该国）</dd>`;
  }
  if (cell.eligibilityNote) {
    extraFieldsHtml += `<dt>适用条件与权益</dt><dd>${escapeHTML(cell.eligibilityNote)}</dd>`;
  }
  if (cell.sourceText) {
    extraFieldsHtml += `<dt>官方原文摘录</dt><dd>${escapeHTML(cell.sourceText)}</dd>`;
  }
  if (cell.appName) {
    extraFieldsHtml += `<dt>来源 App</dt><dd>${escapeHTML(cell.appName)} (ID ${escapeHTML(cell.appId || '—')})</dd>`;
  }
  if (cell.sourceProductName) {
    extraFieldsHtml += `<dt>商店商品名称</dt><dd>${escapeHTML(cell.sourceProductName)}</dd>`;
  }
  if (cell.evidence?.supersededGrandfatheredPrices?.length) {
    extraFieldsHtml += `<dt>已排除旧低价</dt><dd>${cell.evidence.supersededGrandfatheredPrices.map((a) => escapeHTML(formatMoney(a, cell.currency))).join('、')}</dd>`;
  }
  if (cell.evidence?.excludedAnnualPrices?.length) {
    extraFieldsHtml += `<dt>已隔离年付价</dt><dd>${cell.evidence.excludedAnnualPrices.map((a) => escapeHTML(formatMoney(a, cell.currency))).join('、')}</dd>`;
  }
  if (cell.historyRetained) {
    extraFieldsHtml += `<dt>历史账本状态</dt><dd>${cell.historyStale ? '历史保留（超 90 天未复现，已标灰且移出最低价看板）' : '历史账本保留（近 90 天最高有效新价）'}；首次露出 ${escapeHTML(formatDateOnly(cell.historyFirstSeen))}，最近露出 ${escapeHTML(formatDateOnly(cell.historyLastSeen))}</dd>`;
  }

  let historyHtml = '';
  if (Array.isArray(cell.historyTimeline) && cell.historyTimeline.length) {
    historyHtml = `<div class="evidence-section"><h3>App Store 历史价格轨迹（每日 05:05 巡检记录）</h3><ul class="candidate-list">${cell.historyTimeline.map((h) => `<li><strong>${escapeHTML(formatMoney(h.amount, h.currency))}</strong> · ${escapeHTML(h.appName || '')} · 首次 ${escapeHTML(formatDateOnly(h.firstSeenAt))} / 最近 ${escapeHTML(formatDateOnly(h.lastSeenAt))}（出现 ${escapeHTML(h.seenCount)} 次）</li>`).join('')}</ul></div>`;
  }

  let candidatesHtml = '';
  if (Array.isArray(cell.candidates) && cell.candidates.length) {
    candidatesHtml = `<div class="evidence-section"><h3>公开列表候选项目（${cell.candidates.length}）</h3><ul class="candidate-list">${cell.candidates.map((c) => {
      const tag = c.excludedAsAnnual ? ' [已隔离年付]' : c.excludedAsMonthly ? ' [月付档位·非本列]' : c.excludedAsGrandfathered ? ' [老用户旧续订价·已排除]' : c.isPromotional ? ' [试用/促销·已排除]' : '';
      const amtText = c.amount ? formatMoney(c.amount, c.currency || cell.currency || 'USD') : (c.displayPrice || '—');
      return `<li><strong>${escapeHTML(c.sourceProductName || c.appName || '候选')}</strong>：${escapeHTML(amtText)}${escapeHTML(tag)} <span class="subtle">${escapeHTML(c.appName || '')}</span></li>`;
    }).join('')}</ul></div>`;
  }

  let appsHtml = '';
  if (state.activeProduct === 'google_ultra' && channel === 'apple' && Array.isArray(row.apple?.apps) && row.apple.apps.length) {
    appsHtml = `<details class="other-apps-details"><summary>查看已巡检的 ${row.apple.apps.length} 款 Google 含内购 App 状态</summary><ul class="candidate-list">${row.apple.apps.map((a) => `<li><strong>${escapeHTML(a.appName)}</strong> (${escapeHTML(a.appId)}) · HTTP ${escapeHTML(a.httpStatus ?? '0')} · ${escapeHTML(a.finalStorefront || row.code)}${a.skippedStorefrontRedirect ? ' [核心入口已确认跨区，跳过]' : ''}</li>`).join('')}</ul></details>`;
  }

  let adminCalibrateHtml = '';
  if (state.admin.authenticated) {
    const isAnnualCell = (colCfg?.period || cell.period) === 'year';
    adminCalibrateHtml = `<div class="evidence-section"><h3>管理员 · 实测新开${isAnnualCell ? '年' : '月'}价校准</h3>
      <form id="cellOverrideForm" class="form-grid">
        <label class="form-field">币种（3位ISO）<input name="currency" required maxlength="3" value="${escapeHTML(cell.currency || row.web?.currency || '')}" placeholder="例如 USD"></label>
        <label class="form-field">实测${isAnnualCell ? '年' : '月'}付金额<input name="amount" type="number" step="0.01" min="0.01" required value="${escapeHTML(cell.amount || '')}" placeholder="${isAnnualCell ? '例如 200.00' : '例如 19.99'}"></label>
        <label class="form-field" style="grid-column:1 / -1">校准备注<input name="note" maxlength="180" value="${escapeHTML(cell.manualOverrideNote || '')}" placeholder="例如：iOS 土区 App Store 实测新开月价"></label>
        <div class="button-row" style="grid-column:1 / -1">
          <button type="submit" class="button button-primary">保存实测校准价</button>
          ${cell.manualOverride ? `<button type="button" id="deleteCellOverrideBtn" class="button button-danger">清除当前校准</button>` : ''}
        </div>
      </form>
    </div>`;
  }

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${valid ? escapeHTML(formatMoney(cell.amount, cell.currency)) : '暂无可核验价格'}</div>
    <div class="detail-eur">${valid ? escapeHTML(formatConverted(converted, colCfg?.period || cell.period || 'month')) : `状态：${escapeHTML(cell.status || 'pending')}`}</div>
    ${suspectHtml}
    <dl class="detail-grid">
      <dt>采集时间</dt><dd>${escapeHTML(formatTime(cell.observedAt))}</dd>
      ${rawObsHtml}
      ${extraFieldsHtml}
      <dt>官方来源链接</dt><dd>${srcLink}</dd>
    </dl>
    ${historyHtml}
    ${candidatesHtml}
    ${appsHtml}
    ${adminCalibrateHtml}
  `;

  const form = document.getElementById('cellOverrideForm');
  if (form) {
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const fd = new FormData(form);
      await saveOverride({
        product: state.activeProduct,
        country: countryCode,
        channel,
        plan: planKey,
        currency: String(fd.get('currency') || '').toUpperCase().trim(),
        amount: Number(fd.get('amount')),
        note: String(fd.get('note') || '').trim(),
      });
      openDetailDialog(countryCode, channel, planKey);
    });
    const delBtn = document.getElementById('deleteCellOverrideBtn');
    if (delBtn) {
      delBtn.addEventListener('click', async () => {
        await deleteOverride({ product: state.activeProduct, country: countryCode, channel, plan: planKey });
        openDetailDialog(countryCode, channel, planKey);
      });
    }
  }

  document.getElementById('priceDetails').showModal();
}

function formatComboLocalBreakdown(index, tierKey, entry) {
  const s = index.storageList[entry.sIdx];
  const sc = s.cells[tierKey];
  const sPart = formatDisneyMoney(sc.amount, sc.currency);
  if (entry.way === 1 || entry.way === 4) {
    const m = index.musicStandalone[entry.mIdx];
    const mPart = formatDisneyMoney(m.cell.amount, m.cell.currency);
    return `${sPart} + ${mPart}`;
  }
  const d = index.musicDiscount[entry.mIdx];
  const dPart = formatDisneyMoney(d.discCell.amount, d.discCell.currency);
  if (entry.way === 2) {
    return `${sPart} + ${dPart}`;
  }
  const g50Part = formatDisneyMoney(d.gb50Cell.amount, d.gb50Cell.currency);
  return `${sPart} + ${g50Part} + ${dPart}`;
}

function openAppleComboDetailDialog(tierKey, entry) {
  const index = getAppleComboIndex();
  if (!index || !entry) return;
  const fx = state.fx || state.published?.fx;
  const tierMeta = APPLE_COMBO_TIERS.find((t) => t.key === tierKey) || APPLE_COMBO_TIERS[0];
  const wayMeta = COMBO_WAY_META[entry.way];
  const s = index.storageList[entry.sIdx];
  const sCell = s.cells[tierKey];
  const isStandalone = entry.way === 1 || entry.way === 4;
  const m = isStandalone ? index.musicStandalone[entry.mIdx] : index.musicDiscount[entry.mIdx];
  const mCell = isStandalone ? m.cell : m.discCell;

  const totalActive = comboEntryConvertedTotal(index, tierKey, entry, fx, state.displayCurrency);
  const totalCny = comboEntryConvertedTotal(index, tierKey, entry, fx, 'CNY');
  const totalHkd = comboEntryConvertedTotal(index, tierKey, entry, fx, 'HKD');
  const totalEur = comboEntryConvertedTotal(index, tierKey, entry, fx, 'EUR');

  const titleRegions = wayMeta.sameRegion
    ? `${s.flag} ${s.name} (${s.code}) 同区`
    : `${s.flag} ${s.name} (${s.code}) 空间 ＋ ${m.flag} ${m.name} (${m.code}) 音乐`;
  document.getElementById('detailTitle').textContent = `${tierMeta.label} 组合 · ${titleRegions}`;

  const sUrl = safeSourceUrl(sCell.sourceUrl);
  const mUrl = safeSourceUrl(mCell.sourceUrl);
  const items = [
    {
      label: `iCloud+ ${tierMeta.label}（${s.flag} ${s.name}）`,
      local: formatMoney(sCell.amount, sCell.currency),
      conv: formatConverted(convertedAmount(sCell, fx)),
      url: sUrl,
      extra: sCell.taxNote || '',
    },
  ];
  if (entry.way === 5) {
    const g50Url = safeSourceUrl(m.gb50Cell.sourceUrl);
    items.push({
      label: `iCloud+ 50 GB 撬动门票（${m.flag} ${m.name}）`,
      local: formatMoney(m.gb50Cell.amount, m.gb50Cell.currency),
      conv: formatConverted(convertedAmount(m.gb50Cell, fx)),
      url: g50Url,
      extra: '用于解锁该区 iCloud+ 专属优惠加购 Apple Music 家庭（同享该区 Apple TV+ & Arcade）',
    });
  }
  items.push({
    label: `${isStandalone ? '独立 Apple Music 家庭（6 人）' : 'iCloud+ 优惠加购 Apple Music 家庭（6 人）'}（${m.flag} ${m.name}）`,
    local: formatMoney(mCell.amount, mCell.currency),
    conv: formatConverted(convertedAmount(mCell, fx)),
    url: mUrl,
    extra: mCell.regionalFallback ? '拉美/加勒比区域参考价（脚注未单独点名该国）' : (mCell.eligibilityNote || ''),
  });

  const itemsHtml = `<div class="evidence-section"><h3>费用分项明细（共 ${items.length} 项）</h3><ul class="candidate-list">${items
    .map(
      (it) =>
        `<li><strong>${escapeHTML(it.label)}</strong>：${escapeHTML(it.local)} <span class="subtle">${escapeHTML(it.conv)}</span>${it.extra ? `<div>${escapeHTML(it.extra)}</div>` : ''}${it.url ? `<div><a href="${escapeHTML(it.url)}" target="_blank" rel="noreferrer">${escapeHTML(it.url)} ↗</a></div>` : ''}</li>`,
    )
    .join('')}</ul></div>`;

  const multiCurLine = [
    formatConverted(totalCny, 'month', 'CNY'),
    formatConverted(totalHkd, 'month', 'HKD'),
    formatConverted(totalEur, 'month', 'EUR'),
  ].join(' · ');

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${escapeHTML(formatConverted(totalActive))}</div>
    <div class="detail-eur">${escapeHTML(wayMeta.fullLabel)}</div>
    <div class="detail-reason">${escapeHTML(wayMeta.ruleNote)}</div>
    <dl class="detail-grid">
      <dt>三币种参考</dt><dd>${escapeHTML(multiCurLine)}</dd>
      <dt>本地币种拆分</dt><dd>${escapeHTML(formatComboLocalBreakdown(index, tierKey, entry))}</dd>
      <dt>实时联动来源</dt><dd>iCloud+（${escapeHTML(formatTime(index.icUpdatedAt))}）× Apple Music（${escapeHTML(formatTime(index.amUpdatedAt))}）</dd>
    </dl>
    ${itemsHtml}
  `;

  document.getElementById('priceDetails').showModal();
}

function renderAppleComboView(prod) {
  const index = prod?.comboIndex;
  const pager = document.getElementById('comboPager');
  const excludedPanel = document.getElementById('excludedPanel');
  if (excludedPanel) excludedPanel.hidden = true;
  if (!index) {
    if (pager) pager.hidden = true;
    return;
  }

  const fx = state.fx || state.published?.fx;
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const filteredByTier = {};
  let maxRows = 0;
  let filteredTotal = 0;
  for (const tier of APPLE_COMBO_TIERS) {
    const arr = filterAppleComboEntries(index, tier.key, state.tierFilter, state.search);
    filteredByTier[tier.key] = arr;
    filteredTotal += arr.length;
    if (arr.length > maxRows) maxRows = arr.length;
  }

  // 1. Top 5 minimum-price cards (one per storage tier, reflecting current filter/search!)
  const grid = document.getElementById('minimumGrid');
  grid.classList.toggle('cols-5', true);
  grid.classList.toggle('cols-2', false);
  grid.innerHTML = APPLE_COMBO_TIERS.map((tier) => {
    const winner = filteredByTier[tier.key]?.[0] || null;
    const toneClass = tier.badgeClass === 'tier-purple' ? 'purple' : tier.badgeClass === 'tier-team' ? 'teal' : '';
    if (!winner) {
      return `<button type="button" class="minimum-card ${toneClass}" data-combo-card-tier="${tier.key}"><div class="card-heading"><span>${escapeHTML(tier.label)} 最低组合</span><span class="source-label">升序第 1</span></div><div class="empty-minimum">当前筛选无匹配组合</div></button>`;
    }
    const wayMeta = COMBO_WAY_META[winner.way];
    const s = index.storageList[winner.sIdx];
    const m = winner.way === 1 || winner.way === 4 ? index.musicStandalone[winner.mIdx] : index.musicDiscount[winner.mIdx];
    const regionText = wayMeta.sameRegion ? `${s.flag} ${s.name} (${s.code})` : `${s.flag} ${s.name} → ${m.flag} ${m.name}`;
    const totalVal = comboEntryConvertedTotal(index, tier.key, winner, fx);
    const localBreak = formatComboLocalBreakdown(index, tier.key, winner);
    return `<button type="button" class="minimum-card ${toneClass}" data-combo-card-tier="${tier.key}">
      <div class="card-heading"><span>${escapeHTML(tier.label)} 最低组合</span><span class="source-label">${escapeHTML(wayMeta.shortLabel)}</span></div>
      <div class="minimum-country" title="${escapeHTML(regionText)}">${escapeHTML(regionText)}</div>
      <div class="minimum-local">${escapeHTML(formatConverted(totalVal).replace(/^≈\s*/, '').replace(/\s*\/\s*月$/, ''))}</div>
      <div class="minimum-eur">${escapeHTML(localBreak)}</div>
      <span class="card-tag ${winner.way === 2 ? 'teal' : ''}">${escapeHTML(wayMeta.shortLabel)}</span>
    </button>`;
  }).join('');

  grid.querySelectorAll('[data-combo-card-tier]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const tk = btn.dataset.comboCardTier;
      const top = filteredByTier[tk]?.[0];
      if (top) openAppleComboDetailDialog(tk, top);
    });
  });
  document.getElementById('minimumSubtle').textContent =
    `按${curMeta.label}实时升序 · 共 ${filteredTotal.toLocaleString('en-US')} 种匹配组合，点击卡片查看分项账单`;

  // 2. Paginated 5-column ascending table
  const pageSize = state.comboPageSize || 100;
  const totalPages = Math.max(1, Math.ceil(maxRows / pageSize));
  if (state.comboPage > totalPages) state.comboPage = totalPages;
  if (state.comboPage < 1) state.comboPage = 1;
  const startIdx = (state.comboPage - 1) * pageSize;
  const endIdx = Math.min(maxRows, startIdx + pageSize);

  const table = document.getElementById('priceTable');
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const jumpsHost = document.getElementById('tierJumpPills');

  table.className = 'combo-matrix';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      ${APPLE_COMBO_TIERS.map((t) => {
        const cnt = filteredByTier[t.key].length;
        return `<th scope="col" class="combo-tier-head" data-combo-col="${t.key}">
          <span class="tier-badge ${escapeHTML(t.badgeClass)}">${escapeHTML(t.badge)}</span>${escapeHTML(t.label)} 升序 ↑
          <span class="combo-col-count">${cnt.toLocaleString('en-US')} 种</span>
        </th>`;
      }).join('')}
    </tr>
  `;

  if (jumpsHost) {
    jumpsHost.innerHTML = APPLE_COMBO_TIERS.map(
      (t) => `<button type="button" class="jump-pill" data-jump-combo="${t.key}">${escapeHTML(t.label)}</button>`,
    ).join('');
    jumpsHost.querySelectorAll('[data-jump-combo]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const scrollBox = document.getElementById('priceTableScroll');
        const targetTh = document.querySelector(`#tableHead th[data-combo-col="${btn.dataset.jumpCombo}"]`);
        const rankTh = document.querySelector('#tableHead th.rank-head');
        if (scrollBox && targetTh) {
          scrollBox.scrollTo({ left: Math.max(0, targetTh.offsetLeft - (rankTh?.offsetWidth || 54)), behavior: 'smooth' });
        }
      });
    });
  }

  if (maxRows === 0) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="6">没有匹配当前筛选或搜索条件的组合。</td></tr>`;
  } else {
    const rowsHtml = [];
    for (let r = startIdx; r < endIdx; r += 1) {
      const cellsHtml = APPLE_COMBO_TIERS.map((t) => {
        const entry = filteredByTier[t.key][r];
        if (!entry) return `<td class="combo-cell empty-slot">—</td>`;
        const wayMeta = COMBO_WAY_META[entry.way];
        const s = index.storageList[entry.sIdx];
        const isStandalone = entry.way === 1 || entry.way === 4;
        const m = isStandalone ? index.musicStandalone[entry.mIdx] : index.musicDiscount[entry.mIdx];
        const totalVal = comboEntryConvertedTotal(index, t.key, entry, fx);
        const regionLabel = wayMeta.sameRegion ? `${s.flag} ${s.name}` : `${s.flag} ${s.name} → ${m.flag} ${m.name}`;
        const localBreak = formatComboLocalBreakdown(index, t.key, entry);
        const refTag = isStandalone && m.cell.regionalFallback ? ' · 区域参考' : '';
        return `<td class="combo-cell">
          <button type="button" class="combo-cell-btn" data-combo-tier="${t.key}" data-combo-pos="${r}">
            <div class="combo-cell-top">
              <span class="combo-total-price">${escapeHTML(formatConverted(totalVal).replace(/^≈\s*/, ''))}</span>
              <span class="cell-badge ${wayMeta.badgeClass}">${escapeHTML(wayMeta.shortLabel)}</span>
            </div>
            <div class="combo-regions" title="${escapeHTML(regionLabel)}">${escapeHTML(regionLabel)}</div>
            <div class="combo-breakdown" title="${escapeHTML(localBreak + refTag)}">${escapeHTML(localBreak + refTag)}</div>
          </button>
        </td>`;
      }).join('');
      rowsHtml.push(`<tr><td class="rank-cell">${r + 1}</td>${cellsHtml}</tr>`);
    }
    tbody.innerHTML = rowsHtml.join('');
  }

  tbody.querySelectorAll('.combo-cell-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const tk = btn.dataset.comboTier;
      const pos = Number(btn.dataset.comboPos);
      const entry = filteredByTier[tk]?.[pos];
      if (entry) openAppleComboDetailDialog(tk, entry);
    });
  });

  const shownRange = maxRows > 0 ? `第 ${startIdx + 1}–${endIdx} 名` : '0 条';
  document.getElementById('tableStats').textContent =
    `当前展示各档 ${shownRange}（单档最高 ${maxRows.toLocaleString('en-US')} 种 · 5 列合计 ${filteredTotal.toLocaleString('en-US')} / ${index.totalCount.toLocaleString('en-US')} 种 · 各自按${curMeta.label}升序）`;

  // 3. Pager bar
  if (pager) {
    pager.hidden = maxRows === 0;
    document.getElementById('comboPagerInfo').textContent =
      `第 ${state.comboPage} / ${totalPages} 页 · 显示第 ${startIdx + 1}–${endIdx} 名（每档共 ${maxRows.toLocaleString('en-US')} 名）`;
    document.getElementById('comboFirstBtn').disabled = state.comboPage <= 1;
    document.getElementById('comboPrevBtn').disabled = state.comboPage <= 1;
    document.getElementById('comboNextBtn').disabled = state.comboPage >= totalPages;
    document.getElementById('comboLastBtn').disabled = state.comboPage >= totalPages;
    const jumpInput = document.getElementById('comboJumpInput');
    if (jumpInput) jumpInput.max = String(maxRows);
  }

  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(syncScrollAssist);
  }
}

function refurbSpecsList(item) {
  const specs = [];
  if (item.chip) specs.push(item.chip);
  if (item.cores) specs.push(item.cores);
  if (item.memory) specs.push(item.memory);
  if (item.storage) specs.push(item.storage);
  if (item.ethernet) specs.push(item.ethernet);
  if (item.color) specs.push(item.color);
  return specs;
}

function openRefurbDetailDialog(item) {
  if (!item) return;
  const dialog = document.getElementById('priceDetails');
  document.getElementById('detailTitle').textContent =
    `${item.flag || ''} ${item.countryName}（${item.countryCode}）· ${item.modelLabel}${item.partNumber ? ` · ${item.partNumber}` : ''}`;

  const valActive = convertedAmountFromPrice(item.amount, item.currency, state.fx, state.displayCurrency);
  const valCny = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'CNY');
  const valHkd = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'HKD');
  const valEur = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'EUR');
  const safeUrl = safeSourceUrl(item.productUrl || item.sourceUrl);
  const specs = refurbSpecsList(item);
  const srcLink = safeUrl
    ? `<a href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">${escapeHTML(safeUrl)} ↗</a>`
    : '—';

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${escapeHTML(formatMoney(item.amount, item.currency))}</div>
    <div class="detail-eur">${escapeHTML(formatOneTimeConverted(valActive))}（一次买断 · Apple 官方认证翻新${item.countryCode === 'US' ? ' · 不含州消费税' : ''}）</div>
    <div class="detail-reason">${escapeHTML(item.title || item.modelLabel)}</div>
    <dl class="detail-grid">
      <dt>官方型号</dt><dd>${escapeHTML(item.partNumber || '—')}</dd>
      <dt>硬件配置</dt><dd>${escapeHTML(specs.join(' · ') || '—')}</dd>
      ${item.releaseYear ? `<dt>发布年份</dt><dd>${escapeHTML(item.releaseYear)}</dd>` : ''}
      <dt>三币种参考</dt><dd>${escapeHTML(formatOneTimeConverted(valCny, 'CNY'))} ｜ ${escapeHTML(formatOneTimeConverted(valHkd, 'HKD'))} ｜ ${escapeHTML(formatOneTimeConverted(valEur, 'EUR'))}</dd>
      <dt>采集时间</dt><dd>${escapeHTML(formatTime(item.observedAt))}</dd>
      <dt>官网购买页</dt><dd>${srcLink}</dd>
    </dl>
  `;
  dialog.showModal();
}

function renderAppleRefurbishedView(prod) {
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const grid = document.getElementById('minimumGrid');
  const table = document.getElementById('priceTable');
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const jumpsHost = document.getElementById('tierJumpPills');
  const excludedPanel = document.getElementById('excludedPanel');

  const allMiniSorted = sortRefurbishedItemsAscending(prod?.macMini?.items || [], state.fx, state.displayCurrency);
  const allIphoneSorted = sortRefurbishedItemsAscending(prod?.iphoneJp?.items || [], state.fx, state.displayCurrency);

  grid.classList.remove('cols-5');
  grid.classList.add('cols-2');
  const miniBest = allMiniSorted[0] || null;
  const ipBest = allIphoneSorted[0] || null;
  const cardHtml = (label, badgeText, entry, emptyText, tone, cardKey) => {
    if (!entry) {
      return `<div class="minimum-card ${tone}"><div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">${escapeHTML(badgeText)}</span></div><div class="empty-minimum">${escapeHTML(emptyText)}</div></div>`;
    }
    const { item, converted } = entry;
    const specLine = refurbSpecsList(item).slice(0, 4).join(' · ');
    return `<button type="button" class="minimum-card ${tone}" data-refurb-best="${escapeHTML(cardKey)}">
      <div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">${escapeHTML(badgeText)}</span></div>
      <div class="minimum-country">${escapeHTML(item.flag || '')} ${escapeHTML(item.countryName)} · ${escapeHTML(item.modelLabel)}</div>
      <div class="minimum-local">${escapeHTML(formatMoney(item.amount, item.currency))}</div>
      <div class="minimum-eur">${escapeHTML(formatOneTimeConverted(converted))}</div>
      ${specLine ? `<div class="refurb-specs-card">${escapeHTML(specLine)}</div>` : ''}
    </button>`;
  };
  grid.innerHTML =
    cardHtml('官翻 Mac mini 最低', '6 地比价', miniBest, '6 地当前均暂无库存', '', 'mini') +
    cardHtml('日区官翻 iPhone 最低', '仅日本直售', ipBest, '日本当前暂无库存', 'purple', 'iphone');
  grid.querySelectorAll('[data-refurb-best]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.refurbBest === 'mini' ? miniBest?.item : ipBest?.item;
      if (target) openRefurbDetailDialog(target);
    });
  });
  document.getElementById('minimumSubtle').textContent = `按${curMeta.label}升序 · 点击卡片查看完整配置与官网链接`;

  const miniRegions = prod?.macMini?.regions || [];

  const isIphoneFilterMode = state.tierFilter === 'iphone_jp';
  const primaryLabel = document.getElementById('refurbPrimaryLabel');
  const secondaryLabel = document.getElementById('refurbSecondaryLabel');
  const chipSel = document.getElementById('refurbChipSelect');
  const memSel = document.getElementById('refurbMemorySelect');
  if (chipSel && memSel) {
    const opts = getAppleRefurbishedSpecOptions(prod);
    if (isIphoneFilterMode) {
      if (state.refurbIphoneModel && !opts.iphoneModels.includes(state.refurbIphoneModel)) state.refurbIphoneModel = '';
      if (state.refurbIphoneStorage && !opts.iphoneStorages.includes(state.refurbIphoneStorage)) state.refurbIphoneStorage = '';
      if (primaryLabel) primaryLabel.textContent = '机型';
      if (secondaryLabel) secondaryLabel.textContent = '容量';
      chipSel.innerHTML =
        `<option value="">全部机型</option>` +
        opts.iphoneModels.map((m) => `<option value="${escapeHTML(m)}">${escapeHTML(m)}</option>`).join('');
      chipSel.value = state.refurbIphoneModel;
      memSel.innerHTML =
        `<option value="">全部容量</option>` +
        opts.iphoneStorages.map((s) => `<option value="${escapeHTML(s)}">${escapeHTML(s)}</option>`).join('');
      memSel.value = state.refurbIphoneStorage;
    } else {
      if (state.refurbChip && !opts.chips.includes(state.refurbChip)) state.refurbChip = '';
      if (state.refurbMemory && !opts.memories.includes(state.refurbMemory)) state.refurbMemory = '';
      if (primaryLabel) primaryLabel.textContent = '芯片';
      if (secondaryLabel) secondaryLabel.textContent = '内存';
      chipSel.innerHTML =
        `<option value="">全部芯片</option>` +
        opts.chips.map((c) => `<option value="${escapeHTML(c)}">${escapeHTML(c)}</option>`).join('');
      chipSel.value = state.refurbChip;
      memSel.innerHTML =
        `<option value="">全部内存</option>` +
        opts.memories.map((m) => `<option value="${escapeHTML(m)}">${escapeHTML(m)}</option>`).join('');
      memSel.value = state.refurbMemory;
    }
  }

  const useSpecFilter = state.tierFilter === 'mac_mini' || state.tierFilter === 'iphone_jp';
  const filtered = filterAppleRefurbished(
    prod,
    state.tierFilter,
    '',
    state.fx,
    state.displayCurrency,
    !useSpecFilter
      ? {}
      : isIphoneFilterMode
      ? { iphoneModel: state.refurbIphoneModel, iphoneStorage: state.refurbIphoneStorage }
      : { chip: state.refurbChip, memory: state.refurbMemory },
  );
  const itemMap = new Map();
  const renderRows = (list) =>
    list
      .map(({ item, converted }, idx) => {
        itemMap.set(item.id, item);
        const safeUrl = safeSourceUrl(item.productUrl || item.sourceUrl);
        const specs = refurbSpecsList(item);
        const catBadge = item.category === 'mac_mini'
          ? '<span class="refurb-cat-badge mini">Mac mini</span>'
          : '<span class="refurb-cat-badge iphone">iPhone</span>';
        const buyHtml = safeUrl
          ? `<a class="refurb-buy-link" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
          : '—';
        const mobileBuyHtml = safeUrl
          ? `<a class="refurb-mobile-buy" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
          : '';
        const localText = formatMoney(item.amount, item.currency);
        return `<tr>
          <td class="rank-cell">${idx + 1}</td>
          <td class="refurb-cat-cell">${catBadge}</td>
          <td class="refurb-region-cell"><span class="country-flag">${escapeHTML(item.flag || '')}</span>${escapeHTML(item.countryName)} <span class="country-code">${escapeHTML(item.countryCode)}</span></td>
          <td class="refurb-model-cell">
            <button type="button" class="refurb-model-btn" data-refurb-id="${escapeHTML(item.id)}">
              <div class="refurb-model-title"><span class="refurb-mobile-region">${escapeHTML(item.flag || '')}${escapeHTML(item.countryCode)} · </span>${escapeHTML(item.modelLabel)}${item.partNumber ? ` <span class="refurb-part">${escapeHTML(item.partNumber)}</span>` : ''}</div>
              <div class="refurb-specs">${specs.map((sp) => `<span class="refurb-spec-chip">${escapeHTML(sp)}</span>`).join('')}</div>
            </button>
          </td>
          <td class="refurb-num-cell refurb-local-cell">${escapeHTML(localText)}</td>
          <td class="refurb-num-cell sorted">
            <div class="refurb-conv-price">${escapeHTML(formatOneTimeConverted(converted))}</div>
            <div class="refurb-mobile-local">${escapeHTML(localText)}</div>
            ${mobileBuyHtml}
          </td>
          <td class="refurb-link-cell">${buyHtml}</td>
        </tr>`;
      })
      .join('');

  table.className = 'refurb-table';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      <th scope="col" class="refurb-cat-head">品类</th>
      <th scope="col" class="refurb-region-head">地区</th>
      <th scope="col" class="refurb-model-head">机型与配置</th>
      <th scope="col" class="refurb-num-head refurb-local-head">本地官网价</th>
      <th scope="col" class="refurb-num-head refurb-conv-head">折合${escapeHTML(curMeta.label)} ↑</th>
      <th scope="col" class="refurb-num-head refurb-link-head">官网直达</th>
    </tr>
  `;
  if (jumpsHost) jumpsHost.innerHTML = '';

  const chunks = [];
  if (filtered.includeMini) {
    if (state.tierFilter === 'all') {
      chunks.push(`<tr class="refurb-section-row"><td colspan="7">💻 官翻 Mac mini（日 / 韩 / 新 / 台 / 港 / 美 升序 · 共 ${filtered.macMini.length} 款）</td></tr>`);
    }
    if (filtered.macMini.length) {
      chunks.push(renderRows(filtered.macMini));
    } else {
      const regionName = miniRegions.find((r) => r.code === state.tierFilter)?.name;
      const msg = filtered.hasSpecFilter
        ? '没有符合所选芯片 / 内存条件的官翻 Mac mini。'
        : regionName
        ? `${regionName}当前暂无官翻 Mac mini 库存（0 款），每日 05:05 自动复查补货。`
        : '6 地当前均暂无官翻 Mac mini 库存。';
      chunks.push(`<tr class="empty-table"><td colspan="7">${escapeHTML(msg)}</td></tr>`);
    }
  }
  if (filtered.includeIphone) {
    if (state.tierFilter === 'all') {
      chunks.push(`<tr class="refurb-section-row"><td colspan="7">📱 日区官翻 iPhone（升序 · 共 ${filtered.iphoneJp.length} 款）</td></tr>`);
    }
    if (filtered.iphoneJp.length) {
      chunks.push(renderRows(filtered.iphoneJp));
    } else {
      const msg = filtered.hasSpecFilter
        ? '没有符合所选机型 / 容量条件的日区官翻 iPhone。'
        : '日本官网当前暂无官翻 iPhone 库存（0 款），每日 05:05 自动复查补货。';
      chunks.push(`<tr class="empty-table"><td colspan="7">${escapeHTML(msg)}</td></tr>`);
    }
  }
  tbody.innerHTML = chunks.join('');

  tbody.querySelectorAll('.refurb-model-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const it = itemMap.get(btn.dataset.refurbId);
      if (it) openRefurbDetailDialog(it);
    });
  });

  const shownCount = filtered.macMini.length + filtered.iphoneJp.length;
  const specParts = [];
  if (useSpecFilter && isIphoneFilterMode) {
    if (state.refurbIphoneModel) specParts.push(`机型 ${state.refurbIphoneModel}`);
    if (state.refurbIphoneStorage) specParts.push(`容量 ${state.refurbIphoneStorage}`);
  } else if (useSpecFilter) {
    if (state.refurbChip) specParts.push(`芯片 ${state.refurbChip}`);
    if (state.refurbMemory) specParts.push(`内存 ${state.refurbMemory}`);
  }
  const specHint = specParts.length ? ` · 已筛选：${specParts.join(' / ')}` : '';
  document.getElementById('tableStats').textContent =
    `当前显示 ${shownCount} 款官翻机型（${filtered.includeMini ? `Mac mini ${filtered.macMini.length} 款` : ''}${filtered.includeMini && filtered.includeIphone ? ' + ' : ''}${filtered.includeIphone ? `日区 iPhone ${filtered.iphoneJp.length} 款` : ''}${specHint} · 全部按${curMeta.label}升序）`;

  if (excludedPanel) {
    excludedPanel.hidden = true;
  }

  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(syncScrollAssist);
  }
}

function surfaceSpecsList(item) {
  const specs = [];
  if (item.chip) specs.push(item.chip);
  if (item.display) specs.push(item.display);
  if (item.memory) specs.push(item.memory);
  if (item.storage) specs.push(item.storage);
  if (item.network) specs.push(item.network);
  if (item.color) specs.push(item.color);
  return specs;
}

function openSurfaceDetailDialog(item) {
  if (!item) return;
  const dialog = document.getElementById('priceDetails');
  document.getElementById('detailTitle').textContent =
    `${item.flag || '🇺🇸'} 美国（US）· ${item.modelLabel}${item.partNumber ? ` · ${item.partNumber}` : ''}`;

  const valActive = convertedAmountFromPrice(item.amount, item.currency, state.fx, state.displayCurrency);
  const valCny = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'CNY');
  const valHkd = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'HKD');
  const valEur = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'EUR');
  const safeUrl = safeSourceUrl(item.productUrl || item.pdpUrl);
  const specs = surfaceSpecsList(item);
  const srcLink = safeUrl
    ? `<a href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">${escapeHTML(safeUrl)} ↗</a>`
    : '—';

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${escapeHTML(formatMoney(item.amount, item.currency))}</div>
    <div class="detail-eur">${escapeHTML(formatOneTimeConverted(valActive))}（${escapeHTML(item.stockText)} · ${escapeHTML(item.channelLabel)} · 不含州消费税${item.msrp ? ` · 原价 ${escapeHTML(formatMoney(item.msrp, item.currency))}` : ''}）</div>
    <div class="detail-reason">${escapeHTML(item.title || item.modelLabel)}</div>
    <dl class="detail-grid">
      <dt>产品线</dt><dd>${escapeHTML(item.series || 'Surface')} · ${escapeHTML(item.channelLabel)}</dd>
      <dt>微软 MPN</dt><dd>${escapeHTML(item.partNumber || item.skuId || '—')}</dd>
      <dt>硬件配置</dt><dd>${escapeHTML(specs.join(' · ') || '—')}</dd>
      ${item.msrp ? `<dt>官翻原价</dt><dd>${escapeHTML(formatMoney(item.msrp, item.currency))}${item.savingsText ? `（${escapeHTML(item.savingsText)}）` : ''}</dd>` : ''}
      <dt>三币种参考</dt><dd>${escapeHTML(formatOneTimeConverted(valCny, 'CNY'))} ｜ ${escapeHTML(formatOneTimeConverted(valHkd, 'HKD'))} ｜ ${escapeHTML(formatOneTimeConverted(valEur, 'EUR'))}</dd>
      <dt>采集时间</dt><dd>${escapeHTML(formatTime(item.observedAt))}</dd>
      <dt>官网配置页</dt><dd>${srcLink}</dd>
    </dl>
  `;
  dialog.showModal();
}

function renderSurfaceRefurbishedView(prod) {
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const grid = document.getElementById('minimumGrid');
  const table = document.getElementById('priceTable');
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const jumpsHost = document.getElementById('tierJumpPills');
  const excludedPanel = document.getElementById('excludedPanel');

  const allItems = prod?.items || [];
  const consumerSorted = sortRefurbishedItemsAscending(
    allItems.filter((it) => it.channel === 'consumer' && it.inStock),
    state.fx,
    state.displayCurrency,
  );
  const businessSorted = sortRefurbishedItemsAscending(
    allItems.filter((it) => it.channel === 'business' && it.inStock),
    state.fx,
    state.displayCurrency,
  );
  const consumerBest = consumerSorted[0] || sortRefurbishedItemsAscending(allItems.filter((it) => it.channel === 'consumer'), state.fx, state.displayCurrency)[0] || null;
  const businessBest = businessSorted[0] || sortRefurbishedItemsAscending(allItems.filter((it) => it.channel === 'business'), state.fx, state.displayCurrency)[0] || null;

  grid.classList.remove('cols-5');
  grid.classList.add('cols-2');
  const cardHtml = (label, badgeText, entry, emptyText, tone, cardKey) => {
    if (!entry) {
      return `<div class="minimum-card ${tone}"><div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">${escapeHTML(badgeText)}</span></div><div class="empty-minimum">${escapeHTML(emptyText)}</div></div>`;
    }
    const { item, converted } = entry;
    const specLine = surfaceSpecsList(item).slice(0, 4).join(' · ');
    return `<button type="button" class="minimum-card ${tone}" data-surface-best="${escapeHTML(cardKey)}">
      <div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">${escapeHTML(item.inStock ? '有货 · 美区' : '暂缺货 · 美区')}</span></div>
      <div class="minimum-country">🇺🇸 ${escapeHTML(item.modelLabel)}</div>
      <div class="minimum-local">${escapeHTML(formatMoney(item.amount, item.currency))}</div>
      <div class="minimum-eur">${escapeHTML(formatOneTimeConverted(converted))}</div>
      ${specLine ? `<div class="refurb-specs-card">${escapeHTML(specLine)}</div>` : ''}
    </button>`;
  };
  grid.innerHTML =
    cardHtml('个人版 Surface 官翻最低', '美区直售', consumerBest, '当前暂无个人版库存', '', 'consumer') +
    cardHtml('商用版 Surface 官翻最低', '美区直售', businessBest, '当前暂无商用版库存', 'purple', 'business');
  grid.querySelectorAll('[data-surface-best]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.surfaceBest === 'consumer' ? consumerBest?.item : businessBest?.item;
      if (target) openSurfaceDetailDialog(target);
    });
  });
  const s = prod?.summary || {};
  document.getElementById('minimumSubtle').textContent =
    `共 ${s.productLineCount ?? (prod?.productLines || []).length} 条产品线 / ${allItems.length} 个配置 · 按${curMeta.label}升序`;

  const opts = getSurfaceRefurbishedSpecOptions(prod, state.tierFilter);
  if (state.surfaceModel && !opts.models.includes(state.surfaceModel)) state.surfaceModel = '';
  if (state.surfaceMemory && !opts.memories.includes(state.surfaceMemory)) state.surfaceMemory = '';
  if (state.surfaceStorage && !opts.storages.includes(state.surfaceStorage)) state.surfaceStorage = '';
  const primaryLabel = document.getElementById('refurbPrimaryLabel');
  const secondaryLabel = document.getElementById('refurbSecondaryLabel');
  const tertiaryLabel = document.getElementById('refurbTertiaryLabel');
  const chipSel = document.getElementById('refurbChipSelect');
  const memSel = document.getElementById('refurbMemorySelect');
  const storSel = document.getElementById('refurbStorageSelect');
  if (primaryLabel) primaryLabel.textContent = '型号';
  if (secondaryLabel) secondaryLabel.textContent = '内存';
  if (tertiaryLabel) tertiaryLabel.textContent = '硬盘';
  if (chipSel) {
    chipSel.innerHTML = `<option value="">全部型号</option>` + opts.models.map((m) => `<option value="${escapeHTML(m)}">${escapeHTML(m)}</option>`).join('');
    chipSel.value = state.surfaceModel;
  }
  if (memSel) {
    memSel.innerHTML = `<option value="">全部内存</option>` + opts.memories.map((m) => `<option value="${escapeHTML(m)}">${escapeHTML(m)}</option>`).join('');
    memSel.value = state.surfaceMemory;
  }
  if (storSel) {
    storSel.innerHTML = `<option value="">全部硬盘</option>` + opts.storages.map((st) => `<option value="${escapeHTML(st)}">${escapeHTML(st)}</option>`).join('');
    storSel.value = state.surfaceStorage;
  }

  const filtered = filterSurfaceRefurbished(prod, state.tierFilter, state.fx, state.displayCurrency, {
    model: state.surfaceModel,
    memory: state.surfaceMemory,
    storage: state.surfaceStorage,
  });
  const itemMap = new Map();

  table.className = 'refurb-table';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      <th scope="col" class="refurb-cat-head">版本</th>
      <th scope="col" class="refurb-region-head">库存</th>
      <th scope="col" class="refurb-model-head">型号与配置</th>
      <th scope="col" class="refurb-num-head refurb-local-head">美区官网价</th>
      <th scope="col" class="refurb-num-head refurb-conv-head">折合${escapeHTML(curMeta.label)} ↑</th>
      <th scope="col" class="refurb-num-head refurb-link-head">官网直达</th>
    </tr>
  `;
  if (jumpsHost) jumpsHost.innerHTML = '';

  if (!filtered.items.length) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="7">没有符合当前筛选条件的 Surface 官翻配置。</td></tr>`;
  } else {
    tbody.innerHTML = filtered.items.map(({ item, converted }, idx) => {
      itemMap.set(item.id, item);
      const safeUrl = safeSourceUrl(item.productUrl || item.pdpUrl);
      const specs = surfaceSpecsList(item);
      const chBadge = item.channel === 'business'
        ? '<span class="refurb-cat-badge biz">商用版</span>'
        : '<span class="refurb-cat-badge consumer">个人版</span>';
      const stockBadge = item.inStock
        ? '<span class="refurb-cat-badge in-stock">有货</span>'
        : '<span class="refurb-cat-badge out-of-stock">缺货</span>';
      const stockInline = item.inStock
        ? '<span class="refurb-cat-badge in-stock refurb-stock-inline">有货</span>'
        : '<span class="refurb-cat-badge out-of-stock refurb-stock-inline">缺货</span>';
      const buyHtml = safeUrl
        ? `<a class="refurb-buy-link" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
        : '—';
      const mobileBuyHtml = safeUrl
        ? `<a class="refurb-mobile-buy" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
        : '';
      const localText = formatMoney(item.amount, item.currency);
      const msrpHtml = item.msrp ? `<div class="refurb-msrp">${escapeHTML(formatMoney(item.msrp, item.currency))}</div>` : '';
      return `<tr class="${item.inStock ? '' : 'refurb-oos-row'}">
        <td class="rank-cell">${idx + 1}</td>
        <td class="refurb-cat-cell">${chBadge}</td>
        <td class="refurb-region-cell">${stockBadge}</td>
        <td class="refurb-model-cell">
          <button type="button" class="refurb-model-btn" data-surface-id="${escapeHTML(item.id)}">
            <div class="refurb-model-title"><span class="refurb-mobile-region">${escapeHTML(item.channelLabel)} · </span>${escapeHTML(item.modelLabel)}${stockInline}${item.partNumber ? ` <span class="refurb-part">${escapeHTML(item.partNumber)}</span>` : ''}</div>
            <div class="refurb-specs">${specs.map((sp) => `<span class="refurb-spec-chip">${escapeHTML(sp)}</span>`).join('')}</div>
          </button>
        </td>
        <td class="refurb-num-cell refurb-local-cell">${escapeHTML(localText)}${msrpHtml}</td>
        <td class="refurb-num-cell sorted">
          <div class="refurb-conv-price">${escapeHTML(formatOneTimeConverted(converted))}</div>
          <div class="refurb-mobile-local">${escapeHTML(localText)}</div>
          ${mobileBuyHtml}
        </td>
        <td class="refurb-link-cell">${buyHtml}</td>
      </tr>`;
    }).join('');
  }

  tbody.querySelectorAll('.refurb-model-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const it = itemMap.get(btn.dataset.surfaceId);
      if (it) openSurfaceDetailDialog(it);
    });
  });

  const inStockShown = filtered.items.filter((x) => x.item.inStock).length;
  const specParts = [];
  if (state.surfaceModel) specParts.push(`型号 ${state.surfaceModel}`);
  if (state.surfaceMemory) specParts.push(`内存 ${state.surfaceMemory}`);
  if (state.surfaceStorage) specParts.push(`硬盘 ${state.surfaceStorage}`);
  const specHint = specParts.length ? ` · 已筛选：${specParts.join(' / ')}` : '';
  document.getElementById('tableStats').textContent =
    `当前显示 ${filtered.items.length} 个配置（有货 ${inStockShown} 个 / 缺货 ${filtered.items.length - inStockShown} 个${specHint} · 按${curMeta.label}升序）`;

  if (excludedPanel) excludedPanel.hidden = true;
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(syncScrollAssist);
}

function pixelSpecsList(item) {
  const specs = [];
  if (item.storage) specs.push(item.storage);
  if (item.color) specs.push(item.color);
  if (item.carrier) specs.push(item.carrier);
  if (item.connectivity) specs.push(item.connectivity);
  return specs;
}

function openPixelDetailDialog(item) {
  if (!item) return;
  const dialog = document.getElementById('priceDetails');
  document.getElementById('detailTitle').textContent =
    `${item.flag || ''} ${item.countryName}（${item.countryCode}）· ${item.modelLabel}`;

  const valActive = convertedAmountFromPrice(item.amount, item.currency, state.fx, state.displayCurrency);
  const valCny = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'CNY');
  const valHkd = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'HKD');
  const valEur = convertedAmountFromPrice(item.amount, item.currency, state.fx, 'EUR');
  const safeUrl = safeSourceUrl(item.productUrl || item.sourceUrl);
  const specs = pixelSpecsList(item);
  const srcLink = safeUrl
    ? `<a href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">${escapeHTML(safeUrl)} ↗</a>`
    : '—';

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${escapeHTML(formatMoney(item.amount, item.currency))}</div>
    <div class="detail-eur">${escapeHTML(formatOneTimeConverted(valActive))}（${escapeHTML(item.stockText)} · Google 官方认证翻新 · ${escapeHTML(item.taxNote || '')}）</div>
    <div class="detail-reason">${escapeHTML(item.title || item.modelLabel)}</div>
    <dl class="detail-grid">
      <dt>官方 SKU</dt><dd>${escapeHTML(item.skuCode || '—')}</dd>
      <dt>规格明细</dt><dd>${escapeHTML(specs.join(' · ') || '—')}</dd>
      <dt>三币种参考</dt><dd>${escapeHTML(formatOneTimeConverted(valCny, 'CNY'))} ｜ ${escapeHTML(formatOneTimeConverted(valHkd, 'HKD'))} ｜ ${escapeHTML(formatOneTimeConverted(valEur, 'EUR'))}</dd>
      <dt>采集时间</dt><dd>${escapeHTML(formatTime(item.observedAt))}</dd>
      <dt>Google 商店</dt><dd>${srcLink}</dd>
    </dl>
  `;
  dialog.showModal();
}

function renderPixelRefurbishedView(prod) {
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const grid = document.getElementById('minimumGrid');
  const table = document.getElementById('priceTable');
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const jumpsHost = document.getElementById('tierJumpPills');
  const excludedPanel = document.getElementById('excludedPanel');

  const allItems = prod?.items || [];
  const usItems = allItems.filter((it) => it.countryCode === 'US');
  const jpItems = allItems.filter((it) => it.countryCode === 'JP');
  const usBest = sortRefurbishedItemsAscending(usItems.filter((it) => it.inStock), state.fx, state.displayCurrency)[0]
    || sortRefurbishedItemsAscending(usItems, state.fx, state.displayCurrency)[0]
    || null;
  const jpBest = sortRefurbishedItemsAscending(jpItems.filter((it) => it.inStock), state.fx, state.displayCurrency)[0]
    || sortRefurbishedItemsAscending(jpItems, state.fx, state.displayCurrency)[0]
    || null;

  grid.classList.remove('cols-5');
  grid.classList.add('cols-2');
  const cardHtml = (label, entry, emptyText, tone, cardKey) => {
    if (!entry) {
      return `<div class="minimum-card ${tone}"><div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">Google 商店</span></div><div class="empty-minimum">${escapeHTML(emptyText)}</div></div>`;
    }
    const { item, converted } = entry;
    const specLine = pixelSpecsList(item).join(' · ');
    return `<button type="button" class="minimum-card ${tone}" data-pixel-best="${escapeHTML(cardKey)}">
      <div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">${escapeHTML(item.inStock ? '有货' : '暂缺货')}</span></div>
      <div class="minimum-country">${escapeHTML(item.flag || '')} ${escapeHTML(item.countryName)} · ${escapeHTML(item.modelLabel)}</div>
      <div class="minimum-local">${escapeHTML(formatMoney(item.amount, item.currency))}</div>
      <div class="minimum-eur">${escapeHTML(formatOneTimeConverted(converted))}</div>
      ${specLine ? `<div class="refurb-specs-card">${escapeHTML(specLine)}</div>` : ''}
    </button>`;
  };
  grid.innerHTML =
    cardHtml('🇺🇸 美区官翻 Pixel 最低', usBest, '美区当前暂无库存', '', 'US') +
    cardHtml('🇯🇵 日区官翻 Pixel 最低', jpBest, '日区当前暂无库存', 'purple', 'JP');
  grid.querySelectorAll('[data-pixel-best]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.dataset.pixelBest === 'US' ? usBest?.item : jpBest?.item;
      if (target) openPixelDetailDialog(target);
    });
  });
  document.getElementById('minimumSubtle').textContent = `按${curMeta.label}升序 · 点击卡片查看完整 SKU 与购买链接`;

  const opts = getPixelRefurbishedSpecOptions(prod, state.tierFilter);
  if (state.pixelModel && !opts.models.includes(state.pixelModel)) state.pixelModel = '';
  if (state.pixelStorage && !opts.storages.includes(state.pixelStorage)) state.pixelStorage = '';
  const primaryLabel = document.getElementById('refurbPrimaryLabel');
  const secondaryLabel = document.getElementById('refurbSecondaryLabel');
  const chipSel = document.getElementById('refurbChipSelect');
  const memSel = document.getElementById('refurbMemorySelect');
  if (primaryLabel) primaryLabel.textContent = '机型';
  if (secondaryLabel) secondaryLabel.textContent = '容量';
  if (chipSel) {
    chipSel.innerHTML = `<option value="">全部机型</option>` + opts.models.map((m) => `<option value="${escapeHTML(m)}">${escapeHTML(m)}</option>`).join('');
    chipSel.value = state.pixelModel;
  }
  if (memSel) {
    memSel.innerHTML = `<option value="">全部容量</option>` + opts.storages.map((st) => `<option value="${escapeHTML(st)}">${escapeHTML(st)}</option>`).join('');
    memSel.value = state.pixelStorage;
  }

  const filtered = filterPixelRefurbished(prod, state.tierFilter, state.fx, state.displayCurrency, {
    model: state.pixelModel,
    storage: state.pixelStorage,
  });
  const itemMap = new Map();

  table.className = 'refurb-table';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      <th scope="col" class="refurb-cat-head">库存</th>
      <th scope="col" class="refurb-region-head">地区</th>
      <th scope="col" class="refurb-model-head">机型与规格</th>
      <th scope="col" class="refurb-num-head refurb-local-head">本地官网价</th>
      <th scope="col" class="refurb-num-head refurb-conv-head">折合${escapeHTML(curMeta.label)} ↑</th>
      <th scope="col" class="refurb-num-head refurb-link-head">官网直达</th>
    </tr>
  `;
  if (jumpsHost) jumpsHost.innerHTML = '';

  if (!filtered.items.length) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="7">没有符合当前筛选条件的 Pixel 官翻机型。</td></tr>`;
  } else {
    tbody.innerHTML = filtered.items.map(({ item, converted }, idx) => {
      itemMap.set(item.id, item);
      const safeUrl = safeSourceUrl(item.productUrl || item.sourceUrl);
      const specs = pixelSpecsList(item);
      const stockBadge = item.inStock
        ? '<span class="refurb-cat-badge in-stock">有货</span>'
        : '<span class="refurb-cat-badge out-of-stock">缺货</span>';
      const stockInline = item.inStock
        ? '<span class="refurb-cat-badge in-stock refurb-stock-inline">有货</span>'
        : '<span class="refurb-cat-badge out-of-stock refurb-stock-inline">缺货</span>';
      const buyHtml = safeUrl
        ? `<a class="refurb-buy-link" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
        : '—';
      const mobileBuyHtml = safeUrl
        ? `<a class="refurb-mobile-buy" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
        : '';
      const localText = formatMoney(item.amount, item.currency);
      return `<tr class="${item.inStock ? '' : 'refurb-oos-row'}">
        <td class="rank-cell">${idx + 1}</td>
        <td class="refurb-cat-cell">${stockBadge}</td>
        <td class="refurb-region-cell"><span class="country-flag">${escapeHTML(item.flag || '')}</span>${escapeHTML(item.countryName)} <span class="country-code">${escapeHTML(item.countryCode)}</span></td>
        <td class="refurb-model-cell">
          <button type="button" class="refurb-model-btn" data-pixel-id="${escapeHTML(item.id)}">
            <div class="refurb-model-title"><span class="refurb-mobile-region">${escapeHTML(item.flag || '')}${escapeHTML(item.countryCode)} · </span>${escapeHTML(item.modelLabel)}${stockInline}</div>
            <div class="refurb-specs">${specs.map((sp) => `<span class="refurb-spec-chip">${escapeHTML(sp)}</span>`).join('')}</div>
          </button>
        </td>
        <td class="refurb-num-cell refurb-local-cell">${escapeHTML(localText)}</td>
        <td class="refurb-num-cell sorted">
          <div class="refurb-conv-price">${escapeHTML(formatOneTimeConverted(converted))}</div>
          <div class="refurb-mobile-local">${escapeHTML(localText)}</div>
          ${mobileBuyHtml}
        </td>
        <td class="refurb-link-cell">${buyHtml}</td>
      </tr>`;
    }).join('');
  }

  tbody.querySelectorAll('.refurb-model-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const it = itemMap.get(btn.dataset.pixelId);
      if (it) openPixelDetailDialog(it);
    });
  });

  const inStockShown = filtered.items.filter((x) => x.item.inStock).length;
  const specParts = [];
  if (state.pixelModel) specParts.push(`机型 ${state.pixelModel}`);
  if (state.pixelStorage) specParts.push(`容量 ${state.pixelStorage}`);
  const specHint = specParts.length ? ` · 已筛选：${specParts.join(' / ')}` : '';
  document.getElementById('tableStats').textContent =
    `当前显示 ${filtered.items.length} 个 SKU（有货 ${inStockShown} 个 / 缺货 ${filtered.items.length - inStockShown} 个${specHint} · 按${curMeta.label}升序）`;

  if (excludedPanel) excludedPanel.hidden = true;
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(syncScrollAssist);
}

function zzSpecsList(item) {
  const specs = [];
  if (item.chip) specs.push(item.chip);
  if (item.memory) specs.push(item.memory);
  if (item.storage) specs.push(item.storage);
  if (item.screen) specs.push(item.screen);
  if (item.battery) specs.push(`电池 ${item.battery}`);
  if (item.channel) specs.push(item.channel);
  if (item.color) specs.push(item.color);
  return specs;
}

function openZhuanzhuanDetailDialog(item) {
  if (!item) return;
  const dialog = document.getElementById('priceDetails');
  document.getElementById('detailTitle').textContent =
    `转转在售 · ${item.categoryLabel} · ${item.modelLabel}${item.condition ? ` (${item.condition})` : ''}`;

  const effectiveAmt = zhuanzhuanEffectiveAmount(item) ?? item.amount;
  const hasPromo =
    Number.isFinite(Number(item.promoPrice)) &&
    Number(item.promoPrice) > 0 &&
    Number(item.promoPrice) < Number(item.amount);
  const valActive = convertedAmountFromPrice(effectiveAmt, item.currency, state.fx, state.displayCurrency);
  const valCny = convertedAmountFromPrice(effectiveAmt, item.currency, state.fx, 'CNY');
  const valHkd = convertedAmountFromPrice(effectiveAmt, item.currency, state.fx, 'HKD');
  const valEur = convertedAmountFromPrice(effectiveAmt, item.currency, state.fx, 'EUR');
  const safeUrl = safeSourceUrl(item.productUrl);
  const srcLink = safeUrl
    ? `<a href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">${escapeHTML(safeUrl)} ↗</a>`
    : '—';

  const specEntries = Object.entries(item.specs || {});
  const specsHtml = specEntries.length
    ? `<div class="evidence-section"><h3>product_detail 硬件规格参数</h3><ul class="candidate-list">${specEntries
        .map(([k, v]) => `<li><strong>${escapeHTML(k)}</strong>：${escapeHTML(v)}</li>`)
        .join('')}</ul></div>`
    : '';

  const inspections = item.inspections || [];
  const inspHtml = inspections.length
    ? `<div class="evidence-section"><h3>官方验质检报告（通过 ${item.inspectionSummary?.passedCount ?? 0} 项 · 瑕疵 ${item.inspectionSummary?.defectCount ?? 0} 项）</h3><ul class="candidate-list">${inspections
        .map(
          (ins) =>
            `<li><strong>${escapeHTML(ins.name)}</strong>：通过 ${ins.passedCount} 项，瑕疵 ${ins.defectCount} 项${
              ins.defects?.length ? `<br>明细：${escapeHTML(ins.defects.join('；'))}` : ''
            }</li>`,
        )
        .join('')}</ul></div>`
    : '';

  const origSup = hasPromo
    ? `<sup class="zz-orig-inline">原价 <s>${escapeHTML(formatMoney(item.amount, item.currency))}</s></sup>`
    : '';
  const promoNote = item.promotion ? ` · 优惠：${escapeHTML(item.promotion)}` : '';

  document.getElementById('detailBody').innerHTML = `
    <div class="detail-price">${escapeHTML(formatMoney(effectiveAmt, item.currency))}${origSup}</div>
    <div class="detail-eur">${hasPromo ? '券后到手约 ' : ''}${escapeHTML(formatOneTimeConverted(valActive))}（成色 ${escapeHTML(item.condition || '—')}${promoNote}）</div>
    <div class="detail-reason">${escapeHTML(item.title || item.modelLabel)}</div>
    <dl class="detail-grid">
      <dt>商品 ID</dt><dd>${escapeHTML(item.infoId || '—')}</dd>
      <dt>核心配置</dt><dd>${escapeHTML(zzSpecsList(item).join(' · ') || '—')}</dd>
      ${item.benefits?.length ? `<dt>平台权益</dt><dd>${escapeHTML(item.benefits.join(' · '))}</dd>` : ''}
      <dt>三币种参考</dt><dd>${escapeHTML(formatOneTimeConverted(valCny, 'CNY'))} ｜ ${escapeHTML(formatOneTimeConverted(valHkd, 'HKD'))} ｜ ${escapeHTML(formatOneTimeConverted(valEur, 'EUR'))}</dd>
      <dt>采集时间</dt><dd>${escapeHTML(formatTime(item.observedAt))}</dd>
      <dt>转转直达</dt><dd>${srcLink}</dd>
    </dl>
    ${inspHtml}
    ${specsHtml}
    ${item.disclaimer ? `<p class="table-footnote">${escapeHTML(item.disclaimer)}</p>` : ''}
  `;
  dialog.showModal();
}

function renderZhuanzhuanView(prod) {
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const grid = document.getElementById('minimumGrid');
  const table = document.getElementById('priceTable');
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const jumpsHost = document.getElementById('tierJumpPills');
  const excludedPanel = document.getElementById('excludedPanel');

  const allItems = prod?.items || [];
  const miniBest = sortZhuanzhuanItemsAscending(allItems.filter((it) => it.category === 'mac_mini'), state.fx, state.displayCurrency)[0] || null;
  const pixelBest = sortZhuanzhuanItemsAscending(allItems.filter((it) => it.category === 'pixel'), state.fx, state.displayCurrency)[0] || null;
  const surfaceBest = sortZhuanzhuanItemsAscending(allItems.filter((it) => it.category === 'surface'), state.fx, state.displayCurrency)[0] || null;

  grid.classList.remove('cols-5', 'cols-2');
  grid.classList.add('cols-3');
  const cardHtml = (label, entry, emptyText, tone, cardKey) => {
    if (!entry) {
      return `<div class="minimum-card ${tone}"><div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">转转 MCP</span></div><div class="empty-minimum">${escapeHTML(emptyText)}</div></div>`;
    }
    const { item, effectiveAmount, hasPromo, converted } = entry;
    const specLine = zzSpecsList(item).slice(0, 3).join(' · ');
    const origCorner = hasPromo
      ? `<sup class="zz-orig-inline">原价 <s>¥${Number(item.amount).toLocaleString('en-US')}</s></sup>`
      : '';
    return `<button type="button" class="minimum-card ${tone}" data-zz-best="${escapeHTML(cardKey)}">
      <div class="card-heading"><span>${escapeHTML(label)}</span><span class="source-label">成色 ${escapeHTML(item.condition || '—')}</span></div>
      <div class="minimum-country">${escapeHTML(item.modelLabel)}</div>
      <div class="minimum-local">${escapeHTML(formatMoney(effectiveAmount, item.currency))}${origCorner}</div>
      <div class="minimum-eur">${hasPromo ? '券后 ' : ''}${escapeHTML(formatOneTimeConverted(converted))}${item.promotion ? ` · ${escapeHTML(item.promotion)}` : ''}</div>
      ${specLine ? `<div class="refurb-specs-card">${escapeHTML(specLine)}</div>` : ''}
    </button>`;
  };
  grid.innerHTML =
    cardHtml('💻 转转 Mac mini 最低', miniBest, '当前暂无在售 Mac mini', '', 'mac_mini') +
    cardHtml('📱 转转 Pixel 最低', pixelBest, '当前暂无在售 Pixel', 'teal', 'pixel') +
    cardHtml('🖥️ 转转 Surface 最低', surfaceBest, '当前暂无在售 Surface', 'purple', 'surface');
  grid.querySelectorAll('[data-zz-best]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target =
        btn.dataset.zzBest === 'mac_mini'
          ? miniBest?.item
          : btn.dataset.zzBest === 'pixel'
          ? pixelBest?.item
          : surfaceBest?.item;
      if (target) openZhuanzhuanDetailDialog(target);
    });
  });
  const s = prod?.summary || {};
  document.getElementById('minimumSubtle').textContent =
    `Mac mini ${s.macMiniCount ?? 0} / Pixel ${s.pixelCount ?? 0} / Surface ${s.surfaceCount ?? 0} · 按券后价升序 · 点击卡片查看质检与链接`;

  if (state.tierFilter !== 'all') {
    const opts = getZhuanzhuanSpecOptions(prod, state.tierFilter);
    if (state.zzPrimary && !opts.primaries.includes(state.zzPrimary)) state.zzPrimary = '';
    if (state.zzSecondary && !opts.secondaries.includes(state.zzSecondary)) state.zzSecondary = '';
    if (state.zzCondition && !opts.conditions.includes(state.zzCondition)) state.zzCondition = '';
    const primaryLabel = document.getElementById('refurbPrimaryLabel');
    const secondaryLabel = document.getElementById('refurbSecondaryLabel');
    const tertiaryLabel = document.getElementById('refurbTertiaryLabel');
    const chipSel = document.getElementById('refurbChipSelect');
    const memSel = document.getElementById('refurbMemorySelect');
    const storSel = document.getElementById('refurbStorageSelect');
    const pName = state.tierFilter === 'mac_mini' ? '芯片' : '机型';
    const sName = state.tierFilter === 'pixel' ? '容量' : '内存';
    if (primaryLabel) primaryLabel.textContent = pName;
    if (secondaryLabel) secondaryLabel.textContent = sName;
    if (tertiaryLabel) tertiaryLabel.textContent = '成色';
    if (chipSel) {
      chipSel.innerHTML = `<option value="">全部${pName}</option>` + opts.primaries.map((v) => `<option value="${escapeHTML(v)}">${escapeHTML(v)}</option>`).join('');
      chipSel.value = state.zzPrimary;
    }
    if (memSel) {
      memSel.innerHTML = `<option value="">全部${sName}</option>` + opts.secondaries.map((v) => `<option value="${escapeHTML(v)}">${escapeHTML(v)}</option>`).join('');
      memSel.value = state.zzSecondary;
    }
    if (storSel) {
      storSel.innerHTML = `<option value="">全部成色</option>` + opts.conditions.map((v) => `<option value="${escapeHTML(v)}">${escapeHTML(v)}</option>`).join('');
      storSel.value = state.zzCondition;
    }
  }

  const filtered = filterZhuanzhuanItems(
    prod,
    state.tierFilter,
    state.fx,
    state.displayCurrency,
    state.tierFilter === 'all'
      ? {}
      : { primary: state.zzPrimary, secondary: state.zzSecondary, condition: state.zzCondition },
  );
  const itemMap = new Map();

  table.className = 'refurb-table';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      <th scope="col" class="refurb-cat-head">品类</th>
      <th scope="col" class="refurb-region-head">成色</th>
      <th scope="col" class="refurb-model-head">在售机型与质检配置</th>
      <th scope="col" class="refurb-num-head refurb-local-head">券后价</th>
      <th scope="col" class="refurb-num-head refurb-conv-head">折合${escapeHTML(curMeta.label)} ↑</th>
      <th scope="col" class="refurb-num-head refurb-link-head">转转直达</th>
    </tr>
  `;
  if (jumpsHost) jumpsHost.innerHTML = '';

  const renderRows = (list) =>
    list
      .map(({ item, effectiveAmount, hasPromo, converted, originalConverted }, idx) => {
        itemMap.set(item.id, item);
        const safeUrl = safeSourceUrl(item.productUrl);
        const specs = zzSpecsList(item);
        const catBadge =
          item.category === 'mac_mini'
            ? '<span class="refurb-cat-badge mini">Mac mini</span>'
            : item.category === 'pixel'
            ? '<span class="refurb-cat-badge zz-pixel">Pixel</span>'
            : '<span class="refurb-cat-badge zz-surface">Surface</span>';
        const condBadge = `<span class="refurb-cat-badge zz-cond">${escapeHTML(item.condition || '—')}</span>`;
        const condInline = item.condition
          ? `<span class="refurb-cat-badge zz-cond refurb-stock-inline">${escapeHTML(item.condition)}</span>`
          : '';
        const promoChip = item.promotion
          ? `<span class="refurb-spec-chip refurb-promo-chip">${escapeHTML(item.promotion)}</span>`
          : '';
        const inspChip =
          item.detailLoaded && item.inspectionSummary
            ? `<span class="refurb-spec-chip">验机 ${item.inspectionSummary.passedCount}通/${item.inspectionSummary.defectCount}瑕</span>`
            : '';
        const buyHtml = safeUrl
          ? `<a class="refurb-buy-link" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
          : '—';
        const mobileBuyHtml = safeUrl
          ? `<a class="refurb-mobile-buy" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer">购买 ↗</a>`
          : '';
        const effectiveText = formatMoney(effectiveAmount, item.currency);
        const origLocalSub = hasPromo
          ? `<div class="zz-orig-sub">原价 <s>¥${Number(item.amount).toLocaleString('en-US')}</s></div>`
          : '';
        const origConvSub =
          hasPromo && originalConverted != null
            ? `<div class="zz-orig-sub">原价 <s>${escapeHTML(formatOneTimeConverted(originalConverted))}</s></div>`
            : '';
        const mobileSub = hasPromo
          ? `${item.promotion ? `${item.promotion} · ` : ''}原价 ¥${Number(item.amount).toLocaleString('en-US')}`
          : effectiveText;
        return `<tr>
          <td class="rank-cell">${idx + 1}</td>
          <td class="refurb-cat-cell">${catBadge}</td>
          <td class="refurb-region-cell">${condBadge}</td>
          <td class="refurb-model-cell">
            <button type="button" class="refurb-model-btn" data-zz-id="${escapeHTML(item.id)}">
              <div class="refurb-model-title"><span class="refurb-mobile-region">${escapeHTML(item.categoryLabel)} · </span>${escapeHTML(item.modelLabel)}${condInline}</div>
              <div class="refurb-specs">${promoChip}${specs.map((sp) => `<span class="refurb-spec-chip">${escapeHTML(sp)}</span>`).join('')}${inspChip}</div>
            </button>
          </td>
          <td class="refurb-num-cell refurb-local-cell"><div class="zz-price-main${hasPromo ? ' discounted' : ''}">${escapeHTML(effectiveText)}</div>${origLocalSub}</td>
          <td class="refurb-num-cell sorted">
            <div class="refurb-conv-price">${escapeHTML(formatOneTimeConverted(converted))}</div>
            ${origConvSub}
            <div class="refurb-mobile-local">${escapeHTML(mobileSub)}</div>
            ${mobileBuyHtml}
          </td>
          <td class="refurb-link-cell">${buyHtml}</td>
        </tr>`;
      })
      .join('');

  if (!filtered.items.length) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="7">没有符合当前筛选条件的转转在售设备。</td></tr>`;
  } else if (state.tierFilter === 'all') {
    const chunks = [];
    for (const [ck, title] of [
      ['mac_mini', '💻 Mac mini'],
      ['pixel', '📱 Pixel 手机'],
      ['surface', '🖥️ 微软 Surface'],
    ]) {
      const sub = filtered.items.filter((x) => x.item.category === ck);
      chunks.push(`<tr class="refurb-section-row"><td colspan="7">${title}（按券后价升序 · 共 ${sub.length} 台在售）</td></tr>`);
      if (sub.length) {
        chunks.push(renderRows(sub));
      } else {
        chunks.push(`<tr class="empty-table"><td colspan="7">当前暂无在售 ${title}。</td></tr>`);
      }
    }
    tbody.innerHTML = chunks.join('');
  } else {
    tbody.innerHTML = renderRows(filtered.items);
  }

  tbody.querySelectorAll('.refurb-model-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const it = itemMap.get(btn.dataset.zzId);
      if (it) openZhuanzhuanDetailDialog(it);
    });
  });

  const specParts = [];
  if (state.tierFilter !== 'all') {
    if (state.zzPrimary) specParts.push(state.zzPrimary);
    if (state.zzSecondary) specParts.push(state.zzSecondary);
    if (state.zzCondition) specParts.push(state.zzCondition);
  }
  const specHint = specParts.length ? ` · 已筛选：${specParts.join(' / ')}` : '';
  document.getElementById('tableStats').textContent =
    `当前显示 ${filtered.items.length} 台转转在售设备（点击任意条目查看 product_detail 质检明细${specHint} · 按券后${curMeta.label}升序）`;

  if (excludedPanel) excludedPanel.hidden = true;
  if (typeof requestAnimationFrame === 'function') requestAnimationFrame(syncScrollAssist);
}

function renderAppleGiftCardsTable(prod) {
  const table = document.getElementById('priceTable');
  const thead = document.getElementById('tableHead');
  const tbody = document.getElementById('tableBody');
  const jumpsHost = document.getElementById('tierJumpPills');
  const excludedPanel = document.getElementById('excludedPanel');

  const rows = filterAppleGiftCards(prod, state.tierFilter, state.search);
  const allCount = (prod?.countries || []).length;

  table.className = 'giftcard-table';
  thead.innerHTML = `
    <tr class="disney-head">
      <th scope="col" class="rank-head">#</th>
      <th scope="col" class="gc-country-head">国家 / 地区</th>
      <th scope="col" class="gc-link-head">苹果官网直购链接（点击跳转）</th>
    </tr>
  `;
  if (jumpsHost) jumpsHost.innerHTML = '';

  if (!rows.length) {
    tbody.innerHTML = `<tr class="empty-table"><td colspan="3">没有匹配当前筛选或搜索条件的国家/地区。</td></tr>`;
  } else {
    tbody.innerHTML = rows.map((row, idx) => {
      const safeUrl = safeSourceUrl(row.buyUrl);
      const rangeText =
        typeof row.minAmount === 'number' && typeof row.maxAmount === 'number' && row.currency
          ? `${row.currency} ${row.minAmount.toLocaleString('en-US')}–${row.maxAmount.toLocaleString('en-US')}`
          : row.currency || '';
      const linkHtml = safeUrl
        ? `<a class="giftcard-link" href="${escapeHTML(safeUrl)}" target="_blank" rel="noopener noreferrer"><span>${escapeHTML(safeUrl)}</span><span class="giftcard-link-cta">前往官网购买 ↗</span></a>`
        : '—';
      return `<tr>
        <td class="rank-cell">${idx + 1}</td>
        <td class="gc-country-cell">
          <div class="gc-country-main">
            <span class="country-flag">${escapeHTML(row.flag || '')}</span>
            <span>${escapeHTML(row.name)}</span>
            <span class="country-code">${escapeHTML(row.code)}</span>
          </div>
          <div class="gc-country-meta">
            ${row.regionLabel ? `<span class="gc-region-pill">${escapeHTML(row.regionLabel)}</span>` : ''}
            ${rangeText ? `<span>${escapeHTML(rangeText)}</span>` : ''}
          </div>
        </td>
        <td class="gc-link-cell">${linkHtml}</td>
      </tr>`;
    }).join('');
  }

  document.getElementById('tableStats').textContent =
    `显示 ${rows.length} / ${allCount} 个国家/地区（全部支持 Apple 官网直售 Email 电子卡并可用于 App Store 应用内购与订阅）`;

  const hwOnly = prod?.hardwareOnlyCountries || [];
  if (excludedPanel) {
    excludedPanel.hidden = hwOnly.length === 0;
    document.getElementById('excludedSummary').textContent =
      `避坑提醒：苹果官网也直售但仅限买硬件、不能充 App Store 内购的地区（${hwOnly.length}）`;
    document.getElementById('excludedList').innerHTML = hwOnly.length
      ? `<div class="excluded-group"><strong>以下地区官网所售为旧版 Apple Store 硬件专卡（明文不可用于 App Store / iTunes 充值），请勿买错：</strong>${escapeHTML(hwOnly.map((r) => `${r.flag || ''} ${r.name} (${r.code})`).join('、'))}</div>`
      : '';
  }

  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(syncScrollAssist);
  }
}

async function saveOverride(payload) {
  const res = await fetch('/api/admin/overrides', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || '保存校准失败');
    return;
  }
  state.overrides = data.overrides;
  renderAll();
  showToast('已保存实测校准价并同步至 GitHub 仓库');
}

async function deleteOverride(payload) {
  const res = await fetch('/api/admin/overrides', {
    method: 'DELETE',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || '清除校准失败');
    return;
  }
  state.overrides = data.overrides;
  renderAll();
  showToast('已清除该条实测校准');
}

function renderAdminBody() {
  const body = document.getElementById('adminBody');
  const entryBtn = document.getElementById('openAdminBtn');
  entryBtn.classList.toggle('authed', state.admin.authenticated);
  entryBtn.textContent = state.admin.authenticated ? '管理员（已登录）' : '管理员';

  if (!state.admin.authenticated) {
    body.innerHTML = `
      <div class="admin-section">
        <p class="hero-description" style="margin-top:0">当前网站对所有访客公开只读。输入云端环境变量 <code>ADMIN_PASSWORD</code> 对应的管理员口令后，可派发 GitHub Actions 抓价任务、查看每日 Apple 巡检记录与录入实测校准价。</p>
        <form id="adminLoginForm" class="button-row" style="margin-top:16px">
          <input id="adminPasswordInput" type="password" required placeholder="输入管理员口令" style="flex:1;min-width:180px;border:1px solid #d8e1ee;border-radius:8px;padding:9px 11px;">
          <button type="submit" class="button button-primary">登录管理员</button>
        </form>
      </div>
    `;
    document.getElementById('adminLoginForm').addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const pw = document.getElementById('adminPasswordInput').value;
      const res = await fetch('/api/admin/login', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ password: pw }),
      });
      const data = await res.json();
      if (!res.ok) {
        showToast(data.error || '登录失败');
        return;
      }
      await refreshAdminSessionAndStatus();
      showToast('管理员登录成功');
    });
    return;
  }

  const secrets = state.admin.status?.proxySecrets || {};
  const secretPills = ['IPROYAL_PROXY_USER', 'IPROYAL_PROXY_PASS', 'IPROYAL_PROXY_ENDPOINT', 'X_SUBSCRIPTION_COOKIES_JSON', 'ZHUANZHUAN_MCP_TOKEN'].map((name) => {
    const info = secrets[name] || {};
    return `<span class="secret-pill ${info.configured ? 'ok' : 'missing'}">${info.configured ? '✓' : '!'} ${escapeHTML(name)}${info.updatedAt ? ` (${escapeHTML(formatDateOnly(info.updatedAt))})` : ''}</span>`;
  }).join('');

  const overridesList = Object.entries(state.overrides?.entries || {});
  const runs = state.admin.jobs || [];

  body.innerHTML = `
    <div class="admin-section">
      <h3>1. GitHub Actions Secrets 状态（代理与 X 会话凭据均不回传浏览器）</h3>
      <div>${secretPills}</div>
      <p class="subtle" style="margin-top:4px">${state.admin.status?.githubConfigured ? `仓库：${escapeHTML(state.admin.status.repo)} · 仅服务端核对是否存在` : '未配置 GITHUB_TOKEN / GITHUB_REPO'}</p>
      <div class="button-row">
        ${state.admin.status?.secretsSettingsUrl ? `<a class="button" href="${escapeHTML(state.admin.status.secretsSettingsUrl)}" target="_blank" rel="noreferrer">在 GitHub Secrets 修改代理配置 ↗</a>` : ''}
        <button type="button" id="refreshAdminStatusBtn" class="button">刷新状态</button>
        <button type="button" id="adminLogoutBtn" class="button button-danger" style="margin-left:auto">退出登录</button>
      </div>
    </div>

    <div class="admin-section">
      <h3>2. 派发云端采集任务（GitHub Actions）</h3>
      <form id="dispatchRefreshForm" class="form-grid">
        <label class="form-field">产品
          <select name="product">
            <option value="all">全部（ChatGPT + Google + Claude + Disney+ + Netflix + HBO Max + X + Apple）</option>
            <option value="chatgpt">仅 ChatGPT（8 档）</option>
            <option value="google_ultra">仅 Google AI Ultra（2 档）</option>
            <option value="claude">仅 Claude（App Store 4 档，零代理）</option>
            <option value="disney_plus">仅 Disney+（官网直连，零代理）</option>
            <option value="netflix">仅 Netflix（官网直连，零代理）</option>
            <option value="hbo_max">仅 HBO Max（官网直连，零代理）</option>
            <option value="x_subscription">仅 The X Subscription（官方目录直连，零代理）</option>
            <option value="apple_services">Apple 三页全刷（iCloud+ / Music 家庭 / Apple One，零代理）</option>
            <option value="icloud_plus">仅 iCloud+（5 档，零代理）</option>
            <option value="apple_music">仅 Apple Music 家庭（独立 + 加购，零代理）</option>
            <option value="apple_one">仅 Apple One（家庭 + 高级，零代理）</option>
            <option value="apple_gift_cards">仅苹果直售礼品卡（23 国链接核验，零代理）</option>
            <option value="apple_refurbished">仅苹果官翻（Mac mini 6 地 + 日区 iPhone，零代理）</option>
            <option value="surface_refurbished">仅 Microsoft Surface 官翻（美区全系，零代理）</option>
            <option value="pixel_refurbished">仅 Google Pixel 官翻（美 / 日，零代理）</option>
            <option value="zhuanzhuan_mcp">仅转转在售（Mac mini / Pixel / Surface，MCP）</option>
          </select>
        </label>
        <label class="form-field">渠道范围
          <select name="scope">
            <option value="apple">仅 App Store（直连，零代理）</option>
            <option value="web">仅官网（走住宅代理）</option>
            <option value="all">全部（官网 + App Store）</option>
          </select>
        </label>
        <label class="form-field">执行模式
          <select name="mode">
            <option value="full">全量刷新</option>
            <option value="retry">仅补抓失败 / 待核实项</option>
          </select>
        </label>
        <label class="form-field">指定地区（可选）
          <input name="countries" placeholder="留空全量，或填如 TR,US,JP">
        </label>
        <div class="button-row" style="grid-column:1 / -1">
          <button type="submit" class="button button-primary">立即触发云端抓价</button>
        </div>
      </form>
    </div>

    <div class="admin-section">
      <h3>3. 最近云端任务（含每日 05:05 Apple / Claude、Disney+、Netflix 与 X 巡检）</h3>
      ${runs.length ? `<ul class="candidate-list">${runs.map((r) => `<li><strong>${escapeHTML(r.name)}</strong> · ${escapeHTML(r.status)} ${r.conclusion ? `(${escapeHTML(r.conclusion)})` : ''} · ${escapeHTML(formatTime(r.updatedAt))} <a href="${escapeHTML(r.htmlUrl)}" target="_blank" rel="noreferrer">日志 ↗</a></li>`).join('')}</ul>` : '<p class="subtle">暂无最近运行记录。</p>'}
    </div>

    <div class="admin-section">
      <h3>4. 已有实测校准（${overridesList.length} 条 · 可在任意价格弹窗中新增）</h3>
      ${overridesList.length ? `<ul class="candidate-list">${overridesList.map(([k, v]) => `<li><strong>${escapeHTML(k)}</strong> → ${escapeHTML(formatMoney(v.amount, v.currency))} (${escapeHTML(v.note || '')}) <button type="button" class="text-btn-del" data-del-ov="${escapeHTML(k)}">删除</button></li>`).join('')}</ul>` : '<p class="subtle">当前无人工实测校准条目。</p>'}
    </div>
  `;

  document.getElementById('refreshAdminStatusBtn').addEventListener('click', () => refreshAdminSessionAndStatus());
  document.getElementById('adminLogoutBtn').addEventListener('click', async () => {
    await fetch('/api/admin/logout', { method: 'POST' });
    state.admin = { authenticated: false, adminConfigured: state.admin.adminConfigured, status: null, jobs: [] };
    renderAdminBody();
    showToast('已退出管理员登录');
  });
  document.getElementById('dispatchRefreshForm').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const fd = new FormData(ev.currentTarget);
    const res = await fetch('/api/admin/refresh', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        product: fd.get('product'),
        scope: fd.get('scope'),
        mode: fd.get('mode'),
        countries: fd.get('countries'),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.error || '派发任务失败');
      return;
    }
    showToast('已派发 GitHub Actions 采集任务；完成后页面部署会自动更新');
    await refreshAdminSessionAndStatus();
  });
  body.querySelectorAll('[data-del-ov]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const [product, country, channel, plan] = btn.dataset.delOv.split(':');
      await deleteOverride({ product, country, channel, plan });
      renderAdminBody();
    });
  });
}

async function refreshAdminSessionAndStatus() {
  try {
    const sess = await fetch('/api/admin/session').then((r) => r.json());
    state.admin.authenticated = Boolean(sess.authenticated);
    state.admin.adminConfigured = Boolean(sess.adminConfigured);
    if (state.admin.authenticated) {
      const [statusRes, jobsRes] = await Promise.all([
        fetch('/api/admin/status').then((r) => r.json()).catch(() => null),
        fetch('/api/admin/jobs').then((r) => r.json()).catch(() => ({ runs: [] })),
      ]);
      state.admin.status = statusRes;
      state.admin.jobs = jobsRes?.runs || [];
    }
  } catch {
    state.admin.authenticated = false;
  }
  renderAdminBody();
}

function renderFxState() {
  const fx = state.fx || state.published?.fx;
  const fxInfo = formatFxUpdatedDisplay(fx);
  const fxTimeEl = document.getElementById('fxUpdatedTime');
  if (fxTimeEl) {
    fxTimeEl.textContent = fxInfo.text;
    if (fxInfo.datetime) {
      fxTimeEl.setAttribute('datetime', fxInfo.datetime);
    } else {
      fxTimeEl.removeAttribute('datetime');
    }
  }
  const fxItemEl = document.getElementById('fxUpdatedItem');
  if (fxItemEl) {
    fxItemEl.title = fxInfo.title;
  }
  const el = document.getElementById('fxState');
  if (!el) return;
  const count = Object.keys(fx?.rates || {}).length;
  const curMeta = displayCurrencyMeta(state.displayCurrency);
  const targetRate = fx?.rates?.[curMeta.code]?.rate;
  const crossNote =
    curMeta.code === 'EUR'
      ? `当前按${curMeta.label}折算`
      : typeof targetRate === 'number' && Number.isFinite(targetRate)
      ? `当前按${curMeta.label}折算（1 EUR = ${targetRate.toFixed(4)} ${curMeta.code}）`
      : `当前按${curMeta.label}折算`;
  el.textContent = count
    ? `已加载 ${count} 个币种官方参考汇率（意大利央行实时同步 · ${crossNote}）`
    : '正在读取意大利央行官方汇率';
}

function renderAll() {
  const prod = activeProductRaw();
  if (!prod) return;
  const isDynamic = isDynamicPlansProduct(state.activeProduct);
  const isCombo = isAppleComboProduct(state.activeProduct);
  const isGiftCards = isGiftCardsProduct(state.activeProduct);
  const isRefurb = isRefurbishedProduct(state.activeProduct);
  const isSurface = isSurfaceRefurbishedProduct(state.activeProduct);
  const isPixel = isPixelRefurbishedProduct(state.activeProduct);
  const isZz = isZhuanzhuanProduct(state.activeProduct);
  const pager = document.getElementById('comboPager');
  if (pager && !isCombo) pager.hidden = true;
  renderHeaderAndStats(prod);
  renderFilterPills();
  if (isZz) {
    renderZhuanzhuanView(prod);
  } else if (isSurface) {
    renderSurfaceRefurbishedView(prod);
  } else if (isPixel) {
    renderPixelRefurbishedView(prod);
  } else if (isRefurb) {
    renderAppleRefurbishedView(prod);
  } else if (isGiftCards) {
    renderAppleGiftCardsTable(prod);
  } else if (isCombo) {
    renderAppleComboView(prod);
  } else if (isDynamic) {
    renderDisneyTable(prod);
  } else {
    const cols = visibleColumns();
    renderMinimumGrid(prod, cols);
    renderTable(prod, cols);
  }
  renderFxState();
}

function ensureFixedPegRates(fxObj) {
  if (!fxObj || !fxObj.rates) return fxObj;
  if (!fxObj.rates.BGN) {
    fxObj.rates.BGN = { rate: 1.95583, date: fxObj.referenceDate || null };
  }
  return fxObj;
}

async function refreshLiveFx() {
  try {
    const res = await fetch('/api/fx');
    if (res.ok) {
      const data = await res.json();
      if (data?.rates?.USD) {
        state.fx = ensureFixedPegRates(data);
        renderAll();
      }
    }
  } catch {
    // Keep published snapshot FX silently on offline fallback
  }
}

async function boot() {
  try {
    state.displayCurrency = normalizeDisplayCurrency(localStorage.getItem(DISPLAY_CURRENCY_STORAGE_KEY));
  } catch {
    state.displayCurrency = DEFAULT_DISPLAY_CURRENCY;
  }
  state.activeProduct = productFromHash();
  if (isDynamicPlansProduct(state.activeProduct)) {
    state.tierFilter = 'by_region';
    state.sort = 'tier-0';
  }

  document.querySelectorAll('.currency-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const nextCur = normalizeDisplayCurrency(btn.dataset.currency);
      if (nextCur === state.displayCurrency) return;
      state.displayCurrency = nextCur;
      try {
        localStorage.setItem(DISPLAY_CURRENCY_STORAGE_KEY, nextCur);
      } catch {
        // Ignore private browsing storage errors
      }
      renderAll();
    });
  });

  window.addEventListener('hashchange', () => {
    const next = productFromHash();
    if (next === state.activeProduct) return;
    state.activeProduct = next;
    if (isDynamicPlansProduct(next)) {
      state.tierFilter = 'by_region';
      state.sort = 'tier-0';
    } else {
      state.tierFilter = 'all';
      state.sort = null;
    }
    const scrollBox = document.getElementById('priceTableScroll');
    if (scrollBox) scrollBox.scrollLeft = 0;
    renderAll();
  });

  document.querySelectorAll('.product-tab').forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = btn.dataset.product;
      if (next === state.activeProduct) return;
      state.activeProduct = next;
      if (isDynamicPlansProduct(next)) {
        state.tierFilter = 'by_region';
        state.sort = 'tier-0';
      } else {
        state.tierFilter = 'all';
        state.sort = null;
      }
      const scrollBox = document.getElementById('priceTableScroll');
      if (scrollBox) scrollBox.scrollLeft = 0;
      const nextHash =
        next === 'zhuanzhuan_mcp'
          ? '#zhuanzhuan'
          : next === 'surface_refurbished'
          ? '#surface-refurbished'
          : next === 'pixel_refurbished'
          ? '#pixel-refurbished'
          : next === 'apple_refurbished'
          ? '#apple-refurbished'
          : next === 'apple_gift_cards'
          ? '#apple-gift-cards'
          : next === 'apple_combo'
          ? '#apple-combo'
          : next === 'icloud_plus'
          ? '#icloud-plus'
          : next === 'apple_music'
          ? '#apple-music'
          : next === 'apple_one'
          ? '#apple-one'
          : next === 'x_subscription'
          ? '#x-subscription'
          : next === 'hbo_max'
          ? '#hbo-max'
          : next === 'netflix'
          ? '#netflix'
          : next === 'disney_plus'
          ? '#disney-plus'
          : next === 'claude'
          ? '#claude'
          : next === 'google_ultra'
          ? '#google-ultra'
          : '#chatgpt';
      if (isAppleComboProduct(next)) {
        state.comboPage = 1;
      }
      history.replaceState(null, '', nextHash);
      renderAll();
    });
  });

  document.getElementById('comboFirstBtn')?.addEventListener('click', () => {
    state.comboPage = 1;
    renderAll();
  });
  document.getElementById('comboPrevBtn')?.addEventListener('click', () => {
    state.comboPage = Math.max(1, state.comboPage - 1);
    renderAll();
  });
  document.getElementById('comboNextBtn')?.addEventListener('click', () => {
    state.comboPage += 1;
    renderAll();
  });
  document.getElementById('comboLastBtn')?.addEventListener('click', () => {
    state.comboPage = 999999;
    renderAll();
  });
  document.getElementById('comboJumpForm')?.addEventListener('submit', (ev) => {
    ev.preventDefault();
    const raw = Number(document.getElementById('comboJumpInput')?.value);
    if (!Number.isFinite(raw) || raw < 1) return;
    state.comboPage = Math.floor((raw - 1) / (state.comboPageSize || 100)) + 1;
    renderAll();
    const scrollBox = document.getElementById('priceTableScroll');
    if (scrollBox) scrollBox.scrollTop = 0;
  });

  document.getElementById('searchInput').addEventListener('input', (ev) => {
    state.search = ev.target.value;
    if (isAppleComboProduct(state.activeProduct)) state.comboPage = 1;
    renderAll();
  });
  document.getElementById('refurbChipSelect')?.addEventListener('change', (ev) => {
    if (isZhuanzhuanProduct(state.activeProduct)) {
      state.zzPrimary = ev.target.value;
    } else if (isSurfaceRefurbishedProduct(state.activeProduct)) {
      state.surfaceModel = ev.target.value;
    } else if (isPixelRefurbishedProduct(state.activeProduct)) {
      state.pixelModel = ev.target.value;
    } else if (state.tierFilter === 'iphone_jp') {
      state.refurbIphoneModel = ev.target.value;
    } else {
      state.refurbChip = ev.target.value;
    }
    renderAll();
  });
  document.getElementById('refurbMemorySelect')?.addEventListener('change', (ev) => {
    if (isZhuanzhuanProduct(state.activeProduct)) {
      state.zzSecondary = ev.target.value;
    } else if (isSurfaceRefurbishedProduct(state.activeProduct)) {
      state.surfaceMemory = ev.target.value;
    } else if (isPixelRefurbishedProduct(state.activeProduct)) {
      state.pixelStorage = ev.target.value;
    } else if (state.tierFilter === 'iphone_jp') {
      state.refurbIphoneStorage = ev.target.value;
    } else {
      state.refurbMemory = ev.target.value;
    }
    renderAll();
  });
  document.getElementById('refurbStorageSelect')?.addEventListener('change', (ev) => {
    if (isZhuanzhuanProduct(state.activeProduct)) {
      state.zzCondition = ev.target.value;
    } else if (isSurfaceRefurbishedProduct(state.activeProduct)) {
      state.surfaceStorage = ev.target.value;
    }
    renderAll();
  });
  document.getElementById('verifiedOnlyInput').addEventListener('change', (ev) => {
    state.verifiedOnly = ev.target.checked;
    renderAll();
  });
  document.getElementById('suspectOnlyInput').addEventListener('change', (ev) => {
    state.suspectOnly = ev.target.checked;
    renderAll();
  });
  document.getElementById('closeDetailsBtn').addEventListener('click', () => {
    document.getElementById('priceDetails').close();
  });
  document.getElementById('openAdminBtn').addEventListener('click', async () => {
    await refreshAdminSessionAndStatus();
    document.getElementById('adminDialog').showModal();
  });
  document.getElementById('closeAdminBtn').addEventListener('click', () => {
    document.getElementById('adminDialog').close();
  });

  const scrollBox = document.getElementById('priceTableScroll');
  const slider = document.getElementById('tableScrollSlider');
  document.getElementById('scrollLeftBtn')?.addEventListener('click', () => {
    scrollBox?.scrollBy({ left: -320, behavior: 'smooth' });
  });
  document.getElementById('scrollRightBtn')?.addEventListener('click', () => {
    scrollBox?.scrollBy({ left: 320, behavior: 'smooth' });
  });
  slider?.addEventListener('input', () => {
    if (scrollBox) scrollBox.scrollLeft = Number(slider.value);
    syncScrollAssist();
  });
  scrollBox?.addEventListener('scroll', syncScrollAssist, { passive: true });
  scrollBox?.addEventListener('wheel', (ev) => {
    if (ev.shiftKey && Math.abs(ev.deltaY) > Math.abs(ev.deltaX)) {
      ev.preventDefault();
      scrollBox.scrollLeft += ev.deltaY;
    }
  }, { passive: false });
  window.addEventListener('resize', syncScrollAssist);

  const statusPill = document.getElementById('serviceState');
  try {
    const [pubRes, ovRes] = await Promise.all([
      fetch('/data/published.json', { cache: 'no-store' }),
      fetch('/data/overrides.json', { cache: 'no-store' }).catch(() => null),
    ]);
    if (!pubRes.ok) throw new Error(`HTTP ${pubRes.status}`);
    state.published = await pubRes.json();
    state.fx = state.published.fx || null;
    if (ovRes && ovRes.ok) {
      state.overrides = await ovRes.json();
    }
    statusPill.dataset.state = 'ready';
    statusPill.textContent = '云端数据已就绪';
    renderAll();
    refreshAdminSessionAndStatus();
    refreshLiveFx();
    setInterval(refreshLiveFx, 30 * 60 * 1000);
  } catch (err) {
    statusPill.dataset.state = 'error';
    statusPill.textContent = '数据加载失败';
    document.getElementById('tableBody').innerHTML =
      `<tr class="empty-table"><td colspan="10">无法读取 /data/published.json（${escapeHTML(err.message)}）</td></tr>`;
  }
}

if (typeof document !== 'undefined') {
  window.addEventListener('DOMContentLoaded', boot);
}
