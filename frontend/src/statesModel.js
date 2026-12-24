import dashboard from './data/dashboard.json'
import { STATES as COPY } from './content/public.js'

export const STATE_COPY = COPY

export const STATE_DOMAINS = [
  { id: 'economy', label: 'State income' },
  { id: 'vitals', label: 'Vital rates' },
  { id: 'survey', label: 'Household survey' },
  { id: 'prices', label: 'Prices' },
  { id: 'tax', label: 'GST' },
  { id: 'schemes', label: 'Schemes' },
]

const NATIONAL = new Set(['All India', 'India'])
const SKIP_GST = new Set(['Center Jurisdiction'])

const GST_SKIP_FOLD = new Set(['center-jurisdiction'])

function gstDates(basis) {
  const dates = dashboard.series.gst_state
    .filter((row) => row.basis === basis && !SKIP_GST.has(row.state))
    .map((row) => row.date)
  return { first: dates.reduce((a, b) => (a < b ? a : b)), latest: dates.reduce((a, b) => (a > b ? a : b)) }
}

const GST_BASIS = 'incl_cess'
const GST_SPAN = gstDates(GST_BASIS)

// The two consumer-price bases, described by the export rather than by this
// file. The state price items below read their labels and periods from here, so
// the vintage a reader sees is always the vintage that was exported.
const CPI_BASES = dashboard.cpi_bases || {}
const CPI_LEGACY_ROWS = dashboard.series.cpi_state_monthly_legacy || []
const CPI_CURRENT_STATE_ROWS = (dashboard.series.cpi_2024_states || [])
  .filter((row) => row.sector === 'Combined')
// Every published month is offered, not two of them. The map draws one month
// at a time because a choropleth can only carry one number per shape; the
// control below the map is how the reader moves through the record, and the
// earlier vintage is the first month the base ever published.
const CPI_LEGACY_LATEST = (CPI_BASES.legacy || {}).latest
const CPI_LEGACY_FIRST = (CPI_BASES.legacy || {}).first
const CPI_CURRENT_LATEST = (CPI_BASES.current || {}).latest
const CPI_CURRENT_FIRST = (CPI_BASES.current || {}).first_inflation_month
const MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December']
const monthsOf = (rows, key) => [...new Set(rows
  .filter((row) => row[key] != null)
  .map((row) => row.date))].sort().reverse()
const monthLabel = (date) => (date
  ? `${MONTH_NAMES[Number(date.slice(5)) - 1]} ${date.slice(0, 4)}`
  : '')
const CPI_LEGACY_MONTHS = monthsOf(CPI_LEGACY_ROWS, 'index')
  .map((date) => [date, monthLabel(date)])
// The base-2024 map shows the publisher's year-on-year figure, which exists
// only from January 2026. Months carrying a level and no rate are not offered,
// because there is nothing to colour the map with.
const CPI_CURRENT_MONTHS = monthsOf(CPI_CURRENT_STATE_ROWS, 'inflation_yoy')
  .map((date) => [date, monthLabel(date)])

const ROUND_LABEL = {
  4: 'NFHS-4 (2015–16)',
  5: 'NFHS-5 (2019–21)',
  6: 'NFHS-6 (2023–24)',
}

function nfhsItem(row) {
  return {
    ...row,
    domain: 'survey',
    kind: 'nfhs',
    format: 'percent',
    firstLabel: ROUND_LABEL[row.firstRound],
    latestLabel: ROUND_LABEL[row.latestRound],
    note: row.note || COPY.manipur,
    how: row.firstRound === 4 && row.latestRound === 6
      ? `Combined rural and urban figures from ${ROUND_LABEL[4]} and ${ROUND_LABEL[6]}. Both rounds are after 2014. NFHS-6 does not cover Manipur.`
      : `Combined rural and urban figures from ${ROUND_LABEL[row.firstRound]} and ${ROUND_LABEL[row.latestRound]}. NFHS-6 does not publish this measure.`,
  }
}

export const STATE_ITEMS = [
  {
    id: 'state-income-now',
    domain: 'economy',
    cluster: 'Current economic level',
    short: 'Income per person',
    title: 'Per-capita net state domestic product, FY2025',
    unit: '₹ per person at current prices',
    latestLabel: 'FY2025 actual',
    kind: 'state-income',
    format: 'crore',
    desirable: 'higher',
    note: 'A current-price level, not a cost-of-living-adjusted welfare ranking. FY2026 estimates are excluded because many states are blank. State-boundary histories are not joined.',
    what: 'The net value of production attributed to each resident, as the RBI table publishes it.',
    how: 'RBI Handbook Table 9, current prices, 2011-12 base. This view uses the latest broadly complete actual year and does not compare it with an earlier geography.',
  },
  {
    id: 'srs-imr-compare',
    domain: 'vitals',
    cluster: 'Publisher comparison',
    short: 'Infant mortality, printed averages',
    title: COPY.srsTitle,
    unit: 'deaths per 1,000 live births',
    firstLabel: '2012–14 average',
    latestLabel: '2022–24 average',
    kind: 'srs-compare',
    format: 'rate',
    desirable: 'lower',
    note: COPY.srsNote,
    what: 'Infant deaths in the first year of life, as ORGI prints them for each state.',
    how: 'ORGI’s own three-year averages for 2012–14 and 2022–24 (Statement 47). This page does not average annual rows. Only geographies whose boundaries did not change enter this comparison.',
  },
  {
    id: 'srs-imr-now',
    domain: 'vitals',
    cluster: 'Current SRS levels',
    short: 'Infant mortality, 2024',
    title: 'Infant mortality rate, 2024',
    unit: 'deaths per 1,000 live births',
    latestLabel: '2024',
    kind: 'srs-level',
    format: 'rate',
    desirable: 'lower',
    metric: 'infant_mortality_rate',
    sourceTable: 'Statement 46',
    firstPeriod: null,
    latestPeriod: '2024',
    note: 'Bigger states in the Sample Registration System. Andhra Pradesh, Telangana and Jammu & Kashmir appear as they stand in 2024; they are not joined to an earlier geography.',
    what: 'Infant deaths in the first year of life in 2024, as ORGI publishes them for each state.',
    how: 'Statement 46, residence total, both sexes. A published 2024 figure, not the Statement 47 period averages.',
  },
  {
    id: 'srs-tfr',
    domain: 'vitals',
    cluster: 'Current SRS levels',
    short: 'Fertility, 2024',
    title: 'Total fertility rate, 2024',
    unit: 'children per woman',
    latestLabel: '2024',
    kind: 'srs-level',
    format: 'rate',
    desirable: 'lower',
    metric: 'total_fertility_rate',
    sourceTable: 'Statement 24',
    firstPeriod: null,
    latestPeriod: '2024',
    note: 'The publisher’s bigger-state panel, not every state and UT.',
    what: 'The average number of children a woman would have, as ORGI publishes it for 2024.',
    how: 'Statement 24, 2024, residence total. Printed values only.',
  },
  {
    id: 'srs-nmr',
    domain: 'vitals',
    cluster: 'Current SRS levels',
    short: 'Neonatal mortality',
    title: 'Neonatal mortality rate',
    unit: 'deaths per 1,000 live births',
    firstLabel: '2014',
    latestLabel: '2024',
    kind: 'srs-level',
    format: 'rate',
    desirable: 'lower',
    metric: 'neonatal_mortality_rate',
    sourceTable: 'Statement 48',
    firstPeriod: '2014',
    latestPeriod: '2024',
    note: 'Two printed years, not a publisher-owned period average. Andhra Pradesh, Telangana and Jammu & Kashmir are shown in each year as published; they are not one continuous geography.',
    what: 'Deaths in the first 28 days of life, as ORGI publishes them.',
    how: 'Statement 48, residence total, both sexes. 2014 and 2024 are the years the table prints.',
  },
  {
    id: 'srs-u5mr',
    domain: 'vitals',
    cluster: 'Current SRS levels',
    short: 'Under-five mortality',
    title: 'Under-five mortality rate',
    unit: 'deaths per 1,000 live births',
    firstLabel: '2014',
    latestLabel: '2024',
    kind: 'srs-level',
    format: 'rate',
    desirable: 'lower',
    metric: 'under_five_mortality_rate',
    sourceTable: 'Statement 53',
    firstPeriod: '2014',
    latestPeriod: '2024',
    note: 'Two printed years, not a publisher-owned period average. Andhra Pradesh, Telangana and Jammu & Kashmir are shown in each year as published; they are not one continuous geography.',
    what: 'Deaths before age five, as ORGI publishes them.',
    how: 'Statement 53, residence total, both sexes. 2014 and 2024 are the years the table prints.',
  },
  {
    id: 'srs-mmr',
    domain: 'vitals',
    cluster: 'Current SRS levels',
    short: 'Maternal mortality',
    title: 'Maternal mortality ratio, 2022–24',
    unit: 'deaths per 100,000 live births',
    latestLabel: '2022–24',
    kind: 'srs-level',
    format: 'rate',
    desirable: 'lower',
    metric: 'maternal_mortality_ratio',
    sourceTable: 'Table 1',
    firstPeriod: null,
    latestPeriod: '2022-24',
    note: 'A smaller state panel. Publisher aggregates such as regional groups are not mapped. This is a current window, not a before/after-2014 comparison.',
    what: 'Maternal deaths per 100,000 live births in 2022–24, as the special bulletin prints them.',
    how: 'Table 1 of the 2022–24 bulletin, state and UT rows only. Printed values; no averaging here.',
  },
  nfhsItem({
    id: 'stunting',
    cluster: 'Child nutrition',
    short: 'Stunting',
    title: 'Children under five who are stunted',
    unit: '% of children under 5',
    table: 'nfhs_nutrition',
    metric: 'stunting',
    firstRound: 4,
    latestRound: 6,
    desirable: 'lower',
    what: 'The share of children under five whose height is low for their age.',
  }),
  nfhsItem({
    id: 'underweight',
    cluster: 'Child nutrition',
    short: 'Underweight',
    title: 'Children under five who are underweight',
    unit: '% of children under 5',
    table: 'nfhs_nutrition',
    metric: 'underweight',
    firstRound: 4,
    latestRound: 6,
    desirable: 'lower',
    what: 'The share of children under five whose weight is low for their age.',
  }),
  nfhsItem({
    id: 'wasting',
    cluster: 'Child nutrition',
    short: 'Wasting',
    title: 'Children under five who are wasted',
    unit: '% of children under 5',
    table: 'nfhs_nutrition',
    metric: 'wasting',
    firstRound: 4,
    latestRound: 6,
    desirable: 'lower',
    what: 'The share of children under five whose weight is low for their height.',
  }),
  nfhsItem({
    id: 'child_anaemia',
    cluster: 'Anaemia',
    short: 'Child anaemia',
    title: 'Children with anaemia',
    unit: '% of children',
    table: 'nfhs_nutrition',
    metric: 'child_anaemia',
    firstRound: 4,
    latestRound: 5,
    desirable: 'lower',
    note: 'NFHS-6 does not publish anaemia. The latest mapped round is NFHS-5 (2019–21).',
    what: 'The share of children with anaemia, as NFHS publishes it.',
  }),
  nfhsItem({
    id: 'women_anaemia',
    cluster: 'Anaemia',
    short: 'Women’s anaemia',
    title: 'Women with anaemia',
    unit: '% of women',
    table: 'nfhs_nutrition',
    metric: 'women_anaemia',
    firstRound: 4,
    latestRound: 5,
    desirable: 'lower',
    note: 'NFHS-6 does not publish anaemia. The latest mapped round is NFHS-5 (2019–21).',
    what: 'The share of women with anaemia, as NFHS publishes it.',
  }),
  nfhsItem({
    id: 'electricity',
    cluster: 'Household access',
    short: 'Electricity',
    title: 'Households with electricity',
    unit: '% of households',
    table: 'nfhs_access',
    metric: 'electricity',
    firstRound: 4,
    latestRound: 6,
    desirable: 'higher',
    what: 'The share of households with electricity.',
  }),
  nfhsItem({
    id: 'improved_drinking_water',
    cluster: 'Household access',
    short: 'Drinking water',
    title: 'Households with an improved drinking-water source',
    unit: '% of households',
    table: 'nfhs_access',
    metric: 'improved_drinking_water',
    firstRound: 4,
    latestRound: 6,
    desirable: 'higher',
    what: 'The share of households with an improved drinking-water source. Broader than a functional tap.',
  }),
  nfhsItem({
    id: 'improved_sanitation',
    cluster: 'Household access',
    short: 'Sanitation',
    title: 'Households with improved sanitation',
    unit: '% of households',
    table: 'nfhs_access',
    metric: 'improved_sanitation',
    firstRound: 4,
    latestRound: 5,
    desirable: 'higher',
    note: 'NFHS-6 fact sheets omit sanitation. The latest mapped round is NFHS-5 (2019–21).',
    what: 'The share of households with improved sanitation.',
  }),
  nfhsItem({
    id: 'clean_cooking_fuel',
    cluster: 'Household access',
    short: 'Clean cooking fuel',
    title: 'Households using clean cooking fuel',
    unit: '% of households',
    table: 'nfhs_access',
    metric: 'clean_cooking_fuel',
    firstRound: 4,
    latestRound: 5,
    desirable: 'higher',
    note: 'NFHS-6 fact sheets omit cooking fuel. The latest mapped round is NFHS-5 (2019–21).',
    what: 'The share of households using clean fuel for cooking.',
  }),
  {
    id: 'cpi-level',
    domain: 'prices',
    cluster: 'Cost of living',
    short: 'Price level by state',
    title: 'The consumer price index in each state, as published',
    unit: 'index, 2012 = 100',
    firstLabel: monthLabel(CPI_LEGACY_FIRST),
    latestLabel: monthLabel(CPI_LEGACY_LATEST),
    kind: 'cpi-level',
    months: CPI_LEGACY_MONTHS,
    format: 'rate',
    desirable: 'lower',
    note: `The publisher\u2019s own index for each state, drawn one month at a time; the control under the map holds every month the source actually printed. Nothing is averaged into a year and nothing is rebased: 100 is the price level of 2012, so 200 means prices in that state are about twice what they were then. This base ended with ${monthLabel(CPI_LEGACY_LATEST)}; the months since are on a 2024 base, in the other panel here. Four things are left blank rather than filled in: April and May 2020 are missing from the state tables altogether and are not in the month list; Arunachal Pradesh prints a combined figure in only ten of these months, and is unfilled in the rest; Ladakh has no index on this base at all; and the base still prints Dadra & Nagar Haveli and Daman & Diu as two states where the map draws one, so that outline stays unfilled too. None of them is merged, carried forward or estimated.`,
    what: 'How high prices stand in each state on the official index, villages and towns together.',
    how: 'The published monthly index for the state. The month control holds the 154 months the state tables actually carry \u2014 January 2013 to December 2025, less April and May 2020, which the publisher did not print for states. The earlier vintage is the first of those months. States can be compared on this map because every state\u2019s index counts from the same year, 2012 \u2014 but each state prices its own basket, so this is how far prices rose there, not what a basket costs there.',
  },
  {
    id: 'cpi-current',
    domain: 'prices',
    cluster: 'Cost of living',
    short: 'Inflation now',
    title: 'Consumer price inflation by state, on the current index',
    unit: '% from a year earlier',
    firstLabel: monthLabel(CPI_CURRENT_FIRST),
    latestLabel: monthLabel(CPI_CURRENT_LATEST),
    kind: 'cpi-current',
    months: CPI_CURRENT_MONTHS,
    format: 'percent',
    desirable: 'lower',
    note: `The base-2024 index, villages and towns together. Its year-on-year figures begin with ${monthLabel(CPI_CURRENT_FIRST)}, the first month with a matching month a year earlier on this base; the months before that carry a level and no rate, so they are not offered here and nothing is calculated to fill them. Chandigarh publishes no rural index on this base, which does not affect its combined figure.`,
    what: 'How fast prices were rising in each state in the latest published month, as the publisher prints it.',
    how: 'The ministry\u2019s own year-on-year inflation figure for the state, all-sector combined. It is read as published and never recomputed, and it is not joined to the base-2012 panel beside it.',
  },
  {
    id: 'gst-gross',
    domain: 'tax',
    cluster: 'Collections',
    short: 'Gross GST, latest month',
    title: 'State-wise gross domestic GST collections',
    unit: '₹ crore',
    firstLabel: GST_SPAN.first,
    latestLabel: GST_SPAN.latest,
    kind: 'gst',
    format: 'crore',
    desirable: 'higher',
    note: 'Domestic collections only, so states do not sum to the national GST series. Import GST is excluded. Compensation-cess months after this basis are a different series and are not mixed in. Centre jurisdiction is not a state and is omitted.',
    what: 'Gross GST collected in the state that month, as the GST portal table prints it.',
    how: `Including compensation cess, ${GST_SPAN.first} to ${GST_SPAN.latest}. Each cell is that month’s published gross figure.`,
  },
  {
    id: 'pmkisan',
    domain: 'schemes',
    cluster: 'Snapshots',
    short: 'PM-KISAN beneficiaries',
    title: 'PM-KISAN 19th-instalment beneficiaries',
    unit: 'beneficiaries',
    latestLabel: '19th instalment',
    kind: 'count',
    format: 'count',
    source: 'pmkisan',
    valueKey: 'beneficiaries',
    nameKey: 'state_name',
    desirable: 'higher',
    note: 'A headcount, not a rate. Agricultural-household numbers from SAS 2019 are a different definition and are not used as a denominator.',
    what: 'How many people the 19th instalment lists as beneficiaries in each state.',
    how: 'One published snapshot. No eligibility rate is calculated here.',
  },
  {
    id: 'sas-2019',
    domain: 'schemes',
    cluster: 'Snapshots',
    short: 'Agricultural households',
    title: 'SAS 2019 agricultural households',
    unit: 'households',
    latestLabel: '2019',
    kind: 'count',
    format: 'count',
    source: 'sas_2019',
    valueKey: 'agricultural_households',
    nameKey: 'state_name',
    desirable: 'higher',
    note: 'Broader than PM-KISAN’s eligible landholding family. Not a denominator for the beneficiary map.',
    what: 'Agricultural households as SAS 2019 counts them.',
    how: 'One published cross-section of 28 states.',
  },
  {
    id: 'pmjay-cards',
    domain: 'schemes',
    cluster: 'Snapshots',
    short: 'PM-JAY cards',
    title: 'PM-JAY cards issued',
    unit: 'lakh cards',
    latestLabel: 'Published snapshot',
    kind: 'count',
    format: 'lakh',
    source: 'pmjay',
    valueKey: 'cards_lakh',
    nameKey: 'state_name',
    desirable: 'higher',
    note: COPY.excluded + ' These card counts also mix SECC, state expansions and the 70+ tier, so they are not comparable utilisation rates.',
    what: 'Cards issued, in lakh, as the state table prints them.',
    how: 'One snapshot. The tier is combined; this page does not turn it into a coverage rate.',
  },
  {
    id: 'pmjay-admissions',
    domain: 'schemes',
    cluster: 'Snapshots',
    short: 'PM-JAY admissions',
    title: 'PM-JAY hospital admissions',
    unit: 'lakh admissions',
    latestLabel: 'Published snapshot',
    kind: 'count',
    format: 'lakh',
    source: 'pmjay',
    valueKey: 'admissions_lakh',
    nameKey: 'state_name',
    desirable: 'higher',
    note: 'Admissions on the same mixed eligibility pool as the card counts. Not a utilisation rate.',
    what: 'Hospital admissions, in lakh, as the state table prints them.',
    how: 'One snapshot. No rate is calculated against cards or population.',
  },
]

export function stateItemsFor(domainId) {
  return STATE_ITEMS.filter((item) => item.domain === domainId)
}

export function stateClusters(items) {
  const order = []
  const by = new Map()
  for (const item of items) {
    if (!by.has(item.cluster)) {
      by.set(item.cluster, [])
      order.push(item.cluster)
    }
    by.get(item.cluster).push(item)
  }
  return order.map((name) => ({ name, items: by.get(name) }))
}

export function foldName(name) {
  return String(name)
    .toLowerCase()
    .replace(/nct of /g, '')
    .replace(/&/g, 'and')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
}

const MAP_ALIASES = {
  'andaman-and-n-islands': 'andaman-and-nicobar-islands',
  'puduchery': 'puducherry',
  'dadra-and-nagar-haveli': 'dadra-and-nagar-haveli-and-daman-and-diu',
  'daman-and-diu': 'dadra-and-nagar-haveli-and-daman-and-diu',
  'dadra-and-nagar-haveli-and-daman-and-d': 'dadra-and-nagar-haveli-and-daman-and-diu',
  // The base-2024 CPI prints this one with a leading article.
  'the-dadra-and-nagar-haveli-and-daman-and-diu': 'dadra-and-nagar-haveli-and-daman-and-diu',
}

export function mapIdFor(name) {
  const folded = foldName(name)
  return MAP_ALIASES[folded] || folded
}

export function rowsForMapId(rows, mapId) {
  return rows.filter((row) => mapIdFor(row.state) === mapId)
}

export function formatStateValue(item, value) {
  if (value == null) return 'not published'
  if (item.format === 'count') return Math.round(Number(value)).toLocaleString('en-IN')
  if (item.format === 'crore') return Math.round(Number(value)).toLocaleString('en-IN')
  if (item.format === 'lakh') return Number(value).toFixed(1)
  if (item.format === 'rate') return Number(value).toFixed(1)
  return `${Number(value).toFixed(1)}%`
}

export function valueOn(row, vintage) {
  return vintage === 'first' ? row.first : row.latest
}

export function vintagesOf(item) {
  if (!item.firstLabel) {
    return [{ id: 'latest', label: item.latestLabel, tag: 'Published' }]
  }
  return [
    { id: 'latest', label: item.latestLabel, tag: 'Latest published' },
    { id: 'first', label: item.firstLabel, tag: 'Earlier published' },
  ]
}

export function scaleOf(rows, vintage) {
  const values = rows.map((row) => valueOn(row, vintage)).filter((value) => value != null)
  if (!values.length) return null
  return { min: Math.min(...values), max: Math.max(...values) }
}

function hslToHex(h, s, l) {
  const sat = s / 100
  const light = l / 100
  const a = sat * Math.min(light, 1 - light)
  const f = (n) => {
    const k = (n + h / 30) % 12
    const channel = light - a * Math.max(Math.min(k - 3, 9 - k, 1), -1)
    return Math.round(255 * channel)
  }
  return `#${[f(0), f(8), f(4)].map((n) => n.toString(16).padStart(2, '0')).join('')}`
}

export function colourFor(value, scale) {
  if (value == null || !scale) return null
  if (scale.max === scale.min) return hslToHex(158, 64, 28)
  const t = Math.min(1, Math.max(0, (value - scale.min) / (scale.max - scale.min)))
  return hslToHex(158, 14 + t * 50, 91 - t * 63)
}

export function colourStops(scale, steps = 8) {
  if (!scale) return []
  return Array.from({ length: steps }, (_, i) => {
    const t = i / (steps - 1)
    return colourFor(scale.min + t * (scale.max - scale.min), scale)
  })
}

export function mapPaint(rows, vintage, scale) {
  const grouped = new Map()
  for (const row of rows) {
    const id = mapIdFor(row.state)
    const list = grouped.get(id) || []
    list.push(row)
    grouped.set(id, list)
  }
  const fills = {}
  const kind = {}
  for (const [id, list] of grouped) {
    const values = list.map((row) => valueOn(row, vintage)).filter((value) => value != null)
    if (!values.length) {
      fills[id] = null
      kind[id] = 'empty'
      continue
    }
    const unique = [...new Set(values.map((value) => Number(value).toFixed(1)))]
    if (unique.length > 1) {
      fills[id] = null
      kind[id] = 'mixed'
      continue
    }
    fills[id] = colourFor(values[0], scale)
    kind[id] = 'value'
  }
  return { fills, kind }
}

export function readingOf(item, month) {
  if (item.kind === 'srs-compare') return srsCompareReading()
  if (item.kind === 'srs-level') return srsLevelReading(item)
  if (item.kind === 'nfhs') return nfhsReading(item)
  if (item.kind === 'cpi-level') return cpiLevelReading(month)
  if (item.kind === 'cpi-current') return cpiCurrentReading(month)
  if (item.kind === 'gst') return gstReading()
  if (item.kind === 'state-income') return stateIncomeReading()
  return countReading(item)
}

function stateIncomeReading() {
  const rows = (dashboard.series.rbi_state_income || [])
    .filter((row) => row.fy === 2025)
    .map((row) => ({ state: row.state, first: null, latest: row.value_rupees }))
    .sort((a, b) => b.latest - a.latest)
  return { rows, national: { first: null, latest: null }, missing: [] }
}

function srsCompareReading() {
  const by = new Map()
  let national = { first: null, latest: null }
  for (const row of dashboard.series.srs_state_outcomes) {
    if (row.source_table !== 'Statement 47') continue
    if (row.residence !== 'total' || row.sex !== 'total') continue
    if (NATIONAL.has(row.entity) || row.entity_type === 'national') {
      if (row.period === '2012-14') national.first = row.value
      if (row.period === '2022-24') national.latest = row.value
      continue
    }
    if (!row.comparison_eligible) continue
    const entry = by.get(row.entity) || { state: row.entity }
    if (row.period === '2012-14') entry.first = row.value
    if (row.period === '2022-24') entry.latest = row.value
    by.set(row.entity, entry)
  }
  const rows = [...by.values()]
    .filter((row) => row.first != null && row.latest != null)
    .sort((a, b) => a.latest - b.latest)
  return { rows, national, missing: [] }
}

function srsLevelReading(item) {
  const by = new Map()
  let national = { first: null, latest: null }
  for (const row of dashboard.series.srs_state_outcomes) {
    if (row.metric !== item.metric) continue
    if (row.source_table !== item.sourceTable) continue
    if (row.residence !== 'total' || row.sex !== 'total') continue
    if (row.entity_type === 'aggregate') continue
    if (NATIONAL.has(row.entity) || row.entity_type === 'national') {
      if (item.firstPeriod && row.period === item.firstPeriod) national.first = row.value
      if (row.period === item.latestPeriod) national.latest = row.value
      continue
    }
    if (row.entity_type !== 'state_or_ut') continue
    const entry = by.get(row.entity) || { state: row.entity }
    if (item.firstPeriod && row.period === item.firstPeriod) entry.first = row.value
    if (row.period === item.latestPeriod) entry.latest = row.value
    by.set(row.entity, entry)
  }
  const rows = [...by.values()]
    .filter((row) => row.latest != null || row.first != null)
    .sort((a, b) => {
      if (a.latest == null) return 1
      if (b.latest == null) return -1
      return a.latest - b.latest
    })
  return { rows, national, missing: rows.filter((row) => row.latest == null).map((row) => row.state) }
}

function nfhsReading(item) {
  const source = dashboard.series[item.table]
  const by = new Map()
  let national = { first: null, latest: null }
  for (const row of source) {
    if (row.metric !== item.metric) continue
    if (row.sector !== 'Combined') continue
    if (NATIONAL.has(row.state)) {
      if (row.round === item.firstRound) national.first = row.value_pct
      if (row.round === item.latestRound) national.latest = row.value_pct
      continue
    }
    const entry = by.get(row.state) || { state: row.state }
    if (row.round === item.firstRound) entry.first = row.value_pct
    if (row.round === item.latestRound) entry.latest = row.value_pct
    by.set(row.state, entry)
  }
  const rows = [...by.values()]
    .filter((row) => row.first != null || row.latest != null)
    .sort((a, b) => {
      if (a.latest == null) return 1
      if (b.latest == null) return -1
      return item.desirable === 'lower' ? a.latest - b.latest : b.latest - a.latest
    })
  return {
    rows,
    national,
    missing: rows.filter((row) => row.latest == null).map((row) => row.state),
  }
}

// Two published months of one published column. Nothing is averaged, rebased
// or converted here; the map draws the index MOSPI printed.
function cpiLevelReading(month) {
  const latestDate = month || CPI_LEGACY_LATEST
  const by = new Map()
  for (const row of CPI_LEGACY_ROWS) {
    if (row.date !== CPI_LEGACY_FIRST && row.date !== latestDate) continue
    const entry = by.get(row.state) || { state: row.state }
    if (row.date === CPI_LEGACY_FIRST) entry.first = row.index
    if (row.date === latestDate) entry.latest = row.index
    by.set(row.state, entry)
  }
  const national = { first: null, latest: null }
  for (const row of dashboard.series.cpi_legacy_national || []) {
    if (row.sector !== 'Combined' || row.measure !== 'general') continue
    if (row.date === CPI_LEGACY_FIRST) national.first = row.index
    if (row.date === latestDate) national.latest = row.index
  }
  const rows = [...by.values()]
    .filter((row) => row.latest != null || row.first != null)
    .sort((a, b) => (b.latest || 0) - (a.latest || 0))
  return { rows, national, missing: rows.filter((row) => row.latest == null).map((row) => row.state) }
}

function cpiCurrentReading(month) {
  const latestDate = month || CPI_CURRENT_LATEST
  const by = new Map()
  for (const row of CPI_CURRENT_STATE_ROWS) {
    if (row.date !== CPI_CURRENT_FIRST && row.date !== latestDate) continue
    const entry = by.get(row.state) || { state: row.state }
    if (row.date === CPI_CURRENT_FIRST) entry.first = row.inflation_yoy
    if (row.date === latestDate) entry.latest = row.inflation_yoy
    by.set(row.state, entry)
  }
  const national = { first: null, latest: null }
  for (const row of dashboard.series.cpi_2024_national || []) {
    if (row.sector !== 'Combined' || row.division !== 'CPI (General)') continue
    if (row.date === CPI_CURRENT_FIRST) national.first = row.inflation_yoy
    if (row.date === latestDate) national.latest = row.inflation_yoy
  }
  const rows = [...by.values()]
    .filter((row) => row.latest != null || row.first != null)
    .sort((a, b) => {
      if (a.latest == null) return 1
      if (b.latest == null) return -1
      return b.latest - a.latest
    })
  return { rows, national, missing: rows.filter((row) => row.latest == null).map((row) => row.state) }
}

function gstReading() {
  const by = new Map()
  for (const row of dashboard.series.gst_state) {
    if (row.basis !== GST_BASIS) continue
    if (SKIP_GST.has(row.state)) continue
    if (GST_SKIP_FOLD.has(foldName(row.state))) continue
    const entry = by.get(row.state) || { state: row.state }
    if (row.date === GST_SPAN.first) entry.first = row.gross_domestic_crore
    if (row.date === GST_SPAN.latest) entry.latest = row.gross_domestic_crore
    by.set(row.state, entry)
  }
  const rows = [...by.values()]
    .filter((row) => row.latest != null || row.first != null)
    .sort((a, b) => (b.latest || 0) - (a.latest || 0))
  return { rows, national: { first: null, latest: null }, missing: [] }
}

function countReading(item) {
  const rows = dashboard.series[item.source].map((row) => ({
    state: row[item.nameKey],
    latest: row[item.valueKey],
    first: null,
  })).sort((a, b) => b.latest - a.latest)
  return { rows, national: { first: null, latest: null }, missing: [] }
}
