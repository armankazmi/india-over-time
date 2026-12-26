import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { measureCsv } from '../src/downloads.js'

const { measures } = JSON.parse(readFileSync(new URL('../src/data/overview.json', import.meta.url), 'utf8'))
const PAGE = 'https://www.indiaovertime.com/measure/'

// Enough of a CSV reader for these files: quoted cells may hold commas and doubled quotes.
const parse = (csv) => csv.trimEnd().split('\r\n').map((line) => (
  [...line.matchAll(/(?:^|,)("(?:[^"]|"")*"|[^,]*)/g)].map(([, cell]) => cell.replace(/^"|"$/g, '').replaceAll('""', '"'))
))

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
