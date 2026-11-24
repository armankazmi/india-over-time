import dashboard from './data/dashboard.json'
import {
  FINANCING_PLAIN,
  FINANCING_SHORT,
  HEALTH_SYSTEM_CONTEXT,
} from './content/public.js'

// Extra series that sit on By domain as context, not as registered questions.
// Placement: a run of years → Since 2005; a latest figure only → India today;
// a state panel → Across states (already mapped where the export holds one).
// Not placed: indexed “latest vs earlier” ratios, D7 insurance by state,
// facility change-since-2005 percentages, or any splice across a survey break.

const CONTEXT = HEALTH_SYSTEM_CONTEXT.label
const NHA_START = 'The National Health Accounts begin in 2013-14, so this run cannot be a before-and-after-2014 comparison.'

const NEW_SERIES = new Set([
  'the_pct_gdp_new_series',
  'ghe_pct_gdp_new_series',
  'oope_pct_gdp_new_series',
])

function social(metric, source) {
  return dashboard.series.context_social.filter(
    (row) => row.metric === metric && (!source || row.source === source),
  )
}

function latestSocial(metric, source) {
  return social(metric, source).at(-1)
}

function srs(metric) {
  return dashboard.series.srs_vitals
    .filter((row) => row.metric === metric && row.sex === 'total')
    .sort((a, b) => a.end_year - b.end_year)
}

function nha(slug) {
  const rows = dashboard.series.nha_financing.filter(
    (row) => row.indicator_slug === slug && row.value != null,
  )
  const tables = [...new Set(rows.map((row) => row.source_table))]
  const table = tables.length > 1 ? 'Table 1' : tables[0]
  return rows.filter((row) => row.source_table === table).sort((a, b) => a.fy - b.fy)
}

function fmtNum(value, digits = 1) {
  return Number(value).toLocaleString('en-IN', {
    minimumFractionDigits: Number.isInteger(value) ? 0 : digits,
    maximumFractionDigits: digits,
  })
}

function fmtPct(value, digits = 1) {
  return `${fmtNum(value, digits)}%`
}

function snapshot(spec) {
  return {
    kind: 'snapshot',
    contextLabel: spec.contextLabel || CONTEXT,
    ...spec,
  }
}

function sinceItem(spec) {
  return spec
}

export function contextTodayItems() {
  const tfr = srs('total_fertility_rate').at(-1)
  const hmis = latestSocial('full_immunization', 'HMIS')
  const nfhsImm = latestSocial('full_immunization', 'NFHS')
  const sdg = latestSocial('sdg_composite')
  const mpi = latestSocial('multidimensional_poverty_headcount')
  const giniR = latestSocial('consumption_gini_rural', 'HCES API')
  const giniU = latestSocial('consumption_gini_urban', 'HCES API')
  const gst = dashboard.series.gst.at(-1)
  const fraudCount = dashboard.series.context_counters.filter((row) => row.metric === 'card_internet_fraud_count').at(-1)
  const fraudAmt = dashboard.series.context_counters.filter((row) => row.metric === 'card_internet_fraud_amount').at(-1)
  const accidents = dashboard.series.context_counters.find((row) => row.metric === 'road_accidents')
  const deaths = dashboard.series.context_counters.find((row) => row.metric === 'road_fatalities')
  const undertrials = dashboard.series.context_governance.find((row) => row.metric === 'undertrial_prisoners')
  const convicts = dashboard.series.context_governance.find((row) => row.metric === 'convicted_prisoners')
  const rsf = dashboard.series.context_governance.find((row) => row.metric === 'press_freedom_score')
  const fh = dashboard.series.context_governance.find((row) => row.metric === 'freedom_score')
  const electoral = dashboard.series.context_governance.filter((row) => row.metric === 'electoral_democracy').at(-1)
  const gheGge = nha('ghe_pct_gge').at(-1)
  const theNew = nha('the_pct_gdp_new_series').at(-1)
  const care = dashboard.series.nha_care_level.find(
    (row) => row.category === 'Primary' && row.scope === 'combined' && row.fy === 2023,
  )
  const provider = [...dashboard.series.nha_providers].sort((a, b) => b.share_pct - a.share_pct)[0]

  return [
    snapshot({
      id: 'ctx:gst',
      domainId: 'Economy',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Gross GST collections',
      short: 'GST collections',
      value: `₹${fmtNum(gst.gross_crore, 0)} crore`,
      unit: 'gross, latest month',
      asOf: gst.date,
      indexAsOf: gst.date,
      source: 'GST Council monthly releases',
      contextLabel: 'Published collections — shown here as a current level, not as a finding.',
      plain: {
        what: 'The rupees collected as GST in the latest month the Council has published, before any refunds are taken off.',
        how: 'Read from the GST Council’s monthly release of gross collections. A later “net of refunds” figure exists only from June 2024 and is not used in its place, because the two are not the same total.',
      },
    }),
    snapshot({
      id: 'ctx:fraud-count',
      domainId: 'Economy',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Card and internet fraud cases',
      short: 'Payment-fraud cases',
      value: fmtNum(fraudCount.value, 0),
      unit: fraudCount.unit,
      asOf: fraudCount.period,
      indexAsOf: fraudCount.period,
      source: 'RBI Annual Report',
      contextLabel: 'Published by the Reserve Bank — shown as a current level, not as a finding.',
      plain: {
        what: 'How many card and internet payment-fraud cases the Reserve Bank recorded in the latest financial year.',
        how: 'The count printed in the RBI Annual Report for that year. The category covers card and internet operations together; it is not a UPI-only figure, and it is not turned into a rate against the number of transactions.',
      },
    }),
    snapshot({
      id: 'ctx:fraud-amount',
      domainId: 'Economy',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Amount involved in card and internet fraud',
      short: 'Payment-fraud amount',
      value: `₹${fmtNum(fraudAmt.value, 0)} crore`,
      unit: 'reported amount',
      asOf: fraudAmt.period,
      indexAsOf: fraudAmt.period,
      source: 'RBI Annual Report',
      contextLabel: 'Published by the Reserve Bank — shown as a current level, not as a finding.',
      plain: {
        what: 'The rupees the Reserve Bank says were involved in those same card and internet fraud cases.',
        how: 'Taken from the same Annual Report table as the case count. The two figures sit beside each other as published; they are not divided into an amount-per-case.',
      },
    }),
    snapshot({
      id: 'ctx:tfr',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Total fertility rate',
      short: 'Fertility',
      value: fmtNum(tfr.value, 1),
      unit: tfr.unit,
      asOf: String(tfr.end_year),
      indexAsOf: String(tfr.end_year),
      source: 'ORGI Sample Registration System',
      plain: {
        what: 'How many children a woman would have over her lifetime if the birth rates recorded this year stayed the same at every age. It is a summary of current fertility, not a prediction for any one woman.',
        how: 'The Sample Registration System watches births in a large, continuous sample of villages and urban blocks and publishes one national figure for the calendar year.',
      },
    }),
    snapshot({
      id: 'ctx:nfhs-imm',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Full immunisation, household survey',
      short: 'Immunisation, NFHS',
      value: fmtPct(nfhsImm.value),
      unit: nfhsImm.unit,
      asOf: nfhsImm.period,
      indexAsOf: nfhsImm.period,
      source: 'National Family Health Survey',
      plain: {
        what: 'The share of children whose mothers, in a household interview, report the full set of routine vaccines the survey counts as complete.',
        how: 'Taken from the last National Family Health Survey round held in this table (2019–21). It is a household report. The clinic-register figure beside it is a different count from a different system, and the two are never averaged or substituted for each other.',
      },
    }),
    snapshot({
      id: 'ctx:hmis-imm',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Full immunisation, clinic returns',
      short: 'Immunisation, HMIS',
      value: fmtPct(hmis.value),
      unit: hmis.unit,
      asOf: hmis.period,
      indexAsOf: hmis.period,
      source: 'Health Management Information System',
      plain: {
        what: 'The share of children public clinics record as having received the full set of routine vaccines, among those they report on.',
        how: 'Taken from the Health Management Information System’s administrative returns for the latest year held here. A clinic register and a household survey answer different questions, so this figure is not mixed with the NFHS immunisation number beside it.',
      },
    }),
    snapshot({
      id: 'ctx:ghe-gge',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Health’s share of all government spending',
      short: 'Health in the budget',
      value: fmtPct(gheGge.value),
      unit: gheGge.unit,
      asOf: gheGge.fy_label,
      indexAsOf: gheGge.fy_label,
      source: HEALTH_SYSTEM_CONTEXT.financing.sourceLabel,
      sourceUrl: HEALTH_SYSTEM_CONTEXT.financing.source,
      plain: {
        what: 'Of everything Indian governments spend in a year — roads, defence, schools, salaries and the rest — the part that went to health.',
        how: 'Read from India’s National Health Accounts for 2022-23. This is the government’s own book-keeping of public money. A separate, internationally comparable series for public health spending exists on this page; the two compilers are named and neither figure is derived from the other.',
      },
    }),
    snapshot({
      id: 'ctx:the-gdp-new',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'All health spending against rebased GDP',
      short: 'Health / GDP, new series',
      value: fmtPct(theNew.value),
      unit: theNew.unit,
      asOf: theNew.fy_label,
      indexAsOf: theNew.fy_label,
      source: HEALTH_SYSTEM_CONTEXT.financing.sourceLabel,
      sourceUrl: HEALTH_SYSTEM_CONTEXT.financing.source,
      plain: {
        what: 'All health spending in the country — public, private and household — set against the size of the economy on the latest national-accounts base.',
        how: 'The health accounts print this restatement for 2022-23 only, using the rebased GDP series. It is a single published point, not a continuation of the older GDP comparison, and no earlier year is filled in from the old base.',
      },
    }),
    snapshot({
      id: 'ctx:care-primary',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Primary care’s share of current health spending',
      short: 'Primary-care share',
      value: fmtPct(care.share_pct, 0),
      unit: 'of current health expenditure, combined',
      asOf: care.fy_label,
      indexAsOf: care.fy_label,
      source: HEALTH_SYSTEM_CONTEXT.financing.sourceLabel,
      sourceUrl: HEALTH_SYSTEM_CONTEXT.financing.source,
      plain: {
        what: 'Of the money spent on running the health system that year, the share the accounts assign to everyday care — a clinic visit, a vaccination, medicines bought over a counter — rather than to hospital stays or specialist treatment.',
        how: 'The National Health Accounts’ own split of current spending for 2022-23, putting government and private spending together. The split is comparable only inside this accounting framework; earlier frameworks are not joined to it.',
      },
    }),
    snapshot({
      id: 'ctx:provider',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: `Largest provider: ${provider.provider}`,
      short: 'Largest health provider',
      value: fmtPct(provider.share_pct),
      unit: 'of current health expenditure',
      asOf: provider.fy_label,
      indexAsOf: provider.fy_label,
      source: HEALTH_SYSTEM_CONTEXT.financing.sourceLabel,
      sourceUrl: HEALTH_SYSTEM_CONTEXT.financing.source,
      plain: {
        what: 'Which kind of organisation received the largest slice of current health spending in 2022-23, as the accounts classify providers — a government hospital, a private hospital, a pharmacy, and so on.',
        how: 'Taken from the provider table of the 2022-23 National Health Accounts, which prints this split for that year only. Every published category is kept; none are added into an “other” group, and no earlier year is shown because the accounts do not print one.',
      },
    }),
    snapshot({
      id: 'ctx:mpi',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Multidimensional poverty headcount',
      short: 'MPI poverty',
      value: fmtPct(mpi.value),
      unit: mpi.unit,
      asOf: mpi.period,
      indexAsOf: mpi.period,
      source: 'NITI National MPI',
      contextLabel: 'Published by NITI Aayog — shown as a current level, not as a finding.',
      plain: {
        what: 'The share of people NITI Aayog classifies as poor across several deprivations at once — health, schooling and living standards — rather than by a single income line.',
        how: 'The latest National Multidimensional Poverty Index round held here (2019–21). It is not a consumption-poverty estimate and is not joined to the household consumption survey.',
      },
    }),
    snapshot({
      id: 'ctx:sdg',
      domainId: 'Health and living conditions',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'SDG India Index composite',
      short: 'SDG composite',
      value: fmtNum(sdg.value, 0),
      unit: sdg.unit,
      asOf: sdg.period,
      indexAsOf: sdg.period,
      source: 'NITI SDG India Index',
      contextLabel: 'Published by NITI Aayog — shown as a current level, not as a finding.',
      plain: {
        what: 'NITI Aayog’s single score summarising how India stands on the Sustainable Development Goals, on a 0–100 scale.',
        how: 'The latest SDG India Index round held here (2023–24). The composite is shown as published; the underlying goals are not unpacked on this page.',
      },
    }),
    snapshot({
      id: 'ctx:gini',
      domainId: 'Economy',
      cluster: 'Broader records',
      group: 'Broader records',
      label: 'Consumption Gini, household survey',
      short: 'Consumption Gini',
      source: 'HCES API',
      contextLabel: 'Published from the household consumption survey — shown as a current level, not as a finding.',
      defaultVariant: 'rural',
      variantAriaLabel: 'sector',
      variants: {
        rural: {
          label: 'Rural',
          value: fmtNum(giniR.value, 3),
          unit: giniR.unit,
          asOf: giniR.period,
          indexAsOf: giniR.period,
          source: 'HCES API',
          designNote: 'Rural households',
        },
        urban: {
          label: 'Urban',
          value: fmtNum(giniU.value, 3),
          unit: giniU.unit,
          asOf: giniU.period,
          indexAsOf: giniU.period,
          source: 'HCES API',
          designNote: 'Urban households',
        },
      },
      plain: {
        what: 'How uneven monthly household consumption is, on a 0–1 scale: closer to 0 means households spend more alike, closer to 1 means spending is more concentrated among some households.',
        how: 'Calculated by the National Sample Survey from the current-design Household Consumption Expenditure Survey. Rural and urban figures stay separate; no all-India Gini is made by combining them. The 2011-12 consumption survey used a different design and is not joined to these two rounds.',
      },
    }),
    snapshot({
      id: 'ctx:accidents',
      domainId: 'civic',
      cluster: 'Roads',
      group: 'Roads',
      label: 'Road accidents',
      short: 'Road accidents',
      value: fmtNum(accidents.value, 0),
      unit: accidents.unit,
      asOf: accidents.period,
      indexAsOf: accidents.period,
      source: 'Ministry of Road Transport and Highways',
      contextLabel: 'Published road-safety totals — shown as current levels, not as a finding.',
      plain: {
        what: 'How many road accidents the police reported in the latest published calendar year.',
        how: 'The national total printed by the Ministry of Road Transport and Highways. It is a count of reported accidents, not a rate per kilometre driven, because a consistent traffic-volume denominator is not held here.',
      },
    }),
    snapshot({
      id: 'ctx:road-deaths',
      domainId: 'civic',
      cluster: 'Roads',
      group: 'Roads',
      label: 'People killed in road accidents',
      short: 'Road deaths',
      value: fmtNum(deaths.value, 0),
      unit: deaths.unit,
      asOf: deaths.period,
      indexAsOf: deaths.period,
      source: 'Ministry of Road Transport and Highways',
      contextLabel: 'Published road-safety totals — shown as current levels, not as a finding.',
      plain: {
        what: 'How many people the ministry records as having died in those road accidents in the same year.',
        how: 'Taken from the same MoRTH publication as the accident count. The two are shown as published totals; they are not divided into a deaths-per-accident figure.',
      },
    }),
    snapshot({
      id: 'ctx:undertrials',
      domainId: 'civic',
      cluster: 'Prisons',
      group: 'Prisons',
      label: 'Undertrial prisoners',
      short: 'Undertrials',
      value: fmtNum(undertrials.value, 0),
      unit: undertrials.unit,
      asOf: undertrials.period,
      indexAsOf: undertrials.period,
      source: 'NCRB / Parliament',
      contextLabel: 'Published prison counts — shown as current levels, not as a finding.',
      plain: {
        what: 'How many people were in prison awaiting trial at the end of the reported year, rather than serving a sentence.',
        how: 'The National Crime Records Bureau figure as reported to Parliament. It is a headcount. Prison occupancy is not inferred, because a checked capacity total is not held here.',
      },
    }),
    snapshot({
      id: 'ctx:convicts',
      domainId: 'civic',
      cluster: 'Prisons',
      group: 'Prisons',
      label: 'Convicted prisoners',
      short: 'Convicts',
      value: fmtNum(convicts.value, 0),
      unit: convicts.unit,
      asOf: convicts.period,
      indexAsOf: convicts.period,
      source: 'NCRB / Parliament',
      contextLabel: 'Published prison counts — shown as current levels, not as a finding.',
      plain: {
        what: 'How many people were in prison serving a sentence at the end of the reported year.',
        how: 'The same NCRB return to Parliament as the undertrial count. The two groups are shown as published; they are not added into a total occupancy figure.',
      },
    }),
    snapshot({
      id: 'ctx:rsf',
      domainId: 'civic',
      cluster: 'Civic indexes',
      group: 'Civic indexes',
      label: 'Press freedom score',
      short: 'RSF press freedom',
      value: fmtNum(rsf.value, 2),
      unit: rsf.unit,
      asOf: rsf.period,
      indexAsOf: rsf.period,
      source: 'Reporters Without Borders',
      contextLabel: 'An outside index — shown as published, not combined with other civic scores.',
      plain: {
        what: 'How Reporters Without Borders scores press freedom in India, on a 0–100 scale of its own design.',
        how: 'The latest score as RSF prints it. In 2023 the Government told Parliament that it disputed RSF’s sample, weighting and method; that objection is recorded, not used to rewrite the number.',
      },
    }),
    snapshot({
      id: 'ctx:fh',
      domainId: 'civic',
      cluster: 'Civic indexes',
      group: 'Civic indexes',
      label: 'Freedom House score',
      short: 'Freedom House',
      value: fmtNum(fh.value, 0),
      unit: fh.unit,
      asOf: fh.period,
      indexAsOf: fh.period,
      source: 'Freedom House',
      contextLabel: 'An outside index — shown as published, not combined with other civic scores.',
      plain: {
        what: 'How Freedom House scores political rights and civil liberties in India, on a 0–100 scale of its own design.',
        how: 'The latest score as Freedom House prints it. It is a different construct from the RSF and V-Dem indexes beside it, and the three are never added or averaged.',
      },
    }),
    snapshot({
      id: 'ctx:vdem',
      domainId: 'civic',
      cluster: 'Civic indexes',
      group: 'Civic indexes',
      label: 'Electoral democracy index',
      short: 'V-Dem electoral',
      value: fmtNum(electoral.value, 3),
      unit: electoral.unit,
      asOf: electoral.period,
      indexAsOf: electoral.period,
      source: 'V-Dem',
      contextLabel: 'An outside index — shown as published, not combined with other civic scores.',
      plain: {
        what: 'How the Varieties of Democracy project scores the electoral side of democracy in India, on a 0–1 scale of its own design.',
        how: 'The latest published year as V-Dem prints it. V-Dem also publishes a liberal-democracy index; that is a different construct and is not mixed into this figure.',
      },
    }),
  ]
}

const NHA_TOPIC_COPY = {
  'who-pays': {
    what: 'Who paid for health care in India in each year of the accounts: a government budget, a household at the point of care, an insurer, or a donor.',
    how: 'Each line is one published share of total health expenditure from the National Health Accounts. Pick a payer in the chart. The accounts start in 2013-14, so the run cannot be read as a before-and-after-2014 comparison.',
  },
  'against-economy': {
    what: 'How large health spending is when it is set against the size of the whole economy, so a busy year and a quiet year can be compared on the same footing.',
    how: 'The same National Health Accounts, expressed as a share of GDP. Pick one measure in the chart. Restatements on the rebased national accounts exist only for the latest round and sit on India today, not on this line.',
  },
  'per-person': {
    what: 'How much was spent on health for each person in the country that year, in rupees.',
    how: 'Total spending from the National Health Accounts, divided by the population they use. Figures in the money of the day still include price rises; the constant-price series has those stripped out. Pick one measure in the chart.',
  },
  'union-or-states': {
    what: 'Of the public money spent on health, how much came from the Union government in Delhi and how much from the states.',
    how: 'Shares of government health expenditure in the National Health Accounts. Health is largely a state subject, so both sources matter. Pick one measure in the chart.',
  },
  'budget-priority': {
    what: 'Of everything governments spend — on everything — the share that went to health that year.',
    how: 'Government health expenditure as a share of general government expenditure in the National Health Accounts. This is a question about priority inside the budget, not about health spending against the size of the economy.',
  },
  'running-or-building': {
    what: 'Whether the year’s health money went on running the system — salaries, medicines, electricity — or on buildings and equipment that last beyond the year.',
    how: 'Shares of total health expenditure in the National Health Accounts. Pick running, capital, or AYUSH in the chart. The three are published separately and are not added here.',
  },
  medicines: {
    what: 'Of the money spent on running the health system that year, the share that went on medicines.',
    how: 'The National Health Accounts’ published share of current health expenditure spent on pharmaceuticals — prescribed, over the counter, and supplied during treatment.',
  },
}

function nhaTopic(topic) {
  const slugs = topic.slugs.filter((slug) => !NEW_SERIES.has(slug))
  const defaultSlug = slugs[0]
  const rows = nha(defaultSlug)
  const copy = NHA_TOPIC_COPY[topic.id] || { what: topic.blurb, how: NHA_START }
  return sinceItem({
    id: `nha:${topic.id}`,
    domainId: 'health',
    cluster: 'Health accounts',
    short: topic.title.replace(/\?$/, ''),
    title: topic.title,
    kind: 'nha',
    what: copy.what,
    how: copy.how,
    note: `${NHA_START} ${HEALTH_SYSTEM_CONTEXT.financing.parallelSeries}`,
    series: {
      slugs,
      unit: rows[0]?.unit || '',
      bySlug: Object.fromEntries(slugs.map((slug) => [slug, nha(slug)])),
    },
  })
}

export function contextSinceItems() {
  const tfr = srs('total_fertility_rate')
  const mmr = srs('maternal_mortality_ratio')
  const u5 = srs('under_five_mortality_rate')
  const nmr = srs('neonatal_mortality_rate')
  const births = dashboard.series.nfhs_health.filter(
    (row) => row.metric === 'institutional_births' && row.sector === 'Combined',
  )
  const vax = dashboard.series.nfhs_health.filter(
    (row) => row.metric === 'full_vaccination' && row.sector === 'Combined',
  )
  const nhaTopics = HEALTH_SYSTEM_CONTEXT.financing.topics.filter((topic) => topic.kind === 'question')
  const ruralFacilities = ['Sub-centre', 'Primary Health Centre', 'Community Health Centre'].map((facility) => {
    const at = (year) => dashboard.series.health_facilities.find(
      (row) => row.facility === facility
        && row.area === 'rural'
        && row.year === year
        && row.measure === 'functioning',
    )?.value ?? null
    return {
      name: facility.replace(' Health Centre', ''),
      values: { 2005: at(2005), 2024: at(2024) },
    }
  })
  const staff = ['Doctors (allopathic)', 'Nursing staff', 'Pharmacists', 'Laboratory technicians', 'Radiographers']
    .map((cadre) => {
      const at = (year) => dashboard.series.health_workforce.find(
        (row) => row.cadre === cadre && row.year === year && row.measure === 'in_position',
      )?.value ?? null
      return {
        name: cadre.replace(' (allopathic)', ''),
        values: { 2005: at(2005), 2024: at(2024) },
      }
    })
    .filter((row) => row.values[2005] != null && row.values[2024] != null)

  const careCats = ['Primary', 'Secondary', 'Tertiary']
  const careGroups = careCats.map((category) => {
    const at = (fy, scope) => dashboard.series.nha_care_level.find(
      (row) => row.category === category && row.fy === fy && row.scope === scope,
    )?.share_pct ?? null
    return { name: category, values: { '2021-22': at(2022, 'combined'), '2022-23': at(2023, 'combined') } }
  })

  const ipc = dashboard.series.context_governance.filter((row) => row.metric === 'ipc_conviction_rate')
  const sll = dashboard.series.context_governance.filter((row) => row.metric === 'sll_conviction_rate')
  const electoral = dashboard.series.context_governance.filter((row) => row.metric === 'electoral_democracy')
  const liberal = dashboard.series.context_governance.filter((row) => row.metric === 'liberal_democracy')
  const fraudCount = dashboard.series.context_counters.filter((row) => row.metric === 'card_internet_fraud_count')
  const giniR = social('consumption_gini_rural', 'HCES API')
  const giniU = social('consumption_gini_urban', 'HCES API')

  return [
    sinceItem({
      id: 'ctx:cpi',
      domainId: 'economy',
      cluster: 'Prices and collections',
      short: 'Headline CPI inflation',
      title: 'Has headline inflation stayed inside the RBI band?',
      kind: 'run',
      what: 'How fast the prices in a typical household’s basket of goods and services were rising, compared with the same month a year earlier.',
      how: 'The statistics office prices that basket each month and publishes the all-India combined consumer-price index. This chart uses the older CPI series, not the 2024-base pulse on India today. The two bases are different baskets and are not joined.',
      note: 'From August 2016 the Reserve Bank’s tolerance band has been 2–6%. That band is a policy range, not a line calculated here.',
      series: {
        rows: dashboard.series.cpi.map((row) => ({ date: row.date, value: row.inflation_yoy })),
        xKey: 'date', yKey: 'value', unit: '% from a year earlier',
      },
    }),
    sinceItem({
      id: 'ctx:gst-run',
      domainId: 'economy',
      cluster: 'Prices and collections',
      short: 'Monthly GST collections',
      title: 'How have GST collections moved since the tax began?',
      kind: 'run',
      what: 'How many rupees GST brought in each month, before refunds, from the first month the tax was collected.',
      how: 'Gross collections as the GST Council publishes them each month. The smoother line is the Council’s own twelve-month average from the same table, not an average worked out here. A net-of-refund series starts only in June 2024 and is not drawn in its place.',
      note: 'The record begins in August 2017, when GST started. There is no earlier comparable tax to join to it.',
      series: {
        rows: dashboard.series.gst,
        xKey: 'date', yKey: 'gross_crore', unit: '₹ crore',
        extra: [['rolling_12m', 'Published 12-month average']],
      },
    }),
    sinceItem({
      id: 'ctx:gini-run',
      domainId: 'economy',
      cluster: 'Prices and collections',
      short: 'Consumption Gini, two HCES rounds',
      title: 'What do the two current-design consumption rounds say about inequality?',
      kind: 'points',
      what: 'How uneven monthly household spending was in rural India and in urban India, in each of the two current-design consumption surveys.',
      how: 'Gini coefficients published from the Household Consumption Expenditure Survey for 2022-23 and 2023-24. Rural and urban stay as two series. The 2011-12 consumption survey used a different design and is not joined to these rounds.',
      series: {
        unit: 'Gini coefficient',
        groups: [
          { name: 'Rural', values: Object.fromEntries(giniR.map((row) => [row.period, row.value])) },
          { name: 'Urban', values: Object.fromEntries(giniU.map((row) => [row.period, row.value])) },
        ],
        years: giniR.map((row) => row.period),
      },
    }),
    sinceItem({
      id: 'ctx:fraud-run',
      domainId: 'economy',
      cluster: 'Prices and collections',
      short: 'Payment-fraud cases',
      title: 'What has the Reserve Bank reported on card and internet fraud?',
      kind: 'points',
      what: 'How many card and internet payment-fraud cases the Reserve Bank recorded in each financial year it has published.',
      how: 'The case counts printed in the RBI Annual Report. The category covers card and internet operations together, not UPI alone. The rupee amounts for the latest year sit on India today rather than on a second axis here.',
      series: {
        unit: 'cases',
        points: fraudCount.map((row) => ({ label: row.period, value: row.value })),
      },
    }),
    sinceItem({
      id: 'ctx:tfr-run',
      domainId: 'health',
      cluster: 'Survival, extra SRS',
      short: 'Total fertility',
      title: 'How has the total fertility rate moved?',
      kind: 'trend',
      what: 'How many children a woman would have over her lifetime if the birth rates of that year stayed the same at every age.',
      how: 'The Sample Registration System’s annual national estimate, from births recorded in a continuous sample of villages and urban blocks. Calendar years are plotted as the office publishes them.',
      series: { rows: tfr, xKey: 'end_year', yKey: 'value', unit: 'births per woman', basis: 'CY' },
    }),
    sinceItem({
      id: 'ctx:mmr-run',
      domainId: 'health',
      cluster: 'Survival, extra SRS',
      short: 'Maternal mortality',
      title: 'How has the maternal mortality ratio moved?',
      kind: 'trend',
      what: 'Out of every hundred thousand live births, how many mothers died from causes related to pregnancy or childbirth.',
      how: 'The Sample Registration System publishes this as rolling multi-year windows, not as a single calendar year. Each point is the office’s own window, placed at that window’s last year. No annual series is built from the windows.',
      series: { rows: mmr, xKey: 'end_year', yKey: 'value', unit: 'per 100,000 live births', basis: 'CY' },
    }),
    sinceItem({
      id: 'ctx:u5-nmr',
      domainId: 'health',
      cluster: 'Survival, extra SRS',
      short: 'Under-five and neonatal mortality',
      title: 'What did SRS publish for under-five and neonatal mortality in 2014 and 2024?',
      kind: 'grouped',
      what: 'Out of every thousand live births, how many children died before age five, and how many died in the first 28 days of life, in the two years the office has printed for this comparison.',
      how: 'Direct figures from the Sample Registration System Statistical Reports for 2014 and 2024. Nothing is drawn between those two years, and neither series is used to score infant mortality on this site.',
      series: {
        unit: 'per 1,000 live births',
        years: [2014, 2024],
        groups: [
          { name: 'Under-five', values: Object.fromEntries(u5.map((row) => [row.end_year, row.value])) },
          { name: 'Neonatal', values: Object.fromEntries(nmr.map((row) => [row.end_year, row.value])) },
        ],
      },
    }),
    sinceItem({
      id: 'ctx:births',
      domainId: 'health',
      cluster: 'Survey rounds',
      short: 'Institutional births',
      title: 'Are births taking place in facilities?',
      kind: 'run',
      what: 'The share of recent births that took place in a hospital, clinic or other facility rather than at home.',
      how: 'Asked of mothers in the National Family Health Survey about births in the years before the interview. The three rounds shown are NFHS-4, NFHS-5 and NFHS-6, combined rural and urban households. All three rounds were fielded after 2014.',
      series: {
        rows: births.map((row) => ({ label: row.round_label, value: row.value })),
        xKey: 'label', yKey: 'value', unit: '% of births',
      },
    }),
    sinceItem({
      id: 'ctx:vax',
      domainId: 'health',
      cluster: 'Survey rounds',
      short: 'Full child vaccination',
      title: 'Are children being fully vaccinated?',
      kind: 'run',
      what: 'The share of children the household survey records as having received the full set of routine vaccines it counts as complete.',
      how: 'National Family Health Survey rounds 4, 5 and 6, combined households. This is a survey report. The clinic-register immunisation figure on India today comes from a different system and is not joined to this line.',
      series: {
        rows: vax.map((row) => ({ label: row.round_label, value: row.value })),
        xKey: 'label', yKey: 'value', unit: '% of children',
      },
    }),
    sinceItem({
      id: 'ctx:nfhs-imm-run',
      domainId: 'health',
      cluster: 'Survey rounds',
      short: 'NFHS immunisation, two rounds',
      title: 'What did the household survey report for full immunisation?',
      kind: 'points',
      what: 'The share of children whose mothers reported the full set of routine vaccines, in the two survey rounds carried in this table.',
      how: 'The two National Family Health Survey points held as social context. They are not joined to the clinic-register figures beside them.',
      series: {
        unit: '% of children',
        points: social('full_immunization', 'NFHS').map((row) => ({ label: row.period, value: row.value })),
      },
    }),
    sinceItem({
      id: 'ctx:hmis-imm-run',
      domainId: 'health',
      cluster: 'Survey rounds',
      short: 'HMIS immunisation, two years',
      title: 'What did clinic registers report for full immunisation?',
      kind: 'points',
      what: 'The share of children public clinics recorded as fully immunised, in the two years this table holds.',
      how: 'Health Management Information System returns. A clinic register and a household survey are different counts, so these bars are not mixed with the NFHS immunisation points.',
      series: {
        unit: '% of children',
        points: social('full_immunization', 'HMIS').map((row) => ({ label: row.period, value: row.value })),
      },
    }),
    sinceItem({
      id: 'ctx:mpi-run',
      domainId: 'health',
      cluster: 'Development snapshots',
      short: 'Multidimensional poverty',
      title: 'What has the National MPI published?',
      kind: 'points',
      what: 'The share of people NITI Aayog classified as poor across several deprivations at once, in the two index rounds held here.',
      how: 'The National Multidimensional Poverty Index. Each bar is a published round. This is not a consumption-poverty line, and the two rounds are not turned into a yearly series.',
      series: {
        unit: '% of population',
        points: social('multidimensional_poverty_headcount').map((row) => ({ label: row.period, value: row.value })),
      },
    }),
    sinceItem({
      id: 'ctx:sdg-run',
      domainId: 'health',
      cluster: 'Development snapshots',
      short: 'SDG India Index',
      title: 'What has the SDG India Index published?',
      kind: 'points',
      what: 'NITI Aayog’s composite score for the Sustainable Development Goals, on a 0–100 scale, in the two index rounds held here.',
      how: 'The SDG India Index as published. Each bar is a round; the underlying goals are not unpacked on this chart.',
      series: {
        unit: '0–100 score',
        points: social('sdg_composite').map((row) => ({ label: row.period, value: row.value })),
      },
    }),
    ...nhaTopics.map(nhaTopic),
    sinceItem({
      id: 'ctx:care-run',
      domainId: 'health',
      cluster: 'Health accounts',
      short: 'Primary, secondary, tertiary',
      title: 'How did current health spending split across levels of care?',
      kind: 'grouped',
      what: 'Of the money spent on running the health system, how much went to everyday primary care, how much to general hospital and specialist care, and how much to the most specialised treatment.',
      how: 'The National Health Accounts’ own allocation of current health spending, government and private together, for the two rounds printed under the current framework. Government-only shares are a different split and are not mixed into these bars.',
      series: { unit: '% of current health expenditure', years: ['2021-22', '2022-23'], groups: careGroups },
    }),
    sinceItem({
      id: 'ctx:facilities-pair',
      domainId: 'health',
      cluster: 'Public clinics, 2005 and 2024',
      short: 'Rural clinics, two counts',
      title: 'Rural sub-centres, PHCs and CHCs as counted in 2005 and 2024',
      kind: 'grouped',
      what: 'How many government clinics of each rural tier were counted as functioning on 31 March 2005 and on 31 March 2024.',
      how: 'The ministry’s infrastructure return. Only the rural column has both years, so only rural is drawn. The publication also prints a percentage change since 2005; that percentage is not shown. Urban and tribal counts have no 2005 pair and stay on India today.',
      series: { unit: 'functioning facilities', years: [2005, 2024], groups: ruralFacilities },
    }),
    sinceItem({
      id: 'ctx:staff-pair',
      domainId: 'health',
      cluster: 'Public clinics, 2005 and 2024',
      short: 'Rural staff in position',
      title: 'Rural health workers in position, 2005 and 2024',
      kind: 'grouped',
      what: 'How many people in each rural cadre the ministry recorded as actually in post on those two dates — not the number of posts sanctioned, and not the number required by its own norm.',
      how: 'The in-position column of the same infrastructure return. Auxiliary nurse midwives have no 2005 comparison in this edition, so they are left out rather than filled from an older book.',
      series: { unit: 'in position', years: [2005, 2024], groups: staff },
    }),
    sinceItem({
      id: 'ctx:vdem-run',
      domainId: 'civic',
      cluster: 'Civic indexes',
      short: 'V-Dem democracy indexes',
      title: 'What did V-Dem publish for 2014 and 2024?',
      kind: 'grouped',
      what: 'How the Varieties of Democracy project scored two different ideas of democracy in India in 2014 and in 2024: the electoral index and the liberal index.',
      how: 'The two published years as V-Dem prints them. The indexes are different constructs and are not averaged. RSF and Freedom House scores are latest-only and sit on India today.',
      series: {
        unit: '0–1 index',
        years: [2014, 2024],
        groups: [
          { name: 'Electoral', values: Object.fromEntries(electoral.map((row) => [Number(row.period), row.value])) },
          { name: 'Liberal', values: Object.fromEntries(liberal.map((row) => [Number(row.period), row.value])) },
        ],
      },
    }),
    sinceItem({
      id: 'ctx:conviction',
      domainId: 'civic',
      cluster: 'Justice',
      short: 'Conviction rates',
      title: 'What did NCRB publish for conviction rates in 2020 and 2022?',
      kind: 'grouped',
      what: 'Of criminal trials that reached a verdict, the share that ended in conviction, for Indian Penal Code cases and for special and local laws.',
      how: 'National Crime Records Bureau figures for 2020 and 2022. Each bar is a published year. A crime-rate time series and a prison-occupancy rate are not held here.',
      series: {
        unit: '% of completed trials',
        years: ['2020', '2022'],
        groups: [
          { name: 'IPC', values: Object.fromEntries(ipc.map((row) => [row.period, row.value])) },
          { name: 'SLL', values: Object.fromEntries(sll.map((row) => [row.period, row.value])) },
        ],
      },
    }),
  ]
}

export const FINANCING_NAMES = FINANCING_SHORT
export const FINANCING_LINES = FINANCING_PLAIN
