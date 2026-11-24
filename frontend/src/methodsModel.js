import dashboard from './data/dashboard.json'
import {
  EVIDENCE,
  GAP_LABELS,
  GLOSSARY,
  METHOD,
  PILLAR_LABELS,
  RESULT_LABELS,
} from './content/public.js'
import { publicLanguage } from './content/language.js'

export const METHOD_COPY = {
  eyebrow: 'Reference',
  title: 'Method and sources',
  standfirst:
    'How questions are chosen, how a comparison is kept honest, what the five result words mean, and where every displayed series comes from. Findings stay on the Findings page. This page is the record behind them.',
  toc: [
    ['made', 'How a finding is made'],
    ['words', 'The five words'],
    ['rules', 'What is never done'],
    ['sources', 'Source register'],
    ['missing', 'What is still missing'],
    ['glossary', 'Glossary'],
  ],
  madeIntro:
    'Each question is written down, with its comparison and required evidence, before the latest values are interpreted. Incomplete questions stay visible so a missing publication does not hide an important outcome.',
  criteria: [
    ['Material', 'Important to public welfare or government performance.'],
    ['Measurable', 'Can be compared over time against a baseline, target or peer.'],
    ['Public', 'Uses documented sources another researcher can check.'],
    ['Balanced', 'Can pair a headline with a constraint or independent check.'],
    ['Distinct', 'Adds a dimension not already covered in the same area.'],
    ['Honest about gaps', 'Stays in scope when a critical measure is missing.'],
  ],
  steps: [
    ['Ask a specific question', 'Name the public outcome or delivery claim being examined.'],
    ['Define the fair comparison', 'Fix the period, population, unit, direction of improvement and evidence needed.'],
    ['Check the sources', 'Prefer primary official data. Keep independent surveys and international series when they measure a different but relevant perspective — never as a substitute for a required input.'],
    ['State the result and its limits', 'Publish the finding with a balancing number, a confidence rating, missing inputs and source links.'],
  ],
  coverage: [
    ['Economy', 'Growth, fiscal policy, jobs, incomes, prices, productivity', 'Growth, fiscal policy, debt servicing, employment quantity and quality, formalisation, rural wages'],
    ['Schemes', 'Reach, adequacy, utilisation, outcomes, leakage', 'Reach and selected utilisation'],
    ['Social', 'Access, health, nutrition, education, inequality', 'Household access, nutrition and education — partially'],
    ['Governance', 'Capacity, accountability, justice, scrutiny', 'Capacity, scrutiny and international comparison — partially'],
    ['Environment', 'Air, water, energy, climate exposure', 'Exposure to fine particulate matter'],
  ],
  owners: EVIDENCE.owners,
  safeguards: [
    ['Financial years and calendar years', 'FY and CY observations are labelled separately and are not treated as the same period.'],
    ['Changing definitions', 'Series are joined only when population, unit and definition remain comparable. Breaks are shown.'],
    ['COVID years', 'FY2021 and FY2022 are identified wherever excluding them changes a comparison; both readings are kept.'],
    ['GDP base-year changes', 'Growth rates can cross a documented base transition. Constant-price levels from different bases are never joined.'],
    ['Administrative and survey data', 'Programme records show what government recorded; household surveys show what people reported. Neither replaces the other.'],
    ['Missing values and revisions', 'Missing points are not interpolated for a headline finding. Provisional values and expected revisions are labelled.'],
  ],
  quality: [
    ['Very strong', 'Primary national statistics, audited public-finance records and major representative surveys with stable documentation.'],
    ['Strong', 'Official Parliament answers and detailed administrative systems with identifiable definitions and dates.'],
    ['Moderate or limited', 'Official dashboards or third-party indices with weaker archives, changing interfaces or more methodological judgement.'],
  ],
  qualityNote:
    'These labels describe a source and how far it can be audited — not whether a result is favourable.',
  catalogIntro:
    'Every chart and headline on this site traces to a row here. Open a series for the publisher, the period it covers, and the notes on limitations or definition changes.',
  stateIntro:
    'A state comparison is offered only where the data behind a question actually has a state dimension. Most registered questions do not.',
}

export const METHOD_GLOSSARY = GLOSSARY
export const METHOD_RESULTS = METHOD
export const RESULT_GUIDE = Object.keys(RESULT_LABELS).map((verdict) => ({
  verdict,
  label: RESULT_LABELS[verdict],
  meaning: METHOD.resultMeanings[verdict],
}))

const PILLAR_ORDER = ['economy', 'schemes', 'social', 'governance', 'environment', 'benchmark']
const PILLAR_NAME = {
  ...PILLAR_LABELS,
  environment: 'Environment and resilience',
  benchmark: 'International comparison series',
}

export function sourceStrength(value) {
  if (value >= 5) return 'Very strong source'
  if (value >= 4) return 'Strong source'
  if (value >= 3) return 'Moderate source'
  return 'Limited source'
}

export const CATALOG = dashboard.catalog.map((item) => ({
  ...item,
  pillarLabel: PILLAR_NAME[item.pillar] || item.pillar,
  strengthLabel: sourceStrength(item.evidence_strength),
  caveats: (item.caveats || []).map(publicLanguage),
}))

export const CATALOG_GROUPS = PILLAR_ORDER
  .map((pillar) => ({
    id: pillar,
    label: PILLAR_NAME[pillar] || pillar,
    items: CATALOG.filter((item) => item.pillar === pillar),
  }))
  .filter((group) => group.items.length)

export const SERIES_COUNT = CATALOG.length

export const OPEN_GAPS = (dashboard.gaps?.acquisition_gaps || [])
  .filter((item) => item.status !== 'resolved')
  .map((item) => ({
    id: item.id,
    label: GAP_LABELS[item.id] || item.id.replaceAll('_', ' '),
    source: item.attempted_source,
    reason: publicLanguage(item.reason),
  }))

export const RESOLVED_GAPS = (dashboard.gaps?.acquisition_gaps || [])
  .filter((item) => item.status === 'resolved')
  .map((item) => ({
    id: item.id,
    label: GAP_LABELS[item.id] || item.id.replaceAll('_', ' '),
    source: item.attempted_source,
    reason: publicLanguage(item.reason),
    resolution: publicLanguage(item.resolution),
  }))

export const STRUCTURAL_GAPS = (dashboard.gaps?.structural_gaps || []).map(publicLanguage)

export const STATE_ROWS = dashboard.questions.map((question) => ({
  id: question.id,
  supported: Boolean(question.state_availability?.supported),
  note: question.state_availability?.coverage || question.state_availability?.reason || '—',
  completeness: question.state_availability?.minimum_completeness_pct,
}))

export const STATE_SUPPORTED = STATE_ROWS.filter((row) => row.supported).length
export { EVIDENCE }
