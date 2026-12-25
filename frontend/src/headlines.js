// Picks the figures shown on the "India today" cards from the prepared data.
// The wording that does not change with the data is in content/public.js.

const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]
const NFHS_YEARS = { 4: '2015-16', 5: '2019-21', 6: '2023-24' }
const RANKS = [
  'Lowest', 'Second-lowest', 'Third-lowest', 'Fourth-lowest',
  'Third-highest', 'Second-highest', 'Highest',
]

const percent = (value, digits = 1) => `${value.toFixed(digits)}%`
const count = (value) => value.toLocaleString('en-IN')
const dollars = (millions) => `${millions < 0 ? '−' : ''}US$${(Math.abs(millions) / 1000).toFixed(1)} billion`
const nfhs = (round) => `NFHS-${round} (${NFHS_YEARS[round]})`
const monthOf = (row) => `${row.month} ${row.year}`

function find(rows, match, name) {
  const row = rows.find((item) => Object.entries(match).every(([key, value]) => item[key] === value))
  if (!row) throw new Error(`No ${name} row for ${JSON.stringify(match)}`)
  return row
}

const newest = (rows, key) => rows.reduce((best, row) => (row[key] > best[key] ? row : best))
const oldest = (rows, key) => rows.reduce((best, row) => (row[key] < best[key] ? row : best))

const byMonth = (rows) => [...rows].sort(
  (a, b) => a.year - b.year || MONTHS.indexOf(a.month) - MONTHS.indexOf(b.month),
)

function economy(series, statistics) {
  const gdpRows = series.gdp_2022_23_base.filter((row) => row.growth_pct != null)
  const gdp = newest(gdpRows, 'fy')
  const firstGdp = oldest(gdpRows, 'fy')
  const gdpStatus = `${gdp.estimate_stage.replaceAll('_', ' ')} estimate`

  const interest = statistics.E7
  const debt = interest.union_debt_to_gdp

  const tax = statistics.E10
  const [lowFy, lowShare] = Object.entries(tax.direct_share_by_fy)
    .filter(([fy]) => fy > tax.baseline_fy && fy < tax.scored_fy)
    .reduce((low, entry) => (entry[1] < low[1] ? entry : low))
  const taxDipped = lowShare < Math.min(tax.direct_share_baseline_pct, tax.direct_share_latest_pct)

  const cpi = byMonth(series.cpi_current).at(-1)

  const iipMonths = byMonth(series.iip_current.filter((row) => row.frequency === 'monthly'))
  const iip = iipMonths.at(-1)
  const iipYearAgo = find(iipMonths, { year: iip.year - 1, month: iip.month }, 'IIP')
  const iipYears = series.iip_current
    .filter((row) => row.frequency === 'annual')
    .sort((a, b) => a.period.localeCompare(b.period))
  const iipYear = iipYears.at(-1)

  const labour = (metric) => {
    const rows = series.plfs_current.filter((row) => row.metric === metric)
    const months = byMonth(rows.filter((row) => row.frequency === 'monthly'))
    const years = rows.filter((row) => row.frequency === 'annual')
    const { year } = newest(years, 'year')
    const annual = (gender) => percent(find(years, { year, gender }, metric).value)
    return {
      variants: {
        monthly: {
          value: percent(months.at(-1).value),
          asOf: monthOf(months.at(-1)),
          anchor: `The same monthly series began at ${percent(months[0].value)} in ${monthOf(months[0])}.`,
        },
        annual: {
          value: annual('person'),
          asOf: `Calendar year ${year}`,
          anchor: `The same annual release reports ${annual('female')} for women and ${annual('male')} for men.`,
        },
      },
    }
  }

  const spendingRows = series.hces.filter((row) => row.metric === 'mpce')
  const spendingYear = newest(spendingRows, 'year').year
  const startYear = Number(spendingYear.slice(0, 4))
  const spending = (sector) => `₹${count(find(
    spendingRows, { year: spendingYear, sector, imputation_type: 'With Imputation' }, 'HCES',
  ).value)}`
  const spendingCard = (sector, other) => ({
    value: spending(sector),
    asOf: `HCES ${spendingYear} (August ${startYear}–July ${startYear + 1})`,
    anchor: `The same release reports ${spending(other)} per ${other.toLowerCase()} resident per month on the same imputation basis.`,
  })

  return {
    gdp_growth: {
      value: percent(gdp.growth_pct),
      asOf: `FY${gdp.fy} ${gdpStatus}`,
      designNote: `${gdp.base_year} base · ${gdpStatus}`,
      anchor: `The same ${gdp.base_year}-base series reports ${percent(firstGdp.growth_pct)} for FY${firstGdp.fy}.`,
    },
    interest_burden: {
      value: percent(interest.interest_to_revenue_latest_pct),
      asOf: `FY${interest.latest_actuals_fy} actuals`,
      anchor: `The same ratio was ${percent(interest.interest_to_revenue_fy2020_pct)} in FY${interest.baseline_fy}.`,
    },
    union_debt: {
      value: percent(debt.latest_pct),
      asOf: `FY${debt.latest_fy}`,
      anchor: `The same measure was ${percent(debt.fy2014_pct)} of GDP in FY2014${debt.covid_peak_pct > debt.latest_pct
        ? `, and peaked at ${percent(debt.covid_peak_pct)} in FY${debt.covid_peak_fy}` : ''}.`,
    },
    direct_tax_share: {
      value: percent(tax.direct_share_latest_pct),
      asOf: `FY${tax.scored_fy}`,
      anchor: `The same share was ${percent(tax.direct_share_baseline_pct)} in FY${tax.baseline_fy}.${taxDipped
        ? ` It fell as low as ${percent(lowShare)} in FY${lowFy} in between.` : ''}`,
    },
    headline_inflation: {
      value: percent(cpi.growth_yoy, 2),
      unit: `in ${cpi.month}, from a year earlier`,
      asOf: `${monthOf(cpi)} provisional`,
      designNote: `Monthly reading, ${cpi.month} ${cpi.year - 1} to ${monthOf(cpi)} · base ${cpi.base_year}=100 · index ${cpi.index.toFixed(2)}`,
    },
    industrial_production: {
      variants: {
        monthly: {
          value: percent(iip.growth_yoy),
          asOf: `${monthOf(iip)} quick estimate`,
          designNote: `Monthly headline IIP · base ${iip.base_year}=100 · index ${iip.index.toFixed(1)}`,
          anchor: `The same month a year earlier had an index of ${iipYearAgo.index.toFixed(1)}.`,
        },
        annual: {
          value: percent(iipYear.growth_yoy),
          asOf: `FY${Number(iipYear.period.slice(0, 4)) + 1}`,
          designNote: `Annual headline IIP · base ${iipYear.base_year}=100 · index ${iipYear.index.toFixed(1)} · API status not exposed`,
          anchor: `The preceding financial year had an index of ${iipYears.at(-2).index.toFixed(1)}.`,
        },
      },
    },
    lfpr: labour('lfpr'),
    unemployment: labour('unemployment_rate'),
    household_consumption: {
      variants: { rural: spendingCard('Rural', 'Urban'), urban: spendingCard('Urban', 'Rural') },
    },
  }
}

function wellbeing(series, statistics) {
  const {
    srs_life_expectancy: life,
    srs_infant_mortality: infant,
    srs_maternal_mortality: maternal,
    nfhs_full_vaccination: vaccinated,
  } = statistics.D4.components
  const roundOf = ({ period }) => nfhs(period.match(/^NFHS-(\d+)/)[1])

  const cover = (area, households) => {
    const shares = statistics.D7[`${area}_pct`]
    const rounds = Object.keys(shares).filter((key) => /^nfhs\d+$/.test(key)).map((key) => Number(key.slice(4)))
    const [first, last] = [Math.min(...rounds), Math.max(...rounds)]
    return {
      value: percent(shares[`nfhs${last}`]),
      asOf: nfhs(last),
      anchor: `The same question returned ${percent(shares[`nfhs${first}`])} of ${households} at ${nfhs(first)}.`,
    }
  }

  const reading = statistics.D3c.aser.std5_read_std2
  const readingDipped = reading.trough < Math.min(reading.first, reading.latest)
  const spending = statistics.D6
  const air = statistics.R1

  const accounts = (slug, table) => {
    const rows = series.nha_financing
      .filter((row) => row.indicator_slug === slug && row.source_table === table)
      .sort((a, b) => a.fy - b.fy)
    return { first: rows[0], previous: rows.at(-2), latest: rows.at(-1) }
  }
  const accountsYear = ({ latest }) => `National Health Accounts ${latest.fy_label}`
  const government = accounts('ghe_pct_the', 'Table 1')
  const perPerson = accounts('ghe_per_capita_current', 'Table 3')
  const households = accounts('oope_pct_the', 'Table 1')

  const clinics = series.health_facilities.filter((row) => row.facility === 'Primary Health Centre')
  const clinicYear = newest(clinics, 'year').year
  const clinicCount = (area, measure = 'functioning', year = clinicYear) => count(
    find(clinics, { area, measure, year }, 'health centre').value,
  )
  const doctors = series.health_workforce.filter(
    (row) => row.cadre === 'Doctors (allopathic)' && row.facility === 'Primary Health Centres',
  )
  const doctorYear = newest(doctors, 'year').year
  const doctorCount = (measure, year = doctorYear) => count(
    find(doctors, { measure, year }, 'doctor').value,
  )

  return {
    life_expectancy: {
      value: life.latest.value.toFixed(1),
      asOf: `SRS ${life.latest.period} window`,
      anchor: `The same series recorded ${life.baseline.value.toFixed(1)} years for the ${life.baseline.period} window.`,
    },
    imr: {
      value: count(infant.latest.value),
      asOf: infant.latest.period,
      anchor: `The same series recorded ${count(infant.baseline.value)} per 1,000 in ${infant.baseline.period}.`,
    },
    mmr: {
      value: count(maternal.latest.value),
      asOf: `${maternal.latest.period} window`,
      anchor: `The same series recorded ${count(maternal.baseline.value)} per 100,000 for the ${maternal.baseline.period} window.`,
    },
    insurance: {
      variants: {
        all: cover('national', 'households'),
        rural: cover('rural', 'rural households'),
        urban: cover('urban', 'urban households'),
      },
    },
    vaccination: {
      value: percent(vaccinated.latest.value),
      asOf: roundOf(vaccinated.latest),
      anchor: `The same measure was ${percent(vaccinated.baseline.value)} at ${roundOf(vaccinated.baseline)}.`,
    },
    aser_reading: {
      value: percent(reading.latest),
      asOf: `ASER ${reading.latest_period}`,
      anchor: `The same measure was ${percent(reading.first)} in ${reading.baseline_period}${readingDipped
        ? `, and fell to ${percent(reading.trough)} in ${reading.trough_period} in between` : ''}.`,
    },
    health_spending: {
      value: percent(spending.india_level_pct_gdp, 2),
      asOf: String(spending.latest_year),
      anchor: `${RANKS[spending.india_rank_of_seven_lowest_first - 1]} of the seven economies compared here. The median of the six fixed peers is ${percent(spending.peer_median_level_pct_gdp, 2)} of GDP.`,
    },
    govt_health_share: {
      value: percent(government.latest.value),
      asOf: accountsYear(government),
      anchor: `The same accounts put it at ${percent(government.first.value)} in their first round, ${government.first.fy_label}.`,
    },
    govt_health_per_person: {
      value: `₹${count(perPerson.latest.value)}`,
      asOf: accountsYear(perPerson),
      anchor: `The same accounts report ₹${count(perPerson.first.value)} per person for ${perPerson.first.fy_label}, the earliest year they print this figure.`,
    },
    out_of_pocket: {
      value: percent(households.latest.value),
      asOf: accountsYear(households),
      anchor: `The same accounts put it at ${percent(households.first.value)} in ${households.first.fy_label} and ${percent(households.previous.value)} in ${households.previous.fy_label}.`,
    },
    rural_phcs: {
      variants: {
        rural: {
          value: clinicCount('rural'),
          asOf: `As on 31 March ${clinicYear}`,
          anchor: `The same annual count recorded ${clinicCount('rural', 'functioning', 2005)} in 2005, and puts the requirement under its own population norm at ${clinicCount('rural', 'required')}.`,
        },
        urban: {
          value: clinicCount('urban'),
          asOf: `As on 31 March ${clinicYear}`,
          anchor: `The same count reports ${clinicCount('rural')} such centres in rural areas. The urban count carries no 2005 column, so it is placed against the rural figure in its own release rather than against its own past.`,
        },
      },
    },
    phc_doctors: {
      value: doctorCount('in_position'),
      asOf: `As on 31 March ${doctorYear}`,
      anchor: `The same count recorded ${doctorCount('in_position', 2005)} in 2005, against ${doctorCount('sanctioned')} posts sanctioned in ${doctorYear}.`,
    },
    pm25: {
      value: air.india_latest.toFixed(1),
      asOf: String(air.scored_year),
      anchor: `The World Health Organization guideline is ${count(air.who_guideline_ug_m3)} µg/m³. This is ${air.multiple_of_who_guideline} times that level.`,
    },
  }
}

function finance(series, generated) {
  const deficits = series.rbi_fiscal_ratios.filter((row) => row.item === 'gross_fiscal_deficit')
  const deficit = newest(deficits.filter((row) => row.estimate_status === 'actual'), 'fy')
  const estimates = deficits
    .filter((row) => row.fy > deficit.fy)
    .sort((a, b) => a.fy - b.fy)
    .map((row, index) => `FY${row.fy} ${index ? 'its' : 'is the publisher’s'} ${row.estimate_status} (${percent(row.value)})`)

  const credit = series.rbi_bank_growth.filter((row) => row.item === 'bank_credit').sort((a, b) => a.fy - b.fy)

  const badLoans = series.rbi_asset_quality.filter(
    (row) => row.bank_group === 'Scheduled Commercial Banks' && row.metric === 'gross_npa_ratio' && row.fy >= 2014,
  )
  const badLoan = newest(badLoans, 'fy')
  const firstBadLoan = find(badLoans, { fy: 2014 }, 'NPA')
  const worstBadLoan = newest(badLoans, 'value')
  const badLoansPeaked = worstBadLoan !== badLoan && worstBadLoan !== firstBadLoan

  const reserves = newest(series.rbi_forex_weekly, 'date')
  const reserves2014 = oldest(series.rbi_forex_weekly.filter((row) => row.date >= '2014-01-01'), 'date')
  const [year, month, day] = reserves.date.split('-').map(Number)

  const trade = byMonth(series.rbi_merchandise_trade
    .filter((row) => row.flow === 'balance' && row.split === 'total')
    .map((row) => ({ ...row, year: MONTHS.indexOf(row.month) < 3 ? row.fy : row.fy - 1 })))
  const balance = trade.at(-1)
  const balanceIn = (when) => find(trade, { year: when, month: balance.month }, 'trade').value_usd_mn
  const gap = (value) => `${value < 0 ? 'gap' : 'surplus'} was ${dollars(Math.abs(value))}`

  const investments = series.rbi_foreign_investment.filter((row) => row.item === 'total')
  const investment = newest(investments, 'fy')
  const stopped = investment.fy <= Number(generated.slice(0, 4)) - 3

  return {
    fiscal_deficit: {
      value: percent(deficit.value),
      asOf: `FY${deficit.fy} accounts`,
      designNote: estimates.length
        ? `${estimates.join(' and ')}. ${estimates.length > 1 ? 'Neither is' : 'It is not'} shown here as the latest figure`
        : undefined,
      anchor: `The same deficit was ${percent(find(deficits, { fy: 2014 }, 'deficit').value)} of GDP in FY2014.`,
    },
    bank_credit_growth: {
      value: percent(credit.at(-1).growth_pct),
      asOf: `FY${credit.at(-1).fy}`,
      anchor: `The same measure grew ${percent(find(credit, { fy: 2014 }, 'credit').growth_pct)} in FY2014, and ${percent(credit.at(-2).growth_pct)} in FY${credit.at(-2).fy}.`,
    },
    gross_npa: {
      value: percent(badLoan.value),
      asOf: `FY${badLoan.fy}`,
      anchor: `The same ratio was ${percent(firstBadLoan.value)} in FY2014${badLoansPeaked
        ? `, and peaked at ${percent(worstBadLoan.value)} in FY${worstBadLoan.fy}` : ''}.`,
    },
    forex_reserves: {
      value: dollars(reserves.total_usd_mn),
      asOf: `Week ending ${day} ${MONTHS[month - 1]} ${year}`,
      anchor: `The same reserves stood at ${dollars(reserves2014.total_usd_mn)} in the first week of January 2014.`,
    },
    trade_balance: {
      value: dollars(balance.value_usd_mn),
      asOf: monthOf(balance),
      anchor: `The same month a year earlier the ${gap(balanceIn(balance.year - 1))}. In ${balance.month} 2014 ${balanceIn(2014) < 0 ? 'it' : 'the surplus'} was ${dollars(Math.abs(balanceIn(2014)))}.`,
    },
    foreign_investment: {
      value: dollars(investment.value_usd_mn),
      asOf: `FY${investment.fy}${stopped ? ' — the publisher has not extended this table since' : ''}`,
      designNote: `Direct investment plus portfolio investment${stopped
        ? '. This is the oldest reading on the page and is shown with its own date rather than dropped' : ''}`,
      anchor: `The same total was ${dollars(find(investments, { fy: 2014 }, 'investment').value_usd_mn)} in FY2014.`,
    },
  }
}

export function buildHeadlines({ series, verdicts, meta }) {
  const statistics = Object.fromEntries(verdicts.map((entry) => [entry.id, entry.statistics]))
  return {
    ...economy(series, statistics),
    ...wellbeing(series, statistics),
    ...finance(series, meta.generated),
  }
}

export function withHeadline(card, headlines) {
  const headline = headlines[card.id]
  if (!headline) throw new Error(`No figures for the ${card.id} card`)
  if (!card.variants) return { ...card, ...headline }
  const variants = Object.fromEntries(Object.entries(card.variants).map(
    ([key, text]) => [key, { ...text, ...headline.variants[key] }],
  ))
  return { ...card, ...headline.variants[card.defaultVariant], variants }
}
