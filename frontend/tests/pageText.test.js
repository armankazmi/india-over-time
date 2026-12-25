import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { MEASURE_TEXT } from '../src/content/measures.js'
import { PUBLISHERS, STUDY_METHOD } from '../src/content/method.js'
import { ANSWERS, CHAPTERS, UNANSWERED } from '../src/content/study.js'

const load = (name) => JSON.parse(readFileSync(new URL(`../src/data/${name}`, import.meta.url)))
const study = load('study.json')

for (const chapter of CHAPTERS.filter((row) => row.parts)) {
  const { figures, findings } = study.chapters[chapter.id]

  test(`the ${chapter.id} chapter agrees with its findings`, () => {
    const scored = chapter.parts.filter((part) => part.finding)
    assert.deepEqual(scored.map((part) => part.finding).sort(), Object.keys(findings).sort())
    for (const { finding, answer } of scored) {
      assert.match(answer, new RegExp(`^${ANSWERS[findings[finding].verdict]}\\b`), finding)
    }
  })

  test(`the ${chapter.id} chapter shows every figure prepared for it`, () => {
    const shown = chapter.parts.flatMap((part) => part.figures.map((figure) => figure.key))
    assert.deepEqual(shown.sort(), Object.keys(figures).sort())
  })
}

test('the study page finds the figures it shows for each chapter', () => {
  for (const { id, cover } of CHAPTERS.filter((row) => row.cover)) {
    const rows = [cover.figure].flat().flatMap((key) => study.chapters[id].figures[key].rows)
    for (const name of cover.rows) assert.ok(rows.some((row) => row.name === name), `${id}: ${name}`)
  }
})

test('the study lists every question that has no answer', () => {
  assert.deepEqual(Object.keys(UNANSWERED.questions).sort(), [...study.unanswered].sort())
})

test('the method page lists every publisher and explains every answer', () => {
  const used = ['overview.json', 'states.json', 'world.json']
    .flatMap((name) => load(name).measures.map((measure) => measure.source))
  const listed = PUBLISHERS.flatMap((publisher) => publisher.sources)
  assert.deepEqual([...listed].sort(), [...new Set(used)].sort())
  assert.deepEqual(Object.keys(STUDY_METHOD.answers).sort(), Object.keys(ANSWERS).sort())
  const levels = Object.values(study.chapters).flatMap(({ findings }) => Object.values(findings).map((row) => row.confidence))
  const explained = STUDY_METHOD.confidence.map(([level]) => level)
  for (const level of levels) assert.ok(explained.includes(level), level)
})

test('every measure has its own text', () => {
  const measures = load('overview.json').measures.map((measure) => measure.id)
  assert.deepEqual(Object.keys(MEASURE_TEXT).sort(), measures.sort())
})
