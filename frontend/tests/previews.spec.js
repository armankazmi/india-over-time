import { expect, test } from '@playwright/test'
import { IMAGE, PAGES, titleOf } from '../scripts/pageHeads.js'
import { SITE } from '../src/links.js'

const meta = (page, property) => page.locator(`meta[property="${property}"]`).getAttribute('content')

test.skip(({ viewport }) => viewport.width < 768, 'The HTML is the same at every width')

test.describe('without JavaScript, as link previews read a page', () => {
  test.use({ javaScriptEnabled: false })

  test('each page has its own title, description and preview', async ({ page }) => {
    for (const shown of PAGES) {
      const { path, heading, description } = shown
      await page.goto(path)
      await expect(page, path).toHaveTitle(titleOf(shown))
      expect(await page.locator('meta[name="description"]').getAttribute('content'), path).toBe(description)
      expect(await meta(page, 'og:title'), path).toBe(heading)
      expect(await meta(page, 'og:url'), path).toBe(`${SITE}${path}`)
      expect(await meta(page, 'og:image'), path).toBe(`${SITE}${IMAGE.path}`)
    }
  })
})

test('the app keeps the title that the HTML gives', async ({ page }) => {
  await page.route('**/_vercel/**', (route) => route.fulfill({ contentType: 'text/javascript', body: '' }))
  await page.route(/fonts\.(googleapis|gstatic)\.com/, (route) => route.abort())
  const measures = PAGES.filter(({ path }) => path.startsWith('/measure/'))
  const others = PAGES.filter(({ path }) => !path.startsWith('/measure/'))
  for (const shown of [...others, measures[0]]) {
    await page.goto(shown.path)
    await page.locator('main:not([aria-busy])').waitFor()
    await expect(page, shown.path).toHaveTitle(titleOf(shown))
  }
})

test('search engines find the sitemap and every page in it', async ({ request }) => {
  expect(await (await request.get('/robots.txt')).text()).toContain(`Sitemap: ${SITE}/sitemap.xml`)
  const sitemap = await (await request.get('/sitemap.xml')).text()
  for (const { path } of PAGES) expect(sitemap).toContain(`<loc>${SITE}${path}</loc>`)
})

test('the preview picture is served at its stated size', async ({ request }) => {
  const picture = await request.get(IMAGE.path)
  expect(picture.headers()['content-type']).toBe('image/png')
  const png = await picture.body()
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([IMAGE.width, IMAGE.height])
})
