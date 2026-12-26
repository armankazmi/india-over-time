// Writes a copy of the built index.html for each page, with its own title, description
// and link preview, plus robots.txt and sitemap.xml. Link previews on WhatsApp, X and
// LinkedIn read only this HTML, because they do not run the site's JavaScript.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { METHOD } from '../src/content/method.js'
import { INDIA_TODAY, LONG_RECORD, SINCE_2005, TWO_DECADES_INTRO } from '../src/content/public.js'
import { CHAPTERS, STUDY, UNANSWERED } from '../src/content/study.js'
import { SITE } from '../src/links.js'

const NAME = 'India Over Time'
const TEMPLATE_TITLE = `<title>${NAME}</title>`
export const IMAGE = {
  path: '/preview.png',
  width: 1200,
  height: 630,
  alt: 'India Over Time: how India has changed, in official figures and plain words',
}

const overview = JSON.parse(readFileSync(new URL('../src/data/overview.json', import.meta.url), 'utf8'))

// Labels match the menu in src/routes.js, so the title matches the one the app sets.
const MAIN_PAGES = [
  {
    path: '/',
    label: NAME,
    heading: NAME,
    description: 'How India’s economy, public services and daily life have changed, in official statistics and plain words. Every figure has its source and date.',
  },
  {
    path: '/states',
    label: 'States',
    heading: 'How is your state doing?',
    description: 'Each state’s figures next to India’s, opened from a map or a list. Every figure has its source and date.',
  },
  {
    path: '/world',
    label: 'World',
    heading: 'How does India compare?',
    description: 'India beside other countries, on charts that play through the years.',
  },
  { path: '/study', label: 'Study', heading: STUDY.title, description: STUDY.lead },
  { path: '/method', label: 'Method', heading: METHOD.title, description: METHOD.lead },
  {
    path: '/today',
    label: 'India today',
    heading: INDIA_TODAY.title,
    description: 'The latest published figure for each national measure, with the period it refers to and its source.',
  },
  {
    path: '/since-2005',
    label: 'Since 2005',
    heading: SINCE_2005.title,
    description: 'Official series from 2005 to the latest year, one measure at a time, each with its source.',
  },
  {
    path: '/long-record',
    label: 'The long record',
    heading: LONG_RECORD.title,
    description: 'Official series that began before 2005, such as bank deposits from 1966 and foreign exchange reserves from 1968.',
  },
  {
    path: '/findings',
    label: 'Findings',
    heading: 'How has India performed across major domains?',
    description: 'What the official figures show for each question in the study of India before and after 2014.',
  },
  {
    path: '/before-after-2014',
    label: 'Before & after 2014',
    heading: TWO_DECADES_INTRO.title,
    description: 'National figures for two fixed ten-year periods, FY2005–FY2014 and FY2015–FY2024, side by side.',
  },
]

// The English answer as src/i18n.jsx writes it, without the bold marks.
export function answerText({ text, values }) {
  const filled = { ...values, about: values.about ? 'about ' : '', About: values.About ? 'About ' : '' }
  const said = values.share ? text.replace(/\{About\}\*[^*]*\*/, `*${values.share}*`) : text
  return said.replace(/\{(\w+)\}/g, (all, name) => filled[name] ?? all).replaceAll('*', '')
}

function measureDescription(measure) {
  const latest = measure.latest ? ` Latest figure: ${measure.latest[1]}. Source: ${measure.source}.` : ''
  return `${answerText(measure.answer)}${latest}`
}

export const PAGES = [
  ...MAIN_PAGES,
  ...[...CHAPTERS, UNANSWERED].map((chapter) => ({
    path: `/study/${chapter.id}`,
    label: chapter.topic,
    heading: chapter.title,
    description: chapter.short,
  })),
  ...overview.measures.map((measure) => ({
    path: `/measure/${measure.id}`,
    label: measure.title,
    heading: measure.question,
    description: measureDescription(measure),
  })),
]

const escaped = (text) => text
  .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;')

export const titleOf = (page) => (page.path === '/' ? NAME : `${page.label} · ${NAME}`)

function head(page) {
  const meta = (key, name, content) => `<meta ${key}="${name}" content="${escaped(String(content))}" />`
  return [
    `<title>${escaped(titleOf(page))}</title>`,
    meta('name', 'description', page.description),
    meta('property', 'og:type', 'website'),
    meta('property', 'og:site_name', NAME),
    meta('property', 'og:locale', 'en_IN'),
    meta('property', 'og:title', page.heading),
    meta('property', 'og:description', page.description),
    meta('property', 'og:url', `${SITE}${page.path}`),
    meta('property', 'og:image', `${SITE}${IMAGE.path}`),
    meta('property', 'og:image:width', IMAGE.width),
    meta('property', 'og:image:height', IMAGE.height),
    meta('property', 'og:image:alt', IMAGE.alt),
    meta('name', 'twitter:card', 'summary_large_image'),
  ].join('\n    ')
}

const sitemap = (pages) => [
  '<?xml version="1.0" encoding="UTF-8"?>',
  '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
  ...pages.map((page) => `  <url><loc>${escaped(`${SITE}${page.path}`)}</loc></url>`),
  '</urlset>',
  '',
].join('\n')

const robots = `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`

export default function pageHeads() {
  return {
    name: 'page-heads',
    // Vercel serves /states from states/index.html, but `vite preview` looks only for states.html.
    configurePreviewServer(server) {
      const paths = new Set(PAGES.map((page) => page.path))
      server.middlewares.use((request, response, next) => {
        const [path, query] = request.url.split('?')
        if (path !== '/' && paths.has(path)) request.url = `${path}/index.html${query ? `?${query}` : ''}`
        next()
      })
    },
    writeBundle({ dir }) {
      const template = readFileSync(join(dir, 'index.html'), 'utf8')
      if (!template.includes(TEMPLATE_TITLE)) throw new Error(`index.html must contain ${TEMPLATE_TITLE}`)
      for (const page of PAGES) {
        const folder = join(dir, page.path)
        mkdirSync(folder, { recursive: true })
        writeFileSync(join(folder, 'index.html'), template.replace(TEMPLATE_TITLE, head(page)))
      }
      writeFileSync(join(dir, 'sitemap.xml'), sitemap(PAGES))
      writeFileSync(join(dir, 'robots.txt'), robots)
    },
  }
}
