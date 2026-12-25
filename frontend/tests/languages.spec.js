import { readFileSync, readdirSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const LOCALES = new URL('../src/locales/', import.meta.url)
const LANGUAGES = readdirSync(LOCALES).map((name) => name.replace('.json', ''))
const wordsOf = (code) => JSON.parse(readFileSync(new URL(`${code}.json`, LOCALES), 'utf8'))
const RIGHT_TO_LEFT = ['ks', 'sd', 'ur']
const PATHS = [
  '/', '/?topic=health', '/measure/inflation', '/measure/infant-deaths', '/states', '/states?state=bihar',
  '/world?measure=LUR', '/study', '/study/economic-growth', '/study/prices', '/study/unanswered', '/method',
]
const PATHS_WITH_FIGURES = ['/', '/?topic=health', '/states?state=bihar', '/world', '/study/prices']

async function openPage(page, path) {
  await page.goto(path)
  await expect(page.locator('main:not([aria-busy]) h1')).toBeVisible()
  if (path.startsWith('/world')) await expect(page.locator('.world-list')).toBeVisible()
  return page.locator('main').innerText()
}
const numbersIn = (text) => (text.match(/\d[\d,.]*\d|\d/g) ?? []).sort()

test('the chosen language stays between pages and visits', async ({ page }) => {
  const words = wordsOf('hi')
  await page.goto('/')
  await page.getByLabel('Language').selectOption('hi')
  await expect(page.locator('h1')).toHaveText(words['How is India doing?'])
  await expect(page).toHaveURL('/')
  const menu = page.locator('button[aria-controls="page-nav"]')
  if (await menu.isVisible()) await menu.click()
  await page.getByRole('navigation', { name: words.Pages }).getByRole('link', { name: words.Method }).click()
  await expect(page.locator('h1')).toHaveText(words['How this site works'])
  await page.reload()
  await expect(page.locator('h1')).toHaveText(words['How this site works'])
  await expect(page.locator('html')).toHaveAttribute('lang', 'hi')
  await page.getByRole('combobox', { name: 'Language' }).selectOption('en')
  await expect(page.locator('h1')).toHaveText('How this site works')
})

test('a link can open a page in a language', async ({ page }) => {
  await page.goto('/states?state=bihar&lang=hi')
  await expect(page.locator('html')).toHaveAttribute('lang', 'hi')
  await expect(page).toHaveURL('/states?state=bihar')
  await page.goto('/?lang=xx')
  await expect(page.locator('html')).toHaveAttribute('lang', 'hi')
})

test('the language selector fits beside the menu at every width', async ({ page }) => {
  for (const code of ['en', ...LANGUAGES]) {
    await openPage(page, `/?lang=${code}`)
    for (const width of [320, 360, 640, 820, 1000, 1280]) {
      await page.setViewportSize({ width, height: 800 })
      const { x, y, width: size } = await page.locator('.language-select').boundingBox()
      expect(x + size, `${code} at ${width}`).toBeLessThanOrEqual(width)
      expect(y, `${code} at ${width}`).toBeLessThan(40)
    }
  }
})

test('a page that is only in English says so in the chosen language', async ({ page }) => {
  await page.goto('/today?lang=hi')
  await expect(page.locator('.only-english')).toHaveText(wordsOf('hi')['This page is only in English.'])
})

for (const code of LANGUAGES) {
  test(`${code}: the pages have no English text left and fit a phone`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    const sentences = Object.keys(wordsOf(code)).filter((text) => text.includes(' ') && !/[{<]/.test(text))
    await page.setViewportSize({ width: 360, height: 800 })
    await page.goto(`/?lang=${code}`)
    await expect(page.locator('html')).toHaveAttribute('dir', RIGHT_TO_LEFT.includes(code) ? 'rtl' : 'ltr')
    for (const path of PATHS) {
      const text = await openPage(page, path)
      expect(sentences.filter((sentence) => text.includes(sentence)), path).toEqual([])
      expect(text, path).not.toMatch(/undefined|NaN|\{/)
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), path).toBeLessThanOrEqual(0)
    }
    expect(errors).toEqual([])
  })

  test(`${code}: the figures are the same as in English`, async ({ page }) => {
    const english = []
    for (const path of PATHS_WITH_FIGURES) english.push(numbersIn(await openPage(page, path)))
    await page.goto(`/?lang=${code}`)
    for (const [index, path] of PATHS_WITH_FIGURES.entries()) {
      expect(numbersIn(await openPage(page, path)), path).toEqual(english[index])
    }
  })
}
