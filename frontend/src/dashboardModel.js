import overview from './data/overview.json'

export const { groups: GROUPS, measures: MEASURES, generated: GENERATED } = overview

// The dashboard's small charts start here. The full record is in the measure's own view.
const TREND_FROM = 2005

const MINUS = '−'

export function formatNumber(value, decimals) {
  const text = Math.abs(value).toLocaleString('en-IN', {
    minimumFractionDigits: decimals, maximumFractionDigits: decimals,
  })
  return value < 0 && Number(text.replaceAll(',', '')) !== 0 ? `${MINUS}${text}` : text
}

const isPercent = (measure) => measure.unit.startsWith('%')

export const formatValue = (measure, value) => (
  `${formatNumber(value, measure.decimals)}${isPercent(measure) ? '%' : ''}`
)

// A value as it reads in a sentence.
const PHRASES = {
  'US$ billion': (number) => `US$ ${number} billion`,
  'US$ at 2015 prices': (number) => `US$ ${number}`,
  '₹ lakh crore': (number) => `₹${number} lakh crore`,
  'crore payments': (number) => `${number} crore payments`,
  years: (number) => `${number} years`,
  'tonnes a year': (number) => `${number} tonnes`,
  '₹ a month': (number) => `₹${number}`,
  'units (kWh) a year': (number) => `${number} units (kWh)`,
  'kg per hectare': (number) => `${number} kg`,
  'crore people': (number) => `${number} crore people`,
  children: (number) => `${number} children`,
  'µg per cubic metre': (number) => `${number} µg`,
}

export const quantity = (measure, value) => (
  PHRASES[measure.unit]?.(formatNumber(value, measure.decimals)) ?? formatValue(measure, value)
)

export const MEASURE_TITLES = Object.fromEntries(MEASURES.map(({ id, title }) => [id, title]))

export const measureAt = (path) => MEASURES.find((measure) => path === `/measure/${measure.id}`)

// Charts start at zero unless that would flatten the line.
export function startsAtZero(measure) {
  const values = measure.runs.flat().map((point) => point[2]).filter((value) => value !== null)
  return Math.min(...values) < Math.max(...values) / 2
}

// "% of GDP" is shown as "7.7%" followed by "of GDP".
export const unitText = (measure) => (
  isPercent(measure) ? measure.unit.slice(1).trim() : measure.unit
)

export function changeText({ change, decimals, unit }) {
  if (!change) return null
  const { amount, kind, since } = change
  if (amount === 0) return { arrow: '→', text: `No change since ${since}` }
  const size = formatNumber(Math.abs(amount), kind === '%' ? 1 : decimals)
  const suffix = kind === '%' ? '%' : unit.startsWith('%') ? ' points' : ''
  return {
    arrow: amount > 0 ? '↑' : '↓',
    text: `${amount > 0 ? 'Up' : 'Down'} ${size}${suffix} since ${since}`,
  }
}

const isShown = ([, , value]) => value !== null

export function trendOf(measure) {
  const recent = measure.runs.map((run) => run.filter(([when]) => when >= TREND_FROM))
  const runs = recent.filter((run) => run.some(isShown))
  const points = runs.flat().filter(isShown)
  return {
    runs,
    first: points[0],
    from: [points[0][0], points.at(-1)[0]],
    range: [Math.min(...points.map((p) => p[2])), Math.max(...points.map((p) => p[2]))],
  }
}

export const publishedRows = (measure) => measure.runs
  .flatMap((run, index) => run.filter(isShown).map(([when, label, value]) => ({ when, label, value, run: index })))
  .reverse()

export const longDate = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', {
  day: 'numeric', month: 'long', year: 'numeric',
})
