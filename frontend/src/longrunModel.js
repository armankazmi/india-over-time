import dashboard from './data/dashboard.json'
import { LONG_RECORD } from './content/public.js'

const SERIES = {
  forex: {
    rows: dashboard.series.long_forex_reserves,
    xKey: 'fy',
    basis: 'FY',
    lines: [
      ['total', 'Total reserves'],
      ['currency_assets', 'Foreign currency assets'],
      ['gold', 'Gold'],
    ],
  },
  inr: {
    rows: dashboard.series.long_inr_usd,
    xKey: 'year',
    basis: 'CY',
    lines: [['usd', 'Rupees per US dollar']],
  },
  debt: {
    rows: dashboard.series.long_govt_debt,
    xKey: 'fy',
    basis: 'FY',
    lines: [
      ['centre', 'Centre'],
      ['states', 'States'],
      ['combined', 'Centre and states combined'],
    ],
  },
  deposits: {
    rows: dashboard.series.long_bank_deposits,
    xKey: 'fy',
    basis: 'FY',
    log: true,
    gridLeft: 92,
    lines: [
      ['aggregate', 'All deposits'],
      ['time', 'Time deposits'],
      ['demand', 'Demand deposits'],
    ],
  },
}

const SHORT = {
  forex: 'Reserves',
  inr: 'The rupee',
  debt: 'Liabilities',
  deposits: 'Bank deposits',
}

function publishedEnds(rows, xKey) {
  const years = rows.filter((row) => row[xKey] != null).map((row) => row[xKey])
  return { first: years[0], last: years[years.length - 1] }
}

export const LONGRUN_COPY = LONG_RECORD

export const LONGRUN_ITEMS = LONG_RECORD.charts.map((chart) => {
  const spec = SERIES[chart.id]
  const { first, last } = publishedEnds(spec.rows, spec.xKey)
  return {
    ...chart,
    short: SHORT[chart.id],
    first,
    last,
    span: `${spec.basis}${first}–${spec.basis}${last}`,
    series: spec,
  }
})
