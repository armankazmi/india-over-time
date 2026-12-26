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
  return page.locator('.measure-actions')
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
  const csv = readFileSync(await download.path(), 'utf8')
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
