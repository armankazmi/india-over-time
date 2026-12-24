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
