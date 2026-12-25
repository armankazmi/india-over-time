import assert from 'node:assert/strict'
import test from 'node:test'
import { fieldsOf, languages, sourceTexts, translationsOf } from '../scripts/translations.js'

const texts = sourceTexts()
const count = (text, mark) => text.split(mark).length - 1
const numbersIn = (text) => (text.replace(/(\d),(?=\d)/g, '$1').match(/\d+/g) ?? []).sort()
// These explain lakh and crore to readers who do not use them, so a translation may put them differently.
const EXPLAINS_A_NUMBER = /^One (lakh|crore|lakh crore) is /

for (const code of languages()) {
  const words = Object.entries(translationsOf(code)).filter(([text]) => texts.has(text))

  test(`${code}: every translation keeps the fields, links and bold words of the English text`, () => {
    for (const [text, translation] of words) {
      assert.deepEqual(fieldsOf(translation), fieldsOf(text), text)
      assert.equal(count(translation, '*'), count(text, '*'), text)
    }
  })

  test(`${code}: every translation keeps the numbers of the English text`, () => {
    for (const [text, translation] of words) {
      if (!EXPLAINS_A_NUMBER.test(text)) assert.deepEqual(numbersIn(translation), numbersIn(text), text)
    }
  })
}
