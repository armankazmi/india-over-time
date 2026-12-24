import { expect, test } from '@playwright/test'

const PAGES = [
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
  const menu = page.locator('button[aria-controls="page-nav"]')
  if (await menu.isVisible()) await menu.click()
  return page.getByRole('navigation', { name: 'Pages' })
}

for (const { name, charts, map } of PAGES) {
  test(`${name} opens without errors`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    // Vercel serves its analytics script only on a deployed site.
    await page.route('**/_vercel/**', (route) => route.fulfill({ contentType: 'text/javascript', body: '' }))
    // Fonts come from another host. Tests should not depend on it.
    await page.route(/fonts\.(googleapis|gstatic)\.com/, (route) => route.abort())

    await page.goto('/')
    await (await navigation(page)).getByRole('button', { name, exact: true }).click()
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
  await expect((await navigation(page)).getByRole('button')).toHaveText(PAGES.map(({ name }) => name))
})
