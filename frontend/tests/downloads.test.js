import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { growthCsv, measureCsv, stateCsv, stateMeasureCsv, studyCsv, wholeStudyCsv, worldCsv } from '../src/downloads.js'

const load = (name) => JSON.parse(readFileSync(new URL(`../src/data/${name}`, import.meta.url), 'utf8'))
const { measures } = load('overview.json')
const states = load('states.json')
const study = load('study.json')
const PAGE = 'https://www.indiaovertime.com/measure/'

// Enough of a CSV reader for these files: quoted cells may hold commas and doubled quotes.
const parse = (csv) => csv.trimEnd().split('\r\n').map((line) => (
  [...line.matchAll(/(?:^|,)("(?:[^"]|"")*"|[^,]*)/g)].map(([, cell]) => cell.replace(/^"|"$/g, '').replaceAll('""', '"'))
))
const records = (csv) => {
  const [header, ...rows] = parse(csv)
  return rows.map((row) => Object.fromEntries(header.map((name, at) => [name, row[at]])))
}
const shown = (value) => (value === null || value === undefined ? '' : String(value))

test('the CSV holds every published period of every measure, with its source', () => {
  for (const measure of measures) {
    const [header, ...rows] = parse(measureCsv(measure, `${PAGE}${measure.id}`))
    const points = measure.runs.flatMap((run, series) => run.map((point) => [...point, series + 1]))
    assert.equal(rows.length, points.length, measure.id)
    for (const [index, [, period, value, series]] of points.entries()) {
      const row = Object.fromEntries(header.map((name, at) => [name, rows[index][at]]))
      assert.equal(row.period, period, measure.id)
      assert.equal(row.value, value === null ? '' : String(value), `${measure.id} ${period}`)
      assert.equal(row.series, String(series), `${measure.id} ${period}`)
      assert.equal(row.source, measure.source)
      assert.equal(row.source_url, measure.sourceUrl)
      assert.equal(row.checked_on, measure.accessed)
      assert.equal(row.page, `${PAGE}${measure.id}`)
    }
  }
})

test('a missing figure stays empty and says so, and a new series gives the reason for the split', () => {
  const inflation = parse(measureCsv(measures.find((measure) => measure.id === 'inflation'), PAGE))
  const lockdown = inflation.find((row) => row[1] === 'April 2020')
  assert.equal(lockdown[2], '')
  assert.match(lockdown[5], /No figure/)
  const newBasket = inflation.find((row) => row[1] === 'January 2026')
  assert.equal(newBasket[4], '2')
  assert.match(newBasket[5], /new basket/)
  assert.equal(newBasket[3], '% change from a year earlier')
})

test('a state CSV has India and every state, and a state without a figure keeps an empty row', () => {
  for (const measure of states.measures) {
    const rows = records(stateMeasureCsv(measure, states.states, PAGE))
    const india = measure.india === null ? [] : [rows.shift()]
    if (india.length) assert.deepEqual([india[0].place, india[0].value], ['India', String(measure.india)])
    assert.equal(rows.length, states.states.length, measure.id)
    for (const [index, { id, name }] of states.states.entries()) {
      const held = measure.states[id]
      assert.equal(rows[index].place, name)
      assert.equal(rows[index].value, shown(held?.value), `${measure.id} ${id}`)
      if (!held) assert.equal(rows[index].note, measure.gap)
    }
  }
})

test('the CSV of one state gives each question with India beside it', () => {
  const kerala = states.states.find(({ id }) => id === 'kerala')
  const rows = records(stateCsv(kerala, states.measures, PAGE))
  for (const measure of states.measures) {
    const own = rows.find((row) => row.question === measure.question && row.place === 'Kerala')
    assert.equal(own.value, shown(measure.states.kerala?.value), measure.id)
  }
})

test('a world CSV gives every year of each country, and marks forecasts and gaps', () => {
  const measure = { question: 'Q?', forecastFrom: 2026, source: 'IMF', sourceUrl: 'https://imf.org', accessed: '2026-12-25' }
  const series = { IND: [[2024, 6.5], [2025, null], [2026, 6.4]], CHN: [[2024, 5]] }
  const countries = [{ id: 'IND', name: 'India' }, { id: 'CHN', name: 'China' }, { id: 'BRA', name: 'Brazil' }]
  const rows = records(worldCsv({ measure, unit: '%', series, countries, page: PAGE }))
  assert.deepEqual(rows.map((row) => [row.country_code, row.year, row.value, row.note]), [
    ['IND', '2024', '6.5', ''],
    ['IND', '2025', '', 'No figure for this period on this site.'],
    ['IND', '2026', '6.4', 'Forecast'],
    ['CHN', '2024', '5', ''],
    ['BRA', '', '', 'No figure for this period on this site.'],
  ])
})

test('a chapter CSV holds every figure of the chapter', () => {
  for (const [id, chapter] of Object.entries(study.chapters)) {
    const values = records(studyCsv(id, chapter, PAGE)).map((row) => row.value)
    const expected = Object.values(chapter.figures).flatMap((figure) => (
      figure.rows?.flatMap((row) => row.points.map(([, value]) => value))
      ?? figure.bars?.map(([, value]) => value)
      ?? figure.table.flatMap(([, ...cells]) => cells)
    ))
    assert.deepEqual(values.sort(), expected.map(shown).sort(), id)
  }
})

test('the whole study CSV has one header and every chapter', () => {
  const csv = wholeStudyCsv(study, 'https://www.indiaovertime.com')
  assert.equal(csv.match(/^chapter,/gm).length, 1)
  const growth = records(growthCsv(study['economic-growth'], PAGE)).length
  const chapters = Object.entries(study.chapters).reduce((sum, [id, chapter]) => sum + records(studyCsv(id, chapter, PAGE)).length, 0)
  assert.equal(records(csv).length, growth + chapters)
})
