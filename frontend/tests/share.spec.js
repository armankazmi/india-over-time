import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const { measures } = JSON.parse(readFileSync(new URL('../src/data/overview.json', import.meta.url), 'utf8'))
const inflation = measures.find((measure) => measure.id === 'inflation')

test.beforeEach(async ({ page }) => {
  await page.route('**/_vercel/**', (route) => route.fulfill({ contentType: 'text/javascript', body: '' }))
  await page.route(/fonts\.(googleapis|gstatic)\.com/, (route) => route.abort())
})

const open = async (page) => {
  await page.goto('/measure/inflation')
  await page.locator('.chart-host canvas').first().waitFor()
  return page.locator('.share-row')
}

test('Share opens the share menu with the question, the answer and the link', async ({ page }) => {
  await page.addInitScript(() => {
    navigator.share = async (shared) => { window.shared = shared }
  })
  await (await open(page)).getByRole('button', { name: 'Share' }).click()
  const shared = await page.evaluate(() => window.shared)
  expect(shared.title).toBe('Inflation')
  expect(shared.text).toMatch(new RegExp(`^${inflation.question.replace('?', '\\?')} .*${inflation.answer.values.after}`))
  expect(shared.url).toMatch(/\/measure\/inflation$/)
})

test('without a share menu, Share copies the link', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.addInitScript(() => { delete Navigator.prototype.share })
  const actions = await open(page)
  await actions.getByRole('button', { name: 'Share' }).click()
  await expect(actions.getByRole('status')).toHaveText('Link copied')
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/\/measure\/inflation$/)
})

test('the figures download as a CSV with their source', async ({ page }) => {
  const actions = await open(page)
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    actions.getByRole('button', { name: 'Download figures (CSV)' }).click(),
  ])
  expect(download.suggestedFilename()).toBe('india-over-time-inflation.csv')
  const csv = readFileSync(await download.path(), 'utf8').replace(/^\uFEFF/, '')
  expect(csv.split('\r\n')[0]).toBe('measure,period,value,unit,series,note,source,source_url,checked_on,page')
  expect(csv).toContain(`Inflation,${inflation.latest[1]},${inflation.latest[2]},% change from a year earlier,2,`)
})

test('the chart downloads as a picture', async ({ page }) => {
  const actions = await open(page)
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    actions.getByRole('button', { name: 'Download chart' }).click(),
  ])
  expect(download.suggestedFilename()).toBe('india-over-time-inflation.png')
  const png = readFileSync(await download.path())
  expect(png.subarray(1, 4).toString()).toBe('PNG')
  expect(png.readUInt32BE(16)).toBeGreaterThan(1000)
})

const download = async (page, row, name) => {
  const [file] = await Promise.all([page.waitForEvent('download'), row.getByRole('button', { name }).click()])
  return { name: file.suggestedFilename(), body: readFileSync(await file.path()) }
}
const csvLines = (body) => body.toString('utf8').replace(/^\uFEFF/, '').split('\r\n')

test('the States map shares its question and downloads every state', async ({ page }) => {
  await page.goto('/states?show=women-in-work')
  const row = page.locator('.state-figures .share-row')
  const { name, body } = await download(page, row, 'Download figures (CSV)')
  expect(name).toBe('india-over-time-states-women-in-work.csv')
  const lines = csvLines(body)
  expect(lines[0]).toBe('question,place,value,unit,period,note,source,source_url,checked_on,page')
  expect(lines[1]).toMatch(/^How many women work or want to\?,India,/)
  expect(lines.some((line) => line.includes(',Kerala,'))).toBe(true)
})

test('a state page shares the state and downloads its figures', async ({ page }) => {
  await page.addInitScript(() => {
    navigator.share = async (shared) => { window.shared = shared }
  })
  await page.goto('/states?state=kerala')
  const row = page.locator('.state-title .share-row')
  await row.getByRole('button', { name: 'Share' }).click()
  const shared = await page.evaluate(() => window.shared)
  expect(shared.title).toBe('How is Kerala doing?')
  expect(shared.url).toMatch(/\/states\?state=kerala$/)
  const { name, body } = await download(page, row, 'Download figures (CSV)')
  expect(name).toBe('india-over-time-kerala.csv')
  expect(csvLines(body)[1]).toMatch(/,Kerala,/)
})

test('the World chart downloads as a picture and as figures for the countries shown', async ({ page }) => {
  await page.goto('/world?measure=SP.DYN.LE00.IN&with=CHN')
  await page.locator('.world-board .chart-host canvas').first().waitFor()
  const row = page.locator('.world-board .share-row')
  const picture = await download(page, row, 'Download chart')
  expect(picture.name).toBe('india-over-time-world-sp-dyn-le00-in.png')
  expect(picture.body.subarray(1, 4).toString()).toBe('PNG')
  const { body } = await download(page, row, 'Download figures (CSV)')
  const codes = new Set(csvLines(body).slice(1, -1).map((line) => line.match(/,([A-Z]{3}),\d*,/)[1]))
  expect([...codes].sort()).toEqual(['CHN', 'IND'])
})

for (const [path, file] of [['/study/prices', 'india-over-time-study-prices.csv'], ['/study/economic-growth', 'india-over-time-study-economic-growth.csv'], ['/study', 'india-over-time-study.csv']]) {
  test(`${path} downloads its figures`, async ({ page }) => {
    await page.goto(path)
    const row = page.locator('.share-row')
    await expect(row.getByRole('button', { name: 'Share' })).toBeVisible()
    const { name, body } = await download(page, row, /Download (all )?figures \(CSV\)/)
    expect(name).toBe(file)
    expect(csvLines(body)[0]).toBe('chapter,question,figure,name,column,value,unit,note,sources,page')
  })
}

test('the chapter of unanswered questions can be shared but has no figures to download', async ({ page }) => {
  await page.goto('/study/unanswered')
  const row = page.locator('.share-row')
  await expect(row.getByRole('button')).toHaveText(['Share'])
})
