import dashboard from './data/dashboard.json'
import {
  HEALTH_FACILITIES_TODAY,
  HEALTH_SYSTEM_CONTEXT,
  INDIA_TODAY,
  LEVEL_CARDS,
  FINANCE_RECORDS,
  FINANCE_CONTEXT,
  SURVEY_BUCKETS,
  SURVEY_CONTEXT,
  SURVEY_DROPPED,
  SURVEY_TODAY,
} from './content/public.js'
import { contextTodayItems } from './domainContext.js'
import { buildHeadlines, withHeadline } from './headlines.js'

const HEADLINES = buildHeadlines(dashboard)

const SURVEY_SECTORS = ['Combined', 'Rural', 'Urban']

const CARD_SHORT = {
  gdp_growth: 'GDP growth',
  interest_burden: 'Interest on revenue',
  union_debt: 'Union liabilities',
  direct_tax_share: 'Direct tax share',
  headline_inflation: 'Inflation',
  industrial_production: 'Industrial output',
  lfpr: 'Labour-force participation',
  unemployment: 'Unemployment',
  household_consumption: 'Household consumption',
  life_expectancy: 'Life expectancy',
  imr: 'Infant mortality',
  mmr: 'Maternal mortality',
  insurance: 'Health cover',
  vaccination: 'Childhood vaccination',
  aser_reading: 'Class V reading',
  health_spending: 'Public health spend',
  govt_health_share: 'Government’s health share',
  govt_health_per_person: 'Health spend per person',
  out_of_pocket: 'Paid at the counter',
  rural_phcs: 'Primary health centres',
  phc_doctors: 'Doctors at rural PHCs',
  pm25: 'PM2.5 exposure',
}

const CARD_CLUSTER = {
  gdp_growth: 'Output',
  industrial_production: 'Output',
  headline_inflation: 'Prices and work',
  lfpr: 'Prices and work',
  unemployment: 'Prices and work',
  household_consumption: 'Prices and work',
  interest_burden: 'Public finance',
  union_debt: 'Public finance',
  direct_tax_share: 'Public finance',
  fiscal_deficit: 'Public finance',
  bank_credit_growth: 'Banking and credit',
  gross_npa: 'Banking and credit',
  forex_reserves: 'External economy',
  trade_balance: 'External economy',
  foreign_investment: 'External economy',
  life_expectancy: 'Survival',
  imr: 'Survival',
  mmr: 'Survival',
  vaccination: 'Coverage',
  insurance: 'Coverage',
  health_spending: 'Who pays',
  govt_health_share: 'Who pays',
  govt_health_per_person: 'Who pays',
  out_of_pocket: 'Who pays',
  rural_phcs: 'Clinics counted',
  phc_doctors: 'Clinics counted',
  aser_reading: 'Learning',
  pm25: 'Air',
}

const SURVEY_SHORT = {
  'mothers who had an antenatal check up in the first trimester': 'First-trimester antenatal care',
  'women with 10 or more years of schooling': 'Women with 10+ years of school',
  'children under age 3 years breastfed within one hour of birth': 'Breastfed within an hour',
  'children age 12 23 months fully vaccinated based on information from vaccination card only': 'Fully vaccinated, card only',
  'any method': 'Any family-planning method',
  'institutional births in public facility': 'Births in a public facility',
  'ever married women age 18 49 years who have ever experienced spousal violence': 'Spousal violence, ever',
  'women age 20 24 years married before age 18 years': 'Married before 18',
  'blood sugar level high 141 160 mg dl men': 'High blood sugar — men',
  'women whose body mass index bmi is below normal bmi 18 5 kg m': 'Women underweight (BMI)',
  'population below age 5 years': 'Population under age 5',
  'mothers who received postnatal care from a doctor nurse lhv anm midwife other health personnel within 2 days of delivery': 'Postnatal care within two days',
  'women age 15 years and above who use any kind of tobacco': 'Women using tobacco',
  'prevalence of diarrhoea in the 2 weeks preceding the survey': 'Childhood diarrhoea, last 2 weeks',
  'total unmet need': 'Unmet need for family planning',
  'blood sugar level high 141 160 mg dl women': 'High blood sugar — women',
  'currently married women who usually participate in three household decisions': 'Women in three household decisions',
}

const SURVEY_PLAIN = {
  'mothers who had an antenatal check up in the first trimester': {
    what: 'Whether the mother of the most recent birth had a pregnancy check-up in the first three months.',
    how: 'Asked of women about their last live birth in the five years before the survey. The timing is as she reports it, not from a clinic register.',
  },
  'women with 10 or more years of schooling': {
    what: 'The share of women aged 15–49 who have completed at least ten years of school.',
    how: 'Interviewers record years of schooling completed. This is the woman’s own education, not whether a child in the house is enrolled.',
  },
  'children under age 3 years breastfed within one hour of birth': {
    what: 'Whether a child under three was put to the breast within an hour of being born.',
    how: 'Asked of the mother about her last live birth. It is early initiation of breastfeeding, not whether the child is still being breastfed.',
  },
  'children age 12 23 months fully vaccinated based on information from vaccination card only': {
    what: 'The share of one-year-olds with a vaccination card showing BCG, measles, and three doses each of polio and DPT or pentavalent vaccine.',
    how: 'Counted only where the card was shown. Children without a card, and doses the mother recalls but the card does not show, are not included. That is a narrower reading than the card-or-recall figure used elsewhere on this site.',
  },
  'any method': {
    what: 'Whether a currently married woman aged 15–49 is using any contraceptive — modern or traditional.',
    how: 'She is asked what method, if any, she or her husband is using now. Sterilisation, IUDs, pills, condoms and rhythm or withdrawal all count.',
  },
  'institutional births in public facility': {
    what: 'The share of recent births that took place in a government hospital, clinic or other public facility.',
    how: 'Asked of births in the five years before the survey. Home births and births in private facilities are outside this figure, so it is not all institutional deliveries.',
  },
  'ever married women age 18 49 years who have ever experienced spousal violence': {
    what: 'Whether an ever-married woman aged 18–49 reports ever having been physically or sexually hurt by her husband.',
    how: 'Asked, in private, of one eligible woman per household. It is lifetime experience as she reports it, not a police or hospital count, and not violence in the last year only.',
  },
  'women age 20 24 years married before age 18 years': {
    what: 'The share of women aged 20–24 whose first marriage took place before they were 18.',
    how: 'Calculated from the age she gives for her first marriage. The 20–24 group is the one the survey uses so the figure describes recent marriage, not older cohorts.',
  },
  'blood sugar level high 141 160 mg dl men': {
    what: 'The share of men aged 15 and above whose random blood-sugar reading sat between 141 and 160 mg/dl.',
    how: 'A capillary reading taken in the home. This band is “high” on the fact sheet; it is not a diabetes diagnosis, and it excludes the “very high” band and people already on medicine.',
  },
  'women whose body mass index bmi is below normal bmi 18 5 kg m': {
    what: 'The share of women aged 15–49 whose weight-for-height is below the WHO cut-off for thinness (BMI under 18.5).',
    how: 'Height and weight are measured in the home. Pregnant women, and women who gave birth in the two months before the survey, are left out of this particular figure.',
  },
  'population below age 5 years': {
    what: 'How much of the people living in surveyed households are under five years old.',
    how: 'Taken from the household listing: every usual resident, by age. It is a snapshot of age structure, not a birth rate.',
  },
  'mothers who received postnatal care from a doctor nurse lhv anm midwife other health personnel within 2 days of delivery': {
    what: 'Whether the mother was seen by a doctor, nurse, ANM, midwife or other health worker within two days of giving birth.',
    how: 'Asked about the last live birth in the five years before the survey. A check after two days, or one by someone the survey does not count as health personnel, is not included.',
  },
  'women age 15 years and above who use any kind of tobacco': {
    what: 'The share of women aged 15 and above who currently use smoked or smokeless tobacco.',
    how: 'Self-reported: cigarettes, bidis, gutkha, khaini and other forms all count. Frequency and how long they have used it are not in this figure.',
  },
  'prevalence of diarrhoea in the 2 weeks preceding the survey': {
    what: 'The share of children under five who had diarrhoea in the two weeks before the interview.',
    how: 'The mother (or caretaker) is asked. It is a two-week snapshot of reported illness, not a laboratory confirmation and not a yearly rate.',
  },
  'total unmet need': {
    what: 'Currently married women aged 15–49 who want to delay or stop having children but are not using any contraceptive.',
    how: 'Built from her answers on fertility intentions and current method use. It combines unmet need for spacing and for limiting, as the survey defines them.',
  },
  'blood sugar level high 141 160 mg dl women': {
    what: 'The share of women aged 15 and above whose random blood-sugar reading sat between 141 and 160 mg/dl.',
    how: 'A capillary reading taken in the home. This band is “high” on the fact sheet; it is not a diabetes diagnosis, and it excludes the “very high” band and people already on medicine.',
  },
  'currently married women who usually participate in three household decisions': {
    what: 'Whether a currently married woman aged 15–49 usually has a say in her own health care, major household purchases, and visits to family or relatives.',
    how: 'She is asked who usually makes each of those three decisions. Counting here means she decides alone or jointly on all three. It is not a measure of paid work, property or freedom of movement.',
  },
}

const FACILITY_PLAIN = {
  'Sub-centre': {
    what: 'The smallest government clinic: usually the first place a village household can walk to for basic care, immunisation and antenatal check-ups.',
    how: 'States report centres that exist and send a return, as on 31 March 2024. The count is not a count of staff on duty. Tribal areas are listed separately and overlap the rural column; they are not added to it.',
  },
  'Primary Health Centre': {
    what: 'The government clinic meant to handle care a sub-centre cannot: a doctor, a small set of beds, and referral upward.',
    how: 'States report centres that exist and send a return, as on 31 March 2024. Whether a posted doctor is actually there is a different table. Tribal areas overlap rural and are not added to it.',
  },
  'Community Health Centre': {
    what: 'A 30-bed public hospital intended as the first specialist referral from primary health centres — typically medicine, surgery, obstetrics and paediatrics.',
    how: 'States report centres that exist and send a return, as on 31 March 2024. Specialist posts filled is a separate staffing count. Tribal areas overlap rural and are not added to it.',
  },
  'Sub-divisional hospital': {
    what: 'The public hospital above the community health centre, serving a sub-division rather than a single block.',
    how: 'A national total as on 31 March 2024. The publication does not split this row by rural or urban area.',
  },
  'District hospital': {
    what: 'The main public hospital at district headquarters, for care that block-level centres do not provide.',
    how: 'A national total as on 31 March 2024. The publication does not split this row by rural or urban area.',
  },
  'Medical college': {
    what: 'Government medical colleges counted in the ministry’s annual infrastructure return — teaching hospitals, not every private college in the country.',
    how: 'A national total as on 31 March 2024. The publication does not split this row by area, and it is a count of institutions, not of seats or doctors.',
  },
}

function displayLabel(indicator) {
  return String(indicator)
    .replace(/\s*\(\s*%\s*\)\s*$/, '')
    .replace(/\)\d+/, ')')
    .replace(/\+$/, '')
    .replace(/(\D)\d+\s*$/, '$1')
    .trim()
}

function displayValue(row) {
  if (row.unit === '%') return `${row.value}%`
  if (typeof row.value === 'number') return row.value.toLocaleString('en-IN')
  return String(row.value)
}

function formatCount(value) {
  if (value == null) return null
  return Number(value).toLocaleString('en-IN')
}

function surveyBySlug(rows) {
  const bySlug = new Map()
  for (const row of rows) {
    const entry = bySlug.get(row.indicator_slug) || { slug: row.indicator_slug, sectors: {} }
    entry.sectors[row.sector] = entry.sectors[row.sector] || {}
    entry.sectors[row.sector][row.round] = row
    bySlug.set(row.indicator_slug, entry)
  }
  return bySlug
}

function placedItems() {
  return LEVEL_CARDS.map((card) => ({
    ...withHeadline(card, HEADLINES),
    kind: 'placed',
    domainId: card.group,
    short: CARD_SHORT[card.id] || card.label,
    cluster: CARD_CLUSTER[card.id] || card.group,
  }))
}

// Context only. No finding uses these, so they have no `question`.
function financeItems() {
  return FINANCE_RECORDS.map((record) => ({
    ...withHeadline(record, HEADLINES),
    kind: 'finance',
    domainId: record.group,
    short: CARD_SHORT[record.id] || record.label,
    cluster: record.cluster,
    contextLabel: FINANCE_CONTEXT.label,
    contextFooter: FINANCE_CONTEXT.footer,
  }))
}

function surveyItems() {
  const slugs = new Set(dashboard.series.health_today.map((row) => row.indicator_slug))
  const bySlug = surveyBySlug(
    dashboard.series.survey_record.filter((row) => slugs.has(row.indicator_slug)),
  )
  const items = []
  for (const bucket of SURVEY_BUCKETS) {
    for (const group of bucket.groups) {
      const match = [...bySlug.values()].find((entry) => {
        const six = entry.sectors.Combined?.[6]
        return six?.group === group
      })
      if (!match) continue
      const six = match.sectors.Combined[6]
      const variants = {}
      for (const sector of SURVEY_SECTORS) {
        const row = match.sectors[sector]?.[6]
        if (!row) continue
        const earlierRow = Object.entries(match.sectors[sector] || {})
          .filter(([round]) => Number(round) < 6)
          .map(([, item]) => item)
          .at(-1)
        variants[sector] = {
          label: sector === 'Combined' ? 'All' : sector,
          value: displayValue(row),
          unit: row.unit,
          asOf: `${row.round_label} (${row.fieldwork})`,
          indexAsOf: row.round_label,
          source: SURVEY_CONTEXT.sourceLabel,
          designNote: sector === 'Combined' ? 'All households' : `${sector} households`,
          earlier: earlierRow
            ? {
              label: `${earlierRow.round_label} (${earlierRow.fieldwork})`,
              value: displayValue(earlierRow),
            }
            : null,
          smallSample: row.small_sample,
        }
      }
      items.push({
        id: `survey:${match.slug}`,
        kind: 'survey',
        domainId: 'survey',
        group: bucket.title,
        cluster: bucket.title,
        bucketId: bucket.id,
        bucketBlurb: bucket.blurb,
        contentNote: match.slug.includes('spousal violence') ? (bucket.contentNote || null) : null,
        label: displayLabel(six.indicator),
        short: SURVEY_SHORT[match.slug] || six.indicator,
        source: SURVEY_CONTEXT.sourceLabel,
        sourceUrl: SURVEY_CONTEXT.source,
        defaultVariant: 'Combined',
        variantAriaLabel: SURVEY_CONTEXT.sectorAria,
        variants,
        plain: SURVEY_PLAIN[match.slug] || {
          what: displayLabel(six.indicator),
          how: SURVEY_CONTEXT.howToRead,
        },
        contextLabel: SURVEY_CONTEXT.label,
      })
    }
  }
  return items
}

function facilityItems() {
  const rows = dashboard.series.health_facilities
  const latest = Math.max(...rows.map((row) => row.year))
  const at = (facility, area) => rows.find(
    (row) => row.facility === facility
      && row.area === area
      && row.year === latest
      && row.measure === 'functioning',
  )?.value ?? null

  return HEALTH_FACILITIES_TODAY.rows.map((spec) => {
    const variants = {}
    for (const area of HEALTH_FACILITIES_TODAY.areas) {
      const value = at(spec.facility, area.key)
      if (value == null) continue
      variants[area.key] = {
        label: area.label,
        value: formatCount(value),
        unit: area.key === 'all' ? 'facilities, not split by area' : `facilities in ${area.label.toLowerCase()} areas`,
        asOf: `As on 31 March ${latest}`,
        indexAsOf: String(latest),
        source: HEALTH_SYSTEM_CONTEXT.capacity.sourceLabel,
        designNote: area.label,
      }
    }
    const defaultVariant = variants.rural ? 'rural' : Object.keys(variants)[0]
    return {
      id: `facility:${spec.facility}`,
      kind: 'facility',
      domainId: 'facilities',
      group: HEALTH_FACILITIES_TODAY.title,
      cluster: `Counted on 31 March ${latest}`,
      label: spec.label,
      short: spec.label,
      source: HEALTH_SYSTEM_CONTEXT.capacity.sourceLabel,
      sourceUrl: HEALTH_SYSTEM_CONTEXT.capacity.source,
      defaultVariant,
      variantAriaLabel: 'area',
      variants,
      plain: FACILITY_PLAIN[spec.facility] || {
        what: spec.label,
        how: HEALTH_FACILITIES_TODAY.note,
      },
      contextLabel: HEALTH_SYSTEM_CONTEXT.label,
    }
  })
}

export const COPY = {
  indiaToday: INDIA_TODAY,
  surveyToday: SURVEY_TODAY,
  surveyDropped: SURVEY_DROPPED,
  facilitiesToday: HEALTH_FACILITIES_TODAY,
}

export const DOMAINS = [
  { id: 'Economy', kind: 'placed', label: 'Economy' },
  { id: 'Health and living conditions', kind: 'placed', label: 'Health' },
  { id: 'Schooling', kind: 'placed', label: 'Schooling' },
  { id: 'Environment', kind: 'placed', label: 'Air' },
  { id: 'survey', kind: 'survey', label: 'Household survey' },
  { id: 'facilities', kind: 'facilities', label: 'Public clinics' },
  { id: 'civic', kind: 'snapshot', label: 'Civic and safety' },
]

export const ITEMS = [...placedItems(), ...financeItems(), ...surveyItems(), ...facilityItems(), ...contextTodayItems()]

export function itemsForDomain(domainId) {
  return ITEMS.filter((item) => item.domainId === domainId)
}

export function readingOf(item, selected) {
  return selected && item.variants ? item.variants[selected] : item
}

export function clusterIndex(items) {
  const order = []
  const byCluster = new Map()
  for (const item of items) {
    const name = item.cluster || item.group
    if (!byCluster.has(name)) {
      byCluster.set(name, [])
      order.push(name)
    }
    byCluster.get(name).push(item)
  }
  return order.map((name) => ({ name, items: byCluster.get(name) }))
}

export const GENERATED = dashboard.meta.generated
