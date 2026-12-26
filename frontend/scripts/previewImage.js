// Draws public/preview.png, the picture shown when a link to the site is shared.
// It holds no figures, so a data refresh does not make it out of date.
//
//   node frontend/scripts/previewImage.js

import { mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'
import { IMAGE } from './pageHeads.js'

const OUTPUT = new URL('../public/preview.png', import.meta.url)
const QUESTIONS = [
  'Are prices rising?',
  'Can young people find work?',
  'How long do people live?',
  'Do schools have internet?',
  'How clean is the air?',
]

const card = `<!doctype html>
<html lang="en">
<head>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600&family=Fraunces:opsz,wght@9..144,600&family=Noto+Serif+Devanagari:wght@600&display=swap" rel="stylesheet" />
<style>
  * { box-sizing: border-box; margin: 0; }
  body {
    width: ${IMAGE.width}px; height: ${IMAGE.height}px; padding: 72px 80px;
    display: flex; flex-direction: column; justify-content: space-between;
    background: #faf9f4; color: #18201c; font-family: 'Bricolage Grotesque', sans-serif;
    border-top: 14px solid #155f45;
  }
  .brand { display: flex; align-items: center; gap: 24px; }
  .mark {
    width: 84px; height: 84px; border-radius: 50%; background: #155f45; color: #fffefa;
    display: grid; place-items: center; font: 600 46px 'Noto Serif Devanagari', serif; padding-top: 6px;
  }
  h1 { font: 600 76px/1 Fraunces, serif; letter-spacing: -1px; }
  p { margin-top: 28px; max-width: 980px; font-size: 34px; line-height: 1.3; color: #3a443e; }
  ul { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 14px; }
  li { padding: 12px 22px; border-radius: 999px; background: #dcebe3; color: #155f45; font-size: 25px; font-weight: 600; }
  footer { display: flex; justify-content: space-between; font-size: 24px; color: #66706a; }
</style>
</head>
<body>
  <div>
    <div class="brand"><span class="mark">भा</span><h1>India Over Time</h1></div>
    <p>How India’s economy, public services and daily life have changed, in official figures and plain words.</p>
  </div>
  <ul>${QUESTIONS.map((question) => `<li>${question}</li>`).join('')}</ul>
  <footer><span>Every figure with its source and date</span><span>indiaovertime.com</span></footer>
</body>
</html>`

const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: IMAGE.width, height: IMAGE.height } })
await page.setContent(card, { waitUntil: 'networkidle' })
await page.evaluate(() => document.fonts.ready)
mkdirSync(new URL('.', OUTPUT), { recursive: true })
await page.screenshot({ path: fileURLToPath(OUTPUT) })
await browser.close()
