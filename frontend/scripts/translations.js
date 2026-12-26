// Lists the text that each language still needs.
//
//   node frontend/scripts/translations.js              what is missing, for every language
//   node frontend/scripts/translations.js hi           the missing Hindi text, ready to fill in
//   node frontend/scripts/translations.js hi new.json  add the filled-in file to the Hindi text

import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { MEASURE_TEXT } from '../src/content/measures.js'
import * as method from '../src/content/method.js'
import * as studyText from '../src/content/study.js'
import { INSETS } from '../src/indiaStates.js'

const SOURCE = new URL('../src/', import.meta.url)
const LOCALES = new URL('locales/', SOURCE)
const load = (name) => JSON.parse(readFileSync(new URL(name, SOURCE), 'utf8'))

// Fields that hold a name for the program or a value, not words for the reader.
const NOT_TEXT = new Set([
  'id', 'group', 'kind', 'verdict', 'url', 'sourceUrl', 'accessed', 'worldAccessed', 'code', 'finding', 'figure', 'key',
  'measures', 'measure_id', 'sources_used', 'unanswered', 'newMethodFrom', 'last',
])
const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]
const PERIOD = /^[\d–-]+( to [\d-]+)?$/

function* textIn(value, field = '') {
  if (typeof value === 'string') {
    if (!NOT_TEXT.has(field) && /[A-Za-z]/.test(value) && !PERIOD.test(value)) yield value
  } else if (value && typeof value === 'object') {
    for (const [key, held] of Object.entries(value)) {
      if (!NOT_TEXT.has(key)) yield* textIn(held, Array.isArray(value) ? field : key)
    }
  }
}

// The strings in the first argument of t(...), and in <Text of="..."> and <Source of="...">.
function* textInCode(code) {
  for (const [, text] of code.matchAll(/<(?:Text|Source)\s+of="([^"]+)"/g)) yield text
  for (const { index } of code.matchAll(/(?<![\w.])t\(/g)) {
    let depth = 0
    for (let at = index + 1; at < code.length; at += 1) {
      const next = code[at]
      if (next === "'") {
        const end = code.indexOf("'", at + 1)
        // A string that is compared with something is not shown.
        if (!/(===|\()\s*$/.test(code.slice(index + 2, at)) || at === index + 2) yield code.slice(at + 1, end)
        at = end
      } else if (next === '(' || next === '{' || next === '[') depth += 1
      else if (next === ')' || next === '}' || next === ']') {
        depth -= 1
        if (depth === 0) break
      } else if (next === ',' && depth === 1) break
    }
  }
}

const pick = (rows, ...fields) => rows.flatMap((row) => fields.map((field) => row[field]))

export function sourceTexts() {
  const overview = load('data/overview.json')
  const ids = new Set(overview.measures.map((measure) => measure.id))
  const states = load('data/states.json')
  const world = load('data/world.json')
  const code = readdirSync(SOURCE, { recursive: true }).filter((name) => /\.jsx?$/.test(name))
    .map((name) => readFileSync(new URL(name, SOURCE), 'utf8'))
  return new Set([
    ...code.flatMap((text) => [...textInCode(text)]),
    ...MONTHS,
    ...pick(overview.groups, 'label'),
    ...pick(overview.measures, 'question', 'title', 'breakNote', 'source', 'unit').filter((text) => text !== '%'),
    ...overview.measures.map((measure) => measure.answer.text),
    ...overview.otherAnswers,
    ...pick(states.states, 'name'),
    ...pick(states.groups, 'label'),
    ...pick(states.measures, 'question', 'answer', 'shown', 'note', 'gap', 'source'),
    'Almost all', 'Fewer than 1 out of 100',
    ...pick([...world.groups, ...world.sets], 'label'),
    ...pick([...world.countries, ...world.averages], 'name'),
    ...pick(world.measures, 'question', 'what', 'careful', 'shown', 'source'),
    ...Object.values(INSETS).map((box) => box.label),
    ...textIn(load('data/measurePages.json')),
    ...textIn(load('data/study.json')),
    ...textIn(MEASURE_TEXT),
    ...textIn({ ...method }),
    ...textIn({ ...studyText, AUTHOR: null }),
  ].filter((text) => text && /[A-Za-z]/.test(text) && !ids.has(text)))
}

export const fieldsOf = (text) => (text.match(/\{\w*\}|<\/?\w+>/g) ?? []).sort()
export const languages = () => readdirSync(LOCALES).map((name) => name.replace('.json', ''))
export const translationsOf = (code) => load(`locales/${code}.json`)

function main([code, file]) {
  const texts = [...sourceTexts()]
  if (file) {
    const all = { ...translationsOf(code), ...JSON.parse(readFileSync(file, 'utf8')) }
    const kept = Object.fromEntries(texts.filter((text) => all[text]).map((text) => [text, all[text]]))
    writeFileSync(new URL(`${code}.json`, LOCALES), `${JSON.stringify(kept, null, 1)}\n`)
    console.log(`${code}: ${Object.keys(kept).length} of ${texts.length} texts`)
  } else if (code) {
    const held = translationsOf(code)
    console.log(JSON.stringify(Object.fromEntries(texts.filter((text) => !held[text]).map((text) => [text, ''])), null, 1))
  } else {
    for (const each of languages()) {
      const held = translationsOf(each)
      console.log(`${each}: ${texts.filter((text) => !held[text]).length} of ${texts.length} missing`)
    }
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) main(process.argv.slice(2))
