import { expect, test } from '@playwright/test'

const PAGES = [
  { name: 'Dashboard' },
  { name: 'India today' },
  { name: 'Since 2005', charts: true },
  { name: 'Before & after 2014', charts: true },
  { name: 'India & the world', charts: true },
  { name: 'Across states', map: true },
  { name: 'The long record', charts: true },
  { name: 'Findings' },
  { name: 'Method & sources' },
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

test('a measure has its own address', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /^Life expectancy/ }).click()
  await expect(page).toHaveURL(/\/measure\/life-expectancy$/)
  const dialog = page.getByRole('dialog', { name: 'Life expectancy' })
  await expect.poll(() => dialog.locator('canvas').first().evaluate(isPainted)).toBe(true)
  await dialog.getByText(/published figures/).click()
  await expect(dialog.getByRole('row')).not.toHaveCount(1)
  await page.goBack()
  await expect(dialog).toBeHidden()
  await page.goto('/measure/electricity')
  await page.getByRole('link', { name: 'Compare with other countries' }).click()
  await expect(page.locator('main')).toContainText('Access to electricity')
})

test('infant deaths opens as a full page', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /^Infant deaths/ }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Infant deaths')
  await expect(page.getByRole('heading', { name: 'How is it calculated?' })).toBeVisible()
  await expect.poll(() => page.locator('.chart-host canvas').first().evaluate(isPainted)).toBe(true)
  await page.getByRole('link', { name: 'All measures' }).click()
  await expect(page).toHaveURL(/\/$/)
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
