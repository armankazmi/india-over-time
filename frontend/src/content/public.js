// The public spine — NARRATIVE_FRAMEWORK.md §3 (Amendment N1, 2026-07-31).
// Seven sections, each defined by the comparison it makes. This is the single
// source of truth for navigation, route validity and section titles.
//
// `ready: false` means the section's content is not built yet; it is kept in
// the spine so the structure is visible and reviewable, but it is not routable
// and not shown in navigation. Phases 3-7 of
// ai/plans/2026-07-31-narrative-restructure-plan.md flip these as they land.
//
// `children` are routes that belong to a section but are not top-level nav
// items. Their hashes are unchanged from the pre-restructure site, so every
// existing deep link (`#economy/E1`, `#twodecades`, `#methodology`) still
// resolves.
export const SECTIONS = [
  { id: 'today', number: 1, nav: 'India today', title: 'Where does India stand today?', comparison: 'A current level, with a position anchor. No comparison.', ready: true },
  { id: 'since2005', number: 2, nav: 'Since 2005', title: 'How has India changed since 2005?', comparison: 'A series against its own past.', ready: true },
  { id: 'twodecades', number: 3, nav: 'Before & after 2014', title: 'FY2005–FY2014 versus FY2015–FY2025', comparison: 'Two fixed ten-year windows.', ready: true },
  { id: 'world', number: 4, nav: 'India & the world', title: 'How does India compare with relevant international economies?', comparison: 'India against six fixed peers.', ready: true },
  {
    id: 'summary', number: 5, nav: 'By domain', title: 'How has India performed across major domains?',
    comparison: 'Whatever each registered question declared.', ready: true,
    children: [['economy', 'Economy'], ['schemes', 'Schemes'], ['social', 'Social development'], ['governance', 'Governance'], ['environment', 'Environment']],
  },
  { id: 'states', number: 6, nav: 'Across states', title: 'How do outcomes and progress differ across states?', comparison: 'State against state.', ready: true },
  {
    id: 'evidence', number: 7, nav: 'Data gaps', title: 'Where the evidence is incomplete',
    comparison: '—', ready: true,
    children: [['gaps', 'The full gap register']],
  },
  // Not a narrative section: a reference page. It carries no `number` and sits
  // outside the seven-section spine, but it is top-level navigation because a
  // reader checking how a figure was produced should not have to find it
  // inside a section about something else.
  { id: 'methodology', nav: 'Method & sources', title: 'Methodology and complete source register', comparison: '—', ready: true, reference: true },
  // Also a reference page, not a spine section (Amendment N8, 2026-08-01). It
  // publishes long official series that no rule scores, and it is bound by a
  // contract stricter than any section: it computes nothing over any span,
  // states no result and no direction, and shows no series a rule reads.
  { id: 'longrun', nav: 'The long record', title: 'The long record, before this site begins', comparison: '—', ready: true, reference: true },
]

// Only section 5 states a verdict (framework §3.1, Amendment N6). Sections 1,
// 2, 4 and 6 present evidence and link here for judgements.
export const VERDICT_SECTION = 'summary'

const readySections = SECTIONS.filter((section) => section.ready)

// Top-level navigation: the ready sections, in spine order.
export const TABS = readySections.map((section) => [section.id, section.nav])

// Where a reader with no hash lands: section 1, the start of the spine. It was
// 'summary' (section 5, the domain pages) before 2026-08-01, which dropped a
// first-time reader into the middle of the argument.
export const DEFAULT_ROUTE = readySections[0].id

// Every routable hash: ready sections plus their children. Children of a
// not-ready section stay routable when they already existed, so no deep link
// breaks while its landing page is still being built.
export const ROUTES = SECTIONS.flatMap((section) => [
  ...(section.ready ? [section.id] : []),
  ...(section.children || []).map(([id]) => id),
])

export const SECTION_OF_ROUTE = Object.fromEntries(
  SECTIONS.flatMap((section) => [
    [section.id, section.id],
    ...(section.children || []).map(([id]) => [id, section.id]),
  ]),
)
// Section 1 — level cards (NARRATIVE_FRAMEWORK.md §3.2, Amendment N2).
//
// This is the most dangerous section on the site: it is made entirely of
// levels, and framework §1 exists because a level was once published as though
// it were an achievement. Every card therefore obeys the same five rules.
//
//   1. value, exact date, unit and source, all stated;
//   2. no verdict, no confidence, no direction word, no tone colour;
//   3. at least one position anchor, of one of four kinds only —
//      `own_earliest` (this series' own earlier published observation),
//      `within_release` (a directly comparable breakdown in the same release),
//      `peers` (position against the six fixed peers), or
//      `external` (a published outside reference);
//   4. never restates a verdict — `question` links to the owner instead;
//   5. explains, never computes. Every number below already exists in
//      data/verdicts.json or data/two_decades.json, enforced by
//      test_level_cards_never_compute;
//   6. `plain` says, in everyday words, what the measure is about in a
//      person's life and how the figure is arrived at. Added 2026-08-01: a
//      label like "interest payments as a share of revenue receipts" is a
//      correct name and tells a general reader nothing, and a reader who does
//      not know what a number counts cannot judge the anchor beside it. It
//      describes the measure, never its size and never its direction — the
//      same no-verdict rule as every other field here, and the numeric guard
//      does not read it, so it must carry no figures.
//
// A measure with no available anchor cannot appear here. That excludes the two
// levels this framework was written about — higher-secondary GER (57.9%) and
// school internet access (53.9%) — because no comparable earlier observation
// exists for either. The section says so rather than showing them unanchored.
export const LEVEL_CARDS = [
  {
    id: 'gdp_growth', group: 'Economy', question: 'E1', record: 'series:gdp_2022_23_base',
    label: 'Real GDP growth', value: '7.7%', unit: 'a year',
    asOf: 'FY2026 provisional estimate', source: 'MOSPI National Accounts', sourceId: 'mospi_nas.gdp_2022_23_base',
    designNote: '2022-23 base · provisional estimate',
    anchorType: 'own_earliest',
    anchor: 'The same 2022-23-base series reports 7.2% for FY2024.',
    plain: {
      what: 'How much the country produces and earns in a year, and how fast that total is expanding.',
      how: 'The national statistics office adds up output across the economy and strips out price rises, so what is left is a change in activity rather than in prices.',
    },
  },
  {
    id: 'interest_burden', group: 'Economy', question: 'E7', record: 'question',
    label: 'Interest payments as a share of revenue receipts', value: '36.7%', unit: 'of revenue receipts',
    asOf: 'FY2025 actuals', source: 'RBI Handbook of Statistics',
    anchorType: 'own_earliest',
    anchor: 'The same ratio was 36.3% in FY2020.',
    plain: {
      what: 'The part of the government’s yearly income that is already promised to lenders as interest, before a rupee is spent on schools, roads or hospitals.',
      how: 'Interest paid during the year, divided by the revenue the Centre actually collected that year, taken from audited accounts.',
    },
  },
  {
    id: 'union_debt', group: 'Economy', question: 'E7', record: 'question',
    label: "Total liabilities of the Union government", value: '56.8%', unit: 'of GDP',
    asOf: 'FY2025', source: 'RBI Handbook of Statistics, Table 239',
    anchorType: 'own_earliest',
    anchor: 'The same measure was 52.2% of GDP in FY2014, and peaked at 62.6% in FY2021.',
    plain: {
      what: 'Everything the central government still owes, set against the size of the economy that has to carry it.',
      how: 'The Reserve Bank totals the Centre’s outstanding liabilities at the close of the financial year and expresses them as a share of GDP. State government debt is not included.',
    },
  },
  {
    id: 'direct_tax_share', group: 'Economy', question: 'E10', record: 'question',
    label: "Direct taxes as a share of the Centre's net tax revenue", value: '56.3%', unit: 'of net tax revenue',
    asOf: 'FY2025', source: 'RBI Handbook of Statistics',
    anchorType: 'own_earliest',
    anchor: 'The same share was 55.9% in FY2014. It fell as low as 40.9% in FY2021 in between.',
    plain: {
      what: 'How much of the Centre’s tax comes from taxes on income and company profits, rather than from taxes added to the price of things people buy.',
      how: 'Income and corporate tax collections, divided by the Centre’s net tax revenue for the year.',
    },
  },
  {
    id: 'headline_inflation', group: 'Economy', question: 'E6', record: 'series:cpi_current',
    label: 'Consumer price inflation', value: '4.45%', unit: 'in July, from a year earlier',
    asOf: 'July 2026 provisional', source: 'MoSPI CPI API', sourceId: 'mospi.cpi_2024_current',
    designNote: 'Monthly reading, July 2025 to July 2026 · base 2024=100 · index 107.94',
    anchorType: 'external',
    anchor: 'The RBI inflation target is 4%, with a tolerance range of 2–6%.',
    plain: {
      what: 'How quickly the prices paid by households for their overall basket of goods and services are changing.',
      how: 'The national statistics office prices a representative household basket each month. This is the percentage change in the combined all-India index from the same month a year earlier.',
    },
  },
  {
    id: 'industrial_production', group: 'Economy', question: 'E1', record: 'series:iip_current',
    label: 'Industrial production growth', value: '7.3%', unit: 'from a year earlier',
    asOf: 'June 2026 quick estimate', source: 'MoSPI IIP API', sourceId: 'mospi.iip_2022_23_current',
    designNote: 'Monthly headline IIP · base 2022-23=100 · index 123.1',
    anchorType: 'own_earliest',
    anchor: 'The same month a year earlier had an index of 114.7.',
    defaultVariant: 'monthly',
    variants: {
      monthly: {
        label: 'Monthly', value: '7.3%', unit: 'from a year earlier',
        asOf: 'June 2026 quick estimate', source: 'MoSPI IIP API', sourceId: 'mospi.iip_2022_23_current',
        designNote: 'Monthly headline IIP · base 2022-23=100 · index 123.1',
        anchorType: 'own_earliest', anchor: 'The same month a year earlier had an index of 114.7.',
        how: 'The index combines physical output from mining, manufacturing, electricity and gas, and water and waste services. Monthly growth compares the published index with the same month a year earlier, which avoids treating ordinary seasonal differences as growth.',
      },
      annual: {
        label: 'Annual', value: '4.3%', unit: 'during the financial year',
        asOf: 'FY2026', source: 'MoSPI IIP API', sourceId: 'mospi.iip_2022_23_current',
        designNote: 'Annual headline IIP · base 2022-23=100 · index 117.7 · API status not exposed',
        anchorType: 'own_earliest', anchor: 'The preceding financial year had an index of 112.9.',
        how: 'The annual index combines the same industrial sectors over the full April-to-March financial year. This is MoSPI’s published annual observation, not an average calculated by this website.',
      },
    },
    plain: {
      what: 'How much physical output India’s mines, factories and utility industries are producing, separate from changes in selling prices.',
      how: 'The selected official index combines output across covered industrial activities using the weights and item basket of its stated base year.',
    },
  },
  {
    id: 'lfpr', group: 'Economy', question: 'E5', record: 'series:plfs_current',
    label: 'Labour-force participation rate, age 15 and above', value: '54.4%', unit: 'of people aged 15+',
    asOf: 'June 2026', source: 'MoSPI PLFS API', sourceId: 'mospi.plfs_current',
    designNote: 'Redesigned monthly series · current weekly status',
    anchorType: 'own_earliest',
    anchor: 'The same monthly series began at 55.6% in April 2025.',
    defaultVariant: 'monthly',
    variants: {
      monthly: {
        label: 'Monthly', value: '54.4%', unit: 'of people aged 15+', asOf: 'June 2026',
        source: 'MoSPI PLFS API', sourceId: 'mospi.plfs_current',
        designNote: 'Redesigned monthly series · current weekly status',
        anchorType: 'own_earliest', anchor: 'The same monthly series began at 55.6% in April 2025.',
        how: 'The survey asks what people did for work during the preceding seven days. Someone working or looking for work in that reference week is in the labour force.',
      },
      annual: {
        label: 'Annual', value: '59.3%', unit: 'of people aged 15+', asOf: 'Calendar year 2025',
        source: 'MoSPI PLFS API', sourceId: 'mospi.plfs_current',
        designNote: 'Redesigned annual series · usual status (principal plus subsidiary)',
        anchorType: 'within_release', anchor: 'The same annual release reports 40.0% for women and 79.1% for men.',
        how: 'The survey classifies a person by their main activity over the preceding year and also counts subsidiary work carried out for a substantial part of that year.',
      },
    },
    plain: {
      what: 'How many adults are in the job market at all — working or looking for work. It counts participation, not what the work pays or how secure it is.',
      how: 'The selected view uses the publisher’s stated reference period and classifies people as working, seeking work or outside the labour force.',
    },
  },
  // The unemployment rate is displayed everywhere and scored nowhere. India
  // Today therefore reads the newest observation the API publishes, while E5
  // continues to score only its registered annual comparison elsewhere.
  {
    id: 'unemployment', group: 'Economy', question: 'E5', record: 'series:plfs_current',
    label: 'Unemployment rate, age 15 and above', value: '5.5%', unit: 'of the labour force',
    asOf: 'June 2026', source: 'MoSPI PLFS API', sourceId: 'mospi.plfs_current',
    designNote: 'Redesigned monthly series · current weekly status',
    anchorType: 'own_earliest',
    anchor: 'The same monthly series began at 5.1% in April 2025.',
    defaultVariant: 'monthly',
    variants: {
      monthly: {
        label: 'Monthly', value: '5.5%', unit: 'of the labour force', asOf: 'June 2026',
        source: 'MoSPI PLFS API', sourceId: 'mospi.plfs_current',
        designNote: 'Redesigned monthly series · current weekly status',
        anchorType: 'own_earliest', anchor: 'The same monthly series began at 5.1% in April 2025.',
        how: 'The survey counts people who had no work during the preceding seven days, were available for work and sought or were available for work, as a share of that week’s labour force.',
      },
      annual: {
        label: 'Annual', value: '3.1%', unit: 'of the labour force', asOf: 'Calendar year 2025',
        source: 'MoSPI PLFS API', sourceId: 'mospi.plfs_current',
        designNote: 'Redesigned annual series · usual status (principal plus subsidiary)',
        anchorType: 'within_release', anchor: 'The same annual release reports 3.1% for women and 3.1% for men.',
        how: 'The survey classifies people by their usual activity over the preceding year and reports those without work but seeking or available for work as a share of the usual-status labour force.',
      },
    },
    plain: {
      what: 'Out of every hundred people who are working or looking for work, how many are looking and have not found any.',
      how: 'The selected view uses the publisher’s stated reference period. The count is a share of the labour force, not of the whole population, so it is read beside participation.',
    },
  },
  {
    id: 'household_consumption', group: 'Economy', question: 'E9', record: 'series:hces',
    label: 'Average monthly consumption per person', value: '₹4,247', unit: 'per person per month',
    asOf: 'HCES 2023-24 (August 2023–July 2024)', source: 'MoSPI HCES API', sourceId: 'mospi.hces_mpce',
    designNote: 'Rural · with imputation of specified welfare items',
    anchorType: 'within_release',
    anchor: 'The same release reports ₹7,078 per urban resident per month on the same imputation basis.',
    defaultVariant: 'rural', variantAriaLabel: 'sector',
    variants: {
      rural: {
        label: 'Rural', value: '₹4,247', unit: 'per person per month',
        asOf: 'HCES 2023-24 (August 2023–July 2024)', source: 'MoSPI HCES API', sourceId: 'mospi.hces_mpce',
        designNote: 'Rural · with imputation of specified welfare items',
        anchorType: 'within_release', anchor: 'The same release reports ₹7,078 per urban resident per month on the same imputation basis.',
        how: 'The annual household survey totals reported consumption for each person and expresses it as a monthly average. This view includes assigned values for specified goods received free through welfare programmes; free health and education services are not assigned a value.',
      },
      urban: {
        label: 'Urban', value: '₹7,078', unit: 'per person per month',
        asOf: 'HCES 2023-24 (August 2023–July 2024)', source: 'MoSPI HCES API', sourceId: 'mospi.hces_mpce',
        designNote: 'Urban · with imputation of specified welfare items',
        anchorType: 'within_release', anchor: 'The same release reports ₹4,247 per rural resident per month on the same imputation basis.',
        how: 'The annual household survey totals reported consumption for each person and expresses it as a monthly average. This view includes assigned values for specified goods received free through welfare programmes; free health and education services are not assigned a value.',
      },
    },
    plain: {
      what: 'The value of goods and services consumed by an average person in a month, shown separately because rural and urban households have different spending patterns and prices.',
      how: 'The selected sector reads one published survey estimate. It is a monthly average from an annual survey round, not a monthly time series and not a measure of household income.',
    },
  },
  {
    id: 'life_expectancy', group: 'Health and living conditions', question: 'D4', record: 'question',
    label: 'Life expectancy at birth', value: '70.6', unit: 'years',
    asOf: 'SRS 2020-24 window', source: 'Sample Registration System', sourceId: 'orgi.srs_life_expectancy',
    anchorType: 'own_earliest',
    anchor: 'The same series recorded 67.9 years for the 2010-14 window.',
    plain: {
      what: 'How long a baby born now could expect to live if the death rates recorded today stayed the same for the whole of its life. It is a summary of current conditions, not a forecast for any individual.',
      how: 'Calculated from deaths by age recorded continuously in a large national sample of villages and urban blocks, and published as a five-year window rather than a single year.',
    },
  },
  {
    id: 'imr', group: 'Health and living conditions', question: 'D4', record: 'question',
    label: 'Infant mortality rate', value: '24', unit: 'per 1,000 live births',
    asOf: '2024', source: 'Sample Registration System', sourceId: 'orgi.srs_primary_vitals',
    anchorType: 'own_earliest',
    anchor: 'The same series recorded 39 per 1,000 in 2014.',
    plain: {
      what: 'Out of every thousand babies born alive, how many do not reach their first birthday.',
      how: 'Births and infant deaths are registered continuously in the same national sample of villages and urban blocks, and counted against each other.',
    },
  },
  {
    id: 'mmr', group: 'Health and living conditions', question: 'D4', record: 'question',
    label: 'Maternal mortality ratio', value: '87', unit: 'per 100,000 live births',
    asOf: '2022-24 window', source: 'Sample Registration System', sourceId: 'orgi.srs_primary_vitals',
    anchorType: 'own_earliest',
    anchor: 'The same series recorded 130 per 100,000 for the 2014-16 window.',
    plain: {
      what: 'How many women die from causes connected to pregnancy or childbirth, for every hundred thousand babies born alive.',
      how: 'Deaths of women of childbearing age in the national sample registration survey are followed up to establish the cause, and pooled over three years because such deaths are rare.',
    },
  },
  {
    id: 'insurance', group: 'Health and living conditions', question: 'D7', record: 'question',
    label: 'Households with any member covered by health insurance or a health scheme', value: '60.2%', unit: 'of households',
    asOf: 'NFHS-6 (2023-24)', source: 'National Family Health Survey', sourceId: 'nfhs.key_indicators',
    anchorType: 'own_earliest',
    anchor: 'The same question returned 28.7% of households at NFHS-4 (2015-16).',
    // The survey publishes all three sectors and the registered rule reads all
    // three, so each is a complete published reading with its own earlier
    // round. Nothing is blended and no gap between them is stated here: the
    // question that owns the judgement makes that comparison.
    defaultVariant: 'all', variantAriaLabel: 'sector',
    variants: {
      all: {
        label: 'All', value: '60.2%', unit: 'of households',
        asOf: 'NFHS-6 (2023-24)', source: 'National Family Health Survey',
        sourceId: 'nfhs.key_indicators', designNote: 'All households',
        anchorType: 'own_earliest',
        anchor: 'The same question returned 28.7% of households at NFHS-4 (2015-16).',
        how: 'A nationwide health survey asks households whether any member is covered. It records cover on paper — not whether the household ever used it, or what it paid when it did.',
      },
      rural: {
        label: 'Rural', value: '62.0%', unit: 'of rural households',
        asOf: 'NFHS-6 (2023-24)', source: 'National Family Health Survey',
        sourceId: 'nfhs.key_indicators', designNote: 'Rural households',
        anchorType: 'own_earliest',
        anchor: 'The same question returned 29.0% of rural households at NFHS-4 (2015-16).',
        how: 'A nationwide health survey asks households whether any member is covered. It records cover on paper — not whether the household ever used it, or what it paid when it did.',
      },
      urban: {
        label: 'Urban', value: '56.4%', unit: 'of urban households',
        asOf: 'NFHS-6 (2023-24)', source: 'National Family Health Survey',
        sourceId: 'nfhs.key_indicators', designNote: 'Urban households',
        anchorType: 'own_earliest',
        anchor: 'The same question returned 28.2% of urban households at NFHS-4 (2015-16).',
        how: 'A nationwide health survey asks households whether any member is covered. It records cover on paper — not whether the household ever used it, or what it paid when it did.',
      },
    },
    plain: {
      what: 'Whether anyone in the household is covered by a health scheme or insurance, so a hospital stay need not be met entirely from savings, a sale or a loan.',
      how: 'A nationwide health survey asks households whether any member is covered. It records cover on paper — not whether the household ever used it, or what it paid when it did.',
    },
  },
  {
    id: 'vaccination', group: 'Health and living conditions', question: 'D4', record: 'question',
    label: 'Children aged 12–23 months who are fully vaccinated', value: '82.6%', unit: 'of children aged 12–23 months',
    asOf: 'NFHS-6 (2023-24)', source: 'National Family Health Survey',
    anchorType: 'own_earliest',
    anchor: 'The same measure was 62.0% at NFHS-4 (2015-16).',
    plain: {
      what: 'The share of toddlers who have had the full set of childhood vaccines the national schedule calls for.',
      how: 'Survey teams read the vaccination card where the family has kept one, and otherwise record what the mother reports, for children aged 12 to 23 months.',
    },
  },
  {
    id: 'aser_reading', group: 'Schooling', question: 'D3c', record: 'question',
    label: 'Rural Standard V children who can read a Standard II text', value: '48.8%', unit: 'of rural Std-V children',
    asOf: 'ASER 2024', source: 'Annual Status of Education Report',
    anchorType: 'own_earliest',
    anchor: 'The same measure was 48.0% in 2014, and fell to 42.8% in 2022 in between.',
    plain: {
      what: 'Whether children in their fifth year of school can read a short passage set for the second year — a plain check on what years in a classroom have added up to.',
      how: 'Volunteers test children at home, village by village, with the same short reading task each round. Rural households only, and it reaches children whether or not they are enrolled.',
    },
  },
  {
    id: 'health_spending', group: 'Health and living conditions', question: 'D6', record: 'question',
    label: 'Government spending on health', value: '1.30%', unit: 'of GDP',
    asOf: '2023', source: 'World Development Indicators',
    anchorType: 'peers',
    anchor: 'Second-lowest of the seven economies compared here. The median of the six fixed peers is 2.71% of GDP.',
    plain: {
      what: 'What government at every level spends on health care — hospitals, staff, medicines and public health — measured against the size of the economy.',
      how: 'Compiled by the World Bank on one definition applied to every country, which is what makes the figure comparable with the peer economies beside it.',
    },
  },
  // Added 2026-08-15 with the health financing and infrastructure layers. Each
  // draws on one newly ingested series and each has the anchor N2 requires —
  // the measure's own earlier reading, published by the same compiler on the
  // same basis. None of them is scored by any rule; the card links to the
  // question that owns the judgement, as every card here does.
  {
    id: 'govt_health_share', group: 'Health and living conditions', question: 'D6',
    record: 'series:nha_financing',
    label: 'Government’s share of all health spending in India', value: '43.7%',
    unit: 'of total health expenditure',
    asOf: 'National Health Accounts 2022-23', source: 'National Health Accounts, MoHFW',
    anchorType: 'own_earliest',
    anchor: 'The same accounts put it at 28.6% in their first round, 2013-14.',
    plain: {
      what: 'Of every rupee spent on health care in the country — by governments, households, employers and insurers together — the part that came from the public purse.',
      how: 'The health ministry compiles a full account of health spending each year from budgets, insurance claims and household surveys, and reports what share each source paid.',
    },
  },
  {
    id: 'govt_health_per_person', group: 'Health and living conditions', question: 'D6',
    record: 'series:nha_financing',
    label: 'Government health spending per person', value: '₹2,786',
    unit: 'per person, per year',
    asOf: 'National Health Accounts 2022-23', source: 'National Health Accounts, MoHFW',
    anchorType: 'own_earliest',
    anchor: 'The same accounts report ₹1,753 per person for 2017-18, the earliest year they print this figure.',
    plain: {
      what: 'What all governments together spent on health care in a year, divided by the number of people in the country.',
      how: 'Total public spending on health from the national health accounts, divided by the official population projection for that year. It is in the money of the day and is not adjusted for price rises.',
    },
  },
  {
    id: 'out_of_pocket', group: 'Health and living conditions', question: 'D7',
    record: 'series:nha_financing',
    label: 'Health spending paid directly by households at the point of care', value: '43.4%',
    unit: 'of total health expenditure',
    asOf: 'National Health Accounts 2022-23', source: 'National Health Accounts, MoHFW',
    anchorType: 'own_earliest',
    anchor: 'The same accounts put it at 64.2% in 2013-14 and 39.4% in 2021-22.',
    plain: {
      what: 'The part of the country’s health bill that people paid themselves at the moment they were treated — cash at a counter, rather than through a tax, a premium or a scheme.',
      how: 'The health ministry estimates household payments for treatment, tests and medicines from consumption surveys and provider records, and sets them against all health spending in the same year.',
    },
  },
  {
    id: 'rural_phcs', group: 'Health and living conditions', question: 'D4',
    record: 'series:health_facilities',
    label: 'Primary health centres functioning', value: '25,785',
    unit: 'centres',
    asOf: 'As on 31 March 2024', source: 'Health Dynamics of India, MoHFW',
    sourceId: 'mohfw.health_facilities',
    anchorType: 'own_earliest',
    anchor: 'The same annual count recorded 23,236 in 2005, and puts the requirement under its own population norm at 30,154.',
    // Rural and urban only: the publication prints the two separately and no
    // combined total, and adding them here would be this project computing a
    // number the publisher does not publish. The urban view is anchored within
    // its own release for the same reason — the urban count has no 2005 column.
    defaultVariant: 'rural', variantAriaLabel: 'area',
    variants: {
      rural: {
        label: 'Rural', value: '25,785', unit: 'centres in rural areas',
        asOf: 'As on 31 March 2024', source: 'Health Dynamics of India, MoHFW',
        sourceId: 'mohfw.health_facilities', designNote: 'Rural areas',
        anchorType: 'own_earliest',
        anchor: 'The same annual count recorded 23,236 in 2005, and puts the requirement under its own population norm at 30,154.',
        how: 'States report the centres they operate to the health ministry each year. The count records that a centre exists and reports; whether it is staffed is a separate question, answered by the staffing tables on the health page.',
      },
      urban: {
        label: 'Urban', value: '6,300', unit: 'centres in urban areas',
        asOf: 'As on 31 March 2024', source: 'Health Dynamics of India, MoHFW',
        sourceId: 'mohfw.health_facilities', designNote: 'Urban areas',
        anchorType: 'within_release',
        anchor: 'The same count reports 25,785 such centres in rural areas. The urban count carries no 2005 column, so it is placed against the rural figure in its own release rather than against its own past.',
        how: 'States report the centres they operate to the health ministry each year. The count records that a centre exists and reports; whether it is staffed is a separate question, answered by the staffing tables on the health page.',
      },
    },
    plain: {
      what: 'The government clinics meant to be the first place a household goes for care that a sub-centre cannot handle, counted separately for rural and urban areas.',
      how: 'States report the centres they operate to the health ministry each year. The count records that a centre exists and reports; whether it is staffed is a separate question, answered by the staffing tables on the health page.',
    },
  },
  {
    id: 'phc_doctors', group: 'Health and living conditions', question: 'D4',
    record: 'series:health_workforce',
    label: 'Doctors in position at rural primary health centres', value: '29,949',
    unit: 'doctors',
    asOf: 'As on 31 March 2024', source: 'Health Dynamics of India, MoHFW',
    anchorType: 'own_earliest',
    anchor: 'The same count recorded 20,308 in 2005, against 39,714 posts sanctioned in 2024.',
    plain: {
      what: 'How many allopathic doctors were actually working at rural primary health centres on the day of the count — not how many posts exist for them.',
      how: 'States report posts sanctioned and posts filled to the health ministry each year. Sanctioned posts and filled posts are reported separately, so the difference between them is visible rather than assumed.',
    },
  },
  {
    id: 'pm25', group: 'Environment', question: 'R1', record: 'question',
    label: 'Population-weighted exposure to fine particulate matter (PM2.5)', value: '54.1', unit: 'µg/m³',
    asOf: '2023', source: 'World Development Indicators (modelled exposure)',
    anchorType: 'external',
    anchor: 'The World Health Organization guideline is 5 µg/m³. This is 10.8 times that level.',
    plain: {
      what: 'The fine particles in the air people breathe, small enough to pass from the lungs into the bloodstream.',
      how: 'A modelled estimate that combines satellite readings, ground monitors and atmospheric models, then weights each place by how many people live there. It is not a reading from India’s own monitoring stations.',
    },
  },
]

// Section 2 — long-run trajectories (NARRATIVE_FRAMEWORK §3, §4.0).
//
// Section 2's role for any series is TRAJECTORY: the shape over time and its
// turning points (§3.1, Amendment N6). It states no verdict and reports no
// period statistic — those belong to sections 5 and 3 respectively — and it
// links to the question that owns the judgement.
//
// A series appears here only if it has an annual (or regularly published)
// observation covering BOTH comparison windows. A series that exists only after
// 2014 has no trajectory to show across the boundary and is excluded; the
// section says which and why rather than leaving the absence to be inferred.
export const TRAJECTORIES = [
  {
    id: 'gdp_growth', question: 'E1', title: 'Economic growth',
    what: 'How much bigger the economy got each year, after stripping out price rises. A bar is one year’s change, not a level: two good years in a row still leave output below where a decade of bad ones would have.',
    shape: 'Growth is the noisiest series on this site. It carries a sharp fall around the global financial crisis, a recovery through the early 2010s, a slowdown from FY2019, the pandemic collapse and rebound, and a settling since. Reading any two years of it as a trend is the mistake this chart exists to prevent.',
  },
  {
    id: 'capex_share', question: 'E2', title: 'Capital spending as a share of the Union budget',
    what: 'Of every hundred rupees the central government spends, how many go on building things that last — roads, rail, power — rather than on salaries, pensions, subsidies and interest.',
    shape: 'The record runs back to the 1980s. Its recent rise is visible, and so is the fact that shares this high have occurred before — the earlier record is drawn faint because it sits before this site’s narrative period, but it is drawn, because a rise looks different when you can see what came before it.',
  },
  {
    id: 'interest_to_revenue', question: 'E7', title: 'Interest payments against revenue receipts',
    what: 'Of every hundred rupees the central government collects, how many are already owed as interest on past borrowing before anything can be spent.',
    shape: 'A long descent from the peaks of the 1990s, flattening through the 2000s, with a pandemic-era spike and a return close to where it was. The level is high and the shape is flat; those are different statements and the chart shows both.',
  },
  {
    id: 'direct_tax_share', question: 'E10', title: 'Direct taxes as a share of the Centre’s net tax revenue',
    what: 'How much of the Centre’s tax take comes from taxes on income and company profits, rather than from taxes added to the price of what people buy.',
    shape: 'A long climb from the early 1980s to a peak in the early 2010s, then a fall and a partial recovery. The endpoints of the compared windows are close together; the path between them is not, which is exactly what a decade average conceals.',
  },
  {
    id: 'imr', question: 'D4', title: 'Infant mortality',
    what: 'Out of every thousand babies born alive, how many do not reach their first birthday. A lower line is better.',
    shape: 'A continuous decline across the whole record, with no visible break at the 2014 boundary. The open question here is not direction but pace, and the pace is what this question’s counter-metric reports.',
  },
  {
    id: 'life_expectancy', question: 'D5', title: 'Life expectancy at birth',
    what: 'How many years a baby born in that year could expect to live if the death rates of the time held for the whole of its life. It summarises current conditions; it is not a prediction about anyone.',
    shape: 'A steady rise across the record, flattening in the windows that contain pandemic years. Published as overlapping five-year windows, so each point summarises five years and consecutive points share four of them — the line moves more smoothly than the underlying years did.',
  },
  {
    id: 'pm25', question: 'R1', title: 'Exposure to fine particulate matter',
    what: 'The fine particles in the air people breathe, averaged over the country and weighted by where people actually live. A lower line is better.',
    shape: 'No trend in either direction, and a wide year-to-year swing — the series moves several units between adjacent years without settling. That volatility is why this question’s registered sensitivity compares three-year averages, and why single-year comparisons should not be read from this chart.',
  },
]

// Section 2, the employment and education record (2026-08-01).
//
// These panels exist because the site could previously show the labour market
// only from 2017-18, which is the year PLFS began. MoSPI's own annual reports
// tabulate the NSS quinquennial rounds — 2004-05, 2009-10, 2011-12 — beside
// PLFS in one statement, so the pre-2014 side is available and is published
// here. The comparison is the publisher's; this site did not construct it.
//
// Every panel below states the instrument break rather than smoothing it, and
// states no verdict: whether any of this is good enough is E5's question, and
// each panel links to it.
// Section 2 — formal work, tax take, the GDP base change, and two institutions.
export const RECORD_EXTRAS = {
  formal: {
    title: 'How much work is formal',
    standfirst: 'Three counts of the formal economy: businesses registered for GST, people newly paying into the state pension fund, and the share of all workers who hold a regular salaried job.',
    what: 'Formal here means on a register somewhere \u2014 a business that files GST, or a worker whose employer pays into the Employees\u2019 Provident Fund. The third is different in kind: it is not a register at all but the survey\u2019s count of how many working people hold a regular salaried job rather than working for themselves or by the day.',
    note: 'The three are not three views of one thing and cannot be added. The first two count registrations, which a single business or worker can trigger more than once over the years. The third is a share of all workers, from the labour-force survey. They are charted one at a time for that reason, each in its own unit.',
    shape: 'Registrations rose steeply. The GST taxpayer base goes from 6.65 million in 2017-18 to 15.10 million in 2024-25. New EPF subscribers go from 6.11 million in 2018-19 to 13.15 million in 2023-24, having peaked at 13.85 million the year before. The share of workers in a regular salaried job did not follow: 22.8 per cent in 2017-18, 20.9 by 2022-23, 21.7 in 2023-24.',
    caveat: 'The subscriber figures are marked in the data as taken from a source whose official host could not be reached when the pipeline last ran, so they are held as published earlier rather than re-verified. And a rising register is not by itself more formal work: a business registering for GST, or an employer enrolling staff already employed, adds a registration without adding a job.',
  },
  taxTake: {
    title: 'What the Centre collects in tax',
    standfirst: 'The Union government\u2019s own tax revenue, set against the size of the economy, from audited accounts.',
    what: 'Out of everything the country produces in a year, how much reaches the Union government as tax. It counts the Centre\u2019s take only \u2014 what the states raise, including their share of GST, is not in this figure.',
    note: 'The companion measure, interest paid against revenue collected, already has its own panel in this section drawn from the Reserve Bank\u2019s compilation. It is not repeated here from a second source: two compilers of one measure in one section would put the same evidence on the page in two voices.',
    shape: 'The ratio moves within a narrow band for the whole period, between 6.7 per cent in 2019-20 and 7.9 per cent in 2023-24, reading 7.1 at the start and 7.6 in 2024-25.',
    caveat: 'The denominator is each budget\u2019s own assumption about the size of the economy for that year, not a single revised series applied throughout. Small movements between adjacent years can come from that as much as from collections.',
  },
  baseChange: {
    title: 'What changed when the base year moved',
    standfirst: 'The national accounts moved their base year from 2011-12 to 2022-23. Two years were published on both, and they do not agree.',
    what: 'A base year is the year whose prices are used to strip inflation out of the growth figure. When it moves, the whole series is recalculated, and growth already published for past years can change. These are the only two years for which both the old and the new calculation exist side by side.',
    shape: 'For 2023-24 the old base gives 9.2 per cent growth and the new base 7.2 \u2014 two full percentage points lower. For 2024-25 the new base is higher, 7.1 against 6.5.',
    caveat: 'Neither figure is a correction of the other and there is no third figure that settles it. Both are the statistics office\u2019s own published output on the method in force at the time. Two years is also too few to say which way the change pushes growth in general \u2014 here it pushes one year down and the next year up.',
  },
  courts: {
    title: 'Empty posts and pending appeals',
    standfirst: 'Two measures of whether the institutions people go to when something goes wrong are staffed and keeping up.',
    what: 'The first is the share of sanctioned judges\u2019 posts sitting empty \u2014 posts that exist on paper and have nobody in them. The second is the number of appeals waiting at the Central Information Commission, which is where a request for government information goes when it has been refused.',
    note: 'Each is two readings years apart, so each is drawn as two bars and never as a line: a line between 2014 and 2024 would draw nine years nobody reported. Police vacancies are in the underlying data for 2014 alone and are marked there as not comparable with any later figure, so they are not charted.',
    shape: 'Judges\u2019 posts lying empty read 23.16 per cent in 2014 and 20.96 per cent in 2024. Appeals pending at the Central Information Commission read 37,323 in April 2015 and 32,611 in February 2026.',
    caveat: 'A vacancy rate is measured against sanctioned posts, and the number sanctioned can itself change between the two readings. A smaller pending pile can mean cases are being decided faster or that fewer are being brought; this does not distinguish them.',
  },
  scrutiny: {
    title: 'Bills sent to committee',
    standfirst: 'The share of bills referred to a parliamentary committee for detailed examination before the House votes on them, across three completed Lok Sabhas.',
    what: 'A committee referral is the stage at which a small cross-party group takes a bill apart in detail, hears evidence and can propose changes, before the full House votes. A bill that is not referred goes to the vote without that stage.',
    shape: 'Of bills introduced, 71 per cent were referred in the 15th Lok Sabha, 27 per cent in the 16th and 16 per cent in the 17th.',
    caveat: 'Only completed terms are counted, so the current Lok Sabha does not appear \u2014 a part-term share would not be comparable with a full one. And referral counts bills, not their weight: a term with fewer, larger bills is not distinguished from one with many small ones.',
  },
}

// Section 2 — rural pay, government debt, and use of government clinics.
export const WAGE_RECORD = {
  wages: {
    title: 'What a day\u2019s work pays in the countryside',
    standfirst: 'The daily wage of a farm labourer and of a non-farm labourer in rural India, every year from 2014-15. Shown first in rupees, then with price rises taken out.',
    what: 'What someone is actually paid for a day\u2019s work \u2014 not a salary, not a monthly figure, but the going daily rate in villages. Two kinds of work are counted separately: farm labour, and the non-farm labouring that goes on in the same villages, such as building work.',
    note: 'The rupee view is the wage as paid. The second view divides it by the price index built for these very households \u2014 the one for agricultural labourers \u2014 and sets 2014-15 to 100, so a reading of 109 means a day\u2019s pay buys nine per cent more than it did then. Output per person is on the chart beside it for scale.',
    shape: 'In rupees the farm wage rises from \u20b9224.60 a day in 2014-15 to \u20b9398.00 in 2024-25, and the non-farm wage from \u20b9237.70 to \u20b9396.30. Once price rises are taken out, the same decade reads 109.1 and 102.7 against a starting 100 \u2014 while output per person reads 160.7.',
    caveat: 'The two lines in the second view are not adjusted by the same measure. Wages are divided by the price index for agricultural labourers, which is the index built for what these households actually buy. Output per person is the national accounts\u2019 own constant-price series, which uses a different deflator entirely. Both are \u201cafter price rises\u201d, and the distance between them is real, but it is not an exact arithmetic difference between two like things.',
  },
  debt: {
    title: 'What the government owes',
    standfirst: 'Government debt as a share of the economy. Two bodies publish this for India and they are not measuring the same government, so each is shown on its own.',
    what: 'How much the government owes, set against the size of the economy for that year. A reading of 57 means debt equals 57 per cent of a year\u2019s national output. It is a stock \u2014 everything owed and not yet repaid \u2014 not the amount borrowed in one year.',
    note: 'The two views count different governments. The Reserve Bank\u2019s figure is the Union government alone, by financial year. The IMF\u2019s is the Union and the states together, by calendar year, and it carries the IMF\u2019s own forecasts for years not yet finished, drawn as a separate line. They are never placed on one axis and neither is worked out from the other: the gap between roughly 57 and roughly 84 is what the states owe, plus the difference between two accounting definitions, not a disagreement about a single number.',
    shape: 'On the Reserve Bank\u2019s measure, Union debt falls from 65.5 per cent of the economy in 2004-05 to 49.5 by 2016-17, rises to 62.6 in 2020-21, and reads 56.8 in 2024-25. On the IMF\u2019s wider measure it runs from 74.9 in 2000 to 84.1 in 2025.',
    caveat: 'The Reserve Bank\u2019s series cannot be brought further forward here: the table it comes from was not in the last data delivery, so it stops at 2024-25 and is not estimated onward. The IMF years from 2026 are that publisher\u2019s forecasts, not outturns, and are drawn apart from the reported years for that reason.',
  },
  clinics: {
    title: 'Who uses a government clinic \u2014 and why the others do not',
    standfirst: 'Two questions the National Family Health Survey asks households, across its rounds of 2005-06, 2015-16 and 2019-21.',
    what: 'First, how many households say they do not generally use a government health facility when a member falls ill. Then, of just those households, the reasons they give for staying away. A household can give more than one reason, so the reasons do not add up to a hundred.',
    note: 'The two charts count different groups of people and must not be read as one. The first is out of all households. The second is out of only those households that said they do not generally use a government facility \u2014 a group that has itself been shrinking, from about two-thirds of households to about half. A reason can therefore take a larger share of a smaller group without more households in the country holding it.',
    shape: 'The share of households not generally using a government facility falls at each round: 65.6 per cent in 2005-06, 55.1 in 2015-16, 49.9 in 2019-21. Among those who stay away, poor quality of care is given by 47.6 per cent and no facility nearby by 40.2 per cent at the latest round, both lower than in 2005-06. Waiting time is given by more of them than before, 24.8 per cent rising to 45.7.',
    caveat: 'These are reasons households give, not findings about clinics. The survey records what people say; it does not inspect the facility or verify the account. And because the second chart\u2019s group is shrinking, a rising percentage there is not by itself a rising number of households.',
  },
}

// Section 2, Economy — the cost of living panels.
export const PRICE_RECORD = {
  // The two consumer-price bases, in the order a reader meets them: the closed
  // 2012 record that reaches back before 2014, then the 2024 record that
  // carries the latest months. Every panel below names its base, because the
  // one thing a reader must not do is read a level on one against the other.
  current: {
    title: 'The latest months, on the new index',
    standfirst: 'MoSPI closed the 2012-base index with December 2025 and started again at 100 in 2024. This is that new index, month by month, for the country as a whole.',
    what: 'Where prices stand now and how fast they are rising, on the index the publisher is currently issuing. The level is set to 100 across 2024, so 107.94 means prices are about 8 per cent above that year’s average. The inflation view is the publisher’s own year-on-year figure.',
    how: 'All-India, villages and towns together, as published. Choose a division to see it instead of the general index. The divisions are the publisher’s COICOP-2018 groupings, which are not the 2012 base’s groups under new names — housing and fuel share one division here, and health excludes some of what the old base called medical care. That regrouping is why the publisher’s own back series stops at prices as a whole: there is no category to carry back to.',
    note: 'MoSPI does carry the older record onto this base — a linked back series for 2013 to 2024, built from the two indices’ overlap in 2025 — but only for prices as a whole. There is no linked history for any division, so every category line here starts in January 2025. Year-on-year figures start later still, in January 2026, once a matching month a year earlier existed on this basket.',
    shape: 'The general index reads 107.94 in July 2026, 4.45 per cent above July 2025. Food and beverages is above that at 109.10 and 5.24 per cent. The fastest-rising division by far is personal care, social protection and miscellaneous goods and services, at 123.51 and 14.77 per cent. Health is the slowest of the large divisions, at 104.75 and 1.34 per cent, and information and communication has barely moved, at 104.26 and 0.63 per cent.',
    caveat: 'A new base is a new basket and new weights, so a division rising quickly here is not evidence that the same spending rose more slowly before. Eighteen months is also a short record: one month’s reading is provisional and is revised in the next release.',
  },
  byState: {
    title: 'One state, month by month',
    standfirst: 'The whole published run for a single state, on whichever of the two indices you choose. Thirteen years on the closed 2012 base, or nineteen months on the current 2024 base.',
    what: 'How prices moved in one state, month by month, rather than as a national average. The index view is the level the publisher prints; the year-on-year view is its own inflation figure for that state.',
    how: 'All-sector combined for the state, exactly as published. The two bases are two separate runs and are never drawn as one line: choosing a base changes which record you are looking at, and the banner above the chart says which.',
    note: 'The 2012-base run counts from 2012 = 100 and is not rebased here, so a level of 200 means prices roughly doubled since 2012 in that state. The 2024-base run counts from 2024 = 100. A level on one says nothing about a level on the other, and the publisher’s linked back series covers all-India only — there is no linked state history.',
    caveat: 'State indices are built from a sample of markets and villages inside the state and describe that state\u2019s basket, not what a household elsewhere would pay for the same things. Comparing two states\u2019 levels compares two baskets.',
  },
  essentials: {
    title: 'What has got dearer',
    standfirst: 'The official price index for things a household cannot easily go without, exactly as MoSPI publishes it. 100 is the price level of 2012. Pick one to see it against prices as a whole.',
    what: 'How high prices stand, not how fast they are moving. A reading of 200 means prices are about twice what they were in 2012. Prices as a whole is always on the chart; the other line is whatever you pick, so you can see whether it has run ahead of everything else or behind.',
    note: 'Nothing here is recalculated. The level is the number the ministry printed for that month, and the year-on-year view is the ministry\u2019s own inflation figure for the same month. This page does not average months into years, does not move the base year, and does not re-weight anything.',
    shape: 'Prices as a whole read 105.1 in January 2013 and 198.0 in December 2025. Health care ends highest, at 204.8, and food is just above the overall figure at 201.1. Schooling and fees end at 196.1, a little below prices as a whole. Fuel and light is the clear laggard, ending at 181.3.',
    caveat: 'One national index does not describe any particular household. What a family actually spends on food, fuel, health and school fees differs enormously by income and by place, and the weights behind this index are an average across all of them.',
  },
  pricesByPlace: {
    title: 'Villages, towns and rent',
    standfirst: 'The same official index, published separately for village and town households, with rent in towns shown as its own series. All three are printed on the 2012 base and drawn as printed.',
    what: 'Whether prices stand as high for households in villages as in towns. Rent is charted alongside because the price index measures it in towns only \u2014 there is no village figure to compare it with.',
    shape: 'Villages and towns track each other closely for the whole record and end within a little of each other, at 199.9 and 195.9 in December 2025. Rent in towns ends lowest of the three, at 186.9.',
    caveat: 'Rent here is what the price index measures, which is not the same as what a new tenant pays on signing a lease. And the village and town baskets are not the same basket: households in each spend their money differently, so this is two indices moving in parallel, not one index split in two.',
  },
}

export const WORK_RECORD = {
  eyebrow: 'Employment and Schooling',
  title: 'The employment and schooling record, back to 2004-05',
  standfirst: 'India’s labour-force surveys changed instrument in 2017-18, and the two are drawn separately here for that reason. Read within each instrument the direction is clear; read across the join it is not, and no line is drawn across it.',
  breakNote: 'The gap in every chart below is the survey redesign. Up to 2011-12 these are the National Sample Survey’s quinquennial Employment–Unemployment rounds; from 2017-18 they are the Periodic Labour Force Survey, a different instrument with a different sampling design, questionnaire and periodicity. The publisher prints them in one table and attaches a note that they must be read with its explanation of comparability. The size of the step is why: rural male unemployment reads 1.7% in 2011-12 and 5.8% in 2017-18, which is not a change any labour market produces in six years.',
  panels: [
    {
      id: 'participation', question: 'E5',
      title: 'How many adults are in the job market',
      metric: 'lfpr', category: '15+',
      unit: '% of people aged 15+',
      sexes: ['person', 'female', 'male'],
      what: 'The labour-force participation rate: out of every hundred people aged 15 and above, how many are either working or looking for work. It counts being in the job market at all — not what the work pays, and not whether it is any good.',
      shape: 'Participation fell across all three NSS rounds and again at the first PLFS round, then rose at every PLFS round since. Women’s participation carries almost all of the movement in both directions: 42.7% in 2004-05, 23.3% by 2017-18, and 41.7% in 2023-24. The recent rise is large, and on this measure it has not yet returned to where the series began.',
    },
    {
      id: 'employment', question: 'E5',
      title: 'How many adults are actually in work',
      metric: 'wpr', category: '15+',
      unit: '% of people aged 15+',
      sexes: ['person', 'female', 'male'],
      what: 'The worker-population ratio: out of every hundred people aged 15 and above, how many are actually working. It differs from the line above only by the people who are looking for work and have not found it.',
      shape: 'The worker-population ratio follows participation closely, which is what a low unemployment rate means in an economy where few can afford to be counted as unemployed: people are working, and the question the next panels ask is at what, and on what terms.',
    },
  ],
  unemployment: {
    title: 'How many of those looking for work cannot find it',
    what: 'The unemployment rate: out of every hundred people in the labour force — working or looking — how many are looking and have not found work. It is a share of the job market, not of the population, so it falls when people stop looking as well as when they find work.',
    standfirst: 'This is the one measure on the page that must not be read across the gap. The redesign moves it further than any real change in the record does, so both instruments are shown and never compared — and no registered rule scores it.',
    shape: 'Within each instrument the picture is steady and then improving: the rate sat in a narrow band across four decades of NSS rounds, jumped at the change of instrument, and has fallen at every PLFS round since 2017-18. Urban women carry the highest rate throughout, on both instruments.',
    caveat: 'A falling unemployment rate is not by itself more work. It falls when people find jobs and equally when they stop looking — and in India most people cannot afford to be recorded as unemployed at all, which is why participation and the worker-population ratio above are the more informative measures.',
  },
  quality: {
    title: 'Salaried, self-employed or casual — what kind of work people do',
    standfirst: 'Employment status is the survey’s own classification of how a worker is engaged. The long run — back to 1983 — is published for men and women separately, with no combined column, so it is charted that way rather than averaged into an all-India line this source does not print. Rural workers are shown; the urban and all-India cuts are in the underlying table.',
    what: 'A regular salaried worker is paid a wage or salary by an employer. A self-employed worker works for themselves, or unpaid in a family enterprise. A casual labourer is hired by the day. Of the three, salaried work is the one that usually comes with a contract, paid leave or social security.',
    shape: 'For rural men the regular salaried share sat between 8.5% and 10.3% across every round from 1983 to 2011-12, then stepped up to 14.0% at the first PLFS round and reached 15.8% in 2023-24 — a real rise, and one that begins at the change of instrument. For rural women it peaked at 10.5% in 2017-18 and has fallen at every round since, to 7.8%. Casual labour has declined for both. What replaced it is mostly self-employment, which for women is largely unpaid work in a household enterprise.',
  },
  conditions: {
    title: 'Whether a salaried job comes with a contract, leave and cover',
    standfirst: 'Among regular wage or salaried employees in non-agriculture, the share with no written contract, no paid leave and no social-security benefit. These are the survey’s three direct measures of job security, and they exist on a matched basis from 2004-05.',
    what: 'These three are what separate a job that can be ended without notice from one that cannot: a written contract, the right to paid time off, and a provident fund, pension, health cover or maternity benefit. A lower line is better — it means fewer workers going without.',
    caveat: 'This covers regular salaried employees only. The self-employed and casual labourers, who together are the large majority of India’s workers, are not asked these questions at all, so no figure here describes them.',
  },
  education: {
    title: 'How much schooling adults have completed',
    standfirst: 'The share of people aged 15 and above at each level of general education, and the literacy rate among everyone aged 7 and above. This is education as a stock held by the population, which is a different measurement from what children are learning now.',
    what: 'Not what schools are doing today, but what schooling the adults alive today actually completed. It moves slowly by construction — each survey round replaces only the small part of the population that has newly finished its education — so a steady climb across rounds is a large change.',
    shape: 'Both move steadily and in one direction at every round. Among rural women aged 15 and above, the share who are not literate falls from 58.5% in 2004-05 to 41.8% in 2017-18 while the share with secondary schooling or more rises from 10.2% to 22.7% — the largest movements anywhere in this section. Rural men start from a better position and improve by less: 32.0% to 22.5% not literate, 21.1% to 35.8% secondary and above. The gap between women and men narrows on both measures and closes on neither.',
    stops: 'Both charts end at 2017-18, and nothing is missing from the page. The literacy rate and the distribution of adults across levels of schooling are published in the labour-force report’s households-and-population chapter, and the 2023-24 report does not carry that chapter — so this source has no later observation of either. It is an absence in the publication, not a break in the trend, and no later value is estimated to fill it.',
  },
  apiEducation: {
    title: 'How employment outcomes differ by completed education',
    what: 'For one selected education level, this compares participation in the labour force, the share actually working, and unemployment among those in the labour force. It describes education and employment together; it does not measure school quality or what students are learning.',
    note: 'The government API supplies all ten published education categories for every old-design PLFS round from 2017-18 to 2023-24. Choose a category to inspect the three measures without crowding ten separate lines into one chart.',
  },
  earnings: {
    title: 'What the work pays',
    standfirst: 'What people actually take home, published for each of the four quarters of two survey years — July 2017 to June 2018, and July 2023 to June 2024. Pick a kind of worker, and whether to look at villages or towns.',
    what: 'Earnings from work, as the people surveyed reported them. Salaried workers report a monthly wage; casual labourers report a daily rate; the self-employed report what they cleared over the past thirty days. The three are different things paid in different ways, so each has its own chart rather than being placed on one axis.',
    note: 'The two survey years are drawn as separate charts, not as one line, because there are five years between them that nobody surveyed. Villages and towns are charted separately, and the combined figure is published for 2023-24 only, so it is not offered as a choice.',
    shape: 'Men earn more than women in every quarter, of every year, for every kind of work and in both villages and towns. Among village salaried workers in July–September 2023 the figures are ₹11,071 for women and ₹17,791 for men; in towns, ₹19,363 and ₹24,739.',
    caveat: 'These are rupees of the day, with nothing taken out for rising prices. Between the two survey years prices rose a great deal, so the later bars being higher does not by itself mean anyone is better off, and this site does not adjust them — that would be a calculation it does not make. What can be read straight off the chart is the gap between women and men inside a single year, because both are being paid in the same rupees.',
  },
  industry: {
    title: 'What kind of work people do',
    standfirst: 'Out of every hundred workers, how many are in each broad kind of work — farming, building, factories, shops, transport and the rest. This is the longest run on the site: twelve survey rounds from 1977-78 to 2023-24. Pick a kind of work, and whether to look at villages or towns.',
    what: 'Not how many people have jobs, but what those jobs are. Out of every hundred people who are working, this counts how many work in the kind of work you have chosen. Because it is a share of workers, a line can fall while the number of people doing that work still rises — it falls whenever other kinds of work grow faster.',
    note: 'Villages and towns are charted separately, and women and men separately within each, because that is how the surveys published it. There is no combined all-India column before 2021-22, so making one would mean inventing forty years of numbers nobody reported. The eight kinds of work are the survey’s own groupings.',
    shape: 'Farming is the largest single kind of work in villages throughout, and its share of village men falls at every round: 80.6% in 1977-78, 66.5% in 2004-05, 49.4% in 2023-24. Building work takes up much of the difference, from 1.7% to 17.7% over the same span. For village women farming falls to 73.2% by 2017-18 and reads 76.9% in 2023-24. In towns, factory work moves from 27.6% of men in 1977-78 to 19.3% in 2023-24.',
    caveat: 'A share is not a count. India’s workforce grew a great deal across these fifty years, so a kind of work can take a smaller share while employing many more people than before. Nothing here says whether any of this work pays well or is secure — those are the panels above.',
    breakNote: 'The gap in the middle of each line is the change of survey. Rounds up to 2011-12 come from the National Sample Survey’s employment rounds; 2017-18 onward come from the Periodic Labour Force Survey that replaced it. The publisher prints them in one table with a note that they must be read together with its explanation of comparability, and no line is drawn across the gap.',
  },
  socialGroups: {
    title: 'Work by social group',
    standfirst: 'The same three counts as the panels above, worked out separately for each social group. Across India, towns and villages together. The survey only began publishing this in 2021-22, so there is nothing here from before 2014.',
    what: 'Three counts, made separately for the people of each social group. Out of every hundred adults in that group: how many are in the job market, meaning they are either working or looking for work; how many are actually working; and, of those in the job market, how many are looking and have not found anything. None of the three says what the work pays or whether it is secure.',
    note: 'The four groups charted — Scheduled Tribe, Scheduled Caste, Other Backward Classes and Others — are the ones the survey reports separately, using whichever group the household itself gives. The last bar, “All groups”, is the figure for the country as a whole: it also counts people who gave no answer, so it is not the four bars added together.',
    shape: 'Scheduled Tribe households have the most people in the job market at every round: 53.0% in 2023-24, against 43.2% in the Others category. They also have the fewest people looking for work without finding it, 1.9% against 3.8%. The distance is widest among women — 46.7% of Scheduled Tribe women are in the job market, against 26.2% of women in the Others category.',
    caveat: 'More people in work does not mean a group is better off. It often means the opposite: in a poorer household everyone who can work has to. This page does not say why any of these differences exist, and no finding on this site is based on these numbers.',
  },
  religiousGroups: {
    title: 'Work by religious group',
    standfirst: 'The same three counts, worked out separately for people of each religion. How many are in the job market is also published for 2017-18; the other two begin at 2021-22.',
    what: 'Three counts, made separately for the people of each religion. Out of every hundred adults in that group: how many are in the job market, working or looking for work; how many are actually working; and, of those in the job market, how many are looking and have not found anything. Nothing here measures belief or practice — the survey simply records which religion a household says it follows, and then counts jobs.',
    note: 'Hinduism, Islam, Christianity and Sikhism are the four the survey reports separately. Jains, Buddhists, Parsis, smaller groups and people who gave no answer — together about two people in every hundred — are not charted on their own; they are counted inside the last bar, “All groups”, which is the figure for the country as a whole. That is why it is not the four bars added together.',
    shape: 'Fewer Muslims are in the job market than any of the other three, at every round: 38.2% in 2023-24, against 47.4% among Christians. Among women the distance is wider still, 21.4% against 38.3%. Sikhs have the most people looking for work without finding it, 5.8% in 2023-24, while the number of Sikhs in the job market sits close to the figure for the country as a whole.',
    caveat: 'The survey records these differences. It does not explain them, and neither does this page — nothing here says why the gaps are there or what caused them. No finding on this site is based on these numbers.',
  },
  groupShares: {
    title: 'How large each group is',
    standfirst: 'How big each group is, at four survey rounds from 2004-05. This is the only chart in this cluster that goes back to before 2014.',
    what: 'This chart counts people, not jobs. Out of every hundred people in India, how many belong to each group. It says nothing at all about whether those people have work — a group can be large and mostly out of work, or small and mostly in work, and this chart would look the same either way.',
    note: 'Switch between social groups and religions with the control above the chart. The survey’s own “All groups” row is 100% at every round by definition, so it is left off: a bar four times the height of every other one that tells you nothing.',
    caveat: 'How many people are in a group and how many of them are working are two different things. That is why this is drawn on a chart of its own and is never drawn beside the job-market bars above — set side by side, the two invite reading one as the cause of the other, which neither the survey nor this site claims.',
    shape: 'Neither picture changes much across the four rounds. Among the social groups, Other Backward Classes stays between 41.1% and 44.0% of everyone, and the Others category moves from 30.7% to 28.2%. Among religions, Hindus stay between 81.4% and 82.5% and Muslims between 12.2% and 13.8%.',
    breakNote: 'The first three rounds come from an older survey, the National Sample Survey’s employment rounds; the fourth comes from the Periodic Labour Force Survey that replaced it. That is the same change of survey as the charts above. Each round is drawn as its own bar and none is joined to another, so a step caused by the change of survey is never shown as a change in the population.',
  },
  latest: {
    title: 'The redesigned PLFS record beginning in 2025',
    what: 'The survey moved to a calendar-year design in 2025 and began publishing monthly participation, work and unemployment measures. These observations are current evidence, but they are a separate series rather than the next point on the July–June annual record above.',
    note: 'The 2025 annual figures use usual status; the monthly readings use current weekly status and now run through June 2026. They are labelled separately, are not joined to 2023-24 and do not change any registered finding.',
  },
}

export const SINCE_2005 = {
  eyebrow: 'Section 2',
  title: 'How has India changed since 2005?',
  standfirst: 'The long view, one measure at a time. Each chart shows the whole defensible record, so the shape of the run stays visible: a decade average can hide an improvement followed by a decline, a one-time step, or a collapse and a recovery, and these are not the same thing.',
  contextRule: 'Some of these records begin well before 2005. Those years are drawn as a grey dashed line, separate from the measure’s own colour, because they are context and not the subject: this site’s narrative period begins in 2005, and no statistic anywhere is computed over a span starting earlier unless a registered rule already does so.',
  roleRule: 'This section describes shape. It does not say whether a measure passed a test — that is answered by the registered question behind each chart, and every panel links to it.',
  // Corrected 2026-08-01. This note previously excluded PLFS employment on the
  // ground that it begins in 2017-18. That was true of the PLFS series and
  // false of the evidence: MoSPI's own reports carry the NSS quinquennial
  // rounds back to 2004-05 in the same statements. A note about what the
  // evidence cannot show is itself a claim about the evidence, and it has to be
  // corrected when the evidence changes.
  excluded: 'Measures that begin after 2014 are not here, because a trajectory across the 2014 boundary is exactly what they do not have: rural wages and the base-2012 CPI-Combined cost-of-living basket (FY2015 onward), the new-base CPI and IIP current pulse, state GST collections (FY2025 onward), and the survey-round measures published only from 2015-16 — nutrition, learning, household access, health insurance. Those appear under their own questions or as explicitly unscored current context with the comparison the data can actually support. Employment is no longer among them: the labour-force record above now reaches 2004-05, because MoSPI publishes the earlier National Sample Survey rounds alongside PLFS in its own tables. Two health-system records added in August 2026 are also absent, and for two different reasons worth separating: the national health accounts run every year but only from 2013-14, so there is no earlier decade to set beside the later one; and the count of public health facilities and staff reaches back to 2005 but is published as two columns, 2005 and 2024, with nothing in between — drawing a line through that gap would show nineteen years nobody reported. Both are on the health page in full, with the years the publishers actually print.',
}

// Section 4 — international comparison (NARRATIVE_FRAMEWORK §8 rule 4,
// Amendment N4). This section DISPLAYS; it does not judge. Every comparison
// shown here is already computed and published by one of the two rule owners,
// and is attributed to that owner. An indicator no rule scores may appear only
// as labelled context with no direction claim attached — building a route is
// not authorization to invent comparisons.
//
// `owner` is 'question' (docs/RUBRICS.md) or 'period' (docs/TWO_DECADES_RUBRICS.md).
// SH.XPD.GHED.GD.ZS deliberately appears under both: it is the one series both
// owners read, and showing it twice, attributed, is the clearest demonstration
// of the firewall this project runs on.
export const PEER_COMPARISONS = {
  question: [
    { id: 'G3', metric: 'GOV_WGI_RL.SC', title: 'Governance scores against the peer median' },
    { id: 'D6', metric: 'SH.XPD.GHED.GD.ZS', title: 'Government spending on health' },
    { id: 'R1', metric: 'EN.ATM.PM25.MC.M3', title: 'Exposure to fine particulate matter' },
  ],
  period: [
    { metric: 'NY.GDP.MKTP.KD.ZG', id: 'peer_NY.GDP.MKTP.KD.ZG', title: 'GDP growth' },
    { metric: 'FP.CPI.TOTL.ZG', id: 'peer_FP.CPI.TOTL.ZG', title: 'Consumer price inflation' },
    { metric: 'NV.IND.MANF.ZS', id: 'peer_NV.IND.MANF.ZS', title: 'Manufacturing share of the economy' },
    { metric: 'SL.UEM.TOTL.ZS', id: 'peer_SL.UEM.TOTL.ZS', title: 'Unemployment rate' },
    { metric: 'SH.XPD.GHED.GD.ZS', id: 'peer_SH.XPD.GHED.GD.ZS', title: 'Government spending on health' },
    { metric: 'SE.XPD.TOTL.GD.ZS', id: 'peer_SE.XPD.TOTL.GD.ZS', title: 'Government spending on education' },
    { metric: 'GGXWDG_NGDP', id: 'peer_GGXWDG_NGDP', title: 'General government gross debt' },
    { metric: 'GGXCNL_NGDP', id: 'peer_GGXCNL_NGDP', title: 'General government net lending or borrowing' },
    { metric: 'BCA_NGDPD', id: 'peer_BCA_NGDPD', title: 'Current account balance' },
  ],
}

export const WORLD = {
  eyebrow: 'Section 4',
  title: 'How does India compare with relevant international economies?',
  standfirst: 'India is compared with six economies fixed in advance — China, Indonesia, Vietnam, Bangladesh, Brazil and South Africa — plus the lower-middle-income average. The comparison group was chosen before any value was looked at, and no country may be dropped or substituted once results are visible.',
  rules: [
    ['The peer median is a reference, not a target', 'It says where India sits among comparable economies. It is not a standard India has agreed to meet, and being above or below it is not by itself a pass or a failure.'],
    ['Income levels differ', 'Several of these economies are considerably richer or poorer than India per person. A share-of-GDP comparison between them is informative, not like-for-like.'],
    ['Nothing here is judged for the first time', 'Every comparison on this page was computed by a registered rule and is shown attributed to the rule that produced it. Where an indicator is not scored by any rule, it appears as context with no direction claim.'],
  ],
  questionIntro: 'These comparisons come from the registered questions. Each was scored against a rule written down before the answer was known, and each links to the full evidence.',
  periodIntro: 'These comparisons come from the separate two-decade framework, which asks a different question under different rules: did India’s position relative to the same fixed peer group change between FY2005–FY2014 and FY2015–FY2024? Its vocabulary is deliberately different from the questions’ and the two are never mapped onto each other.',
  // Describes the structure, not the answers. The two owners' actual results
  // are stated by the owners themselves — D6's on its own card in section 5,
  // the period label in section 3 — and are not restated here in a third
  // voice (framework §3.1, Amendment N6).
  dualOwner: 'Government health spending appears in both lists above, and it is the one series both rule owners read. They ask different things of it: the question owner asks whether India is putting more money in and closing the gap with its peers, and the period owner asks whether India’s position relative to the same peers changed between the two decades. They score different windows under different rules and publish in different vocabularies. Each states its own answer in its own section — the question on its card, the period label in section 3 — and neither is derived from the other. Where they read differently, that is the two rules disagreeing about a genuinely difficult series, not one of them being wrong.',
  contextIntro: 'The underlying series for every indicator held here, including those no rule scores. Read these as context: a line on a chart is not a finding, and nothing on this page assigns a direction to an indicator that no registered rule has tested.',
  unavailable: 'Two peer indicators were candidates for comparison and did not qualify, and are listed rather than quietly dropped. **Government education spending** cannot be compared across the two periods because China has no usable observation in the earlier window at all and Vietnam has seven of ten — comparing anyway would mean silently changing the peer group between periods. **Tax revenue** has five of ten later-window years and only five of the six peers. Both are recorded as *Not sufficiently comparable*, which is a result about the evidence, not about India.',
}

// Section 6 — variation across states (NARRATIVE_FRAMEWORK §3.1: role is
// DISPERSION). Amendment N15 adds one source-owned pre/post comparison: ORGI's
// own average IMR for 2012-14 and 2022-24. The comparison excludes the two
// legacy geographies that cross reorganisation; nothing is reconstructed.
// The five NFHS measures remain post-2014 comparisons only.
//
// Admitted indicators are those NFHS publishes state-wise in BOTH round 4 and
// round 6. Health insurance is deliberately absent: RUBRICS Amendment 25
// prohibits publishing a state comparison for it, because the two official
// NFHS-5 sources diverge by up to 10.01pp at state level while agreeing to
// 0.01pp nationally.
export const STATE_INDICATORS = [
  { id: 'stunting', table: 'nfhs_nutrition', question: 'D2', label: 'Children under five who are stunted', unit: '% of children under 5', desirable: 'lower' },
  { id: 'underweight', table: 'nfhs_nutrition', question: 'D2', label: 'Children under five who are underweight', unit: '% of children under 5', desirable: 'lower' },
  { id: 'wasting', table: 'nfhs_nutrition', question: 'D2', label: 'Children under five who are wasted', unit: '% of children under 5', desirable: 'lower' },
  { id: 'electricity', table: 'nfhs_access', question: 'D1', label: 'Households with electricity', unit: '% of households', desirable: 'higher' },
  { id: 'improved_drinking_water', table: 'nfhs_access', question: 'D1', label: 'Households with an improved drinking-water source', unit: '% of households', desirable: 'higher' },
]

export const STATES = {
  eyebrow: 'Section 6',
  title: 'How do outcomes and progress differ across states?',
  standfirst: 'India’s national figures are averages over states that differ enormously. This section shows that spread directly, keeping each source on its own dates and definitions.',
  boundaryTitle: 'One health outcome now crosses the 2014 boundary',
  boundaryIntro: 'The Sample Registration System publishes its own state comparison of average infant mortality in 2012-14 and 2022-24. That exact comparison is shown here for states whose geography did not change. Andhra Pradesh with Telangana, and Jammu & Kashmir with Ladakh, are retained in the source table but excluded from the comparison; neither legacy geography is reconstructed.',
  whyLimited: 'The household-survey measures below remain a different comparison: NFHS-4 (2015-16) to NFHS-6 (2023-24), both after 2014. NFHS-3 is held for All India only; rural wages and GST collections begin inside the later window or after it. State price indices do reach back before 2014, but they are shown as how far each state’s prices travelled from its own 2014-15, which is a rise measured from the boundary, not a comparison across it. One qualifying SRS measure does not turn the rest of the state evidence into a before-and-after comparison.',
  noMap: 'No map is shown. A choropleth colours area, and the reader infers population — Rajasthan is large and Kerala is not. A ranked list makes the same comparison without that distortion, and a validated official geometry contract does not yet exist in any case.',
  role: 'This section shows spread. It states no verdict: whether a measure improved enough is answered by the registered question behind it, linked under each chart.',
  excluded: 'Household health-insurance coverage is not shown here, and its absence is a rule, not an oversight. The two official sources for the NFHS-5 figure agree nationally to within 0.01 percentage points but differ by as much as 10.01 points at state level. Until the publisher explains that, the registered rule scores the national series and prohibits publishing a state comparison.',
  manipur: 'NFHS-6 does not cover Manipur, so it has a 2015-16 value and no current one. It is listed with its earlier value and no change, rather than dropped.',
  // Rewritten 2026-08-01. The earlier version pointed the reader at an
  // internal working file by filename. Nothing a reader is asked to act on may
  // live outside the site: either the site states it, or it is not a public
  // claim. The counts are read from the published question set rather than
  // written down, so they cannot go stale the way "twenty-five" had.
  matrixTitle: 'What can and cannot be shown by state',
  srsTitle: 'Average infant mortality, before and after 2014',
  srsDescription: 'ORGI’s published averages for 2012-14 and 2022-24, ranked by the later period. Only unchanged geographies enter this comparison; the All-India average is a reference, not a state.',
  srsNote: 'These are the publisher’s own three-year averages and percentage changes. The dashboard does not average annual rows. Lower is fewer infant deaths per 1,000 live births. Andhra Pradesh/Telangana and Jammu & Kashmir/Ladakh are omitted because their boundaries changed inside the comparison.',
  nfhsTitle: 'Measures that begin after 2014',
  nfhsDescription: 'Each state’s value at NFHS-4 (2015-16) and NFHS-6 (2023-24), ranked by where it stands now. These survey rounds do not form a before-and-after-2014 comparison.',
  matrixBody: 'A global “show me one state” view is still not offered. Two registered questions permit local state comparisons, and one additional SRS outcome has a valid source-owned period comparison; the remaining questions do not have comparable state evidence across their registered boundaries. Per-measure views state their own coverage instead of implying a depth the evidence does not have.',
}

// Section 7 — what the data can establish, and where it cannot
// (NARRATIVE_FRAMEWORK §8 rule 5, Amendment N5).
//
// This section STATES limits. It does not re-argue findings: if a limit is
// grave enough to change a result, the change belongs in the owning rubric,
// not in prose here, or the site publishes two answers to one question.
//
// The verdict words below are written out rather than read from RESULT_LABELS.
// That duplication is deliberate: it keeps the machine guarantee that no
// section outside 5 can translate a live verdict into public words, while
// still letting this section explain the vocabulary — which framework §2
// requires it to do.
export const EVIDENCE = {
  eyebrow: 'Section 7',
  title: 'Where the evidence is incomplete',
  standfirst: 'Every finding on this site rests on a rule written down before the answer was known, and on official data that is sometimes missing, sometimes redefined, and sometimes published on a schedule that does not fit the question. This section is the record of what is missing: which questions cannot be answered and why, which official sources were sought and not obtained, and which limitations affect more than one finding.',
  role: 'It reports what is incomplete. It does not re-argue any finding: where a limit is serious enough to change a result, the change belongs in the rule that produced it, not in an explanation attached afterwards.',

  register: {
    title: 'Every official source sought and not obtained',
    intro: 'Each entry names the source that was attempted and what its absence costs. Nothing here is filled in with an estimate, a nearby measure or a press figure — an unobtained source stays unobtained on the record.',
    resolvedTitle: 'Sources that were missing and now are not',
    resolvedIntro: 'These stay on the register so the acquisition history remains visible rather than disappearing once solved.',
  },

  structural: {
    title: 'Limitations that affect more than one finding',
    intro: 'These are not gaps in a single series. They are features of India’s statistical system during this period, and each one constrains several questions at once.',
  },

  assembled: {
    title: 'Series assembled from more than one official file',
    intro: 'The underlying data remain official, but combining editions or vintages introduces risks that a single-file series does not carry. Each is listed with exactly how it was built.',
  },

  triage: {
    title: 'Not every gap can be closed, and they fail differently',
    intro: 'The questions with no firm answer are often treated as one category. They are not. Sorting them by what would actually fix them gives a more useful picture — and a more sobering one, because collecting more data fixes only some.',
    groups: [
      ['Fixable by acquisition', 'roughly 3.5 of 9', 'A source exists and has not been obtained. The comparable UDISE+ baseline is the clearest case: one acquisition would close two questions at once.'],
      ['Needs elapsed time or a future publication', 'roughly 2.5 of 9', 'Nothing can be collected today. The 18th Lok Sabha is not over; NFHS-6 did not publish the two anaemia measures a rule requires; an updated poverty round has not been released.'],
      ['Definitional, and no collection fixes it', '3 of 9', 'The measures do not match and no amount of data makes them match. PM-JAY’s eligibility pools cannot be separated state by state. PM-KISAN’s beneficiary base has no definitionally matched denominator. Administrative claims and survey estimates count different things by construction.'],
    ],
    note: 'The counts are approximate because two questions sit between categories, and they are stated as approximate rather than rounded into a cleaner-looking table.',
  },

  sensitivity: {
    title: 'Would the answer change under a different reasonable choice?',
    intro: 'Every scored question publishes the alternative treatments its rule registered in advance, the result each would produce, and whether the published answer survives them. Registering the alternatives before seeing them is what stops this becoming a search for the treatment that gives the preferred answer.',
    e1: 'One question of the sixteen is not robust: **E1, on economic growth.** Both of its registered alternatives change its answer — including the pandemic years, and excluding the earlier decade’s own crisis year FY2009. Its card says so, in those words, rather than presenting a single figure as settled. Whether its rule should change is an open decision for the rule’s owner, not something this section resolves.',
  },

  vocabulary: {
    title: 'Five words, and what each one means',
    intro: 'The words a finding is reported in are part of the finding. Two in particular are read wrongly by default.',
    items: [
      ['Not enough comparable data', 'A limit on the evidence, never a judgement of performance. It means a required input is missing, a period is incomplete, or two figures measure different populations. It is not a poor result, and it is never counted as one.'],
      ['Little or no change', 'A result inside the question’s own materiality band, registered before the answer was known. It is a finding, not a gap, and it is never counted with the questions above. It is also not a claim of stability — a measure can end where it began having moved a long way in between, and where that happened the full path is published.'],
      ['Mixed evidence', 'The parts of a two-part rule disagreed. Most rules on this site are conjunctive: they ask two things, and this is what it is called when the answers differ.'],
      ['Evidence supports this / Evidence does not support this', 'The registered numerical condition was met, or was not. Neither is a verdict on a government, and neither means the level is good or bad — a measure can improve and still sit far from where it should be, which is what each question’s counter-metric is for.'],
    ],
  },

  owners: {
    title: 'Two sets of rules, deliberately kept apart',
    body: 'This site runs two independent analytical frameworks. The registered questions each test a rule written in advance. The two-decade comparison asks a different thing under its own rules: how two fixed ten-year periods compare, measure by measure. They are never allowed to borrow from each other — no question answer is derived from a period comparison, no period label from a question answer, and their vocabularies are never mapped onto one another.',
    why: 'The cost is that the same series can carry two different-looking results. That is the point rather than a defect: two rules built for different questions, applied honestly, will sometimes disagree, and a reader is better served seeing both attributed than seeing one silently chosen. Government health spending is the live example, and it appears twice, attributed, in the international section.',
  },

  boundaries: {
    title: 'Boundaries that are never crossed',
    items: [
      'No missing value is ever estimated. Not from a trend, not from a neighbouring measure, not from a press report.',
      'A non-equivalent administrative or survey measure is never substituted for a required input, in either direction.',
      'Fiscal and calendar years, base-year revisions, survey redesigns, successor schemes and eligibility pools stay separate. Growth rates may cross a documented base transition; constant-price levels never join.',
      'A missing comparison is never presented as a performance result, and a section that cannot be filled says so rather than being omitted.',
    ],
  },
}

// Public names for the entries in the acquisition register.
//
// The register keys on machine ids, and rendering those with underscores
// swapped for spaces produced labels like "Pmjay Secc Empanelment" and "Upi
// Volume" — the id showing through a CSS text-transform, not a name. Each
// entry now says what is actually missing, in the words a reader would use.
// `test_every_gap_has_a_public_label` fails if a register entry has no label,
// so a new gap cannot quietly fall back to its slug.
export const GAP_LABELS = {
  nas_quarterly_sectoral: 'Quarterly sector-by-sector national accounts',
  cpi_core: 'Core inflation, excluding food and fuel',
  gnpa_ratio: 'Bad loans as a share of bank lending',
  rbi_cab: 'India’s current account balance, on RBI’s own basis',
  rbi_investment_intentions: 'Private corporate investment intentions',
  rural_real_wages: 'Rural wages adjusted for inflation',
  plfs_labour_disaggregation: 'Employment broken down by sex and by town or village',
  gst_state_collections: 'GST collected in each state',
  nrega_year_end_liabilities: 'Unpaid MGNREGA bills at each year end',
  nrega_fy2014_baseline: 'MGNREGA delivery in FY2014, the year before the comparison starts',
  pmkisan_longitudinal_exclusions: 'PM-KISAN beneficiaries removed or rejected over time',
  pmjay_secc_empanelment: 'PM-JAY’s original eligible population, separated from the 70-plus scheme',
  nfhs6_anaemia: 'Anaemia in children and women, in the latest NFHS round',
  udise_baseline: 'School facilities and enrolment on a comparable FY2015 basis',
  njdg_pendency_panel: 'Court backlog, as a consistent national series',
  parliament_complete_term: 'A complete term of the current Lok Sabha, and ordinances by term',
  upi_volume: 'UPI transaction volumes',
  nas_learning: 'National learning assessments on a comparable basis across rounds',
  prison_occupancy: 'Prison capacity, to set against the number held',
  cic_disposal_vacancies: 'Information-commission case disposal and vacancies over time',
  gst_refund_pendency: 'GST refunds still pending',
  highway_fatalities_per_vkm: 'Road deaths per distance travelled',
  electricity_hours_discom: 'Hours of electricity actually supplied, and distribution losses',
  pmjay_empanelment_oop_link: 'Whether PM-JAY reduced what households pay out of pocket',
  ncap_station_pm25: 'Air quality measured at India’s own monitoring stations',
  cag_action_taken: 'What was done about the audit findings',
  union_debt_stock: 'Total outstanding Union government debt',
  hces_consumption_growth: 'Household consumption growth, comparable across the survey redesign',
  srs_u5mr: 'Under-five mortality, from the Sample Registration System',
  srs_state_vitals: 'Mortality and life expectancy for each state',
  nfhs3_state_tables: 'The 2005-06 NFHS round, broken down by state',
  state_domestic_product: 'Economic output for each state',
  pmkisan_instalment_series: 'PM-KISAN payments instalment by instalment',
  pmjay_annual_utilisation: 'Ayushman Bharat cards and hospital admissions, year by year',
  health_dynamics_text_layer: 'Health facilities and staff, in a machine-readable form',
}

// NARRATIVE_FRAMEWORK Amendment N17 — descriptive financial records on section 1.
//
// These are Reserve Bank tables that no registered question scores, so none of
// them may be a LEVEL_CARD: N2 requires a card to link to the question that
// owns its judgement, and there is no such question. They are a distinct card
// type, flagged as context wherever they appear.
//
// N17 is stricter than N13 in the one place it can afford to be. N13 waived
// N2's position anchor because most survey measures have no comparable earlier
// round. Every measure here has decades of its own past, so the anchor is
// required, not waived.
//
// Nothing below is computed in this layer. The trade balance is derived in
// pipeline/sources/rbi_subscription.py and exported; this file quotes it.
export const FINANCE_CONTEXT = {
  label: 'Reserve Bank record · descriptive context',
  footer: 'A published Reserve Bank record, shown so the page can say where India stands today. No registered question scores it, and it is evidence for no finding on this site.',
}

export const FINANCE_RECORDS = [
  {
    id: 'fiscal_deficit', group: 'Economy', cluster: 'Public finance',
    record: 'series:rbi_fiscal_ratios',
    label: "The Centre's gross fiscal deficit", value: '4.8%', unit: 'of GDP',
    asOf: 'FY2025 accounts', source: 'RBI Handbook of Statistics, Table 237', sourceId: 'rbi_subscription.fiscal_ratios',
    designNote: 'FY2026 is the publisher’s revised estimate (4.4%) and FY2027 its budget estimate (4.3%). Neither is shown here as the latest figure',
    anchorType: 'own_earliest',
    anchor: 'The same deficit was 4.5% of GDP in FY2014.',
    plain: {
      what: 'How much more the central government spent in the year than it raised, set against the size of the economy that has to carry the borrowing.',
      how: 'The Reserve Bank divides the Centre’s gross fiscal deficit for the year by GDP for the same year. Only years the publisher reports as accounts are used; its own revised and budget estimates are labelled and kept separate, because an estimate of a year not yet closed is not a reading of it.',
    },
  },
  {
    id: 'bank_credit_growth', group: 'Economy', cluster: 'Banking and credit',
    record: 'series:rbi_bank_growth',
    label: 'Growth in bank credit', value: '17.1%', unit: 'over the year',
    asOf: 'FY2026', source: 'RBI Handbook of Statistics, Table 232', sourceId: 'rbi_subscription.bank_growth',
    designNote: 'Credit outstanding on scheduled commercial banks’ books, year on year. The publisher moved its reporting date from the last reporting Friday of March to the last day of March from FY2026',
    anchorType: 'own_earliest',
    anchor: 'The same measure grew 13.9% in FY2014, and 11.0% in FY2025.',
    plain: {
      what: 'How much more money banks had lent out by the end of the year than a year earlier.',
      how: 'The Reserve Bank compares the total credit outstanding on scheduled commercial banks’ books at the close of one financial year with the close of the year before. It counts how much was lent, not whether it was repaid or what it was spent on.',
    },
  },
  {
    id: 'gross_npa', group: 'Economy', cluster: 'Banking and credit',
    record: 'series:rbi_asset_quality',
    label: 'Bad loans as a share of bank lending', value: '2.2%', unit: 'of gross advances',
    asOf: 'FY2025', source: 'RBI Handbook of Statistics, Table 50', sourceId: 'rbi_subscription.asset_quality',
    designNote: 'All scheduled commercial banks at end-March. The publisher’s five other bank-group panels are different populations and are in the RBI data explorer',
    anchorType: 'own_earliest',
    anchor: 'The same ratio was 3.8% in FY2014, and peaked at 11.2% in FY2018.',
    plain: {
      what: 'The share of everything the banks have lent out that borrowers have stopped repaying.',
      how: 'Loans classified as non-performing at the end of March, divided by all lending outstanding on the same date. A fall can come from recoveries, from bad loans being written off, or simply from new lending growing faster — so it does not by itself say how carefully banks are lending now.',
    },
  },
  {
    id: 'forex_reserves', group: 'Economy', cluster: 'External economy',
    record: 'series:rbi_forex_weekly',
    label: 'Foreign-exchange reserves', value: 'US$707.0 billion', unit: 'held',
    asOf: 'Week ending 7 August 2026', source: 'RBI Weekly Statistical Supplement, Table 2', sourceId: 'rbi_subscription.reserves',
    designNote: 'Reported weekly · foreign currency assets, gold, Special Drawing Rights and the reserve position at the IMF',
    anchorType: 'own_earliest',
    anchor: 'The same reserves stood at US$293.1 billion in the first week of January 2014.',
    plain: {
      what: 'The store of foreign currency and gold the Reserve Bank holds to pay for imports and to steady the rupee when it moves sharply.',
      how: 'Reported every week in US dollars. Movement from one week to the next mixes money actually arriving with the effect of exchange rates and the gold price changing what the existing holdings are worth, so a rise is not always an inflow.',
    },
  },
  {
    id: 'trade_balance', group: 'Economy', cluster: 'External economy',
    record: 'series:rbi_merchandise_trade',
    label: 'Merchandise trade balance', value: '−US$28.3 billion', unit: 'in the month',
    asOf: 'May 2026', source: 'RBI Handbook of Statistics, Table 193', sourceId: 'rbi_subscription.merchandise_trade',
    designNote: 'Goods only · services are not counted here · monthly and not seasonally adjusted',
    anchorType: 'own_earliest',
    anchor: 'The same month a year earlier the gap was US$22.6 billion. In May 2014 it was US$11.0 billion.',
    plain: {
      what: 'The gap between what India sold abroad and what it bought from abroad during the month, counting goods only.',
      how: 'Merchandise exports less merchandise imports in US dollars, from the Reserve Bank’s monthly oil and non-oil series, with the subtraction done in the data layer rather than on this page. Services, which India sells more of than it buys, are not in this figure, so it is not the whole picture of what India earns abroad.',
    },
  },
  {
    id: 'foreign_investment', group: 'Economy', cluster: 'External economy',
    record: 'series:rbi_foreign_investment',
    label: 'Foreign investment coming in', value: 'US$22.8 billion', unit: 'in the year',
    asOf: 'FY2023 — the publisher has not extended this table since',
    source: 'RBI Handbook of Statistics, Table 143', sourceId: 'rbi_subscription.foreign_investment',
    designNote: 'Direct investment plus portfolio investment. This is the oldest reading on the page and is shown with its own date rather than dropped',
    anchorType: 'own_earliest',
    anchor: 'The same total was US$26.4 billion in FY2014.',
    plain: {
      what: 'Money brought into India from abroad during the year, both to own and run businesses here and to buy shares and bonds.',
      how: 'The Reserve Bank adds direct investment to portfolio investment for the financial year. The table it comes from has not been extended for three years, and the Bulletin series that might have replaced it stops even earlier, so this reading is deliberately older than everything else on the page.',
    },
  },
]

export const LEVEL_ANCHOR_LABELS = {
  own_earliest: 'Against its own past',
  within_release: 'Within the same release',
  peers: 'Against peer economies',
  external: 'Against a published reference',
}

export const INDIA_TODAY = {
  eyebrow: 'Section 1',
  title: 'Where does India stand today?',
  standfirst: 'The most recent published value for a set of national measures, each with the date it refers to and the source that published it. These are levels, not results: a level says where something stands, not whether it improved, and nothing on this page is a judgement.',
  // `{count}` and `{groups}` are filled from LEVEL_CARDS at render time, so the
  // page cannot claim a number of measures it no longer carries. Rewritten
  // 2026-08-02: the three notes opened with two rules about what this section
  // refuses to do, before the reader had seen a single measure. The refusals are
  // still here — they are the §3.2 contract — but they now come after a
  // description of what is actually on the page.
  contentsNote: '{count} measures across {groups} areas of national life. Each card gives the latest value published for that measure even when a source has changed design, plus its exact date, source and a plain description of what it counts.',
  anchorNote: 'Every card in the numbered sections below is placed: it sits beside the same measure earlier in its own series, a comparable breakdown within the same release, India’s position against the six peer economies, or a published external reference. The survey measures at the foot of the page are the exception, and they are set apart and labelled for that reason — the survey did not word most of them the same way twice, so there is nothing honest to place them against.',
  judgementNote: 'Nothing on this page traces a measure over time or says whether it improved — that is deliberate. How a measure has moved since 2005 is section 2, and whether the evidence supports a conclusion about it belongs to the registered question behind each card. Both are one link away.',
}

// The long record — the second reference page (Amendment N8, 2026-08-01).
//
// Four series from the Reserve Bank's Handbook that reach far further back than
// this site's narrative period and that no registered rule reads. They were
// ingested, catalogued and displayed nowhere.
//
// The contract is the reason this page is allowed to exist at all. It computes
// NOTHING — no average, no growth rate, no ratio, no peak or trough, not even
// over the span it shows. Every figure is RBI's published value for that year.
// It makes no directional claim: no measure here is called rising, falling,
// high or low. And it shows no series any rule scores, so no evidence appears
// on the site in two voices. `test_the_long_record_computes_nothing` enforces
// all three.
//
// `note` is the only interpretive field, and it is restricted to what a reader
// needs in order to read the axis at all — what the measure counts, and where
// the series is discontinuous. It never characterises the shape of the line.
export const LONG_RECORD = {
  eyebrow: 'Reference',
  title: 'The long record, before this site begins',
  standfirst: 'This site’s narrative period starts in 2005. Some of the official series behind it start much earlier — the Reserve Bank publishes bank deposits from 1966 and foreign exchange reserves from 1968 — and those years exist whether or not anything here is measured against them. This page shows them.',
  rules: [
    ['Nothing on this page is scored', 'No registered question and no period comparison reads any series shown here. Nothing on this page contributes to a finding anywhere else on the site, and no finding elsewhere depends on it.'],
    ['Nothing on this page is calculated', 'There is no average, no growth rate and no comparison of one year with another — not even across the years shown. Every figure is the Reserve Bank’s own published value for that year, drawn as published.'],
    ['It describes nothing', 'The notes say what each measure counts and where a series breaks. They do not say whether a line is high, low, improving or worsening: that is a judgement, and judgements on this site belong to the questions in By domain.'],
  ],
  boundaryNote: 'The vertical marker on each chart is FY2005, where this site’s narrative period begins. Everything to its left is published record that no rule on this site scores.',
  charts: [
    {
      id: 'forex',
      title: 'Foreign exchange reserves',
      unit: 'US$ million',
      source: 'RBI Handbook of Statistics, Table 147',
      what: 'What the Reserve Bank holds in assets it can use to settle obligations abroad — foreign currency, gold, and India’s position at the IMF. It is what the country can draw on to pay for imports and meet external debts when it cannot earn the currency quickly enough.',
      note: 'Reported in US dollars, which is how reserve adequacy is discussed internationally. RBI also publishes the same components in rupees; the two are not a conversion of one another at any single rate, because the rupee series also moves with the exchange rate.',
    },
    {
      id: 'inr',
      title: 'The rupee against the US dollar',
      unit: '₹ per US$',
      source: 'RBI Handbook of Statistics, Table 135',
      what: 'How many rupees one US dollar bought, averaged across the year. It is the price of the dollar, so a larger number means each rupee buys less abroad — which changes what imports cost and what exports earn.',
      note: 'Calendar years, not financial years — this is the one chart on the page that is, because that is how RBI publishes it. Annual averages of daily rates, so the within-year range is not visible.',
    },
    {
      id: 'debt',
      title: 'Government liabilities as a share of GDP',
      unit: '% of GDP',
      source: 'RBI Handbook of Statistics, Table 239',
      what: 'What the Centre and the states owe, each measured against the size of the economy that has to service it. The combined line is not the two added together: it removes what one level of government owes the other.',
      note: 'Each year’s ratio uses the GDP measure current when it was published, so the series spans successive changes of national-accounts base rather than being restated on one. It is comparable with official reporting of the time; reading a level in one decade directly against a level in another is bridged, not direct. The Centre-only line is also published elsewhere on this site under the question that scores the debt-servicing burden, which is where a judgement about it belongs.',
    },
    {
      id: 'deposits',
      title: 'Deposits with scheduled commercial banks',
      unit: '₹ crore, log scale',
      source: 'RBI Handbook of Statistics, Table 44',
      what: 'The money households and businesses hold in bank accounts. Demand deposits are the balances that can be withdrawn at any time; time deposits are those committed for a fixed term.',
      note: 'Drawn on a logarithmic axis, where equal vertical distances are equal proportional changes rather than equal rupee amounts. On a normal axis sixty years of a growing nominal rupee series is a single upward stroke with everything before 2000 flat against the floor. These are rupees of the day and are not adjusted for inflation, so most of the rise is prices and population rather than anything else.',
    },
  ],
  closing: 'If you want to know whether any of this got better or worse, this is not the page that answers it. The site’s findings, each with the rule it was tested against, are in By domain.',
}

// Method & sources — the reference page outside the seven-section spine.
//
// Reviewed 2026-08-01 against a simple test: can a reader who lands here work
// out what every element of a question card means? Four could not. The five
// result words were listed as four (the fifth, added under Amendment 26, was
// never added here). Confidence was shown on every card and defined nowhere.
// The counter-metric — the single most unusual thing this site does — was
// unexplained. And the evidence panel's "6 of 8 required evidence · 2 of 2
// critical inputs" was machinery with no key. All four are below.
export const METHOD = {
  resultsIntro: 'Five words, and no others. Each is the output of a rule written down before the answer was known, and each says something about the evidence rather than about a government.',
  // Keyed by the stored result value so this cannot fall out of step with
  // RESULT_LABELS or with the set of values the analysis can produce.
  resultMeanings: {
    Supported: 'The registered numerical condition was met. It does not mean the level is good — a measure can improve and still sit far from where it should be.',
    'Partially supported': 'The parts of the rule disagreed. Most rules here are conjunctive: they ask two or three things at once, and this is what it is called when the answers differ.',
    'Not supported': 'The complete comparable evidence was assembled and the registered condition was not met.',
    'Broadly unchanged': 'The measure ended inside the band the rule itself registered as too small to call a movement. It is a finding, not a gap — and it is not a claim of stability, because a measure can end where it began having travelled a long way in between.',
    'Data insufficient': 'A required input is missing, a period is incomplete, or two figures measure different populations. This is a limit on the evidence and never a judgement of performance, and it is never counted as a poor result.',
  },
  confidence: {
    title: 'What the confidence rating means',
    intro: 'Confidence describes how much independent evidence stands behind a finding. It is not a probability, and it is not a measure of how carefully the analysis was done — a single authoritative source is capped at Medium no matter how good it is.',
    items: [
      ['High', 'At least two independent kinds of source agree. Independent means genuinely different measurement systems — a continuous administrative count and a household survey, for instance — not two publications compiled from the same underlying accounts.'],
      ['Medium', 'One kind of source. The figure can be entirely authoritative and still have nothing to check it against. This is the most common rating here, and it is a statement about what India publishes rather than about the measure.'],
      ['Low', 'A change of method or a reconstruction sits inside an input the finding depends on. The three employment questions are the only Low findings on this site: their comparison crosses the 2017-18 replacement of one labour-force survey by another, and no bridge across it exists.'],
    ],
  },
  counterMetric: {
    title: 'Why every finding shows a second number that argues with it',
    body: 'Each scored question publishes a counter-metric beside its headline: a measure chosen in advance to show the strongest thing that can be said against the headline reading. It is registered with the rule, before the answer is known, so it cannot be selected afterwards to soften or sharpen a result. It does not change the finding, and it is not a second finding — it is there so that a single favourable number is never the last word on a question.',
  },
  panel: {
    title: 'How to read the evidence panel on a question',
    intro: 'Every question card carries the same panel. It is the audit trail behind the sentence at the top of the card.',
    items: [
      ['Required evidence', 'Each question registers the inputs it needs before any of them is looked at. This counts how many of those are actually present and usable, so a high-coverage finding and a thin one cannot look alike.'],
      ['Critical inputs', 'Some inputs are load-bearing: without them the question cannot be answered at all, however much of the rest exists. A question with an incomplete critical input never receives a firm answer, even when its coverage looks high.'],
      ['Latest evidence', 'The period the newest usable observation refers to, and whether it falls inside the freshness window the question registered in advance.'],
      ['Responsibility', 'How directly the outcome sits within the Union government’s control. It is context for reading the finding, and it forms no part of the test.'],
    ],
  },
  attribution: {
    title: 'What these findings do not say',
    body: 'Nothing here attributes an outcome to a government, a party or a policy. A measure moving after 2014 is not evidence that something done after 2014 caused it: prices, weather, global demand, state governments, earlier decisions and the passage of time all act on the same series. What this site establishes is what the published record shows and how reliably it shows it. Reading a cause into that is a further step, and it is the reader’s to take.',
  },
  furtherReading: 'Where a question could not be answered, why, and what would fix it, is set out in full under Data gaps — including which findings survive being computed a different way.',
}

export const PILLAR_LABELS ={ economy: 'Economic performance', schemes: 'Flagship schemes', social: 'Social development', governance: 'Governance', environment: 'Environment and resilience' }
export const RESULT_LABELS = { Supported: 'Evidence supports this', 'Partially supported': 'Mixed evidence', 'Not supported': 'Evidence does not support this', 'Broadly unchanged': 'Little or no change', 'Data insufficient': 'Not enough comparable data' }
export const GLOSSARY = {
  'Administrative data': 'Records produced while a programme or institution operates.',
  'Survey estimate': 'A population estimate derived from a documented sample.',
  'Real wage': 'A wage adjusted for changes in prices.',
  'Fiscal deficit': 'The gap between government spending and non-borrowed receipts.',
  'Base-year revision': 'A statistical update that changes the reference structure used to measure output or prices.',
  'Confidence interval': 'A published range expressing uncertainty around an estimate.'
}

export const PUBLIC_CONTENT = {
  E1: {
    question: 'Has economic growth kept pace with the previous decade?',
    what: 'Compares India’s average annual real GDP growth before and after FY2014, using official growth rates.',
    why: 'Economic growth affects incomes, jobs, tax revenue and the resources available for public services.',
    lookingFor: 'Post-FY2014 growth that is at least as high as the FY2005–FY2014 average. The two exceptional COVID years are shown separately.',
    baseline: 'The FY2005–FY2014 decade, when official real GDP growth averaged 6.8% a year.',
    result: 'Yes, narrowly. Growth averaged 7.0% a year after FY2014 once the two COVID-disrupted years are excluded, against 6.8% in the previous decade. Including those two years lowers the later average to 6.1%.',
  },
  E2: {
    question: 'Has public spending shifted towards long-term investment while deficits stayed on track?',
    what: 'Tracks the share of Union government spending used for capital investment and compares fiscal-deficit outcomes with Budget targets.',
    why: 'Capital spending can create long-lived assets, but it must be considered alongside borrowing and recurring obligations.',
    lookingFor: 'A sustained rise in capital spending and fiscal deficits that do not exceed the original Budget estimate.',
    baseline: 'FY2020, the year before the investment push, when 19.4% of Union spending was effective capital expenditure. Deficit outcomes are judged against each year’s own Budget target.',
    result: 'Yes on both counts. Capital spending’s share rose from 19.4% to 28.5% of total spending, and the audited fiscal deficit met or bettered the original Budget target in all four assessed years. Interest costs remained a major constraint on the budget.',
  },
  E3: {
    question: 'Are more workers and businesses entering formal systems?',
    what: 'Looks at GST registrations, EPFO payroll records and the share of workers in regular salaried employment.',
    why: 'Formal systems can improve worker protection, access to finance and the government’s ability to collect revenue—but registrations alone do not prove better jobs.',
    lookingFor: 'All three independent indicators moving in the same positive direction over comparable periods.',
    baseline: 'FY2018, the first year all three indicators are comparable: 66.5 lakh GST taxpayers, about 61 lakh annual EPFO payroll additions and regular salaried work at 22.8% of employment.',
    result: 'No—the three measures do not tell one consistent formalisation story. GST registrations more than doubled to 1.51 crore and EPFO payroll additions roughly doubled, but the household-survey share of regular salaried work slipped from 22.8% to 21.7%. Registrations rose; the measured quality of jobs did not.',
  },
  E4: {
    question: 'Are rural wages keeping pace with growth in average income?',
    what: 'Compares official rural wage rates for agricultural and non-agricultural work with rural consumer prices, and sets that against growth in income per person.',
    why: 'GDP can grow even when wages buy little more than before. Real wages provide a more direct view of living standards for workers.',
    lookingFor: 'Wages growing faster than rural prices, at a pace reasonably close to the growth of average incomes.',
    baseline: 'FY2015 levels: about ₹225 a day for agricultural work and ₹238 for non-agricultural work, and rural prices that year. The pace benchmark is real income per person, which grew 4.9% a year over the same period.',
    result: 'No. Rural wages roughly kept pace with rural prices—real growth of about 0.9% a year for agricultural work and 0.3% for non-agricultural work—but income per person grew about 4.9% a year. Purchasing power held its ground; wages did not keep pace with average income growth.',
  },
  E7: {
    question: 'Is the government’s debt-servicing burden staying manageable as it borrows and spends more?',
    what: 'Tracks how much of the Union government’s revenue goes to interest payments, and how much tax it raises relative to the size of the economy, using audited budget accounts.',
    why: 'More borrowing is sustainable only if interest costs stay affordable and the tax base keeps up; otherwise debt crowds out spending on public services.',
    lookingFor: 'Interest payments staying close to their FY2020 share of revenue, and a tax-to-GDP ratio that holds or rises. The two COVID years are shown separately.',
    baseline: 'FY2020, the year before the borrowing surge: interest payments took 36.3% of revenue receipts and net tax revenue was 6.7% of GDP.',
    result: 'Yes, on the registered servicing test. Interest payments were 36.7% of revenue receipts in FY2025, barely above 36.3% in FY2020—after spiking to 41.6% in FY2021—and net tax revenue rose to 7.6% of GDP. The balancing measure is now India’s own Centre-only debt series: total liabilities were 56.8% of GDP in FY2025, above 52.5% in FY2020 and 52.2% in FY2014. The servicing burden held, but on a larger debt stock.',
  },
  E5: {
    question: 'Are as many people working, or looking for work, as before 2014?',
    what: 'The share of everyone aged 15 and above who is either working or looking for work, and the share actually in work — compared with where those shares stood in 2011-12 and in 2004-05.',
    why: 'It is the most basic measure of whether an economy is drawing people into work. A country can grow while the share of its adults in the labour market shrinks, and for two decades that is what India\u2019s record shows.',
    lookingFor: 'Both measures back at or above their 2004-05 levels. They are compared against 2011-12 as well, because that is the last reading before 2014.',
    baseline: 'Two reference rounds the government publishes on the same page: 2011-12, when 55.9% of people aged 15+ were in the labour force, and 2004-05, when 63.7% were.',
    result: 'Yes against 2011-12, no against 2004-05. Participation is 60.1% and employment 58.2%, both clearly above their 2011-12 levels of 55.9% and 54.7% \u2014 and both still below 2004-05, when they were 63.7% and 62.2%. The rise since 2017-18 is real and large. It has not finished undoing the fall that came before it.',
  },
  E11: {
    question: 'Is a bigger share of workers in regular salaried jobs than before 2014?',
    what: 'The share of workers who hold a regular wage or salaried job \u2014 rather than working for themselves or as casual labour \u2014 in the four groups the survey publishes on a long run: rural and urban, women and men.',
    why: 'A salaried job is the kind most likely to come with a contract, paid leave and social security. How many people hold one is a different question from how many people work at all.',
    lookingFor: 'The salaried share higher in 2023-24 than in 2011-12 in all four groups.',
    baseline: '2011-12: 10.0% of rural men, 5.6% of rural women, 43.4% of urban men and 42.8% of urban women were in regular salaried work.',
    result: 'Yes, in all four groups. Rural men went from 10.0% to 15.8%, rural women 5.6% to 7.8%, urban men 43.4% to 46.8% and urban women 42.8% to 49.4%. Read it with the figure beside it: the all-India salaried share still fell, from 22.8% to 21.7%, because employment shifted towards the groups where salaried work is rarest.',
  },
  E12: {
    question: 'Do salaried jobs come with more security than before 2014?',
    what: 'Among people in regular salaried work outside farming, the share who have no written contract, no paid leave, and no social-security benefit such as a provident fund or pension.',
    why: 'Whether a job is secure is not the same as whether it exists. These three are what separate a job that can be ended without notice from one that cannot.',
    lookingFor: 'All three of those shares lower in 2023-24 than in 2011-12 \u2014 fewer workers without a contract, without leave, without cover.',
    baseline: '2011-12: 64.7% of salaried employees had no written contract, 50.0% no paid leave and 55.4% no social-security benefit.',
    result: 'Yes, on all three measures. Employees with no written contract fell from 64.7% to 58.0%, with no paid leave from 50.0% to 47.3%, and with no social security from 55.4% to 53.4%. All three improved, and all three remain close to half. The question also describes only the 21.7% of workers who are salaried employees outside farming.',
  },
  E6: {
    question: 'Are wages keeping pace with the cost of essentials?',
    what: 'Compares how fast the prices of four essentials — food, fuel and light, health and education — rose against general inflation, and whether rural wages kept up with each of them.',
    why: 'A headline inflation figure can look moderate while the things households cannot avoid buying rise much faster. What matters for living standards is whether pay keeps up with the cost of necessities.',
    lookingFor: 'Essential costs rising no faster than general inflation, and wages growing at least as fast as every one of those essentials.',
    baseline: 'FY2015 price levels for each item (2012=100 official index) and an agricultural wage of about ₹225 a day.',
    result: 'Yes, narrowly, on whether wages kept pace with the four measured essentials. Agricultural pay rose from about ₹225 to ₹398 a day and still grew about 0.3% a year after health-cost inflation, the toughest test. But the price-side warning is clear: health rose 72% and food 63% against 62% general inflation. Housing is excluded because the official series is urban-only.',
  },
  S1: {
    question: 'Did MGNREGA provide work when households asked for it—and was funding adequate?',
    what: 'Compares households asking for work, receiving an offer and actually working, together with funds, expenditure and unpaid liabilities.',
    why: 'MGNREGA is a legal employment guarantee. Delivery depends on both access to work and timely, adequate funding.',
    lookingFor: 'Only a small gap between registered demand and work offered, plus consistent year-end evidence that unpaid liabilities were manageable.',
    baseline: 'Each year’s own registered household demand for work, FY2015–FY2025. Funding adequacy would be judged against unpaid liabilities at each year end.',
    result: 'On access, the data are clear: work offers tracked registered demand in every year, with the largest annual shortfall below 1% of households that asked. On funding, a consistent annual series of unpaid year-end liabilities is missing, so that half of the question stays open. Registered demand may also understate real demand where workers were delisted.',
  },
  S2: {
    question: 'Is PM-KISAN reaching the farming households it is intended to support?',
    what: 'Compares PM-KISAN beneficiaries with the official Survey of Agricultural Households nationally and across matched states.',
    why: 'Large differences can point to uneven reach, but the survey population and programme eligibility are not exactly the same.',
    lookingFor: 'Beneficiaries compared with the programme-eligible cultivable-landholding farmer-family population, after applying the scheme’s exclusions.',
    baseline: 'No eligibility-matched national or state denominator has been obtained. The 2019 survey’s 9.31 crore agricultural households are a broader population.',
    result: 'No conclusion is supportable yet. The dated 19th-installment table lists 9.88 crore beneficiaries, while the 2019 survey estimates 9.31 crore agricultural households, but those are not the same population: PM-KISAN applies landholding and exclusion rules. The state ratios are descriptive only and cannot establish reach, under-coverage or leakage.',
  },
  S3: {
    question: 'Are PM-JAY cards translating into hospital care across states?',
    what: 'Examines eligibility, cards issued, hospital admissions and empanelled hospitals across states.',
    why: 'A card is an administrative output; the public benefit depends on eligible people being able to use hospital care.',
    lookingFor: 'Admissions compared with a consistent eligible population, separated by the original SECC pool, state expansions and the newer 70+ pool.',
    baseline: 'Each state’s eligible population should anchor this comparison, but the published totals mix three different eligibility pools, so a fair baseline cannot yet be fixed.',
    result: 'What the available totals suggest: states with more cards do record more hospital admissions, and the five largest states account for 47% of all admissions. But because the totals mix three eligibility groups, they cannot be turned into fair state-by-state utilization rates—so no verdict is drawn.',
  },
  D1: {
    question: 'Do household surveys confirm the access reported by government schemes?',
    what: 'Places administrative claims for electricity, LPG, water and sanitation beside the closest household-survey measures.',
    why: 'A connection recorded by a programme does not always mean that a household has or regularly uses the service.',
    lookingFor: 'Comparable definitions and small gaps between administrative coverage and independently surveyed household access or use.',
    baseline: 'Each scheme’s own official coverage claim per service, checked against the NFHS household surveys (2019–21 and 2023–24 rounds).',
    result: 'No service has a definitionally valid administrative-versus-survey subtraction. Electricity differs by denominator and date; LPG compares connection density with primary-fuel use; sanitation compares rural programme coverage with household-reported improved-facility use; and water compares tap connections with a broader improved-source measure. The values are shown side by side, but no gap or verdict is computed.',
  },
  D2: {
    question: 'Are child and women’s nutrition outcomes improving?',
    what: 'Tracks stunting, wasting, underweight and anaemia across successive National Family Health Surveys.',
    why: 'Nutrition measures whether economic and service improvements are translating into better health, especially for children and women.',
    lookingFor: 'Broad improvement across all five measures, with lower prevalence over time.',
    baseline: 'The pace of improvement between NFHS-4 (2015-16) and NFHS-5 (2019-21) for each of the five measures.',
    result: 'Every measure NFHS-6 publishes improved, but not at the same pace, and pace is what this question asks about. Child stunting fell from 35.5% to 29.3%—improving more than twice as fast as in the previous survey gap. Underweight barely moved, from 32.1% to 31.8%, and wasting from 19.3% to 19.0%; both had been improving several times faster before. Wasting is close to where NFHS-3 found it in 2005-06 (19.8%). And the survey dropped both required anaemia measures—which had worsened between NFHS-4 and NFHS-5—so the five-measure verdict cannot be completed in either direction.',
  },
  E9: {
    question: 'Are the gains from growth reaching people evenly?',
    what: 'Looks at two different things: how unevenly household spending is spread (the Gini measure, for rural and urban India separately), and the share of people counted as poor on several measures at once — nutrition, schooling, cooking fuel, sanitation and similar.',
    why: 'An economy can grow while the gains collect at the top. These two measures ask whether the gains spread out and whether fewer people are living with several deprivations at once.',
    lookingFor: 'Spending inequality not rising, and the multidimensional poverty count falling.',
    baseline: 'The 2022-23 consumption survey for inequality (0.266 rural, 0.314 urban) and the 2015-16 poverty count of 24.85%.',
    result: 'No decade-wide conclusion is supportable. The available short-window indicators moved favourably—consumption inequality fell from 2022-23 to 2023-24, and multidimensional poverty fell from 24.85% in 2015-16 to 14.96% in 2019-21—but neither covers the full post-FY2014 window. The older consumption survey is not comparable across its redesign, and no newer poverty round is available. Income and wealth inequality are not measured here.',
  },
  E10: {
    question: 'Is more of the Centre’s tax revenue coming from income and profits, or from what people buy?',
    what: 'Splits the Union government’s tax revenue into direct taxes — income tax and corporation tax, paid on earnings — and indirect taxes such as GST, excise and customs, which are charged on goods and services.',
    why: 'Indirect taxes are charged at the same rate regardless of income, so they take a larger share of a lower-income household’s budget. The balance between the two is one signal of how the tax system is weighted.',
    lookingFor: 'The direct-tax share moving materially — by more than 2 percentage points either way — from its FY2014 level.',
    baseline: 'FY2014, when direct taxes were 55.9% of the Centre’s net tax revenue.',
    result: 'Little or no change. Direct taxes were 55.9% of the Centre’s net tax revenue in FY2014 and 56.3% in FY2025 — a 0.4-point difference, well inside the 2 points this rule treats as too small to read as a shift either way. That is a finding, not a missing answer: the endpoints are materially similar. It is not the same as saying the path held steady, though — the direct share dropped to 47.3% in FY2017 and 40.9% in FY2021 before returning, and the full year-by-year record is shown below. This measures the Centre’s tax composition, not who ultimately bears the tax burden, and excludes state taxes.',
  },
  D3a: {
    question: 'Are children reaching and staying in school?',
    what: 'Tracks the share of higher-secondary-age children actually enrolled at that level, from official school records.',
    why: 'Enrollment at the senior level is where children are most likely to drop out, so it shows whether earlier gains hold.',
    lookingFor: 'Higher-secondary enrollment rising from a comparable FY2015 starting point.',
    baseline: 'A comparable FY2015 school-records figure, which has not been obtained.',
    result: 'Official records put the higher-secondary gross enrolment ratio at 57.9% in 2023-24. Gross enrolment counts enrolled students of any age against the official-age population, so it cannot be inverted into a dropout or out-of-school share. Without a comparable FY2015 figure there is no way to score the direction.',
  },
  D3b: {
    question: 'Do schools have the facilities to teach in?',
    what: 'Combines three official school-record measures — working electricity, a working girls’ toilet, and internet access — into one facilities measure.',
    why: 'Facilities are what makes a school usable day to day, and connectivity increasingly shapes what can be taught.',
    lookingFor: 'The three facilities together improving from a comparable FY2015 starting point.',
    baseline: 'A comparable FY2015 school-records figure, which has not been obtained.',
    result: 'In 2023-24, 91.8% of schools had working electricity and 97.2% a working girls’ toilet, but only 53.9% had internet access. These are current levels only: without a comparable FY2015 figure the direction cannot be scored, so the question cannot be answered yet.',
  },
  D3c: {
    question: 'Are rural learning outcomes improving?',
    what: 'Uses an independent household survey of rural children to measure whether Standard V children can read a Standard II text and do division.',
    why: 'Enrollment and facilities do not show whether children are actually learning; this is measured independently of the school system.',
    lookingFor: 'Both reading and arithmetic at or above their 2014 levels.',
    baseline: '2014 rural learning levels — 48.0% of Standard V children reading a Standard II text and 26.1% doing division.',
    result: 'Both measures are at or above 2014: reading 48.8% versus 48.0%, arithmetic 30.7% versus 26.1%. Read this narrowly. The test asks only that outcomes have not declined, and reading gained under one percentage point in a decade, having fallen to 42.8% in 2022 before recovering. About half of rural Standard V children still cannot read a Standard II text.',
  },
  D4: {
    question: 'Are fewer mothers and infants dying, and is basic care reaching more people?',
    what: 'Tracks five health outcomes against where they stood around 2014: infant deaths, maternal deaths and life expectancy from the civil registration sample, plus hospital births and full child vaccination from household surveys.',
    why: 'Survival and basic care coverage are the clearest tests of whether health spending and infrastructure are actually reaching people — and they are measured by two systems independent of the ministries that run the programmes.',
    lookingFor: 'At least four of the five measures improving on their 2014-era starting points.',
    baseline: 'Infant mortality of 39 per 1,000 live births (2014), maternal mortality of 130 per 100,000 (2014-16), life expectancy of 67.9 years (2010-14), and NFHS-4 levels of 78.9% institutional births and 62.0% full vaccination.',
    result: 'Yes, on all five measures. Infant mortality fell to 24 per 1,000 (2024), maternal mortality to 87 per 100,000 (2022-24), and life expectancy rose to 70.6 years (2020-24) despite the COVID years sitting inside that window. Hospital births reached 90.6% and full child vaccination 82.6% by NFHS-6 (provisional). The registered counter-point: infant mortality is now falling by 1.5 points a year since 2014 against 2.1 before it — so progress continued but did not accelerate.',
  },
  D5: {
    question: 'Are men and women living longer at the same rate?',
    what: 'Compares how fast life expectancy at birth rose for men and for women after 2014 with how fast it rose in the preceding decade, and tracks the gap between them.',
    why: 'A rise in the national average can hide one group falling behind. Life expectancy is the single broadest measure of survival, and whether a gain is shared is a different question from whether it happened.',
    lookingFor: 'Life expectancy rising for both sexes, and rising at least as fast as it did before 2014, with the gap between them not widening faster than before.',
    baseline: 'The 2004–14 decade, when male life expectancy rose 3.6 years and female life expectancy 4.4 years, and the gap between them widened from 2.4 to 3.2 years.',
    result: 'Partly. Both are living longer, but both gained more slowly than in the previous decade — men 2.3 years against 3.6, women 3.2 against 4.4 — and the gap between them kept widening. Read the path rather than the endpoints: after 2014 the gap first narrowed, to 2.5 years by the window ending 2018, and only then widened to 4.1 years, its widest in the published series. Ending the comparison before the pandemic reverses two of the three tests without changing the answer.',
  },
  D6: {
    question: 'Is the government spending more on health, and is it catching up with comparable countries?',
    what: 'Tracks government spending on health as a share of the economy, and sets India’s increase against the same six comparison countries used elsewhere on this site.',
    why: 'Public health spending is what pays for hospitals, staff, medicines and insurance. It is the money going in — not proof of what comes out, which the mortality and survival questions test separately.',
    lookingFor: 'Spending rising faster than it did before 2014, and rising at least as fast as the typical comparison country over the same years.',
    baseline: 'The 2004–14 decade, when government health spending rose from 0.72% to 0.86% of GDP — a gain of 0.13 points across ten years.',
    result: 'Partly. Spending rose 0.45 points of GDP between 2014 and 2023, more than three times the previous decade’s gain, so on its own history India is clearly doing more. But the six comparison countries rose by 0.53 points at the midpoint over the same years, so India is not catching up. And the level is the harder fact: at 1.30% of GDP India spends the second-lowest share of the seven, against a middle value of 2.71%, and slightly below the average for lower-middle-income countries.',
  },
  D7: {
    question: 'Are more households covered by health insurance, and did the increase reach villages?',
    what: 'Tracks the share of households where at least one member is covered by any health insurance or financing scheme, from the 2015-16 survey round to 2023-24, and compares the rural increase with the urban one.',
    why: 'A hospital bill can undo years of savings. Whether cover reached rural households, not just urban ones, decides who carries that risk.',
    lookingFor: 'Coverage rising nationally, and the rural increase at least as large as the urban one.',
    baseline: 'The 2015-16 survey round, when 28.7% of households reported any member covered — 28.2% in towns and 29.0% in villages.',
    result: 'Yes, on both counts. Coverage more than doubled, from 28.7% to 60.2% of households, and the rural rise was the larger one: villages went from 29.0% to 62.0% while towns went from 28.2% to 56.4%. Read it narrowly. This is what households say about being covered by any scheme, public or private — not whether they used it, and not financial protection: out-of-pocket payments were still 43.4% of all health spending in 2022-23, up from 39.4% the year before. It counts a household as covered if any one member is, so it is an upper bound on how many people are covered, and it is not a measure of PM-JAY.',
  },
  D8: {
    question: 'Did household reliance on government health facilities increase?',
    what: 'Tracks the share of households whose members do not generally use a government health facility across NFHS-3, NFHS-4 and NFHS-5. It separately shows the reasons reported by non-user households.',
    why: 'A household survey can show whether government facilities became a more usual source of care. It can also show which access and experience barriers non-users themselves report, without treating those perceptions as clinical-quality scores.',
    lookingFor: 'The share not generally using a government facility falling by more than 5 percentage points from NFHS-3 to the latest available comparable round.',
    baseline: 'NFHS-3 (2005-06), when 65.6% of households said their members did not generally use a government health facility.',
    result: 'Yes. The non-use share fell to 55.1% in NFHS-4 and 49.9% in NFHS-5, a 15.7-point decline from 2005-06. This means reported reliance increased; it does not show that clinical quality improved. Among the shrinking group of non-user households, reported poor quality and lack of a nearby facility declined, but long waiting time rose from 24.8% to 45.7%, inconvenient timing from 13.1% to 25.3%, and personnel absence from 9.2% to 15.0%. These reasons are conditional and multiple-response, so they do not sum to 100%. NFHS-6 has not published a comparable endpoint.',
  },
  G1: {
    question: 'Are key public institutions reducing vacancies and backlogs?',
    what: 'Tracks vacancies in the judiciary and police alongside pending appeals and complaints at the Central Information Commission.',
    why: 'Institutions cannot deliver timely justice, policing or information access without adequate capacity.',
    lookingFor: 'Improvement in at least two of the three indicators using definitions that remain comparable over time.',
    baseline: 'The earliest comparable levels: a 23.2% combined judicial vacancy rate in 2014 and 37,323 pending CIC appeals and complaints in 2015.',
    result: 'Yes on two of three indicators: the judicial vacancy rate fell from 23.2% to 21.0%, and pending CIC appeals and complaints fell from 37,323 to 32,611. A comparable current police-vacancy measure remains unavailable and is not inferred from a differently defined series.',
  },
  G2: {
    question: 'Is Parliament giving proposed laws enough scrutiny?',
    what: 'Looks at sitting days, committee examination of bills and ordinances across parliamentary terms.',
    why: 'Time for debate and committee review can improve law-making and public accountability.',
    lookingFor: 'Complete term-level evidence showing that scrutiny has been maintained rather than reduced.',
    baseline: 'The 15th and 16th Lok Sabha records: 71% and 27% of bills referred to committees, plus their sitting-day and ordinance rates.',
    result: 'On the one complete measure, committee referral of bills fell from 71% (15th) and 27% (16th) to 16% in the 17th Lok Sabha—a clear decline in that form of scrutiny. A full verdict also needs sitting-day and ordinance comparisons and the still-incomplete 18th term, so the overall question stays open.',
  },
  G3: {
    question: 'Has India’s governance performance improved relative to similar countries across the two decades?',
    what: 'Compares India with six peer countries on the World Bank’s six Worldwide Governance Indicators.',
    why: 'Peer comparison helps separate India-specific change from wider regional or global movement.',
    lookingFor: 'India’s shift from its 2005–14 average to its 2015–24 average matching or exceeding the peer-median shift on at least four of the six governance dimensions.',
    baseline: 'The 2005–14 average score on each World Bank governance dimension, for India and the six peer countries (China, Indonesia, Vietnam, Bangladesh, Brazil, South Africa).',
    result: 'Yes—India’s decade-average shift matched or exceeded the peer median on four of six dimensions: Control of Corruption, Government Effectiveness, Political Stability and Regulatory Quality. Rule of Law and Voice and Accountability lagged the peer median. This describes the published period averages; it is not a formal significance or causal claim.',
  },
  R1: {
    question: 'Is the air people breathe getting cleaner?',
    what: 'Tracks how much fine particulate matter (PM2.5) the average person in India breathes over a year, and compares the change with the same six countries used elsewhere on this site.',
    why: 'Fine particulates lodge deep in the lungs and are linked to heart and lung disease and shortened life expectancy. This measure is weighted by where people actually live, so it reflects exposure rather than the reading at any one monitor.',
    lookingFor: 'Exposure at or below its 2014 level, and India improving at least as much as the typical comparison country.',
    baseline: '2014, when the average person was exposed to 51.7 micrograms of PM2.5 per cubic metre.',
    result: 'No, on both counts. Exposure rose from 51.7 to 54.1 micrograms per cubic metre between 2014 and 2023, while the median comparison country improved by 1.4 — China fell by 20.5. This is the only question on this site where the evidence does not support the proposition at all. The level matters as much as the direction: at 54.1 the average person breathes roughly eleven times the World Health Organization guideline of 5. One limit worth knowing — this is a modelled estimate of what people are exposed to, not a reading from India’s own monitoring stations, which could not be obtained and are recorded as a gap rather than replaced with something else.',
  },
}

export const MISSING_INPUT_LABELS = {
  comparable_consumption_inequality_window: 'A consumption-inequality series comparable across the full evaluation window',
  updated_mpi_round: 'A multidimensional-poverty round extending beyond 2019–21',
  pmkisan_eligible_families_by_state: 'The programme-eligible farmer-family denominator, after exclusions, nationally and by state',
  continuous_year_end_pending_liabilities: 'A continuous annual series of MGNREGA year-end unpaid liabilities',
  secc_only_state_cards_admissions: 'State cards and admissions limited to the original SECC eligibility pool',
  state_eligible_capita: 'A consistent eligible-population denominator for every state',
  nfhs_piped_tap_water_indicator: 'A household-survey water measure that matches the programme’s tap-connection definition',
  nfhs6_child_anaemia: 'NFHS-6 child anaemia results',
  nfhs6_women_anaemia: 'NFHS-6 women’s anaemia results',
  udise_fy2015_comparable_baseline: 'A FY2015 UDISE baseline comparable with the current school indicators',
  latest_comparable_civil_police_vacancy: 'A current civil-police vacancy figure comparable with the earlier definition',
  complete_18th_lok_sabha: 'A completed 18th Lok Sabha term',
  ordinances_by_term: 'A complete ordinance count by parliamentary term',
  official_term_crosscheck: 'An official cross-check for complete term-level scrutiny statistics',
}

export const PUBLIC_HEADLINE_LABELS = {
  R1: 'Fine particulate matter breathed by the average person, 2014 compared with 2023',
  E1: 'Average annual real GDP growth after FY2014 (excluding the two COVID-disrupted years) compared with FY2005–FY2014',
  E2: 'Share of total Union government spending used for effective capital expenditure, FY2020 to FY2025',
  E3: 'Independent indicators that moved towards greater formalisation',
  E4: 'Yearly growth of rural wages after inflation (agricultural & non-agricultural) compared with income per person, FY2015–FY2025',
  E7: 'Interest payments as a share of Union revenue receipts, FY2020 to FY2025',
  E5: 'Labour-force participation rate for people aged 15+, PLFS 2017-18 to 2023-24',
  E6: 'Rise in the cost of the fastest-growing essential compared with general inflation, FY2015–FY2025',
  S1: 'Largest gap between households asking for work and receiving an offer, FY2015–FY2025',
  S2: 'Dated PM-KISAN beneficiaries beside the non-equivalent 2019 agricultural-household estimate',
  S3: 'States and Union Territories included in the official cards-and-admissions table',
  D1: 'Public services with definitions suitable for an administrative-versus-survey comparison',
  D2: 'Required NFHS-6 nutrition measures currently published',
  E9: 'Available short-window indicators moving favourably (consumption inequality; multidimensional poverty)',
  E10: 'Direct taxes as a share of the Centre’s net tax revenue, FY2014 compared with FY2025',
  D3a: 'Share of higher-secondary-age children enrolled at that level, 2023-24',
  D3b: 'Share of schools with internet access, 2023-24 (lowest of the three facilities measures)',
  D3c: 'Rural learning measures at or above their 2014 level',
  D4: 'Registered health outcomes that improved on their FY2014-era baselines (SRS mortality and life expectancy; NFHS births and vaccination)',
  D5: 'Life expectancy gained per year after 2014, against the 2004–14 decade, for each sex',
  D6: 'Change in government health spending, 2014–23, against the previous decade and the peer median',
  D7: 'Households with any member covered by a health insurance or financing scheme, 2015-16 to 2023-24',
  D8: 'Households not generally using a government health facility, 2005-06 to 2019-21',
  G1: 'Institutional-capacity indicators confirmed to have improved',
  G2: 'Share of bills sent to committees in the 17th Lok Sabha',
  G3: 'Governance dimensions where India’s decade-average shift met or exceeded the peer median',
}

// Concise conclusions for the Overview register. These restate the registered
// finding and its binding qualification; they do not define or alter verdicts.
export const OVERVIEW_CONCLUSIONS = {
  E1: 'Post-2014 growth was marginally faster only when the two COVID-disrupted years are excluded; including them makes the later average slower.',
  E2: 'The investment share rose sharply and all four assessed deficit targets were met, although interest costs still absorb a large share of revenue.',
  E3: 'Business and payroll registrations rose, but the share of workers in regular salaried jobs fell. Formalisation did not improve consistently.',
  E4: 'Rural wages did not keep pace with growth in average income. They barely improved after inflation while income per person grew much faster.',
  E7: 'The debt-servicing test passes: interest costs held broadly steady and tax revenue strengthened. But the government is carrying a larger debt stock.',
  E5: 'Participation and employment are back above their 2011-12 levels and still below 2004-05. The recent rise has not undone the earlier fall.',
  E11: 'The regular salaried share rose in all four published groups. The all-India share still fell, because work shifted towards the groups where salaried jobs are rarest.',
  E12: 'Contracts, paid leave and social security all reached more salaried employees than in 2011-12 — and each still misses about half of them.',
  E6: 'Rural wages narrowly kept pace with the four measured essentials, but health and food prices rose faster than headline inflation.',
  E9: 'No decade-wide conclusion is possible. The available inequality and poverty measures moved favourably but cover only incomplete, non-matching windows.',
  E10: 'The Centre’s tax mix did not move materially: the direct-tax share is 0.4 points above its FY2014 level, well inside the band the rule treats as no change.',
  S1: 'Work offers tracked registered MGNREGA demand, but funding adequacy cannot be judged without a comparable annual liabilities series.',
  S2: 'Reach and leakage cannot be judged because the published household count does not match PM-KISAN’s eligible farmer-family definition.',
  S3: 'State utilisation rates cannot be compared because the published totals combine three different PM-JAY eligibility pools.',
  D1: 'Administrative access claims cannot be confirmed against the surveys because every service pair uses a different denominator, date or concept.',
  D2: 'The three child-nutrition measures published in NFHS-6 improved, but only stunting kept up its earlier pace, and missing anaemia measures prevent the required five-measure conclusion.',
  D3a: 'The direction of higher-secondary enrolment cannot be judged because a comparable FY2015 baseline has not been obtained.',
  D3b: 'The direction of school-facility access cannot be judged because a comparable FY2015 baseline has not been obtained.',
  D3c: 'Rural learning technically passes the non-decline test, but reading improved by less than one point in a decade and remains low.',
  D4: 'All five registered health outcomes improved. Infant mortality also fell, although its pace of improvement slowed.',
  D5: 'Life expectancy rose for both sexes but more slowly than in the previous decade, and the gap between them is the widest on record.',
  D6: 'Government health spending rose more than three times faster than in the previous decade, but not as fast as comparable countries, and the level is still the second-lowest of the seven.',
  D7: 'Household health-insurance coverage more than doubled and rose faster in villages than in towns, though out-of-pocket payments remain close to two-fifths of health spending.',
  D8: 'Fewer households reported avoiding government health facilities, but waiting-time, timing and staff-absence barriers worsened among the shrinking group that still did not generally use them.',
  G1: 'Judicial vacancies and the information-commission backlog declined. Police capacity remains unscored because the available definitions do not match.',
  G2: 'Current parliamentary scrutiny cannot be judged until the 18th Lok Sabha is complete and the missing term-level measures are available.',
  G3: 'India outpaced the peer-median decade shift on four of six WGI dimensions, but Rule of Law and Voice and Accountability lagged.',
  R1: 'Air-pollution exposure worsened while the peer median improved, and India’s level remains about eleven times the WHO guideline.',
}

// Two Decades in Data — public copy. The section compares two fixed ten-year
// periods without naming governments; see docs/TWO_DECADES_REVIEW.md.
export const TWO_DECADES_LABELS = {
  'Later period higher': 'Later period higher',
  'Earlier period higher': 'Earlier period higher',
  'Broadly similar': 'Broadly similar',
  'Mixed across indicators': 'Mixed across indicators',
  'Not sufficiently comparable': 'Not sufficiently comparable',
}

export const TWO_DECADES_INTRO = {
  title: 'Before and after 2014',
  standfirst: 'This section compares national outcomes over two fixed ten-year periods: FY2005–FY2014 and FY2015–FY2024. FY2025 and FY2026 observations are shown as recent updates where available but are not included in the fixed-period comparison — the later period is not given the advantage of an extra year, and an incomplete year is not a decade.',
  // NARRATIVE_FRAMEWORK §7: this statement appears prominently near the start of
  // the section, not buried in methodology. Section 3 is where a before/after
  // spine most invites post hoc ergo propter hoc, so it is where the rule earns
  // its place.
  interpret2014: 'We compare periods before and after 2014 because it is a clear governing boundary. The results describe what changed during each period; they do not establish that the government in office caused every change. The commodity cycle, demonetisation (2016), GST (2017) and the pandemic (2020) all fall inside the later period.',
  // Framework §3 requires this disclaimer to travel with the counts.
  countsNote: 'Counts summarize the direction of individual measures. They do not represent a weighted rating of either period.',
  noScore: 'There is no overall score, and no period is declared better overall. Metrics are not weighted and pillars are not added up. Instead, each measure carries its own bottom line: which decade did better on that measure alone, worked out from which period was higher and which direction is desirable for that measure.',
  covid: 'The COVID years FY2021 and FY2022 fall entirely inside the later period. Every fiscal-year measure is therefore shown twice: once using all ten years, and once excluding those two. The first is the published result. Where the second would change the answer, the card says so — those years are never quietly dropped.',
  selection: 'Measures were admitted on whether they can be compared honestly across both periods, not on what they show. That test excludes most post-2014 programmes and data systems, because a measure that exists in only one period cannot compare two. The admitted set therefore leans toward growth, public finance and governance aggregates, and cannot represent the newest delivery systems. It is not a scorecard.',
}

export const ENVIRONMENT_PAGE = {
  eyebrow: 'Environment, Infrastructure and Resilience',
  title: 'What people are exposed to, and whether what was built keeps working',
  standfirst: 'The newest pillar of this review. It asks a different question from the others: not what was raised, spent or delivered, but what actually reaches people — the air they breathe, whether the tap runs, whether the power stays on.',
  topics: 'Air quality · Infrastructure reliability · Energy transition · Climate resilience',
  rules: [
    ['What reaches people, not what was installed', 'The measure has to be what someone actually breathes, drinks or receives — not the number of plants built or connections issued.'],
    ['Measured air and modelled air are not interchangeable', 'A station reading and a modelled estimate answer different questions. Neither stands in for the other.'],
    ['No single environment score', 'Measures are reported one by one. Nothing is weighted together into an overall rating.'],
    ['Say where the gauges are not', 'Monitoring networks are spread unevenly, so an average across stations is not an average across people.'],
  ],
  planned: 'Three further questions are scoped but not yet written: infrastructure reliability and safety, the energy transition, and climate resilience. Each needs its own rule set, agreed in advance, before it appears here.',
}

export const TWO_DECADES_TEASER = {
  eyebrow: 'A separate comparison',
  title: 'Before and after 2014',
  // Retained when the teaser shrank on 2026-07-31. The section became part of
  // the spine and no longer needs selling from here, but this sentence is a
  // contract, not copy: TWO_DECADES_RUBRICS forbids a composite, and a link
  // labelled only "compare the decades" invites the reader to expect one.
  noScore: 'No overall score is produced and no period is declared better overall. Each measure carries its own bottom line; nothing is weighted or added up.',
  cta: 'Open section 3',
}

export const TWO_DECADES_GROUPS = [
  ['growth', 'Growth', 'How fast the economy and average incomes grew.'],
  ['public_finance', 'Public finance', 'What the government borrowed, owed in interest, and spent on assets.'],
  ['prices', 'Prices', 'How fast the cost of living rose.'],
  ['governance', 'Governance', 'How governance scores changed across the two decades.'],
  ['peers', 'Compared with peers', 'Whether India moved differently from a fixed group of comparator economies.'],
]

// WGI presentation copy. The analytical fields remain in data/two_decades.json;
// this map changes only how each already-computed annual pattern is explained.
// Keeping it in one shared data structure prevents six bespoke card layouts.
export const WGI_PRESENTATION = {
  'wgi_CC.SC': {
    order: 3,
    pattern: 'Slightly higher, broadly flat',
    headline: 'Corruption control was slightly better overall, but there was little lasting progress.',
    support: 'Scores recovered from a low point in the early 2010s, but the country ended the period at almost the same level where it began.',
    trend: 'Declined, recovered, then remained mostly flat',
  },
  'wgi_GE.SC': {
    order: 1,
    pattern: 'Sustained shift higher',
    headline: 'Government services and policy delivery were rated much better in the later decade.',
    support: 'Scores rose sharply around 2015 and then stayed at a higher level throughout the following years.',
    trend: 'Rose sharply around 2015, then stayed broadly stable',
  },
  'wgi_PV.SC': {
    order: 2,
    pattern: 'Higher overall, but weakening',
    headline: 'Political stability was better overall, although some of the gains were lost in recent years.',
    support: 'The later decade remained above the earlier one, but scores fell after reaching a higher point midway through the period.',
    trend: 'Recovered strongly, then weakened in recent years',
  },
  'wgi_RL.SC': {
    order: 5,
    pattern: 'Sustained shift lower',
    headline: 'Confidence in laws, courts and institutions was lower in the later decade.',
    support: 'Most of the decline happened earlier, after which scores remained broadly stable at the lower level.',
    trend: 'Declined earlier, then remained broadly stable',
  },
  'wgi_RQ.SC': {
    order: 4,
    pattern: 'Similar overall, later recovery',
    headline: 'The quality of business rules and regulation was broadly similar across the two decades.',
    support: 'Scores declined during the earlier decade but recovered during the later one, ending slightly higher.',
    trend: 'Declined first, then recovered',
  },
  'wgi_VA.SC': {
    order: 6,
    pattern: 'Continuing decline',
    headline: 'Citizens had less voice and accountability in the later decade.',
    support: 'Scores fell throughout most of the twenty-year period, with the decline becoming steeper in recent years.',
    trend: 'Declined throughout, with a faster recent fall',
  },
}

// Plain-language explainers, one per admitted metric. Presentation copy only:
// they describe what each measure is and never restate or reinterpret the
// computed label (docs/TWO_DECADES_RUBRICS.md owns the rules).
export const TWO_DECADES_EXPLAINERS = {
  real_gdp_growth: 'GDP is the total value of everything India produces in a year. This measures how fast that total grew, after stripping out the effect of rising prices. Faster growth generally means more jobs and rising incomes.',
  real_per_capita_gdp_growth: 'This is economic growth per person: how fast the average Indian’s share of the economy grew, adjusted for both price rises and population growth. It sits closer to living standards than total GDP does.',
  fiscal_deficit_pct_gdp: 'The fiscal deficit is the gap between what the central government spends and what it earns in a year — the amount it has to borrow. It is shown as a share of the whole economy. Persistently heavy borrowing pushes up debt and future interest bills.',
  revenue_deficit_pct_gdp: 'The revenue deficit is the borrowing used just to cover day-to-day running costs — salaries, subsidies, interest — rather than to build anything lasting. A lower number means less borrowing merely to keep the lights on.',
  primary_deficit_pct_gdp: 'The primary deficit is government borrowing after setting aside the interest owed on past debt. It answers a simple question: is today’s spending, on its own, adding new debt?',
  interest_to_revenue: 'Out of every 100 rupees the government collects, how many go straight back out as interest on past borrowing? The higher this share, the less money is left over for schools, roads and hospitals.',
  capex_share: 'Of everything the government spends, this is the share that goes into building lasting assets — roads, railways, power lines — rather than day-to-day running costs. A higher share means spending tilted toward investment.',
  cpi_iw_inflation: 'Inflation is how fast everyday prices rise, measured here by the consumer price index for industrial workers — one of the few price measures that exists on the same basis across both decades. Higher inflation eats into what a salary can buy.',
  'wgi_CC.SC': 'The World Bank’s Control of Corruption score summarises how experts and surveys rate the misuse of public office for private gain. This comparison uses the absolute 0–100 score; a higher score means corruption is seen as better controlled.',
  'wgi_GE.SC': 'Government Effectiveness rates the quality of public services and the civil service, and how well policies are made and carried out. A higher score means government is seen as working better.',
  'wgi_PV.SC': 'Political Stability estimates how likely political unrest or violence is, including terrorism. A higher score means the country is seen as more stable.',
  'wgi_RL.SC': 'Rule of Law rates how far people trust and abide by society’s rules — courts, contracts, police and property rights. A higher score means the law is seen as counting for more.',
  'wgi_RQ.SC': 'Regulatory Quality rates whether government rules and regulations help rather than obstruct people doing business. A higher score means rules are seen as sounder.',
  'wgi_VA.SC': 'Voice and Accountability rates how freely citizens can choose their government, speak their minds and rely on a free press. A higher score means more voice.',
  'peer_NY.GDP.MKTP.KD.ZG': 'How fast the whole economy grew each year, set against the same measure for a fixed group of peer economies. The question here is not whether India grew — it did — but whether it pulled ahead of or fell behind comparable countries.',
  'peer_FP.CPI.TOTL.ZG': 'How fast consumer prices rose, set against inflation in the peer group. It asks whether India kept prices under control better or worse than comparable economies.',
  'peer_NV.IND.MANF.ZS': 'Manufacturing’s share of the economy — how much of GDP comes from making things in factories. Set against peers, it asks whether India industrialised faster or slower than comparable countries.',
  'peer_SL.UEM.TOTL.ZS': 'The share of people who want work but cannot find it, using the ILO’s internationally comparable estimate. It asks whether India’s unemployment moved better or worse than its peers’.',
  'peer_SH.XPD.GHED.GD.ZS': 'How much of the economy the government spends on health, set against the peer group. A higher share generally means more public money behind healthcare.',
  'peer_SE.XPD.TOTL.GD.ZS': 'How much of the economy the government spends on education, set against the peer group.',
  peer_GGXWDG_NGDP: 'Everything Indian governments — centre and states together — owe, as a share of the economy, set against the peer group. Lower debt leaves more room to respond when a crisis hits.',
  peer_GGXCNL_NGDP: 'Whether all levels of government together borrowed more or less than they earned, set against the peer group. A number closer to balance means less reliance on borrowing.',
  peer_BCA_NGDPD: 'The current account balance is roughly India’s trade in goods, services and income with the rest of the world. A deficit is not automatically bad — fast-growing economies often import capital — which is why no desirable direction is declared for it.',
}

export const TWO_DECADES_GROUP_OF = {
  real_gdp_growth: 'growth', real_per_capita_gdp_growth: 'growth',
  fiscal_deficit_pct_gdp: 'public_finance', revenue_deficit_pct_gdp: 'public_finance',
  primary_deficit_pct_gdp: 'public_finance', interest_to_revenue: 'public_finance',
  capex_share: 'public_finance', cpi_iw_inflation: 'prices',
}

// Framework §2.1–2.2. One public reading per Tier 1 question, reconciling the
// two independent rule owners without blending them. Every number here must
// already exist in a published owner output — `test_public_readings_never_compute`
// fails the build otherwise. Nothing in this file computes anything.
export const PUBLIC_READINGS = {
  E1: {
    headline: 'India’s underlying growth pace after 2014 was close to the preceding decade, but the decade as actually experienced was slower. Which of those is “the answer” depends on whether the pandemic years are counted.',
    post_2014_assessment: 'Registered question test: Yes — evidence supports this. Growth averaged 7.03% a year over FY2015–FY2026 excluding FY2021 and FY2022, against 6.8% over FY2005–FY2014. Medium confidence.',
    decade_comparison: 'Two-decade comparison: Earlier period higher. FY2015–FY2024 averaged 6.06% against 6.8% in FY2005–FY2014.',
    sensitivity: 'Both rules turn on the same choice, independently. Two-decade, FY2015–FY2024: 6.06% including the pandemic years and 7.19% excluding them — the published label moves to Broadly similar. Question test, FY2015–FY2026: 6.12% including all years and 7.03% excluding FY2021 and FY2022. A further asymmetry is disclosed but not resolved: the earlier decade keeps its own crisis year, FY2009, while the later decade drops FY2021 and FY2022. Treated alike, the comparison is 7.03% against 7.22%.',
    why_they_differ: 'Different windows and different rules. The question test runs to FY2026 and excludes the pandemic years by registered rule; the two-decade comparison uses fixed ten-year windows ending FY2024 and includes them. Figures from the two are not interchangeable and are never paired.',
    attribution_boundary: 'A descriptive comparison across a governing boundary. Growth in either period reflects global conditions, the commodity cycle, demonetisation in 2016, GST in 2017 and the pandemic. The comparison does not establish that any government caused it.',
  },
  E2: {
    headline: 'The composition of Union spending moved towards investment, and deficit outcomes stayed close to their own targets. The debt-servicing side of the same accounts moved the other way.',
    post_2014_assessment: 'Registered question test: Yes — evidence supports this. Effective capital spending rose from 19.4% to 28.5% of total expenditure between FY2020 and FY2025, and deficit actuals met or bettered their Budget targets in enough years. Medium confidence.',
    decade_comparison: 'Two-decade comparison: Later period higher for the capital-spending share, 12.93% against 14.52%. The fiscal deficit is Broadly similar, 4.63% against 5.08% of GDP.',
    sensitivity: 'The question test holds when the pandemic year is removed: dropping FY2022 from the budget-target comparison still leaves every remaining year at or better than target. The two-decade capital-share label is unchanged when the pandemic years are excluded, at 14.68%.',
    why_they_differ: 'They do not conflict here, but they measure different things. The question test compares an FY2020 baseline with the latest audited year; the two-decade comparison averages ten years against ten. A rising share measured from FY2020 and a higher ten-year average are separate statements.',
    attribution_boundary: 'Spending composition is a budget choice, but the levels also reflect nominal GDP, revenue outcomes and the pandemic response. No causal claim is made from the comparison alone.',
  },
  E7: {
    headline: 'The servicing burden is close to where it was in FY2020, but it is heavier than the previous decade’s average. Both statements come from the same accounts and neither corrects the other.',
    post_2014_assessment: 'Registered question test: Yes — evidence supports this. Interest payments were 36.7% of revenue receipts in FY2025 against 36.3% in FY2020, inside the registered 2-point band, and the tax base held. Medium confidence.',
    decade_comparison: 'Two-decade comparison: Later period higher. Interest payments averaged 37.59% of revenue receipts in FY2015–FY2024 against 35.72% in FY2005–FY2014. Higher is the less favourable direction here.',
    sensitivity: 'The question test registers no alternative treatment: it reads only the FY2020 baseline and the FY2025 actual, and neither is a pandemic year, so excluding FY2021 and FY2022 cannot change it. The two-decade label is also unchanged when those years are excluded, at 37.14%.',
    why_they_differ: 'A short baseline-to-latest test asks whether the burden worsened from a fixed recent point. A ten-year average asks whether the burden is heavier than it used to be. Both are true at once: roughly flat since FY2020, and above the earlier decade’s norm.',
    attribution_boundary: 'Interest cost reflects the accumulated debt stock, past and present interest rates and revenue growth. The comparison describes the burden; it does not attribute it to any administration.',
  },
  E10: {
    headline: 'The Centre’s tax mix ended up near where it started. The 0.4-point difference is inside the band the rule treats as no change — which is an answer, not a gap.',
    post_2014_assessment: 'Registered question test: Little or no change. The direct-tax share was 56.3% of the Centre’s net tax revenue in FY2025 against 55.9% in FY2014 — 0.4 percentage points, inside the registered 2-point band, which the rule reports in its own terms. Medium confidence. The endpoints being close does not mean the path was flat: the share fell to 47.3% in FY2017 and 40.9% in FY2021 before recovering.',
    decade_comparison: 'No admitted two-decade metric. Tax composition is not in the two-decade register, so there is no ten-year-average comparison to place beside this. The result stands on the question test alone.',
    sensitivity: 'No alternative treatment is registered: the FY2014 baseline and FY2025 endpoint are both non-pandemic audited actuals, so excluding FY2021 and FY2022 cannot change the result. The FY2026 figure is a budget estimate and the rule scores actuals only.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'This is composition, not incidence. It describes which taxes the Centre collects, not who ultimately bears them, and the perimeter excludes all state taxes.',
  },
  G3: {
    headline: 'Against the same six comparison countries, India’s governance scores improved on more dimensions than they slipped — but the two dimensions that slipped are not minor ones.',
    post_2014_assessment: 'Registered question test: Yes — evidence supports this. India’s decade-average shift met or exceeded the peer median on 4 of 6 dimensions. Rule of Law and Voice and Accountability trailed it. Medium confidence.',
    decade_comparison: 'Two-decade comparison, India’s own scores without reference to peers: higher in the later period on Control of Corruption, Government Effectiveness and Political Stability; broadly similar on Regulatory Quality; lower on Rule of Law, 57.89 against 55.61, and Voice and Accountability, 64.04 against 58.27.',
    sensitivity: 'The question test holds when the pandemic years are excluded from the later decade for India and all six peers alike: still 4 of 6.',
    why_they_differ: 'They agree, and they answer different questions. The question test is peer-relative — did India move more than comparable countries. The two-decade comparison is absolute — did India’s own score rise or fall. A score can fall while still falling less than peers.',
    attribution_boundary: 'These are aggregated perception-based indices with published uncertainty, compared descriptively across a governing boundary. They are not a measurement of any specific policy.',
  },
  E3: {
    headline: 'The three formalisation signals do not tell one story. Two rose; the one that measures job quality did not.',
    post_2014_assessment: 'Registered question test: Partly. 2 of 3 registered signals rose over their comparable windows. The GST taxpayer base and EPFO payroll additions both grew; the share of workers in regular wage or salaried jobs did not, sitting at 21.7%.',
    decade_comparison: 'No admitted two-decade metric. Formalisation is not in the two-decade register — GST did not exist before 2017 and the PLFS series begins in 2017-18 — so there is no ten-year-average comparison to place beside this.',
    sensitivity: 'No alternative treatment is registered. The rule reads the direction between the FY2018 and latest endpoints, both non-pandemic years, and does not score the path between them, so no registered alternative can change the result.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Registrations and payroll additions are counts of entry into a system, not counts of new jobs or new businesses. A rising administrative base can reflect enforcement, threshold changes or formalisation of existing activity, and the comparison does not separate them.',
  },
  E4: {
    headline: 'Rural wages rose faster than rural prices, but far more slowly than average income — so purchasing power held while the gap with the wider economy widened.',
    post_2014_assessment: 'Registered question test: Partly. Real rural wages grew about 0.9% a year for agricultural work and 0.3% for non-agricultural work over FY2015–FY2025, against real per-capita GDP growth of 4.9% a year. Positive, but below the registered half-of-income-growth threshold. Medium confidence.',
    decade_comparison: 'Two-decade comparison, on the income side of that gap: real per-capita GDP growth is Broadly similar across the two periods, 5.16% a year in FY2005–FY2014 against 4.91% in FY2015–FY2024. There is no admitted two-decade metric for rural wages themselves.',
    sensitivity: 'The deflator is a registered choice, so it was tested. Deflating the same nominal wages by New CPI Rural instead of CPI-AL gives 0.83% and 0.22% a year against 4.86% per-capita GDP — the same conclusion either way.',
    why_they_differ: 'They measure the two sides of one comparison. The question test asks whether wages kept pace with average income; the two-decade figure describes what happened to that income across the fixed windows. Neither is derived from the other.',
    attribution_boundary: 'Wage levels reflect rural labour demand, crop prices, migration, public works and the wider economy. A descriptive comparison across a governing boundary establishes none of these as the cause.',
  },
  E5: {
    headline: 'Two comparisons, two answers: participation is well above where it stood in 2011-12, and still below where it stood in 2004-05.',
    post_2014_assessment: 'Registered question test: Partly. The labour-force participation rate at age 15 and above is 60.1% in 2023-24 against 55.9% in 2011-12, and the worker-population ratio 58.2% against 54.7% — both clearly higher. Against 2004-05 both are lower: 63.7% and 62.2%. Low confidence, because the comparison crosses the 2017-18 replacement of the National Sample Survey rounds by PLFS.',
    decade_comparison: 'Two-decade comparison, on the closest admitted measure: unemployment is Broadly similar across the periods. India averaged 7.62% in FY2005–FY2014 and 6.44% in FY2015–FY2024, against a peer median of 5.3% and 4.55%. Lower is the favourable direction.',
    sensitivity: 'This answer depends on which round it is measured against, and both registered alternatives say so. Compared within PLFS alone — 2017-18 to 2023-24 — it would read Supported, because both measures rose. Compared against 2009-10 instead of 2011-12 it stays Partly.',
    why_they_differ: 'They measure different things over different spans. The question test is India’s own household survey of who is in the labour force; the two-decade figure is a modelled international unemployment series, which counts people looking for work rather than people in it.',
    attribution_boundary: 'Participation is shaped by school and college enrolment, incomes, migration, how unpaid work is recorded, and the design of the survey itself. A comparison across a governing boundary establishes none of these as the cause.',
  },
  E11: {
    headline: 'Every group the survey publishes moved towards salaried work, and the national share still fell — both are published, and the second is why the first is not the whole answer.',
    post_2014_assessment: 'Registered question test: Yes. The regular salaried share of workers rose against 2011-12 in all 4 published groups — rural men 10.0% to 15.8%, rural women 5.6% to 7.8%, urban men 43.4% to 46.8%, urban women 42.8% to 49.4%. Low confidence, because the comparison crosses the 2017-18 survey change.',
    decade_comparison: 'No admitted two-decade metric. The two-decade framework scores no measure of employment composition, so it says nothing here and nothing is inferred on its behalf.',
    sensitivity: 'The answer turns on the reference round. Measured within PLFS alone, from 2017-18, it would read Partly: the salaried share fell for both rural and urban women after 2017-18 even as it rose for men. Measured against 2004-05 it stays Yes.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'A shift towards salaried work reflects where jobs were created, who entered the labour force and how enterprises are organised. Nothing here identifies a cause, and a salaried job is not by itself evidence of a good one.',
  },
  E12: {
    headline: 'The three protections that define a secure job each reached more salaried employees than in 2011-12, and each still misses about half of them.',
    post_2014_assessment: 'Registered question test: Yes. Among salaried employees outside farming, those with no written contract fell from 64.7% to 58.0%, with no paid leave from 50.0% to 47.3%, and with no social-security benefit from 55.4% to 53.4%. Low confidence, because the comparison crosses the 2017-18 survey change.',
    decade_comparison: 'No admitted two-decade metric. Conditions of employment are not in the two-decade register, so that framework states nothing about them.',
    sensitivity: 'Measured against 2004-05 rather than 2011-12 this would read Partly, because the share with no paid leave is higher now than it was in 2004-05. Measured within PLFS alone it would also read Partly.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'The survey asks these questions only of salaried employees outside farming, who are 21.7% of workers. Nothing here describes the self-employed or casual labourers, and nothing identifies why coverage changed.',
  },
  E6: {
    headline: 'Wages kept ahead of the cost of every essential measured — but health and food costs still rose faster than inflation overall.',
    post_2014_assessment: 'Registered question test: Partly. Health costs rose 72% against 62% for headline inflation over FY2015–FY2025, so only 2 of the 4 essentials passed the cost test. Wages did keep pace with all four, clearing the weakest margin at 0.26% a year against health. Medium confidence.',
    decade_comparison: 'Two-decade comparison: Earlier period higher for inflation — consumer prices for industrial workers rose 8.61% a year in FY2005–FY2014 against 5.37% in FY2015–FY2024. Lower is the favourable direction, so overall price growth slowed even though specific essentials outran it.',
    sensitivity: 'No alternative treatment is registered. Housing is excluded because the index is collected for urban areas only and cannot enter a rural deflator or an all-sector comparison; including it would breach a definitional boundary rather than test one. FY2026 is incomplete and cannot serve as an endpoint.',
    why_they_differ: 'They answer different questions and both are true. The two-decade figure is the general price level, which slowed. The question test is about specific essentials, two of which rose faster than that general level.',
    attribution_boundary: 'This measures wage purchasing power against the cost of essentials, not household income overall — household consumption growth is a registered gap. Prices reflect global commodity cycles, monsoons, taxes and supply chains.',
  },
  E9: {
    headline: 'The few indicators that exist point in a favourable direction, but between them they cover one year of a decade-long question.',
    post_2014_assessment: 'Registered question test: Cannot conclude. 2 of 2 available indicators moved favourably, but the consumption-inequality evidence covers 1 year of the FY2014–FY2025 window and the deprivation measure ends in 2019-21. Neither can answer a question about how a decade of growth was shared.',
    decade_comparison: 'No admitted two-decade metric. Consumption inequality is not in the two-decade register, because the survey redesign between the earlier and later periods means the two cannot be compared like for like.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Nothing here speaks to income or wealth concentration, which are not measured at all. A favourable movement in a one-year window is not evidence about a decade.',
  },
  S1: {
    headline: 'Work was offered whenever households registered demand. Whether the scheme was funded to meet that demand cannot be established.',
    post_2014_assessment: 'Registered question test: Cannot conclude. Offers tracked registered demand closely — the largest annual shortfall was 0.8% — but the funding half of the question needs continuous year-end pending liabilities, which are not published on a comparable basis. Only 7.0% of employed households completed the full 100 days in FY2025.',
    decade_comparison: 'No admitted two-decade metric. MGNREGA figures enter this project from FY2015 onward, so the scheme cannot be set against the decade before 2014 even though it began in 2006.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Registered demand is demand that reached the system. Households deterred from registering do not appear in it, so a small gap between demand and offers is not evidence that need was met.',
  },
  S2: {
    headline: 'The programme pays more households than one survey estimate of farming households — but the two count different populations, so this is not a measure of reach.',
    post_2014_assessment: 'Registered question test: Cannot conclude. The 19th instalment reached 9.88 crore beneficiaries against a survey estimate of 9.31 crore agricultural households, with state ratios varying widely at a dispersion of 0.37. The scheme defines eligibility around landholding farmer families with exclusions; the survey counts a broader group. Without an eligibility-matched denominator, neither reach nor leakage can be estimated.',
    decade_comparison: 'No admitted two-decade metric, and none is possible: PM-KISAN began in 2019, so no pre-2014 counterpart exists. This question uses the since-launch treatment instead.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'A programme created in 2019 cannot be compared with a decade that ended in 2014. Coverage counts are also not payments received, and neither is a measure of whether farm incomes changed.',
  },
  S3: {
    headline: 'States with more cards do record more hospital admissions — but the eligible populations behind those cards cannot be separated, so coverage cannot be turned into use.',
    post_2014_assessment: 'Registered question test: Cannot conclude. The official table covers 32 states and union territories, with the five largest accounting for 47.0% of admissions. The table combines the SECC-based pool, state-funded expansions and the universal 70+ tier, which the registered rule requires to be separated and which cannot be.',
    decade_comparison: 'No admitted two-decade metric, and none is possible: PM-JAY began in 2018. This question uses the since-launch treatment instead.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Cards are not use, admissions are not health outcomes, and a relationship between two administrative counts is not evidence that people who needed care received it.',
  },
  D1: {
    headline: 'Government and household surveys both report on the same four services, but not one pair measures the same thing closely enough to be subtracted.',
    post_2014_assessment: 'Registered question test: Cannot conclude. 0 of 4 service pairs are definitionally comparable. Electricity differs by denominator and date; cooking-fuel connections are not primary-fuel use; tap connections are not the survey’s broader improved-source definition; and toilet coverage is not survey-reported use.',
    decade_comparison: 'No admitted two-decade metric. Most of the administrative programmes involved began between 2015 and 2019, so they have no pre-2014 counterpart at all.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Both sides are published and both are shown; neither is corrected by the other. A gap between an administrative count and a survey figure is not by itself evidence of overstatement.',
  },
  D2: {
    headline: 'Every nutrition measure the latest survey publishes improved — but two of the three almost stopped improving, and the survey dropped two more that the registered test requires.',
    post_2014_assessment: 'Registered question test: Cannot conclude. 3 of the 5 required indicators are available in NFHS-6, and all three improved — but the rule tests pace, and their pace diverged. Stunting improved at 1.54 percentage points a year against 0.73 in the previous survey gap. Underweight fell to 0.08 a year from 0.9, and wasting to 0.07 from 0.44 — so 1 of the 3 matched or exceeded its prior pace. The two anaemia measures the rule requires were not published in that round, and they had worsened between the two previous rounds, so a five-measure verdict cannot be completed in either direction.',
    decade_comparison: 'No admitted two-decade metric. Nutrition is measured in survey rounds rather than annual series, so it cannot fill two fixed ten-year windows.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'The missing measures are missing from the source, not withheld here, and the gap sits at the recent end — no earlier survey round can fill it. Manipur is absent from all NFHS-6 state comparisons.',
  },
  D3a: {
    headline: 'Enrolment at the senior-secondary level is known for the latest year, but there is no comparable earlier figure to judge it against.',
    post_2014_assessment: 'Registered question test: Cannot conclude. The higher-secondary gross enrolment ratio was 57.9% in 2023-24. The registered test is direction from a comparable FY2015 baseline, and that baseline is an open acquisition gap, so the level is reported without a direction.',
    decade_comparison: 'No admitted two-decade metric. School statistics changed collection system across the boundary, so the two periods are not yet comparable.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'A gross enrolment ratio counts enrolled students of any age against the official-age population, so it cannot be read as the share of children of that age who are in school, and it cannot be inverted into a share who are out of it.',
  },
  D3b: {
    headline: 'Basic school facilities are close to universal and connectivity is not — but with no comparable earlier figures, none of it can be read as progress or decline.',
    post_2014_assessment: 'Registered question test: Cannot conclude. Internet access reached 53.9% of schools in 2023-24, alongside much higher electricity and girls’ toilet coverage. The registered test is the direction of the three-indicator composite from a comparable FY2015 baseline, which is an open acquisition gap.',
    decade_comparison: 'No admitted two-decade metric, for the same reason: the collection system changed across the boundary.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'These are counts of facilities recorded as present and functional. They are inputs to schooling, not measures of whether teaching or learning improved.',
  },
  D3c: {
    headline: 'Rural learning is back at its 2014 level after falling in between — which the registered test counts as a pass, and which is a low bar.',
    post_2014_assessment: 'Registered question test: Yes. 2 of 2 registered measures are at or above their 2014 level. Medium confidence.',
    decade_comparison: 'No admitted two-decade metric. Learning outcomes come from an annual survey that does not enter the two-decade register, so there is no ten-year-average comparison beside this.',
    sensitivity: 'No alternative treatment is registered. The rule tests non-decline between the 2014 baseline and the latest round; selecting any other round would be choosing a comparison point against the data rather than varying a registered treatment.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Read the counter-metric with the finding: reading gained 0.8 percentage points across the decade and fell sharply in between. The registered test asks only whether the level is non-declining, not whether learning improved.',
  },
  D4: {
    headline: 'Every registered health measure improved — the clearest positive finding on the site — though the rate of improvement in infant mortality slowed.',
    post_2014_assessment: 'Registered question test: Yes. 5 of 5 registered components improved against their FY2014-era baselines, across two independent evidence classes. High confidence — the strongest on the site.',
    decade_comparison: 'No admitted two-decade metric. Vital statistics and survey rounds do not fill two fixed ten-year windows, so this rests on the question test alone.',
    sensitivity: 'No alternative treatment is registered, and that is a limitation rather than a clean result. Excluding the two provisional survey components is a fair question, but the threshold is defined over exactly five registered components; dropping two leaves no registered threshold for a three-component set, and inventing one is not permitted.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'The registered counter-metric cuts against the finding: infant mortality is now falling by 1.5 points a year, slower than before 2014. Health outcomes reflect incomes, nutrition, sanitation and health services together.',
  },
  D5: {
    headline: 'Both sexes are living longer, but each gained less than in the decade before 2014, and the gap between them is the widest the series records.',
    post_2014_assessment: 'Registered question test: Partly. Life expectancy rose for both sexes, so the question does not fail, but all three registered components are worse than the 2004–14 decade: men gained 0.23 years a year against 0.36, women 0.32 against 0.44, and the female−male gap widened 0.09 a year against 0.08. Medium confidence — one source class, with no independent second estimate.',
    decade_comparison: 'No admitted two-decade metric. Life expectancy is published as overlapping five-year windows, which cannot fill two fixed ten-year windows, so this rests on the question test alone.',
    sensitivity: 'Two alternatives are registered and neither changes the answer. Ending the later period at the window ending 2019, the last with no COVID year, turns two of the three components the other way — men then gained 0.4 years a year, faster than before 2014, and the gap narrows by 0.1 a year instead of widening — but women still slowed, so the verdict stays Partly. Making both periods nine years long changes nothing.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'The gap between men and women reflects occupational exposure, tobacco and alcohol use, road deaths and care-seeking behaviour as much as anything a government does. The comparison describes what changed; it does not establish a cause. The windows are five-year averages, so the pandemic sits inside several published observations rather than one.',
  },
  D6: {
    headline: 'India is putting noticeably more public money into health than it used to — and is still falling further behind its comparison group, which is doing the same thing faster.',
    post_2014_assessment: 'Registered question test: Partly. 1 of the 2 registered components passes. Spending rose 0.447 points of GDP over 2014–23 against 0.132 over the previous decade, so India is well ahead of its own past. The six fixed peers moved by a median of 0.526 points over the same years, so the second component fails. Medium confidence — one source class, and this measures money committed rather than care delivered.',
    decade_comparison: 'Two-decade comparison: Broadly similar. India’s ten-year mean rose from 0.85% to 1.12% of GDP while the peer median mean rose from 1.97% to 2.51%, so India’s distance from the peer median widened from 1.12 to 1.39 points.',
    sensitivity: 'Two alternatives are registered and neither changes the answer. Smoothing both endpoints to three-year means for India and every peer gives India 0.458 against a peer median of 0.665. Making both periods the same nine-year length only widens the margin by which India beats its own past.',
    why_they_differ: 'They do not conflict, they measure different things. The question test asks how much India’s own spending changed and compares that change with its peers’ change; the two-decade comparison asks where India sat relative to the peer median on average across each decade. Both point the same way: spending is rising, and the distance to the peer group is still growing. The figures come from different rules over different windows and are never paired.',
    attribution_boundary: 'This is money committed, not care delivered or health produced — the survival and mortality questions test outcomes separately, and no causal chain between them is asserted here. A share of GDP also moves with the denominator: India’s grew quickly, so a flat share would already mean more real money, and the 2020–21 rise partly reflects economies contracting, for every country here alike.',
  },
  D7: {
    headline: 'Reported health cover more than doubled in eight years, and villages gained more than towns — but being covered is not the same as being protected.',
    post_2014_assessment: 'Registered question test: Yes. 2 of 2 registered components pass. Coverage rose from 28.7% of households in 2015-16 to 60.2% in 2023-24, and the rural gain of 33 points exceeded the urban gain of 28.2. Medium confidence — one survey system, self-reported, and the 2023-24 figures are provisional.',
    decade_comparison: 'No admitted two-decade metric, and no earlier baseline exists: the survey did not carry this measure before 2015-16, and the schemes at issue began after 2014. This is an available-baseline comparison, not two equal periods.',
    sensitivity: 'One alternative is registered and it does not change the answer. Scoring the rural-reach test as a ratio rather than a difference still puts villages ahead — coverage multiplied by 2.14 there against 2.00 in towns.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'This is self-reported cover by any scheme, public or private. It does not measure use, adequacy or financial protection, and the registered counter-metric is the reason: households still paid 43.4% of all health spending out of pocket in 2022-23 — a share that has fallen a long way since 2013-14 but rose in the latest year. It also does not answer whether PM-JAY reached the people it was designed for — that question stays open for want of an eligibility-matched denominator. Results are national: the two official sources for the 2019-21 round disagree by up to 10 points at state level while agreeing nationally, so no state comparison is published here.',
  },
  D8: {
    headline: 'Government facilities became a more usual source of care, while several barriers reported by the remaining non-users became more common.',
    post_2014_assessment: 'Registered question test: Yes. The share of households not generally using a government health facility fell from 65.6% in NFHS-3 to 49.9% in NFHS-5, a 15.7-point fall that clears the registered 5-point materiality band. Medium confidence — one self-reported survey system, a changing non-user denominator and no published NFHS-6 endpoint.',
    decade_comparison: 'No admitted two-decade metric. These are three survey rounds rather than annual observations filling two fixed ten-year windows, so this is an available-baseline comparison from 2005-06 to 2019-21.',
    sensitivity: 'All three registered alternatives preserve the answer. The 15.7-point fall clears both a 2-point and a 10-point materiality band; using NFHS-4 instead of NFHS-3 gives a 5.2-point fall and still clears the registered 5-point band.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'The finding concerns reported general use, not clinical quality, observed waiting time or satisfaction among all households. Reasons are asked only of households whose members do not generally use a government facility, respondents may select more than one, and that denominator shrinks over time. Provider choice also reflects private supply, household resources and expectations; no administration or programme is credited with the change.',
  },
  G1: {
    headline: 'Two of the three institutions measured reduced their backlogs and vacancies. The third could not be checked.',
    post_2014_assessment: 'Registered question test: Yes, on the measures available. 2 of 3 registered capacity indicators are confirmed improving. The third, civil police vacancy, has no comparable recent figure and is published as a missing input rather than assumed. Medium confidence.',
    decade_comparison: 'No admitted two-decade metric. These are institutional capacity counts rather than annual national series, so they do not enter the two-decade register.',
    sensitivity: 'No alternative treatment is registered. A missing input is not an alternative treatment — the police measure is absent, not treated differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Vacancies and pending cases measure the capacity of an institution to process its workload. They are not measures of the quality of its decisions.',
  },
  G2: {
    headline: 'Committee scrutiny of bills fell sharply across three parliaments — but the current one is still sitting, so the comparison cannot be completed.',
    post_2014_assessment: 'Registered question test: Cannot conclude. On the one complete measure, referral of bills to committees fell to 16% in the 17th Lok Sabha from much higher rates in the two before it — a clear decline. The 18th Lok Sabha is incomplete, and two further registered inputs are missing, so the registered test cannot be scored.',
    decade_comparison: 'No admitted two-decade metric. Parliamentary terms do not align with fixed ten-year windows.',
    sensitivity: 'No alternative treatment is registered: the question returns no scored result, so there is nothing to test differently.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'Referral rates describe process, not the quality of laws passed. The missing input here is time — the current term has not finished — rather than an unavailable source.',
  },
  R1: {
    headline: 'Exposure to fine particulate pollution rose over the decade while the comparison countries improved, and the level remains many times the health guideline.',
    post_2014_assessment: 'Registered question test: No — evidence does not support this, on both parts. Population-weighted PM2.5 exposure rose from 51.7 to 54.1 micrograms per cubic metre between 2014 and 2023, while the median comparison country improved by 1.4. This is the only question on the site where the evidence does not support the proposition at all.',
    decade_comparison: 'No admitted two-decade metric. Air quality is not in the two-decade register, so there is no ten-year-average comparison to place beside this.',
    sensitivity: 'The finding is not an artefact of the endpoint year. The series is volatile — 50.7 in 2022 against 54.1 in 2023 — so comparing three-year averages instead, for India and all six peers alike, gives 52.3 rising to 53.4 against a peer median change of -0.7. The conclusion is unchanged.',
    why_they_differ: 'Not applicable — only one owner speaks to this question.',
    attribution_boundary: 'A modelled estimate of average population exposure across a governing boundary, not a reading from India’s own monitoring stations, which could not be obtained. Exposure reflects industry, transport, agriculture, household fuel and weather. The comparison does not attribute it to any administration.',
  },
}

// NARRATIVE_FRAMEWORK §5.5. The applied result of the headline-selection rule.
// This set is not editorial preference: `test_headline_selection_rule` re-checks
// every representation rule in §5.2 against live verdict data, so the set cannot
// drift into favouring a tone. The other ten questions are supporting analyses —
// reachable everywhere, never deleted or hidden.
export const HEADLINE_QUESTIONS = ['E1', 'E2', 'E5', 'E6', 'E9', 'D1', 'D2', 'D3c', 'D4', 'D5', 'D7', 'D8', 'G1', 'R1', 'S1']

// §5.2's "household or citizen outcome" criterion, declared so the rule can be
// tested rather than asserted.
export const CITIZEN_OUTCOME_QUESTIONS = ['E4', 'E5', 'E6', 'E9', 'E11', 'E12', 'D1', 'D2', 'D3a', 'D3c', 'D4', 'D5', 'D7', 'D8', 'R1']

// NARRATIVE_FRAMEWORK §4. Every card declares which kind of comparison it makes,
// so a reader is never left to assume two decade averages where there are none.
export const COMPARISON_TYPES = {
  E1: 'two_equal_periods', E2: 'two_equal_periods', E7: 'two_equal_periods',
  E10: 'two_equal_periods', G3: 'two_equal_periods', R1: 'two_equal_periods',
  E3: 'available_baseline', E4: 'two_equal_periods', E5: 'available_baseline',
  E11: 'available_baseline', E12: 'available_baseline',
  E6: 'two_equal_periods', E9: 'available_baseline',
  D1: 'available_baseline', D2: 'available_baseline', D3a: 'two_equal_periods',
  D3b: 'two_equal_periods', D3c: 'two_equal_periods', D4: 'available_baseline',
  D5: 'two_equal_periods', D6: 'two_equal_periods', D7: 'available_baseline', D8: 'available_baseline',
  G1: 'available_baseline', G2: 'available_baseline',
  S1: 'available_baseline', S2: 'since_launch', S3: 'since_launch',
}

export const COMPARISON_TYPE_LABELS = {
  two_equal_periods: {
    short: 'Two equal periods',
    detail: 'Compares FY2005–FY2014 with FY2015–FY2024, or an equivalent like-for-like pair of windows.',
  },
  available_baseline: {
    short: 'Available historical baseline',
    detail: 'Compares the earliest comparable observation with a later one. These are not two decade averages, and are not presented as such.',
  },
  since_launch: {
    short: 'Since launch',
    detail: 'The programme began after 2014, so no pre-2014 counterpart exists. This tracks reach and use since it started, and is not a before-and-after comparison.',
  },
}

// NARRATIVE_FRAMEWORK §4.1. Programmes created after 2014 have no pre-2014
// counterpart, so they get a different card entirely rather than a forced
// before/after frame. Sections that cannot be filled from held data state their
// absence explicitly — they are never omitted, because a silent gap reads as a
// finding of "nothing to report".
export const SINCE_LAUNCH = {
  S2: {
    programme: 'PM-KISAN',
    launched: 'February 2019',
    promise: 'An income transfer of ₹6,000 a year, paid in three instalments, to every eligible landholding farmer family.',
    reach: 'The 19th instalment reached 9.88 crore beneficiaries — 6.2% above the 9.31 crore agricultural households the 2019 Situation Assessment Survey estimated. That is a descriptive comparison between two different populations, not a measure of reach.',
    distribution: 'Across the 28 states that can be matched to a survey estimate, the ratio of beneficiaries to agricultural households varies widely: a coefficient of variation of 0.37, from roughly a third in Manipur to close to double in Kerala.',
    trajectory: null,
    trajectory_absent: 'Only a single instalment snapshot is held, so no trend since launch can be shown. Whether coverage rose, plateaued or fell over the programme’s life is not answerable from the ingested data.',
    unmeasured: 'The scheme defines eligibility around cultivable-landholding farmer families with categorical exclusions; the survey counts the broader population of agricultural households. Without an eligibility-matched denominator by state, neither reach nor leakage can be estimated, and none is inferred here.',
    audit_absent: 'No audit or evaluation findings are ingested for this programme, so implementation risk is not reported. This is an absence of evidence in this project, not evidence that none exists.',
  },
  S3: {
    programme: 'Ayushman Bharat PM-JAY',
    launched: 'September 2018',
    promise: 'Cashless hospital cover of ₹5 lakh per family per year for eligible households, later extended to everyone aged 70 and over.',
    reach: 'The parliamentary table of 31 December 2025 covers 32 implementing states and union territories. A separate universal 70+ tier records 1.14 crore cards and 12.48 lakh admissions as of 28 February 2026, and is kept apart from the main pool. Both are dated cumulative totals and newer national figures have since been announced; they are not shown here because the later answers report national aggregates only, and a national total cannot replace a state table without changing what is being counted.',
    distribution: 'Admissions are concentrated: the five largest states account for 47.0% of all admissions. States with more cards do record more admissions — a rank correlation of 0.81 — but that is a relationship between two administrative counts, not a measure of whether people who needed care received it.',
    trajectory: null,
    trajectory_absent: 'Only a single cross-section of cards and admissions is held, with no year-by-year series, so no trend since launch can be shown.',
    unmeasured: 'The state table combines the SECC-based pool, state-funded expansions and the 70+ tier, which cannot be separated. Card counts are not use, and admissions are not health outcomes; neither is treated as the other.',
    audit_absent: 'No audit or evaluation findings are ingested for this programme, so implementation risk is not reported. This is an absence of evidence in this project, not evidence that none exists.',
  },
}

// Held survey evidence, embedded — framework Amendments N12 and N13.
//
// Routing is by the publisher's own topic group, never by indicator. Every
// published group must appear here exactly once; a test fails if the survey
// adds one we have not placed.
//
// The buckets are named for what the measures ARE. An earlier version filed all
// seventeen groups under "health", which was simply wrong: spousal violence,
// bank accounts, land ownership, schooling and internet use are not health
// measures, and calling them that misdescribes both them and the survey.
export const SURVEY_BUCKETS = [
  {
    id: 'health',
    title: 'Health and healthcare',
    blurb: 'Care during pregnancy and birth, child vaccination and illness, and adult weight, blood pressure and blood sugar.',
    groups: [
      'Antenatal Care (for last birth in the 5 years before the survey)',
      'Delivery Care (for births in the 5 years before the survey)',
      'Postnatal Care (for last birth in the 5 years before the survey)',
      'Child Vaccinations and Vitamin A Supplementation',
      'Treatment of Childhood Diseases (children under age 5 years)',
      'Child Feeding Practices and Nutritional Status of Children',
      'Nutritional Status of Adults (age 15-49 years)',
      'Women',
      'Men',
    ],
  },
  {
    id: 'family',
    title: 'Family planning and fertility',
    blurb: 'Contraceptive use, unmet need, age at marriage and childbearing.',
    groups: [
      'Current Use of Family Planning Methods (currently married women age 15–49 years)',
      'Unmet Need for Family Planning (currently married women age 15–49 years)',
      'Marriage and Fertility',
    ],
  },
  {
    id: 'risks',
    title: 'Tobacco and alcohol',
    blurb: 'Self-reported use among adults, by sex.',
    groups: ['Tobacco Use and Alcohol Consumption among Adults (age 15 years and above)'],
  },
  {
    id: 'agency',
    title: 'Women’s agency and safety',
    blurb: 'Decision-making, earnings, assets — and experience of violence.',
    contentNote: 'Includes measures of physical and sexual violence, including violence experienced before the age of 18.',
    groups: [
      "Women's Empowerment (women age 15-49 years)",
      'Gender Based Violence (age 18-49 years)',
    ],
  },
  {
    id: 'schooling',
    title: 'Schooling and connectivity',
    blurb: 'Years of schooling completed and whether adults have ever used the internet.',
    groups: ['Characteristics of Adults (age 15-49 years)'],
  },
  {
    id: 'households',
    title: 'Households and population',
    blurb: 'Age structure, and what households have — bank accounts, iodised salt, land in a woman’s name.',
    groups: ['Population and Household Profile'],
  },
]

// The survey prints its blood-sugar and blood-pressure block twice under
// one-word headings, "Women" and "Men". Those headings are the only thing
// telling the two sets of figures apart, so they are kept — but shown with the
// subject they head, because a topic called "Men" tells a reader nothing.
export const SURVEY_GROUP_TITLES = {
  Women: 'Blood sugar and blood pressure — women',
  Men: 'Blood sugar and blood pressure — men',
}

// An area the survey itself no longer fills.
export const SURVEY_DROPPED = 'NFHS-6 also drops measures the previous round carried: all four cancer-screening indicators, anaemia, knowledge of HIV/AIDS, and the survey’s own infant and child mortality rates. They are held here for rounds 4 and 5 and are not shown as a current level, because there is no current level to show.'

export const SURVEY_CONTEXT = {
  // The one fixed form of words N12 rule 5 requires, on every module.
  label: 'Broader NFHS evidence — shown for context, not used in this finding.',
  source: 'https://www.nfhsiips.in/nfhsuser/index.php',
  sourceLabel: 'NFHS-6 fact sheets, IIPS',
  seriesId: 'nfhs.key_indicators',
  // Said once per page, not once per module.
  howToRead: 'Every figure is the survey’s own, for the round named on it. Where the survey used the same words in an earlier round, that round’s figure is shown too — as a second published number, never as a change worked out from the pair. Nothing here is a before-and-after-2014 comparison: the earliest round is NFHS-4, fieldwork 2015-16.',
  sectorAria: 'Rural or urban',
  smallSample: 'Small sample: the survey flags this figure as resting on few cases.',
  expand: 'Show',
  collapse: 'Hide',
}

// Held administrative health-system records, embedded as context on the Social
// page (framework Amendment N14). Two publications, two ministries, two
// vintages, and each block states its own — a single "as of" line covering both
// would be wrong about one of them.
export const HEALTH_SYSTEM_CONTEXT = {
  // The one fixed form of words N14 requires, on every module.
  label: 'Official health-system records — shown for context, not used in any finding here.',
  expand: 'Show',
  collapse: 'Hide',
  financing: {
    eyebrow: 'Context, not evidence',
    title: 'What India spends on health, and who pays',
    source: 'https://nhsrcindia.org/national-health-accounts-records',
    sourceLabel: 'National Health Accounts Estimates for India 2022-23, NHSRC',
    seriesId: 'nha.financing_indicators',
    howToRead: 'The National Health Accounts are the government’s own annual accounting of every rupee spent on health in India — public, private and household. Each figure below is the published estimate for the round named on it, and no change between rounds is worked out here. The series starts in 2013-14, so it can show a path since then and cannot be a before-and-after-2014 comparison.',
    parallelSeries: 'The share of the economy going into public health also appears above, in the question about health spending. That comparison uses an internationally harmonised series so that India can be set beside other countries; these accounts are India’s own, on a financial year rather than a calendar year, and the two put the figure in slightly different places. Both are published as their compilers report them and neither is derived from the other.',
    // How current this is, stated before anything is shown. These accounts are
    // slow by design and a reader who does not know that reads a three-year-old
    // figure as a stale one. Both dates verified against the publisher on
    // 2026-08-15: PIB announced this edition on 27 May 2026, and it is the
    // tenth and latest in the series.
    vintage: 'This is the most recent edition, and it covers the financial year April 2022 to March 2023. That gap is normal for these accounts rather than a sign of neglect: they reconcile budgets, insurance claims, company accounts and household surveys across the Union government, every state and the private sector before publishing, and the last four editions have each appeared about three years after the year they describe — this one in May 2026, the two before it in September 2024, and the one before those in April 2023. Nothing more recent has been published.',
    topics: [
      // Each question is its own heading with its own chart. Two earlier
      // builds are superseded and both were the same mistake in different
      // clothes: grouping the publisher's indicators by their unit, and then
      // hiding seven questions behind one selector. A reader arrives with a
      // question, not with a denominator.
      {
        id: 'who-pays',
        title: 'Who pays for health care in India?',
        blurb: 'Every rupee spent on health in India comes from somewhere: a government budget, a household’s own pocket, an insurance premium, or a donor. Pick a source to see the share of the total it accounted for in each round.',
        kind: 'question',
        slugs: ['ghe_pct_the', 'oope_pct_the', 'household_pct_the',
          'social_security_pct_the', 'private_insurance_pct_the',
          'external_funding_pct_the'],
      },
      {
        id: 'against-economy',
        title: 'How much of the economy goes into health?',
        blurb: 'The same spending measured against the size of the whole economy, so the figure means the same thing in a large year and a small one. Three of these are also restated on the rebased national accounts for the latest round only, and appear as a single point.',
        kind: 'question',
        slugs: ['the_pct_gdp', 'ghe_pct_gdp', 'oope_pct_gdp',
          'the_pct_gdp_new_series', 'ghe_pct_gdp_new_series',
          'oope_pct_gdp_new_series'],
      },
      {
        id: 'per-person',
        title: 'How much is that per person?',
        blurb: 'The same spending divided by the population. The current-price figures are in the money of the day, so part of any change is price rises; the constant-price one has those stripped out.',
        kind: 'question',
        slugs: ['the_per_capita_current', 'the_per_capita_constant',
          'ghe_per_capita_current', 'oope_per_capita_current'],
      },
      {
        id: 'union-or-states',
        title: 'Within government, does the money come from Delhi or from the states?',
        blurb: 'Health is largely a state subject in India, so public spending on it has two sources. These are shares of all public health spending, with the part routed through government-funded insurance and the part spent on running the system beside them.',
        kind: 'question',
        slugs: ['union_pct_ghe', 'state_pct_ghe', 'cghe_pct_ghe',
          'govt_voluntary_insurance_pct_ghe'],
      },
      {
        id: 'budget-priority',
        title: 'What share of everything government spends goes to health?',
        blurb: 'Of the whole government budget — roads, defence, schools, salaries and the rest — the part that went to health. This is a measure of priority inside the budget, which is a different question from how health spending compares with the economy.',
        kind: 'question',
        slugs: ['ghe_pct_gge'],
      },
      {
        id: 'running-or-building',
        title: 'Is the money running the system or building it?',
        blurb: 'Spending that keeps the system going for a year — salaries, medicines, electricity — against spending on things that outlast the year, such as hospitals and equipment. The AYUSH share sits here because it is measured against the same total.',
        kind: 'question',
        slugs: ['che_pct_the', 'capital_pct_the', 'ayush_pct_the'],
      },
      {
        id: 'medicines',
        title: 'How much of it goes on medicines?',
        blurb: 'Of the year’s running health spending, the part that went on medicines — prescribed, bought over a counter, and supplied during treatment.',
        kind: 'question',
        slugs: ['pharmaceutical_pct_che'],
      },
      {
        id: 'care-level',
        title: 'Primary, secondary and tertiary care',
        blurb: 'Primary care is the everyday level — a clinic visit, a vaccination, medicines bought over a counter. Secondary care is a stay in a general hospital or a visit to a specialist. Tertiary care is the most specialised treatment, at the largest hospitals. This is the publisher’s own allocation of current health spending across those levels, shown for government spending and for all spending together, and it is comparable only within the current accounting framework.',
        kind: 'care',
      },
      {
        id: 'providers',
        title: 'Who provides the care that is paid for',
        blurb: 'Where the money ends up: the kind of organisation that received it. A private hospital, a government hospital and a pharmacy are separate categories here and are never added together. This is a single round — the accounts print this split for the latest year only — so it shows where money went in 2022-23 and nothing about movement over time.',
        kind: 'providers',
        note: 'Every slice is a published share of current health expenditure. The smallest categories are a fraction of a percent and are drawn too thin to label; the full list below gives every one of them with its amount in rupees.',
      },
    ],
  },
  capacity: {
    eyebrow: 'Context, not evidence',
    title: 'The public health system: buildings and staff',
    source: 'https://hmis.mohfw.gov.in/#!/publications',
    sourceLabel: 'Health Dynamics of India (Infrastructure & Human Resources) 2023-24, Ministry of Health and Family Welfare',
    seriesId: 'mohfw.health_facilities',
    howToRead: 'Counts of government health facilities and of the people working in them, as on 31 March 2024. Where the publication prints 2005 beside 2024, both are shown as it prints them and no difference is worked out here. National totals only: the publication reports every state, but state boundaries changed in 2014 and again in 2019 and this project has not settled how to compare across them.',
    vintage: 'This is the most recent edition, covering the position on 31 March 2024, and it was published about nine months later — this count is quick in a way the health accounts above are not. The ministry issues it without machine-readable text, so the figures here are read from a full transcription of the published pages rather than from the file itself. That transcription is not taken on trust: the 2005 column it carries is checked cell by cell, state by state, against the earlier edition that does have readable text — about a thousand figures — and every 2024 column is checked against the sum of its own state rows. A single disagreement stops the data being published at all.',
    counted: 'A facility here is one that exists and reports. Whether it is staffed is a separate question, and the staffing tables below are the only evidence about it on this page. The requirement column is the publication’s own norm — one doctor for each primary health centre, and so on — not an assessment of need. The national vacancy and shortfall totals are sums of the state figures with surpluses elsewhere left out, which is the publisher’s method and is why they do not reconcile with the columns beside them. Two things this edition stopped printing are left as gaps rather than filled from the older one: there is no 2005 comparison for auxiliary nurse midwives, and the specialists table no longer carries a requirement or a shortfall.',
    topics: [
      {
        id: 'facilities',
        title: 'Facilities and beds',
        blurb: 'Sub-centres, primary and community health centres, hospitals and medical colleges, with the beds in them.',
        kind: 'facilities',
      },
      {
        id: 'workforce',
        title: 'Posts required, sanctioned, filled and vacant',
        blurb: 'Rural cadres, as the publication prints them for 2005 and for 2024.',
        kind: 'workforce',
      },
    ],
  },
}

// The accounts write in acronyms — THE, GHE, CHE, GGE, OOPE — and the labels
// this project quotes verbatim carry them. The quote stays exact, because a
// reader checking a figure against the report needs the report's own wording;
// the expansion is printed beside it instead of replacing it.
export const FINANCING_ACRONYMS = {
  THE: 'total health expenditure — everything spent on health in India, by governments, households and insurers together',
  GHE: 'government health expenditure — the part of that paid from public budgets',
  CHE: 'current health expenditure — the part spent on running the system that year, excluding buildings and equipment',
  GGE: 'general government expenditure — everything government spends, on everything',
  OOPE: 'out-of-pocket expenditure — what households pay directly at the point of care',
  CGHE: 'current government health expenditure — public spending on running the system that year',
}

// A short reader-facing name for each measure, for the selector and the chart
// heading. The publisher's own label is longer and more precise ("Government
// Health Expenditure (GHE) as a percent of THE") and is printed under every
// chart, so nothing is renamed away — but a dropdown of twenty-word acronym
// strings is a dropdown nobody reads.
export const FINANCING_SHORT = {
  ghe_pct_the: 'Government',
  oope_pct_the: 'Households, paid at the point of care',
  household_pct_the: 'Households, including insurance premiums',
  social_security_pct_the: 'Government-financed insurance and employee schemes',
  private_insurance_pct_the: 'Commercial health insurers',
  external_funding_pct_the: 'Donors from outside India',
  the_pct_gdp: 'All health spending',
  ghe_pct_gdp: 'Government health spending',
  oope_pct_gdp: 'Paid directly by households',
  the_pct_gdp_new_series: 'All health spending, on the rebased accounts',
  ghe_pct_gdp_new_series: 'Government health spending, on the rebased accounts',
  oope_pct_gdp_new_series: 'Paid directly by households, on the rebased accounts',
  the_per_capita_current: 'All health spending, money of the day',
  the_per_capita_constant: 'All health spending, price rises stripped out',
  ghe_per_capita_current: 'Government health spending',
  oope_per_capita_current: 'Paid directly by households',
  union_pct_ghe: 'The Union government’s share',
  state_pct_ghe: 'The states’ share',
  cghe_pct_ghe: 'Spent on running the system',
  govt_voluntary_insurance_pct_ghe: 'Routed through government-funded insurance',
  ghe_pct_gge: 'Health’s share of the government budget',
  che_pct_the: 'Running the system',
  capital_pct_the: 'Building the system',
  ayush_pct_the: 'AYUSH',
  pharmaceutical_pct_che: 'Medicines',
}

// One plain sentence for every health-accounts measure, because the publisher's
// own label is a correct name and an explanation to nobody: "GHE as a percent of
// GGE" tells a reader nothing they did not already know. Each says what the
// measure counts and, where the denominator does the work, what it is measured
// against. None of them says whether the number is high, low or moving.
export const FINANCING_PLAIN = {
  ghe_pct_the: 'Of every rupee spent on health care in India — by governments, households, employers and insurers together — the part that came from the public purse.',
  oope_pct_the: 'The part of the country’s health bill that people paid themselves when they were treated — cash at a counter, not a tax, a premium or a scheme.',
  household_pct_the: 'Everything households put in, counting both what they paid at the point of care and the insurance premiums and contributions they paid in advance.',
  social_security_pct_the: 'Spending through government-financed insurance and employee schemes — Ayushman Bharat, state schemes, and the cover that comes with a government job.',
  private_insurance_pct_the: 'Spending that flowed through commercial health insurers, paid for by premiums from households or their employers.',
  external_funding_pct_the: 'Money from outside the country: foreign governments, international agencies and overseas donors.',
  the_pct_gdp: 'All health spending in the country, set against the size of the whole economy, so that the figure means the same thing in a large year and a small one.',
  the_pct_gdp_new_series: 'The same measure recalculated against the rebased national accounts, which the report prints for the latest round only — hence the single point.',
  the_per_capita_current: 'All health spending in the country divided by its population — in the money of the day, so part of any change is price rises.',
  the_per_capita_constant: 'The same per-person figure with price rises stripped out, so it can be read across years as a change in what the money bought.',
  ghe_pct_gdp: 'Public spending on health measured against the size of the economy. This is the measure most often quoted in debates about how much India spends on health.',
  ghe_pct_gdp_new_series: 'The same public-spending measure against the rebased national accounts, printed for the latest round only.',
  ghe_per_capita_current: 'What all governments together spent on health in a year, divided by the population — in the money of the day.',
  ghe_pct_gge: 'Of everything government spends — roads, defence, schools, salaries — the share that went to health, which is a measure of priority inside the budget.',
  oope_pct_gdp: 'What households paid directly for treatment, measured against the size of the economy.',
  oope_pct_gdp_new_series: 'The same household-payment measure against the rebased national accounts, printed for the latest round only.',
  oope_per_capita_current: 'What households paid directly for treatment in a year, divided by the population. It is an average, and says nothing about how unevenly those payments fall.',
  union_pct_ghe: 'Of all public spending on health, the part that came from the Union government in Delhi.',
  state_pct_ghe: 'Of all public spending on health, the part that came from state governments — health being largely a state subject in India.',
  cghe_pct_ghe: 'Of all public spending on health, the part that went on running the system year to year — salaries, medicines, electricity — rather than on building it.',
  govt_voluntary_insurance_pct_ghe: 'Of all public spending on health, the part routed through government-funded insurance that people join rather than buy, Ayushman Bharat chief among them.',
  che_pct_the: 'Of all health spending, the part that went on running the system that year — salaries, medicines, electricity — rather than on buildings and equipment.',
  capital_pct_the: 'The part of health spending that went into building the system rather than running it: hospitals, equipment and other assets that last beyond the year.',
  ayush_pct_the: 'The share of health spending that went to Ayurveda, Yoga, Naturopathy, Unani, Siddha and Homoeopathy rather than to allopathic care.',
  pharmaceutical_pct_che: 'The share of the year’s running health spending that went on medicines — prescribed, over the counter, and those supplied during treatment.',
}

export const HEALTH_AREA_LABELS = { rural: 'Rural', urban: 'Urban', all: 'All areas' }

// A published table shown on section 1 as descriptive context, on the same
// terms as the survey levels below it (Amendment N13): no anchor, no
// judgement, no direction word, and every figure the publisher's own.
//
// The area columns are the publication's own classifications and are **not
// added together anywhere** — tribal areas are reported in their own right and
// overlap the rural count, and the hospital and medical-college rows are
// national totals the publication does not split by area at all. Both facts
// are stated on the page rather than left for a reader to assume.
export const HEALTH_FACILITIES_TODAY = {
  eyebrow: 'Descriptive context',
  title: 'The public health system, as it was counted',
  standfirst: 'Every government health facility the ministry counted in its most recent annual return, as on 31 March 2024.',
  areas: [
    { key: 'rural', label: 'Rural' },
    { key: 'urban', label: 'Urban' },
    { key: 'tribal', label: 'Tribal' },
    { key: 'all', label: 'Not split by area' },
  ],
  rows: [
    { facility: 'Sub-centre', label: 'Sub-centres' },
    { facility: 'Primary Health Centre', label: 'Primary health centres' },
    { facility: 'Community Health Centre', label: 'Community health centres' },
    { facility: 'Sub-divisional hospital', label: 'Sub-divisional hospitals' },
    { facility: 'District hospital', label: 'District hospitals' },
    { facility: 'Medical college', label: 'Medical colleges' },
  ],
  note: 'The columns are the publication’s own and are not added together here. Tribal areas are counted in their own right and overlap the rural column rather than sitting beside it, and the last three rows are national totals the publication does not split by area. Sub-centres, primary and community health centres are the three tiers of the rural primary-care system; the hospitals and medical colleges above them are counted once.',
  linkLabel: 'See these counts against 2005, and the staffing beside them',
}

// Section 1 — descriptive current survey levels (Amendment N13). Not
// `level_card`s: they carry no position anchor, and N2's anchor rule is
// unchanged for the cards that are.
export const SURVEY_TODAY = {
  eyebrow: 'Descriptive context',
  title: 'What the household survey measured',
  standfirst: 'One measure from each topic the National Family Health Survey covers — taken in the survey’s own order, not chosen for interest. These are current levels with nothing to place them against, which is why they sit apart from the cards above and are judged nowhere.',
  linkLabel: 'See every measure',
}
