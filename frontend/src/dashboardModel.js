import overview from './data/overview.json'
import { period, t } from './i18n.jsx'

export const GENERATED = overview.generated
export const GROUPS = overview.groups.map((group) => ({ ...group, label: t(group.label) }))
const localPoint = ([when, label, value]) => [when, period(label), value]
export const MEASURES = overview.measures.map((measure) => ({
  ...measure,
  question: t(measure.question),
  title: t(measure.title),
  what: t(measure.what),
  source: t(measure.source),
  breakNote: measure.breakNote && t(measure.breakNote),
  runs: measure.runs.map((run) => run.map(localPoint)),
  latest: localPoint(measure.latest),
  change: measure.change && { ...measure.change, since: period(measure.change.since) },
}))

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
  'US$ billion': t('US$ {} billion'),
  'US$ at 2015 prices': t('US$ {}'),
  '₹ lakh crore': t('₹{} lakh crore'),
  'crore payments': t('{} crore payments'),
  years: t('{} years'),
  'tonnes a year': t('{} tonnes'),
  '₹ a month': '₹{}',
  'units (kWh) a year': t('{} units (kWh)'),
  'kg per hectare': t('{} kg'),
  'crore people': t('{} crore people'),
  children: t('{} children'),
  'µg per cubic metre': t('{} µg'),
}

export const quantity = (measure, value) => (
  PHRASES[measure.unit]?.replace('{}', formatNumber(value, measure.decimals)) ?? formatValue(measure, value)
)

export const MEASURE_TITLES = Object.fromEntries(MEASURES.map(({ id, title }) => [id, title]))

export const measureAt = (path) => MEASURES.find((measure) => path === `/measure/${measure.id}`)

// Charts start at zero unless that would flatten the line.
export function startsAtZero(measure) {
  const values = measure.runs.flat().map((point) => point[2]).filter((value) => value !== null)
  return Math.min(...values) < Math.max(...values) / 2
}

export function changeText({ change, decimals, unit }) {
  if (!change) return null
  const { amount, kind, since } = change
  if (amount === 0) return { arrow: '→', text: t('No change since {period}', { period: since }) }
  const size = formatNumber(Math.abs(amount), kind === '%' ? 1 : decimals)
  const inPoints = kind !== '%' && unit.startsWith('%')
  const shown = kind === '%' ? `${size}%` : inPoints ? t('{} points').replace('{}', size) : size
  return {
    arrow: amount > 0 ? '↑' : '↓',
    text: t(amount > 0 ? 'Up {size} since {period}' : 'Down {size} since {period}', { size: shown, period: since }),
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
