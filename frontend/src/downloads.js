// Files that a reader can take from a page. The CSVs are built from the English prepared
// data, so they are the same in every language. A missing figure stays empty, never 0.

import { CHAPTERS } from './content/study.js'

const NO_FIGURE = 'No figure for this period on this site.'

const cell = (value) => {
  const text = String(value ?? '')
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text
}
const table = (columns, rows) => [columns, ...rows].map((row) => row.map(cell).join(',')).join('\r\n').concat('\r\n')

// Excel opens a CSV as UTF-8, with ₹ and other signs intact, only when it starts with a byte order mark.
export const csvFile = (text) => new Blob(['\uFEFF', text], { type: 'text/csv;charset=utf-8' })

export function saveFile(blob, name) {
  const address = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = address
  link.download = name
  link.click()
  URL.revokeObjectURL(address)
}

// The dashboard's '%' measures are changes from a year earlier, not shares.
const measureUnit = ({ unit }) => (unit === '%' ? '% change from a year earlier' : unit)

// One row per period, oldest first. Each run is its own series, because runs are not comparable.
export function measureCsv(measure, page) {
  const rows = measure.runs.flatMap((run, series) => run.map(([, period, value], index) => {
    const note = value === null ? NO_FIGURE : (series > 0 && index === 0 ? measure.breakNote : '')
    return [measure.title, period, value, measureUnit(measure), series + 1, note, measure.source, measure.sourceUrl, measure.accessed, page]
  }))
  return table(['measure', 'period', 'value', 'unit', 'series', 'note', 'source', 'source_url', 'checked_on', 'page'], rows)
}

const PLACE_COLUMNS = ['question', 'place', 'value', 'unit', 'period', 'note', 'source', 'source_url', 'checked_on', 'page']

function placeRow(measure, place, held, page) {
  const unit = measure.shown.replace('{}', '').trim()
  const [value, period, note] = held ? [held.value, held.period ?? measure.period, measure.note] : [null, '', measure.gap]
  return [measure.question, place, value, unit, period, note, measure.source, measure.sourceUrl, measure.accessed, page]
}
const indiaRow = (measure, page) => (measure.india === null ? [] : [placeRow(measure, 'India', { value: measure.india }, page)])

// One question in every state, after India. A state without a figure keeps its row, with the reason.
export function stateMeasureCsv(measure, states, page) {
  const rows = states.map(({ id, name }) => placeRow(measure, name, measure.states[id], page))
  return table(PLACE_COLUMNS, [...indiaRow(measure, page), ...rows])
}

// Every question for one state, each followed by India's figure.
export function stateCsv(state, measures, page) {
  return table(PLACE_COLUMNS, measures.flatMap((measure) => [
    placeRow(measure, state.name, measure.states[state.id], page), ...indiaRow(measure, page),
  ]))
}

// Every year of each country shown, as the publisher gives it. Forecasts are marked.
export function worldCsv({ measure, unit, series, countries, page }) {
  const rows = countries.flatMap(({ id, name }) => {
    const points = series[id] ?? [[null, null]]
    return points.map(([year, value]) => {
      const forecast = measure.forecastFrom !== null && year >= measure.forecastFrom
      const note = value === null ? NO_FIGURE : (forecast ? 'Forecast' : '')
      return [measure.question, name, id, year, value, unit, note, measure.source, measure.sourceUrl, measure.accessed, page]
    })
  })
  return table(['question', 'country', 'country_code', 'year', 'value', 'unit', 'note', 'source', 'source_url', 'checked_on', 'page'], rows)
}

const STUDY_COLUMNS = ['chapter', 'question', 'figure', 'name', 'column', 'value', 'unit', 'note', 'sources', 'page']
const sourcesOf = (sources) => sources.map(({ name, url, accessed }) => `${name} (${url}, checked on ${accessed})`).join('; ')

// Every figure in a study chapter, in the order of the page.
export function studyCsv(id, prepared, page) {
  const chapter = CHAPTERS.find((row) => row.id === id)
  const sources = sourcesOf(prepared.sources)
  const rows = chapter.parts.flatMap((part) => part.figures.flatMap(({ key, title, unit = '', note = '' }) => {
    const figure = prepared.figures[key]
    const row = (name, column, value, rowUnit, more) => (
      [chapter.topic, part.title, title ?? part.title, name, column, value, rowUnit, [note, more].filter(Boolean).join(' '), sources, page]
    )
    if (figure.rows) return figure.rows.flatMap((line) => line.points.map(([period, value]) => row(line.name, period, value, line.unit)))
    if (figure.bars) return figure.bars.map(([name, value]) => row(name, figure.period, value, unit))
    return figure.table.flatMap(([name, ...values]) => values.map((value, index) => (
      row(name, figure.head[index + 1], value, unit, `Rows: ${figure.head[0]}.`)
    )))
  }))
  return table(STUDY_COLUMNS, rows)
}

// The growth chapter has its own page and its own figures.
export function growthCsv(growth, page) {
  const topic = CHAPTERS.find((row) => row.id === 'economic-growth').topic
  const sources = sourcesOf([
    ...growth.sources,
    { name: 'Other countries: World Bank', url: 'https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG', accessed: growth.worldAccessed },
  ])
  const row = (question, figure, name, column, value, note = '') => [topic, question, figure, name, column, value, '%', note, sources, page]
  const [before, after, tenAfter] = ['2004-05 to 2013-14', `2014-15 to ${growth.last}`, '2014-15 to 2023-24']
  const labelOf = (fy) => growth.years.find((year) => year.fy === fy).label
  return table(STUDY_COLUMNS, [
    ...growth.ways.flatMap((way) => {
      const note = way.leftOut.length ? `Left out: ${way.leftOut.map(labelOf).join(', ')}.` : ''
      return [before, after].map((column, index) => (
        row('Which years should count?', 'Average growth a year', way.label, column, [way.before, way.after][index], note)
      ))
    }),
    ...growth.countries.flatMap(([name, first, second]) => [['2005–2014', first], ['2015–2024', second]].map(([column, value]) => (
      row('Did other countries slow down too?', 'Average growth a year', name, column, value, 'Calendar years, every year counted.')
    ))),
    ...growth.tenYears.flatMap((line) => [
      row('What about growth per person?', 'Average growth a year', line.measure, before, line.before),
      row('What about growth per person?', 'Average growth a year', line.measure, tenAfter, line.after),
      row('What about growth per person?', 'Average growth a year', line.measure, tenAfter, line.afterWithoutCovid, 'Without COVID years.'),
    ]),
    ...growth.years.map((year) => (
      row('How we worked it out', 'Growth in every year', 'Economic growth', year.label, year.value, year.label >= growth.newMethodFrom ? 'Newer method.' : '')
    )),
  ])
}

// Every chapter of the study in one file, each row with its chapter's page.
export function wholeStudyCsv(prepared, origin) {
  const files = CHAPTERS.map(({ id }) => (id === 'economic-growth'
    ? growthCsv(prepared[id], `${origin}/study/${id}`)
    : studyCsv(id, prepared.chapters[id], `${origin}/study/${id}`)))
  return files.map((csv, index) => (index ? csv.slice(csv.indexOf('\r\n') + 2) : csv)).join('')
}
