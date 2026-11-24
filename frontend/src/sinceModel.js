import dashboard from './data/dashboard.json'
import {
  PRICE_RECORD, RECORD_EXTRAS, SINCE_2005, TRAJECTORIES, WAGE_RECORD, WORK_RECORD,
} from './content/public.js'
import { contextSinceItems } from './domainContext.js'

const SURVEY_ROUNDS = ['2004-05', '2009-10', '2011-12', '2017-18', '2021-22', '2022-23', '2023-24']
const UNEMPLOYMENT_ROUNDS = ['1972-73', '1977-78', '1983', '1987-88', '1993-94', '1999-2000',
  '2004-05', '2009-10', '2011-12', '2017-18', '2021-22', '2022-23', '2023-24']
const LITERACY_ROUNDS = ['2004-05', '2009-10', '2011-12', '2017-18']
const PLFS_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December']

export const STATUS_LABELS = {
  self_employed: 'Self-employed', regular_wage_salaried: 'Regular salaried',
  casual_labour: 'Casual labour',
}
export const CONDITION_LABELS = {
  no_written_contract: 'No written job contract', no_paid_leave: 'No paid leave',
  no_social_security: 'No social-security benefit',
}
export const EDUCATION_LABELS = {
  not_literate: 'Not literate', literate_up_to_primary: 'Up to primary',
  middle: 'Middle', secondary_and_above: 'Secondary and above',
}
// Bar specs are built here rather than in the component. Reshaping a table for
// an axis is the model's job; the component that draws it should not have to
// know that GST is two readings and the salaried share is seven.
function barsByYear(rows, key, label, unit, { fyKey = 'fy', prefix = 'FY' } = {}) {
  return {
    unit,
    years: [label],
    groups: rows
      .filter((row) => row[key] != null)
      .map((row) => ({ name: `${prefix}${row[fyKey]}`, values: { [label]: row[key] } })),
  }
}

// Three counts of formal work in three different units, so each is its own
// chart. They are never added: two count registrations and one is a share of
// all workers.
function formalSpecs() {
  const rows = dashboard.series.formalization || []
  const of = (metric) => rows.filter((row) => row.metric === metric).sort((a, b) => a.fy - b.fy)
  const millions = (list, label) => ({
    unit: 'million',
    years: [label],
    groups: list.map((row) => ({ name: `FY${row.fy}`, values: { [label]: Number((row.value / 1e6).toFixed(2)) } })),
  })
  return [
    ['gst', 'Businesses registered for GST', millions(of('gst_taxpayer_base'), 'Taxpayers on the register')],
    ['epfo', 'New provident-fund subscribers', millions(of('epfo_net_payroll'), 'Subscribers added in the year')],
    ['salaried', 'Share of workers in a salaried job',
      barsByYear(of('plfs_regular_wage_share'), 'value', 'Regular salaried workers', '% of all workers')],
  ]
}

function courtSpecs() {
  const rows = dashboard.series.institutional_capacity || []
  // `comparable: false` is the source's own flag. Police vacancies carry it and
  // have one reading, so they are excluded rather than charted alone beside two
  // measures that do have a later figure.
  const of = (metric) => rows.filter((row) => row.metric === metric && row.comparable)
  const spec = (metric, label, unit, format = (value) => value) => ({
    unit,
    years: [label],
    groups: of(metric).map((row) => ({
      name: row.period.length > 4 ? row.period.slice(0, 7) : row.period,
      values: { [label]: format(row.value) },
    })),
  })
  return [
    ['judges', 'Judges\u2019 posts lying empty', spec('judge_vacancy_rate', 'Sanctioned posts empty', '% of sanctioned posts')],
    ['cic', 'Appeals waiting at the information commission',
      spec('cic_pending', 'Appeals pending', 'appeals')],
  ]
}

function scrutinySpec() {
  const rows = (dashboard.series.parliament_scrutiny || [])
    .filter((row) => row.metric === 'committee_referral_pct' && row.complete_term)
    .sort((a, b) => a.lok_sabha - b.lok_sabha)
  const label = 'Bills referred to a committee'
  return {
    unit: '% of bills introduced',
    years: [label],
    groups: rows.map((row) => ({ name: `${row.lok_sabha}th Lok Sabha`, values: { [label]: row.value } })),
  }
}

function baseChangeSpec() {
  const rows = dashboard.series.gdp_base_overlap || []
  const older = 'Old base, 2011-12'
  const newer = 'New base, 2022-23'
  return {
    unit: '% growth a year',
    years: [older, newer],
    groups: rows.map((row) => ({
      name: `FY${row.fy}`,
      values: { [older]: row.old_base_growth_pct, [newer]: row.new_base_growth_pct },
    })),
  }
}

// Two views of the same wage, in different units, so each states its own.
export const WAGE_VIEWS = [
  ['nominal', 'In rupees', '\u20b9 a day'],
  ['real', 'After price rises', '2014-15 = 100'],
]
export const WAGE_NOMINAL = [
  ['agricultural', 'Farm labour'],
  ['non_agricultural', 'Non-farm labour'],
]
export const WAGE_REAL = [
  ['agricultural_real', 'Farm labour'],
  ['non_agricultural_real', 'Non-farm labour'],
  ['pc_gdp_real', 'Output per person'],
]

// Keep RBI Centre debt and IMF general government debt on separate axes.
export const DEBT_VIEWS = [
  ['union', 'The Centre only', 'Reserve Bank of India'],
  ['general', 'Centre and states', 'IMF World Economic Outlook'],
]

// The reasons are a multiple-response question on a shrinking base, so they are
// never a stacked share and never sit on the headline's axis.
export const CLINIC_VIEWS = [
  ['use', 'How many stay away'],
  ['reasons', 'Why they stay away'],
]
export const CLINIC_REASONS = [
  ['poor_quality_of_care', 'Care is poor'],
  ['no_nearby_facility', 'No facility nearby'],
  ['waiting_time_too_long', 'Waiting time too long'],
  ['facility_timing_not_convenient', 'Opening hours do not suit'],
  ['health_personnel_often_absent', 'Staff often absent'],
]
export const CLINIC_ROUNDS = ['NFHS-3', 'NFHS-4', 'NFHS-5']

// Keep rent separate because it is published for urban areas only.
//
// Every entry is [key, label, sector, measure]. The key exists only so the
// chart can name a line; the sector and measure are how the published row is
// found. No value is averaged, rebased or otherwise altered on the way to the
// axis: what is drawn is the index MOSPI printed for that month.
export const PRICE_BASELINE = [['general', 'All prices', 'Combined', 'general']]
export const PRICE_ESSENTIALS = [
  ['food', 'Food', 'Combined', 'food'],
  ['fuel_light', 'Fuel and light', 'Combined', 'fuel_light'],
  ['health', 'Health care', 'Combined', 'health'],
  ['education', 'Schooling and fees', 'Combined', 'education'],
]
// Rent is urban-only in the price index; there is no village figure to set
// beside it, and none is invented.
export const PRICE_PLACES = [
  ['rural_general', 'Villages', 'Rural', 'general'],
  ['urban_general', 'Towns and cities', 'Urban', 'general'],
  ['urban_housing', 'Rent, towns and cities', 'Urban', 'housing'],
]
// Index levels and year-on-year rates use separate columns from MoSPI.
export const PRICE_VIEWS = [
  ['index', 'Index level', null],
  ['inflation_yoy', 'Year on year', '% from a year earlier'],
]

// The two consumer-price bases as the export describes them. Base labels and
// spans are read from here and never typed into a panel by hand, so a base year
// on screen always matches the rows drawn under it.
export const CPI_BASES = dashboard.cpi_bases || {}

// List the general index before the COICOP divisions.
const CPI_DIVISION_SHORT = {
  '01': 'Food and drink',
  '02': 'Paan and tobacco',
  '03': 'Clothing and footwear',
  '04': 'Housing and fuel',
  '05': 'Household goods',
  '06': 'Health',
  '07': 'Transport',
  '08': 'Phone and internet',
  '09': 'Recreation',
  '10': 'Education',
  '11': 'Eating out and hotels',
  '13': 'Personal care and other',
}

export const CPI_DIVISIONS = (() => {
  const rows = dashboard.series.cpi_2024_national || []
  const seen = new Map()
  for (const row of rows) {
    if (!seen.has(row.division)) seen.set(row.division, row.division_code)
  }
  return [...seen.entries()]
    .sort((a, b) => {
      if (a[1] == null) return -1
      if (b[1] == null) return 1
      return Number(a[1]) - Number(b[1])
    })
    .map(([division, code]) => [
      division,
      division === 'CPI (General)' ? 'All prices' : (CPI_DIVISION_SHORT[code] || division),
    ])
})()

export const CPI_VIEWS = PRICE_VIEWS

export const CPI_SECTORS = [
  ['Combined', 'Villages and towns'],
  ['Rural', 'Villages'],
  ['Urban', 'Towns and cities'],
]

// Three different things paid in three different ways: a monthly wage, a daily
// rate, and thirty days' takings. Each carries its own unit, so each is its own
// chart rather than three lines sharing an axis.
export const EARNINGS_MEASURES = [
  ['regular_wage_monthly', 'Salaried work', '₹ a month'],
  ['casual_daily', 'Casual work', '₹ a day'],
  ['self_employment_monthly', 'Self-employed', '₹ over 30 days'],
]
// Villages and towns only. The combined figure is published for 2023-24 alone,
// so offering it would give one of the two charts nothing to draw.
export const EARNINGS_SECTORS = [['rural', 'Villages'], ['urban', 'Towns and cities']]
export const EARNINGS_SEXES = { female: 'Women', male: 'Men', person: 'All workers' }
// The survey year runs July to June, so its quarters are these four in this
// order. Both rounds use the same four, which is what lets them sit side by
// side without either being relabelled.
export const EARNINGS_QUARTERS = [['Q3', 'Jul–Sep'], ['Q4', 'Oct–Dec'],
  ['Q1', 'Jan–Mar'], ['Q2', 'Apr–Jun']]
export const EARNINGS_ROUNDS = [['2017-18', 'July 2017 – June 2018'],
  ['2023-24', 'July 2023 – June 2024']]

// The survey's own eight broad divisions, named for what they are rather than
// by their NIC code. Eight lines will not fit a four-colour palette, so the
// reader picks one division and sees women and men within it.
export const INDUSTRY_LABELS = {
  agriculture: 'Farming, forestry and fishing',
  mining_quarrying: 'Mining and quarrying',
  manufacturing: 'Factories and workshops',
  electricity_water: 'Electricity, gas and water',
  construction: 'Building and construction',
  trade_hotel_restaurant: 'Shops, hotels and restaurants',
  transport_storage_communications: 'Transport, storage and communications',
  other_services: 'Other services',
}
// Rural and urban only, and male and female only. The combined column and the
// persons column exist for 2021-22 onward and nowhere earlier, so offering
// either would silently cut this run from twelve rounds to three.
export const INDUSTRY_ROUNDS = ['1977-78', '1983', '1987-88', '1993-94', '1999-2000',
  '2004-05', '2009-10', '2011-12', '2017-18', '2021-22', '2022-23', '2023-24']
export const INDUSTRY_SECTORS = [['rural', 'Villages'], ['urban', 'Towns and cities']]

// The publisher's own group names, in the order the reports print them. The
// closing `all` row is MoSPI's own residual-inclusive figure, not a total this
// site derives, so it is labelled for what it is wherever it appears.
export const SOCIAL_GROUP_ORDER = [
  ['scheduled_tribe', 'Scheduled Tribe'],
  ['scheduled_caste', 'Scheduled Caste'],
  ['other_backward_classes', 'Other Backward Classes'],
  ['others', 'Others'],
  ['all', 'All groups'],
]
export const RELIGIOUS_GROUP_ORDER = [
  ['hinduism', 'Hinduism'],
  ['islam', 'Islam'],
  ['christianity', 'Christianity'],
  ['sikhism', 'Sikhism'],
  ['all', 'All groups'],
]
// One measure at a time, each with its own denominator, so switching never
// silently changes what the axis means.
export const GROUP_MEASURES = [
  ['lfpr', 'In the job market', '% of people'],
  ['wpr', 'In work', '% of people'],
  ['unemployment_rate', 'Looking and not finding', '% of the labour force'],
]
export const GROUP_SEXES = [
  ['person', 'Everyone'], ['female', 'Women'], ['male', 'Men'],
]

export const API_EDUCATION_LABELS = {
  all: 'All education levels',
  not_literate: 'Not literate',
  literate_up_to_primary: 'Literate, up to primary',
  middle: 'Middle school',
  secondary: 'Secondary',
  higher_secondary: 'Higher secondary',
  diploma_certificate: 'Diploma or certificate',
  graduate: 'Graduate',
  postgraduate_and_above: 'Postgraduate and above',
  secondary_and_above: 'Secondary and above',
}

const r1 = dashboard.verdicts.find((row) => row.id === 'R1')

function plfsRows(table, filters) {
  return (dashboard.series[table] || []).filter(
    (row) => Object.entries(filters).every(([key, value]) => row[key] === value),
  )
}

// All-India (rural and urban together) is the only cut shown; the sector detail
// stays in the tidy table. Filtering here rather than in the panel keeps the
// sector claim in one place, next to the copy that states it.
function groupRows(groupType, metrics) {
  return (dashboard.series.plfs_social_groups || []).filter(
    (row) => row.group_type === groupType
      && row.sector === 'rural+urban'
      && metrics.includes(row.metric),
  )
}

const trajectoryById = Object.fromEntries(TRAJECTORIES.map((row) => [row.id, row]))

const TREND_HOW = {
  gdp_growth: 'The national statistics office adds up output across the economy each financial year and strips out price rises, so what is left is a change in activity rather than in prices. This is the 2011-12-base growth series used for the long run.',
  capex_share: 'From the Reserve Bank’s Handbook: capital expenditure divided by the Centre’s total expenditure that financial year. State budgets are outside this table.',
  interest_to_revenue: 'Interest the Centre paid during the financial year, divided by the revenue it actually collected, from the Reserve Bank’s Handbook. It is a share of receipts, not of GDP.',
  direct_tax_share: 'Income and corporation tax collections as a share of the Centre’s net tax revenue, from the same Handbook table. Indirect taxes make up the rest of that total; state taxes such as SGST are not in it.',
  imr: 'The Sample Registration System records births and infant deaths in a continuous national sample of villages and urban blocks, and publishes a calendar-year rate for India as a whole.',
  life_expectancy: 'Calculated from deaths by age in the Sample Registration System and published as overlapping five-year windows rather than a single year. Consecutive points share four of those years, so the line moves more smoothly than the underlying years did.',
  pm25: 'Annual exposure to fine particles (PM2.5), averaged over the country and weighted by where people live. The figures are the internationally comparable series this site holds, not a city-by-city monitor average.',
}


// Reshape RBI observations for charting without changing their values.
function trend(id, domainId, cluster, series) {
  const copy = trajectoryById[id]
  return {
    id,
    domainId,
    cluster,
    short: copy.title,
    title: copy.title,
    what: copy.what,
    how: TREND_HOW[id],
    shape: copy.shape,
    kind: 'trend',
    series,
  }
}

export const SINCE_COPY = SINCE_2005
export const WORK_COPY = WORK_RECORD

export const SINCE_DOMAINS = [
  { id: 'economy', label: 'Economy' },
  { id: 'health', label: 'Health' },
  { id: 'air', label: 'Air' },
  { id: 'work', label: 'Employment' },
  { id: 'schooling', label: 'Schooling' },
  { id: 'civic', label: 'Civic' },
]

export const SINCE_ITEMS = [
  trend('gdp_growth', 'economy', 'Output', {
    rows: dashboard.series.gdp_growth, xKey: 'fy', yKey: 'growth_pct', unit: '% a year', basis: 'FY',
  }),
  trend('imr', 'health', 'Survival', {
    rows: dashboard.series.srs_vitals.filter((row) => row.metric === 'infant_mortality_rate' && row.sex === 'total'),
    xKey: 'end_year', yKey: 'value', unit: 'per 1,000 live births', basis: 'CY',
  }),
  trend('life_expectancy', 'health', 'Survival', {
    rows: dashboard.series.srs_vitals.filter((row) => row.metric === 'life_expectancy' && row.sex === 'total'),
    xKey: 'end_year', yKey: 'value', unit: 'years', basis: 'CY',
  }),
  trend('pm25', 'air', 'Air', {
    rows: Object.entries(r1?.statistics?.india_series || {}).map(([year, value]) => ({ year: Number(year), value })),
    xKey: 'year', yKey: 'value', unit: 'µg/m³', basis: 'CY',
  }),
  {
    id: 'participation', domainId: 'work', cluster: 'Who is in work',
    short: 'Labour-force participation', ...WORK_RECORD.panels[0], kind: 'survey-sex',
    how: 'The National Sample Survey’s employment rounds through 2011-12, then the Periodic Labour Force Survey from 2017-18. Usual status, people aged 15 and above. The two surveys are drawn as separate instruments; no line is joined across the redesign.',
    series: {
      rows: plfsRows('plfs_participation', { metric: 'lfpr', category: '15+' }),
      sexes: ['person', 'female', 'male'], unit: '% of people aged 15+', rounds: SURVEY_ROUNDS,
    },
    breakNote: WORK_RECORD.breakNote,
  },
  {
    id: 'employment', domainId: 'work', cluster: 'Who is in work',
    short: 'Worker-population ratio', ...WORK_RECORD.panels[1], kind: 'survey-sex',
    how: 'The same labour-force surveys as participation, on the same usual-status basis. The worker-population ratio counts people who are working; it differs from participation only by those who are looking and have not found work.',
    series: {
      rows: plfsRows('plfs_participation', { metric: 'wpr', category: '15+' }),
      sexes: ['person', 'female', 'male'], unit: '% of people aged 15+', rounds: SURVEY_ROUNDS,
    },
    breakNote: WORK_RECORD.breakNote,
  },
  {
    id: 'unemployment', domainId: 'work', cluster: 'Who is in work',
    short: 'Unemployment', ...WORK_RECORD.unemployment, kind: 'unemployment',
    how: 'Usual-status unemployment among all ages, shown separately for rural and urban, women and men. NSS rounds through 2011-12 sit on one side of the gap; PLFS rounds from 2017-18 sit on the other. The two instruments are not compared.',
    series: {
      rural: plfsRows('plfs_unemployment', {
        metric: 'unemployment_rate', category: 'all ages', status: 'usual', sector: 'rural',
      }),
      urban: plfsRows('plfs_unemployment', {
        metric: 'unemployment_rate', category: 'all ages', status: 'usual', sector: 'urban',
      }),
      sexes: ['female', 'male'], unit: '% of the labour force', rounds: UNEMPLOYMENT_ROUNDS,
    },
    breakNote: WORK_RECORD.breakNote,
  },
  {
    id: 'quality', domainId: 'work', cluster: 'Kind of work',
    short: 'Salaried, self-employed, casual', ...WORK_RECORD.quality, kind: 'quality',
    how: 'The survey’s own classification of how a rural worker is engaged, published separately for women and men. There is no combined column in the source, so none is made here.',
    series: {
      female: plfsRows('plfs_job_quality', {
        metric: 'employment_status_share', sector: 'rural', sex: 'female',
      }),
      male: plfsRows('plfs_job_quality', {
        metric: 'employment_status_share', sector: 'rural', sex: 'male',
      }),
      labels: STATUS_LABELS, unit: '% of workers',
    },
  },
  {
    id: 'conditions', domainId: 'work', cluster: 'Kind of work',
    short: 'Contract, leave and cover', ...WORK_RECORD.conditions, kind: 'category',
    how: 'Asked only of regular salaried employees in non-agriculture, from 2004-05. Each line is the share without that protection. Self-employed and casual workers are not asked these questions.',
    series: {
      rows: plfsRows('plfs_job_quality', {
        metric: 'employment_condition', sector: 'rural+urban', sex: 'person',
      }),
      labels: CONDITION_LABELS, unit: '% of regular salaried employees',
    },
  },
  {
    id: 'latest', domainId: 'work', cluster: 'Current pulse',
    short: 'PLFS from 2025', ...WORK_RECORD.latest, kind: 'latest',
    how: 'The redesigned calendar-year PLFS. Annual figures use usual status; monthly figures use current weekly status. They are a separate series from the July–June rounds above and are not joined to 2023-24.',
    series: {
      annual: (dashboard.series.plfs_current || []).filter(
        (row) => row.frequency === 'annual' && row.gender === 'person',
      ),
      monthly: (dashboard.series.plfs_current || []).filter(
        (row) => row.frequency === 'monthly' && row.metric === 'unemployment_rate' && row.gender === 'person',
      ).sort((a, b) => a.year - b.year || PLFS_MONTHS.indexOf(a.month) - PLFS_MONTHS.indexOf(b.month)),
    },
  },
  {
    id: 'education-stock', domainId: 'schooling', cluster: 'Adults’ schooling',
    short: 'Literacy and attainment', ...WORK_RECORD.education, kind: 'education',
    how: 'Literacy among everyone aged 7 and above, and the distribution of rural adults aged 15 and above across levels of general education, from the labour-force report’s households-and-population chapter. That chapter stops at 2017-18.',
    series: {
      literacy: plfsRows('plfs_education', { metric: 'literacy_rate', sector: 'rural+urban' }),
      women: plfsRows('plfs_education', {
        metric: 'education_level_share', sector: 'rural', sex: 'female', age_band: '15+',
      }),
      men: plfsRows('plfs_education', {
        metric: 'education_level_share', sector: 'rural', sex: 'male', age_band: '15+',
      }),
      labels: EDUCATION_LABELS,
      literacyRounds: LITERACY_ROUNDS,
    },
  },
  {
    id: 'education-employment', domainId: 'schooling', cluster: 'Adults’ schooling',
    short: 'Employment by education', ...WORK_RECORD.apiEducation, kind: 'edu-employment',
    how: 'The labour-force survey API’s ten published education categories, for each old-design PLFS round from 2017-18 to 2023-24. Choose a level to see participation, work and unemployment for that group.',
    series: {
      rows: dashboard.series.plfs_api_education || [],
      labels: API_EDUCATION_LABELS,
      defaultEducation: 'higher_secondary',
    },
  },
  {
    id: 'earnings', domainId: 'work', cluster: 'Kind of work',
    short: 'What the work pays', ...WORK_RECORD.earnings, kind: 'earnings',
    how: 'Each person surveyed is asked what they earned from their work. Salaried workers give a monthly figure, casual labourers a daily rate, and the self-employed what they cleared over the last thirty days. The survey publishes each of the four quarters of its year separately, and those quarters are what is drawn here.',
    series: {
      rows: dashboard.series.plfs_earnings || [],
      measures: EARNINGS_MEASURES, sectors: EARNINGS_SECTORS,
      quarters: EARNINGS_QUARTERS, rounds: EARNINGS_ROUNDS, labels: EARNINGS_SEXES,
    },
  },
  {
    id: 'industry', domainId: 'work', cluster: 'Kind of work',
    short: 'What kind of work', ...WORK_RECORD.industry, kind: 'industry',
    how: 'Every working person is put into one of eight broad kinds of work by the survey, based on what their workplace does rather than what they personally do there. Someone counts as working if that was their main activity over the past year.',
    series: {
      rows: dashboard.series.plfs_industry || [],
      labels: INDUSTRY_LABELS, sectors: INDUSTRY_SECTORS, rounds: INDUSTRY_ROUNDS,
      sexes: ['female', 'male'], unit: '% of workers',
    },
  },
  {
    id: 'social-groups', domainId: 'work', cluster: 'By group',
    short: 'By social group', ...WORK_RECORD.socialGroups, kind: 'groups',
    how: 'The survey asks each household which group it belongs to and records the answer; nothing is worked out or guessed. Someone counts as being in the job market if that is what they were mainly doing over the past year. Towns and villages are counted together, and every survey round is drawn as its own bar.',
    series: {
      rows: groupRows('social', ['lfpr', 'wpr', 'unemployment_rate']),
      order: SOCIAL_GROUP_ORDER, measures: GROUP_MEASURES, sexes: GROUP_SEXES,
    },
  },
  {
    id: 'religious-groups', domainId: 'work', cluster: 'By group',
    short: 'By religious group', ...WORK_RECORD.religiousGroups, kind: 'groups',
    how: 'The same three measures, using the religion each household gives when asked. Someone counts as being in the job market if that is what they were mainly doing over the past year. Towns and villages are counted together.',
    series: {
      rows: groupRows('religious', ['lfpr', 'wpr', 'unemployment_rate']),
      order: RELIGIOUS_GROUP_ORDER, measures: GROUP_MEASURES, sexes: GROUP_SEXES,
    },
  },
  {
    id: 'group-shares', domainId: 'work', cluster: 'By group',
    short: 'Size of each group', ...WORK_RECORD.groupShares, kind: 'groups',
    how: 'Out of everyone the survey covers, how many are in each group. The report publishes this for everybody together rather than separately for women and men, which is why this chart has no women-and-men control.',
    series: {
      rows: [...groupRows('social', ['population_share']),
             ...groupRows('religious', ['population_share'])],
      dimensions: [['social', 'Social group'], ['religious', 'Religious group']],
      orders: { social: SOCIAL_GROUP_ORDER, religious: RELIGIOUS_GROUP_ORDER },
      measures: [['population_share', 'Share of the population', '% of people']],
      // The published `all` row is 100 at every round. Drawing it would add a
      // bar four times the height of every other and say nothing.
      omit: ['all'],
    },
  },
  {
    id: 'essentials', domainId: 'economy', cluster: 'Prices and collections',
    short: 'What has got dearer', ...PRICE_RECORD.essentials, kind: 'prices',
    how: 'The monthly consumer price index as MOSPI publishes it, villages and towns combined, on the publisher\u2019s 2012 base: 100 is the price level of 2012, so 198 means prices are about twice what they were then. Nothing on this chart is averaged into a year, rebased to a later year or re-weighted. The second view is the ministry\u2019s own year-on-year inflation figure for the same month. This base ended with December 2025, when the publisher moved the index to a 2024 base; those later months are a separate series in their own panel. MoSPI does carry prices as a whole onto the new base as a linked back series, but not these categories — so this is the whole published run for each of them.',
    series: {
      rows: dashboard.series.cpi_legacy_national || [],
      baseline: PRICE_BASELINE, options: PRICE_ESSENTIALS, views: PRICE_VIEWS,
      base: CPI_BASES.legacy || {},
    },
  },
  {
    id: 'prices-current', domainId: 'economy', cluster: 'Prices and collections',
    short: 'The latest months', ...PRICE_RECORD.current, kind: 'prices-current',
    series: {
      rows: dashboard.series.cpi_2024_national || [],
      divisions: CPI_DIVISIONS, views: CPI_VIEWS, sectors: CPI_SECTORS,
      base: CPI_BASES.current || {},
    },
  },
  {
    id: 'prices-by-state', domainId: 'economy', cluster: 'Prices and collections',
    short: 'One state at a time', ...PRICE_RECORD.byState, kind: 'prices-states',
    series: {
      legacy: dashboard.series.cpi_state_monthly_legacy || [],
      current: (dashboard.series.cpi_2024_states || [])
        .filter((row) => row.sector === 'Combined'),
      bases: [
        ['legacy', 'The 2012 base', CPI_BASES.legacy || {}],
        ['current', 'The 2024 base', CPI_BASES.current || {}],
      ],
      views: PRICE_VIEWS,
    },
  },
  {
    id: 'prices-by-place', domainId: 'economy', cluster: 'Prices and collections',
    short: 'Villages, towns and rent', ...PRICE_RECORD.pricesByPlace, kind: 'prices',
    how: 'The same published index, taken from its village, town and town-housing panels rather than the combined one. All three are printed on the publisher\u2019s 2012 base and are drawn exactly as printed.',
    series: {
      rows: dashboard.series.cpi_legacy_national || [],
      baseline: PRICE_PLACES, options: [], views: PRICE_VIEWS,
      base: CPI_BASES.legacy || {},
    },
  },
  {
    id: 'rural-wages', domainId: 'economy', cluster: 'Wages',
    short: 'Rural daily wages', ...WAGE_RECORD.wages, kind: 'wages',
    how: 'The Labour Bureau collects the going daily rate in a fixed sample of villages each month; these are financial-year figures for India as a whole. Men only \u2014 the source publishes no women\u2019s series \u2014 and the rate is for a day worked, so it says nothing about how many days of work were available.',
    series: {
      nominal: dashboard.series.rural_wages || [],
      real: dashboard.series.rural_wages_real || [],
      views: WAGE_VIEWS, nominalKeys: WAGE_NOMINAL, realKeys: WAGE_REAL,
    },
  },
  {
    id: 'government-debt', domainId: 'economy', cluster: 'Public finance',
    short: 'What the government owes', ...WAGE_RECORD.debt, kind: 'debt',
    how: 'Both are the publisher\u2019s own ratio, taken as printed. Nothing here divides a debt figure by a national-output figure; the two publishers each do that themselves, on their own definitions of government and their own year.',
    series: {
      union: dashboard.series.union_debt_to_gdp || [],
      general: dashboard.series.debt_to_gdp_context || [],
      views: DEBT_VIEWS,
    },
  },
  {
    id: 'clinic-use', domainId: 'health', cluster: 'Using the health system',
    short: 'Government clinics', ...WAGE_RECORD.clinics, kind: 'clinics',
    how: 'Households are asked whether they generally use a government health facility when someone falls ill, and if not, why. Both are what the household reports; the survey does not visit the facility.',
    series: {
      rows: dashboard.series.nfhs_government_facility_use || [],
      views: CLINIC_VIEWS, reasons: CLINIC_REASONS, rounds: CLINIC_ROUNDS,
    },
  },
  {
    id: 'formal-work', domainId: 'work', cluster: 'Kind of work',
    short: 'How much is formal', ...RECORD_EXTRAS.formal, kind: 'facts',
    how: 'The GST register is the tax authority\u2019s own count of businesses filing; the provident-fund figure is the number of new subscribers added in the year, not the total membership; the salaried share is from the labour-force survey. Three publishers, three definitions, three units.',
    series: { measures: formalSpecs() },
  },
  {
    id: 'tax-take', domainId: 'economy', cluster: 'Public finance',
    short: 'Tax collected against the economy', ...RECORD_EXTRAS.taxTake, kind: 'line',
    how: 'The Union government\u2019s net tax revenue for the year from audited accounts, divided by that budget\u2019s own figure for the size of the economy. The division is the publisher\u2019s, taken as printed.',
    series: {
      rows: dashboard.series.debt_sustainability || [],
      xKey: 'fy', yKey: 'tax_to_gdp_pct', unit: '% of national output', basis: 'FY',
    },
  },
  {
    id: 'base-change', domainId: 'economy', cluster: 'Output',
    short: 'When the base year moved', ...RECORD_EXTRAS.baseChange, kind: 'facts',
    how: 'Both figures are the statistics office\u2019s own published growth rates \u2014 one on the 2011-12 base and one on the 2022-23 base \u2014 for the two years it published on both. Nothing here is recalculated.',
    series: { measures: [['overlap', 'Both bases', baseChangeSpec()]] },
  },
  {
    id: 'courts', domainId: 'civic', cluster: 'Institutions',
    short: 'Empty posts and pending appeals', ...RECORD_EXTRAS.courts, kind: 'facts',
    how: 'Vacancy is the share of sanctioned judges\u2019 posts unfilled, from the Department of Justice. Pending appeals are the Central Information Commission\u2019s own count on the date given.',
    series: { measures: courtSpecs() },
  },
  {
    id: 'scrutiny', domainId: 'civic', cluster: 'Institutions',
    short: 'Bills sent to committee', ...RECORD_EXTRAS.scrutiny, kind: 'facts',
    how: 'PRS Legislative Research counts bills introduced in each Lok Sabha and how many were referred to a committee. Only terms that ran their full course are counted.',
    series: { measures: [['referral', 'Bills referred', scrutinySpec()]] },
  },
  ...contextSinceItems(),
]

export function sinceItemsFor(domainId) {
  return SINCE_ITEMS.filter((item) => item.domainId === domainId)
}

export function sinceClusters(items) {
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
