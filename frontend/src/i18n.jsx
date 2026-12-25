// The English text is the key of its translation. A text without one is shown in English.
//
//   t('Since {year}', { year })          text with values
//   <Text of="See <a>all states</a>" tags={{ a: (text) => <Link>{text}</Link> }} />
//
// The page reloads when the reader picks another language, so `t` can also be used
// outside components.

import { Children, Fragment } from 'react'

const FILES = import.meta.glob('./locales/*.json')
const STORED_AS = 'language'

export const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'hi', name: 'हिन्दी', font: 'Noto Sans Devanagari' },
]

const known = (code) => LANGUAGES.find((row) => row.code === code)

function stored() {
  try {
    return window.localStorage.getItem(STORED_AS)
  } catch {
    return null // The browser blocks storage.
  }
}

function store(code) {
  try {
    window.localStorage.setItem(STORED_AS, code)
  } catch {
    // The choice then lasts only as long as the address holds it.
  }
}

export let language = LANGUAGES[0]
let words = {}

export const byName = (a, b) => a.name.localeCompare(b.name, language.code)
export const isEnglish = () => language.code === 'en'

const addressIn = (code) => {
  const address = new URL(window.location.href)
  address.searchParams.set('lang', code)
  return address
}

export async function loadLanguage() {
  const address = new URL(window.location.href)
  const asked = known(address.searchParams.get('lang'))
  language = asked ?? known(stored()) ?? LANGUAGES[0]
  if (asked) {
    store(asked.code)
    if (stored() === asked.code) {
      address.searchParams.delete('lang')
      window.history.replaceState(null, '', address)
    }
  }
  if (!isEnglish()) words = (await FILES[`./locales/${language.code}.json`]()).default
  document.documentElement.lang = language.code
  document.documentElement.dir = language.dir ?? 'ltr'
  if (language.font) {
    const sheet = document.createElement('link')
    sheet.rel = 'stylesheet'
    sheet.href = `https://fonts.googleapis.com/css2?family=${language.font.replaceAll(' ', '+')}:wght@400..700&display=swap`
    document.head.append(sheet)
    document.documentElement.style.setProperty('--script-font', `'${language.font}'`)
  }
}

export function chooseLanguage(code) {
  window.location.assign(addressIn(code))
}

const fill = (text, values) => text.replace(/\{(\w+)\}/g, (all, name) => values[name] ?? all)

export function t(text, values) {
  const found = words[text] || text
  return values ? fill(found, values) : found
}

// Every known text inside a list or object, for the text files in `content/`.
export function translated(value) {
  if (typeof value === 'string') return t(value)
  if (Array.isArray(value)) return value.map(translated)
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([key, held]) => [key, key === 'id' ? held : translated(held)]))
  }
  return value
}

const withFields = (text, values) => text.split(/\{(\w+)\}/).map((part, index) => (index % 2 ? values[part] : part))

export function Text({ of, values = {}, tags = {} }) {
  return t(of).split(/(<\w+>.*?<\/\w+>)/).map((part, index) => {
    const [, tag, inside] = part.match(/^<(\w+)>(.*)<\/\w+>$/) ?? []
    const filled = withFields(inside ?? part, values)
    return <Fragment key={index}>{tag ? tags[tag](filled) : Children.toArray(filled)}</Fragment>
  })
}

// "a, b and c"
export function listed(items) {
  if (items.length < 2) return items.join('')
  return t('{list} and {last}', { list: items.slice(0, -1).join(', '), last: items.at(-1) })
}

const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]

export const longDate = (iso) => {
  const [year, month, day] = iso.split('-').map(Number)
  return `${day} ${t(MONTHS[month - 1])} ${year}`
}

// A period from the data, such as "2024-25", "April to June 2026" or "19th instalment".
export function period(text) {
  if (!text || isEnglish()) return text
  const [, instalment] = text.match(/^(\d+)\w\w instalment$/) ?? []
  if (instalment) return t('instalment {number}', { number: instalment })
  const [from, to] = text.replace(/[A-Z][a-z]+/g, (month) => t(month)).split(' to ')
  return to ? t('{from} to {to}', { from, to }) : from
}

// The parts of an answer before, inside and after its bold words.
export function answerParts(text, values) {
  const about = { about: values.about && `${t('about')} `, About: values.About && `${t('About')} ` }
  const filled = { ...values, period: period(values.period), since: period(values.since) }
  for (const name in about) if (name in values) filled[name] = about[name] || ''
  let said = t(text)
  if (values.share) said = said.replace(/\{About\}\*[^*]*\*/, `*${t(values.share)}*`)
  return fill(said, filled).split('*')
}

export function Answer({ text, values }) {
  const [before, bold, after] = answerParts(text, values)
  return <>{before}<strong>{bold}</strong>{after}</>
}
