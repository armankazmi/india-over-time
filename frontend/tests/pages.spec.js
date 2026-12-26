import { readFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'
import { STATES as MAP_STATES } from '../src/indiaStates.js'
import { REPOSITORY } from '../src/links.js'

const PAGES = [
  { name: 'Dashboard' },
  { name: 'States', map: true },
  { name: 'World', charts: true },
  { name: 'Study' },
  { name: 'Method' },
]

const { groups, measures } = JSON.parse(readFileSync(new URL('../src/data/overview.json', import.meta.url), 'utf8'))
const { states: STATES, measures: STATE_MEASURES } = JSON.parse(readFileSync(new URL('../src/data/states.json', import.meta.url), 'utf8'))
const WORLD = JSON.parse(readFileSync(new URL('../src/data/world.json', import.meta.url), 'utf8'))
const MEASURES = Object.groupBy(measures, (measure) => measure.group)
for (const group in MEASURES) MEASURES[group] = MEASURES[group].map((measure) => measure.id)

const answerText = ({ text, values }) => {
  const filled = { ...values, about: values.about ? 'about ' : '', About: values.About ? 'About ' : '' }
  return text.replace(/\{About\}\*[^*]*\*/, (all) => values.share ?? all)
    .replace(/\{(\w+)\}/g, (_, name) => filled[name]).replaceAll('*', '')
}

const MAP_ORDER = MAP_STATES.map((state) => state.name)
const MAP_IDS = MAP_STATES.map((state) => state.id)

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

test('the footer links to the code on GitHub', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('link', { name: 'India Over Time on GitHub' })).toHaveAttribute('href', REPOSITORY)
})

test('every study chapter opens from the cover', async ({ page }) => {
  await page.goto('/study')
  await page.locator('.chapters a').first().waitFor()
  await expect(page.locator('.byline')).toHaveText('By Arman Kazmi')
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
  await page.getByRole('link', { name: 'Health', exact: true }).click()
  await page.getByRole('button', { name: /How many babies die/ }).click()
  await page.getByRole('link', { name: /^Read the full explanation.*Infant deaths$/ }).click()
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

test('the dashboard answers a question for every measure', async ({ page }) => {
  await page.goto('/')
  const topics = page.getByRole('navigation', { name: 'Topics' }).getByRole('link')
  await expect(topics).toHaveText(groups.map((group) => group.label))
  for (const [index, group] of groups.entries()) {
    await topics.nth(index).click()
    await expect(topics.nth(index)).toHaveAttribute('aria-current', 'true')
    const showAll = page.getByRole('button', { name: /^Show all/ })
    if (await showAll.isVisible()) await showAll.click()
    const expected = measures.filter((measure) => measure.group === group.id)
    await expect(page.locator('.question h2')).toHaveText(expected.map((measure) => measure.question))
    for (const [row, measure] of expected.entries()) {
      const question = page.locator('.question').nth(row)
      await expect(question.locator('> p')).toHaveText(answerText(measure.answer))
      await question.getByRole('button').click()
      await expect(question.getByRole('link')).toHaveAttribute('href', `/measure/${measure.id}`)
    }
    expect(await page.locator('main').innerText()).not.toMatch(/undefined|NaN|null|\{/)
  }
})

test('a state opens from the list and from the map', async ({ page }) => {
  await page.goto('/states')
  await page.getByLabel('Your state').selectOption('Kerala')
  await expect(page).toHaveURL('/states?state=kerala')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('How is Kerala doing?')
  await page.getByLabel('Change state').selectOption('Bihar')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('How is Bihar doing?')
  await page.goBack()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('How is Kerala doing?')

  await page.getByRole('link', { name: /Map of all states/ }).click()
  await page.locator('.india-map .state').nth(MAP_ORDER.indexOf('Rajasthan')).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('How is Rajasthan doing?')
})

test('every state on the map has a page with all its figures', async ({ page }) => {
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  expect([...MAP_IDS].sort()).toEqual(STATES.map((state) => state.id).sort())
  for (const { id, name } of STATES) {
    await page.goto(`/states?state=${id}`)
    await expect(page.locator('h1')).toHaveText(`How is ${name} doing?`)
    const answered = STATE_MEASURES.filter((measure) => id in measure.states)
    await expect(page.locator('.state-answer')).toHaveCount(answered.length)
    const text = await page.locator('main').innerText()
    expect(text, id).not.toMatch(/undefined|NaN|null|\{/)
    for (const { question } of STATE_MEASURES.filter((measure) => !(id in measure.states))) {
      expect(text, id).toContain(question)
    }
  }
  expect(errors).toEqual([])
})

test('every answer for a state can be opened', async ({ page }) => {
  await page.goto('/states?state=kerala')
  await expect(page.locator('.state-answer')).toHaveCount(STATE_MEASURES.length)
  const closed = page.locator('.state-topics details:not([open]) summary')
  while (await closed.count()) await closed.first().press('Enter')
  for (const [index, measure] of STATE_MEASURES.entries()) {
    const row = page.locator('.state-topics li').nth(index)
    await row.getByRole('button').click()
    await expect(row.getByRole('button')).toContainText(measure.question)
    await expect(row.locator('.state-detail p').first()).toHaveText(answerText({ text: measure.answer, values: measure.states.kerala.answer }))
  }
})

test('the map can show any measure that states can be compared on', async ({ page }) => {
  await page.goto('/states')
  const options = page.getByLabel('Colour the map by').locator('option')
  await expect(options).toHaveText(STATE_MEASURES.filter((measure) => !measure.isTotal).map((measure) => measure.question))
  await page.getByLabel('Colour the map by').selectOption('life-expectancy')
  await expect(page).toHaveURL('/states?show=life-expectancy')
  await expect(page.locator('.state-figures > p').first()).toContainText('about 70.6 years')
  await expect(page.locator('.state-figures li').first()).toHaveText(/Kerala\s*75\.6 years/)
  await expect(page.locator('.state-figures')).toContainText('No figure for Andaman & Nicobar Islands')
})

test('a reader can choose the countries to compare', async ({ page }) => {
  await page.goto('/world?measure=SP.DYN.TFRT.IN')
  const listed = page.locator('.world-list li')
  await expect(listed).toHaveCount(6)
  const search = page.getByLabel('Add a country')
  await search.pressSequentially('Jap')
  await search.press('Enter')
  await expect(page).toHaveURL(/with=.*JPN/)
  await expect(listed).toHaveCount(7)
  await search.fill('cote')
  await page.getByRole('option', { name: 'Côte d’Ivoire' }).click()
  await expect(listed).toHaveCount(8)
  await expect(listed.filter({ hasText: 'Japan' })).toContainText('children')
  await page.getByRole('button', { name: 'Remove Japan' }).click()
  await expect(listed.filter({ hasText: 'Japan' })).toHaveCount(0)

  await page.getByRole('button', { name: 'South Asia' }).click()
  await expect(listed.filter({ hasText: 'Sri Lanka' })).toHaveCount(1)
  await search.fill('Japan')
  await expect(page.getByRole('option', { name: 'Japan' })).toHaveAttribute('aria-disabled', 'true')
  await search.press('Escape')
  await page.getByLabel(/^Question/).selectOption('How many adults have a bank account?')
  await expect(page).toHaveURL(/measure=FX\.OWN\.TOTL\.ZS&with=.*LKA/)
  await expect(listed.filter({ hasText: 'Sri Lanka' })).toContainText('%')

  const remove = page.getByRole('button', { name: /^Remove/ })
  while (await remove.count()) await remove.first().click()
  await expect(listed).toHaveCount(1)
  await page.reload()
  await expect(listed).toHaveCount(1)
})

test('the world chart plays through the years', async ({ page }) => {
  await page.goto('/world?measure=GGXWDG_NGDP&with=CHN')
  const year = page.locator('.world-player strong')
  await expect(year).toHaveText('Latest')
  await page.getByRole('button', { name: 'Bars' }).click()
  await page.getByRole('button', { name: 'Play' }).click()
  await expect(year).toHaveText('2002')
  await page.getByRole('button', { name: 'Pause' }).click()
  await expect(page.locator('.world-list h3')).toHaveText(await year.textContent())
  // Forecasts are drawn on the lines but cannot be chosen as a year.
  const { forecastFrom } = WORLD.measures.find((measure) => measure.id === 'GGXWDG_NGDP')
  await page.getByLabel('Year', { exact: true }).press('End')
  await page.getByLabel('Year', { exact: true }).press('ArrowLeft')
  expect(Number(await year.textContent())).toBeLessThan(forecastFrom)
})

for (const { id, label } of WORLD.groups) {
  test(`every world question on ${label.toLowerCase()} has a chart`, async ({ page }) => {
    const errors = []
    page.on('pageerror', (error) => errors.push(error.message))
    await page.goto('/world')
    for (const measure of WORLD.measures.filter((row) => row.group === id)) {
      await page.getByLabel(/^Question/).selectOption(measure.id)
      await expect(page.getByRole('heading', { level: 2, name: measure.question })).toBeAttached()
      await expect(page.locator('.world-board canvas')).toBeVisible()
      await expect(page.locator('.world-list li.is-india strong')).toHaveText(/\d/)
      expect(await page.locator('main').innerText(), measure.id).not.toMatch(/undefined|NaN|null|Infinity|\{/)
    }
    expect(errors).toEqual([])
  })
}

test('the study page opens its own section of the method page', async ({ page }) => {
  await page.goto('/study')
  await page.getByRole('link', { name: 'How we made the study' }).click()
  await expect(page.getByRole('heading', { name: 'How we made the study' })).toBeInViewport()
})

test('going back from a measure returns to its topic', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Next: Government and banks' }).click()
  await page.getByRole('button', { name: /How much GST/ }).click()
  await page.getByRole('link', { name: /Read the full explanation/ }).click()
  await expect(page).toHaveURL('/measure/gst')
  await page.goBack()
  await expect(page.getByRole('heading', { name: 'How much GST is collected?' })).toBeVisible()
})

test('the dashboard fits the width of the screen', async ({ page }) => {
  for (const { id } of groups) {
    await page.goto(`/?topic=${id}`)
    const main = page.locator('main.dashboard')
    await main.waitFor()
    expect(await main.evaluate((element) => element.scrollWidth - element.clientWidth), id).toBe(0)
  }
})

test('the growth chapter compares the years the reader chooses', async ({ page }) => {
  await page.goto('/study/economic-growth')
  const result = page.locator('.way-result')
  await expect(result).toContainText('slower after 2014')
  await page.getByRole('button', { name: 'Leave out the COVID years' }).click()
  await expect(result).toContainText('faster after 2014')
  await expect.poll(() => page.locator('.chart-host canvas').first().evaluate(isPainted)).toBe(true)
})
