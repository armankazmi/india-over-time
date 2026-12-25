import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const PAGES = [
  { name: 'Dashboard' },
  { name: 'States', map: true },
  { name: 'World', charts: true },
  { name: 'Study' },
  { name: 'Method' },
]

const { measures } = JSON.parse(readFileSync(new URL('../src/data/overview.json', import.meta.url), 'utf8'))
const MEASURES = Object.groupBy(measures, (measure) => measure.group)
for (const group in MEASURES) MEASURES[group] = MEASURES[group].map((measure) => measure.id)

// Pages that left the menu keep their old addresses.
const OTHER_PAGES = [
  { path: '/today', from: '/' },
  { path: '/since-2005', from: '/', charts: true },
  { path: '/long-record', from: '/', charts: true },
  { path: '/findings', from: '/study' },
  { path: '/before-after-2014', from: '/study', charts: true },
]

// True when at least one pixel of the canvas has been painted.
const isPainted = (canvas) => {
  const { data } = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height)
  return data.some((value, index) => index % 4 === 3 && value > 0)
}

const navigation = async (page) => {
  await page.locator('main:not([aria-busy])').waitFor()
  const menu = page.locator('button[aria-controls="page-nav"]')
  if (await menu.isVisible()) await menu.click()
  return page.getByRole('navigation', { name: 'Pages' })
}

test.beforeEach(async ({ page }) => {
  // Vercel serves its analytics script only on a deployed site.
  await page.route('**/_vercel/**', (route) => route.fulfill({ contentType: 'text/javascript', body: '' }))
  // Fonts come from another host. Tests should not depend on it.
  await page.route(/fonts\.(googleapis|gstatic)\.com/, (route) => route.abort())
})

for (const { name, charts, map } of PAGES) {
  test(`${name} opens without errors`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))

    await page.goto('/')
    await (await navigation(page)).getByRole('link', { name, exact: true }).click()
    await expect(page.locator('#page-nav [aria-current="page"]')).toHaveText(name)
    await expect(page.locator('h1')).toHaveText(/\S/)
    await expect(page.locator('main')).toHaveText(/\S/)
    if (charts) {
      const canvas = page.locator('.chart-host canvas').first()
      await expect.poll(() => canvas.evaluate(isPainted)).toBe(true)
    }
    if (map) expect(await page.locator('.india-map path').count()).toBeGreaterThan(30)
    expect(errors).toEqual([])
  })
}

test('the navigation lists every tested page', async ({ page }) => {
  await page.goto('/')
  await expect((await navigation(page)).getByRole('link')).toHaveText(PAGES.map(({ name }) => name))
})

for (const { path, from, charts } of OTHER_PAGES) {
  test(`${path} still opens and is linked from ${from}`, async ({ page }) => {
    await page.goto(from)
    await page.locator(`main a[href="${path}"]`).click()
    await expect(page).toHaveURL(path)
    await expect(page.locator('h1')).toHaveText(/\S/)
    if (charts) {
      await expect.poll(() => page.locator('.chart-host canvas').first().evaluate(isPainted)).toBe(true)
    }
  })
}

test('every study chapter opens from the cover', async ({ page }) => {
  await page.goto('/study')
  await page.locator('.chapters a').first().waitFor()
  const chapters = await page.locator('.chapters h3 a').evaluateAll((links) => links.map((link) => link.getAttribute('href')))
  expect(chapters.length).toBeGreaterThan(7)
  for (const address of chapters) {
    await page.goto(address)
    await expect(page.locator('main .draft-note')).toBeVisible()
    const text = await page.locator('main').innerText()
    expect(text, address).not.toMatch(/undefined|NaN|null|\{/)
  }
})

test('a measure opens as a page that explains it', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /^Infant deaths/ }).click()
  await expect(page).toHaveURL(/\/measure\/infant-deaths$/)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Infant deaths')
  await expect(page.getByRole('heading', { name: 'How is it calculated?' })).toBeVisible()
  await expect.poll(() => page.locator('.chart-host canvas').first().evaluate(isPainted)).toBe(true)
  await page.getByText(/published figures/).click()
  await expect(page.getByRole('row')).not.toHaveCount(1)
  await page.getByRole('link', { name: 'Life expectancy' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Life expectancy')
  await page.getByRole('link', { name: 'Compare more countries' }).click()
  await expect(page.locator('main')).toContainText('Life expectancy')
})

for (const [group, ids] of Object.entries(MEASURES)) {
  test(`every ${group} measure page is complete`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    for (const id of ids) {
      await page.goto(`/measure/${id}`)
      await expect(page.locator('.reading-lead strong').first()).toHaveText(/\d/)
      const text = await page.locator('main').innerText()
      expect(text, id).not.toMatch(/undefined|NaN|null|\{/)
    }
    expect(errors).toEqual([])
  })
}

test('the dashboard links to every measure', async ({ page }) => {
  await page.goto('/')
  await page.locator('a.tile').first().waitFor()
  const addresses = await page.locator('a.tile').evaluateAll((links) => links.map((link) => link.getAttribute('href')))
  expect(addresses.sort()).toEqual(Object.values(MEASURES).flat().map((id) => `/measure/${id}`).sort())
})

test('the growth chapter compares the years the reader chooses', async ({ page }) => {
  await page.goto('/study/economic-growth')
  const result = page.locator('.way-result')
  await expect(result).toContainText('slower after 2014')
  await page.getByRole('button', { name: 'Leave out the COVID years' }).click()
  await expect(result).toContainText('faster after 2014')
  await expect.poll(() => page.locator('.chart-host canvas').first().evaluate(isPainted)).toBe(true)
})

test('a topic shows only its own measures', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Health', exact: true }).click()
  await expect(page.locator('main h2')).toHaveText(['Health'])
})
