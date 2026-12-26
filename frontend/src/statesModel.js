import prepared from './data/states.json'
import { formatNumber } from './dashboardModel.js'
import { byName, period, t } from './i18n.jsx'

export const STATES = prepared.states.map((state) => ({ ...state, name: t(state.name) })).sort(byName)
export const STATE_GROUPS = prepared.groups.map((group) => ({ ...group, label: t(group.label) }))
export const STATE_MEASURES = prepared.measures.map((measure) => ({
  ...measure,
  question: t(measure.question),
  shown: t(measure.shown),
  note: measure.note && t(measure.note),
  gap: t(measure.gap),
  source: t(measure.source),
  period: period(measure.period),
  earlierPeriod: period(measure.earlierPeriod),
}))
// The publisher's English, for files that are the same in every language.
export const ENGLISH_STATES = [...prepared.states].sort((a, b) => a.name.localeCompare(b.name, 'en'))
export const englishMeasure = (id) => prepared.measures.find((measure) => measure.id === id)
// Totals follow the number of people in a state, so the map does not compare them.
export const MAP_MEASURES = STATE_MEASURES.filter((measure) => !measure.isTotal)

export const formatFigure = (measure, value) => (
  measure.shown.replace('{}', formatNumber(value, measure.decimals))
)

export const askedIn = (group, measures) => measures.filter((measure) => measure.group === group.id)

export const periodOf = (measure, id) => period(measure.states[id].period) ?? measure.period

export function valuesOf(measure) {
  return STATES.filter(({ id }) => id in measure.states)
    .map(({ id, name }) => ({ id, name, value: measure.states[id].value, otherPeriod: period(measure.states[id].period) }))
    .sort((a, b) => b.value - a.value || byName(a, b))
}

// Darker for a higher figure.
export function colourOf(value, lowest, highest) {
  const share = highest === lowest ? 1 : (value - lowest) / (highest - lowest)
  return `hsl(158 ${14 + share * 50}% ${91 - share * 63}%)`
}

// Two columns with about the same number of questions, without splitting a topic.
export function columnsOf(topics) {
  const total = topics.reduce((sum, topic) => sum + topic.measures.length, 0)
  let before = 0
  const columns = [[], []]
  for (const topic of topics) {
    columns[before + topic.measures.length / 2 <= total / 2 ? 0 : 1].push(topic)
    before += topic.measures.length
  }
  return columns
}

// The questions without a figure for a state, by the reason for the gap.
export function gapsOf(id) {
  const missing = STATE_MEASURES.filter((measure) => !(id in measure.states))
  return [...new Set(missing.map((measure) => measure.gap))].map((reason) => ({
    reason, questions: missing.filter((measure) => measure.gap === reason).map((measure) => measure.question),
  }))
}
