import { formatNumber } from './dashboardModel.js'
import { byName, t } from './i18n.jsx'
import prepared from './data/world.json'

const FILES = import.meta.glob('./data/world/*.json')

// Readers can also search for a country by its English name.
const localName = (row) => ({ ...row, name: t(row.name), english: row.name })
const localLabel = (row) => ({ ...row, label: t(row.label) })
export const WORLD_GROUPS = prepared.groups.map(localLabel)
export const COUNTRY_SETS = prepared.sets.map(localLabel)
export const AVERAGES = prepared.averages.map(localName)
export const COUNTRIES = prepared.countries.map(localName).sort(byName)
export const WORLD_MEASURES = prepared.measures.map((measure) => ({
  ...measure,
  question: t(measure.question),
  what: t(measure.what),
  careful: measure.careful && t(measure.careful),
  shown: t(measure.shown),
  source: t(measure.source),
  sign: measure.shown.match(/US\$|%/)?.[0] ?? '',
}))
export const INDIA = 'IND'
export const RECENT_FROM = 2000
const FIRST_SHOWN = 'SP.DYN.LE00.IN'
const NAMES = Object.fromEntries([...COUNTRIES, ...AVERAGES].map(({ id, name }) => [id, name]))
const IS_AVERAGE = new Set(AVERAGES.map(({ id }) => id))

const INDIA_COLOUR = '#155f45'
const AVERAGE_COLOURS = { WLD: '#18201c', XN: '#7d8780' }
// Chosen so that colour-blind readers can tell any two apart.
const COLOURS = ['#2456d3', '#f24e71', '#539fb1', '#a54391', '#548c03', '#560499', '#a76ef8']
export const MOST_COUNTRIES = COLOURS.length

export const nameOf = (id) => NAMES[id]
// The publisher's English, for files that are the same in every language.
export const englishMeasure = (id) => prepared.measures.find((measure) => measure.id === id)
export const englishName = (id) => [...prepared.countries, ...prepared.averages].find((row) => row.id === id).name
export const isAverage = (id) => IS_AVERAGE.has(id)
export const seriesOf = (id) => FILES[`./data/world/${id}.json`]().then((file) => file.default)
// The publishers' text has stray control characters where a dash belongs.
export const plainText = (text) => text.replace(/[\u0096\u0097]/g, '–')
export const measureFor = (id) => (
  WORLD_MEASURES.find((measure) => measure.id === id) ?? WORLD_MEASURES.find((measure) => measure.id === FIRST_SHOWN)
)

export const formatFigure = (measure, value) => (
  measure.shown.replace('{}', formatNumber(value / measure.divide, measure.decimals))
)

// The figure with its sign and without its unit, for the scale of a chart.
export function plainNumber({ divide, sign }, value) {
  const number = formatNumber(value / divide, value % divide ? 1 : 0)
  return sign === '%' ? `${number}%` : sign ? `${sign} ${number}` : number
}

// The address holds the added countries, such as `?with=CHN,USA`.
export function chosenFrom(text) {
  if (text === null) return ['WLD', ...COUNTRY_SETS[0].countries]
  const known = [...new Set(text.split(','))].filter((id) => id in NAMES && id !== INDIA)
  const countries = known.filter((id) => !isAverage(id)).slice(0, MOST_COUNTRIES)
  return known.filter((id) => isAverage(id) || countries.includes(id))
}

// A country keeps its colour while others are added and removed.
export function coloursFor(ids, before = {}) {
  const colours = { [INDIA]: INDIA_COLOUR, ...AVERAGE_COLOURS }
  const countries = ids.filter((id) => id !== INDIA && !isAverage(id))
  for (const id of countries) if (before[id]) colours[id] = before[id]
  const free = COLOURS.filter((colour) => !countries.some((id) => colours[id] === colour))
  for (const id of countries) colours[id] ??= free.shift()
  return colours
}

// What the chart draws: every year in the range, and the figures of each country in it.
export function chartData(measure, series, ids, from) {
  const lines = ids.map((id) => ({
    id, figures: new Map((series[id] ?? []).filter(([year, value]) => year >= from && value !== null)),
  }))
  const held = lines.flatMap(({ figures }) => [...figures.keys()])
  if (!held.length) return { lines, years: [], playable: [] }
  const [first, last] = [Math.min(...held), Math.max(...held)]
  const years = Array.from({ length: last - first + 1 }, (_, index) => first + index)
  const published = new Set(held)
  return {
    lines, years, playable: years.filter((year) => published.has(year) && !isForecast(measure, year)),
  }
}

export const isForecast = (measure, year) => measure.forecastFrom !== null && year >= measure.forecastFrom

// The figure of one year, or each country's newest result when no year is chosen.
export function figuresIn(measure, { lines }, year) {
  return lines.map(({ id, figures }) => {
    const at = year ?? Math.max(...[...figures.keys()].filter((held) => !isForecast(measure, held)))
    return { id, year: at, value: figures.get(at) ?? null }
  }).sort((a, b) => (b.value ?? -Infinity) - (a.value ?? -Infinity) || nameOf(a.id).localeCompare(nameOf(b.id)))
}
