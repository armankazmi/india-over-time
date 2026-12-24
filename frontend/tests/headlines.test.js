import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { FINANCE_RECORDS, LEVEL_CARDS } from '../src/content/public.js'
import { buildHeadlines, withHeadline } from '../src/headlines.js'

const dashboard = JSON.parse(readFileSync(new URL('../src/data/dashboard.json', import.meta.url), 'utf8'))
const cards = [...LEVEL_CARDS, ...FINANCE_RECORDS]
const views = (card) => [card, ...Object.values(card.variants ?? {})]
const cardFrom = (data, id) => withHeadline(cards.find((card) => card.id === id), buildHeadlines(data))

test('every card shows a value, a date and a comparison', () => {
  const headlines = buildHeadlines(dashboard)
  for (const card of cards) {
    for (const view of views(withHeadline(card, headlines))) {
      for (const field of ['value', 'unit', 'asOf', 'anchor']) {
        assert.match(view[field] ?? '', /\S/, `${card.id} has no ${field}`)
        assert.doesNotMatch(view[field], /undefined|null|NaN/, `${card.id} ${field}`)
      }
    }
  }
})

test('no headline figure is typed into the page text', () => {
  const figure = /[₹$]\s?\d|\d\s?%/
  for (const card of cards) {
    for (const view of views(card)) {
      for (const field of ['value', 'asOf']) assert.equal(view[field], undefined, `${card.id} ${field} is typed in`)
      // The inflation target is set by policy, so a data refresh does not change it.
      const fields = Object.entries(view).filter(([field]) => !(card.id === 'headline_inflation' && field === 'anchor'))
      for (const [field, text] of fields) {
        assert.notEqual(field, 'anchor', `${card.id} anchor is typed in`)
        if (typeof text === 'string') assert.doesNotMatch(text, figure, `${card.id} ${field}`)
      }
    }
  }
})

test('cards follow the data after a refresh', () => {
  const data = structuredClone(dashboard)
  const latest = data.series.cpi_current.at(-1)
  data.series.cpi_current.push({ ...latest, year: latest.year + 1, month: 'January', index: 123.45, growth_yoy: 1.5 })
  data.series.rbi_forex_weekly.push({ date: '2099-01-02', total_usd_mn: 123456 })

  const inflation = cardFrom(data, 'headline_inflation')
  assert.equal(inflation.value, '1.50%')
  assert.equal(inflation.unit, 'in January, from a year earlier')
  assert.equal(inflation.asOf, `January ${latest.year + 1} provisional`)
  assert.match(inflation.designNote, /index 123\.45$/)

  const reserves = cardFrom(data, 'forex_reserves')
  assert.equal(reserves.value, 'US$123.5 billion')
  assert.equal(reserves.asOf, 'Week ending 2 January 2099')
})

test('budget estimates do not replace the latest accounts', () => {
  const data = structuredClone(dashboard)
  data.series.rbi_fiscal_ratios.push({ fy: 2099, item: 'gross_fiscal_deficit', value: 1, estimate_status: 'budget estimate' })
  assert.equal(cardFrom(data, 'fiscal_deficit').value, cardFrom(dashboard, 'fiscal_deficit').value)
})

test('a peak is not mentioned when the latest value is the highest', () => {
  assert.match(cardFrom(dashboard, 'gross_npa').anchor, /peaked/)
  const data = structuredClone(dashboard)
  data.series.rbi_asset_quality.push({ fy: 2099, bank_group: 'Scheduled Commercial Banks', metric: 'gross_npa_ratio', value: 99 })
  assert.doesNotMatch(cardFrom(data, 'gross_npa').anchor, /peaked/)
})
