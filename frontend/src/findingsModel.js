import dashboard from './data/dashboard.json'
import {
  COMPARISON_TYPE_LABELS,
  COMPARISON_TYPES,
  METHOD,
  MISSING_INPUT_LABELS,
  OVERVIEW_CONCLUSIONS,
  PILLAR_LABELS,
  PUBLIC_CONTENT,
  PUBLIC_HEADLINE_LABELS,
  RESULT_LABELS,
} from './content/public.js'
import { publicLanguage } from './content/language.js'

const SHORT = {
  E1: 'Economic growth',
  E2: 'Investment and deficits',
  E3: 'Formal work',
  E4: 'Rural wages vs income',
  E5: 'People in work',
  E6: 'Wages vs essentials',
  E7: 'Debt servicing',
  E9: 'Inequality and poverty',
  E10: 'Direct-tax share',
  E11: 'Salaried jobs',
  E12: 'Job security',
  S1: 'MGNREGA work',
  S2: 'PM-KISAN',
  S3: 'PM-JAY',
  D1: 'Service access',
  D2: 'Child nutrition',
  D3a: 'Higher-secondary enrolment',
  D3b: 'School facilities',
  D3c: 'Rural learning',
  D4: 'Survival and basic care',
  D5: 'Life expectancy by sex',
  D6: 'Public health spending',
  D7: 'Health insurance',
  D8: 'Government clinics',
  G1: 'Institutional capacity',
  G2: 'Parliamentary scrutiny',
  G3: 'Governance vs peers',
  R1: 'The air people breathe',
}

const PILLAR_NAV = [
  { id: 'economy', label: 'Economy' },
  { id: 'schemes', label: 'Schemes' },
  { id: 'social', label: 'Social' },
  { id: 'governance', label: 'Governance' },
  { id: 'environment', label: 'Air' },
]

const TONE = {
  Supported: 'support',
  'Partially supported': 'mixed',
  'Not supported': 'against',
  'Broadly unchanged': 'steady',
  'Data insufficient': 'open',
}

export const FINDINGS_COPY = {
  eyebrow: 'Section 5',
  title: 'How has India performed across major domains?',
  standfirst: 'This is the only page that states a finding. Each question was written down before it was scored. The other pages show the numbers; this one says what the registered test concluded.',
  onlyHere: 'A current level, a trajectory, a two-decade comparison or an international ranking is evidence. Whether that evidence supports the question is answered only here, in the five words the rulebook allows.',
  attribution: METHOD.attribution.body,
  vocabulary: RESULT_LABELS,
}

export const FINDINGS_DOMAINS = PILLAR_NAV

export const FINDINGS_COUNTS = Object.keys(RESULT_LABELS).map((verdict) => [
  RESULT_LABELS[verdict],
  dashboard.verdicts.filter((row) => row.verdict === verdict).length,
])

function missingOf(item) {
  return (item.pending_inputs || []).map((input) => MISSING_INPUT_LABELS[input] || input.replaceAll('_', ' '))
}

function alternativesOf(item) {
  const alts = item.sensitivity?.alternatives
  if (!alts?.length) return []
  return alts.map((row) => ({
    label: publicLanguage(row.label),
    statistic: row.statistic,
    verdict: RESULT_LABELS[row.verdict] || row.verdict,
    changes: row.verdict_changes,
  }))
}

export const FINDINGS_ITEMS = dashboard.verdicts.map((item) => {
  const copy = PUBLIC_CONTENT[item.id]
  const comparison = COMPARISON_TYPES[item.id]
  return {
    id: item.id,
    domainId: item.pillar,
    cluster: PILLAR_LABELS[item.pillar],
    short: SHORT[item.id] || copy?.question || item.question,
    title: copy?.question || item.question,
    tone: TONE[item.verdict],
    verdict: item.verdict,
    verdictLabel: RESULT_LABELS[item.verdict] || item.verdict,
    confidence: item.confidence,
    conclusion: OVERVIEW_CONCLUSIONS[item.id],
    result: copy?.result || publicLanguage(item.narrative),
    what: copy?.what,
    why: copy?.why,
    lookingFor: copy?.lookingFor,
    baseline: copy?.baseline,
    headline: item.headline
      ? {
        value: item.headline.value,
        label: PUBLIC_HEADLINE_LABELS[item.id] || item.headline.label,
        unit: item.headline.unit,
      }
      : null,
    counter: item.counter_metric
      ? {
        value: item.counter_metric.latest == null ? 'Not available' : item.counter_metric.latest,
        label: item.counter_metric.label,
        note: publicLanguage(item.counter_metric.note),
      }
      : null,
    comparison: comparison ? COMPARISON_TYPE_LABELS[comparison] : null,
    computed: item.computed,
    missing: missingOf(item),
    robust: item.sensitivity?.robust !== false,
    alternatives: alternativesOf(item),
    provisional: publicLanguage(item.provisional_note),
  }
})

export function findingsItemsFor(domainId) {
  return FINDINGS_ITEMS.filter((item) => item.domainId === domainId)
}

export function findingsClusters(items) {
  return [{ name: items[0]?.cluster || 'Questions', items }]
}
