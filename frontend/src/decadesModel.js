import dashboard from './data/dashboard.json'
import {
  TWO_DECADES_EXPLAINERS,
  TWO_DECADES_GROUP_OF,
  TWO_DECADES_GROUPS,
  TWO_DECADES_INTRO,
  WGI_PRESENTATION,
} from './content/public.js'
import { publicLanguage } from './content/language.js'

const td = dashboard.two_decades

export const DECADES_COPY = TWO_DECADES_INTRO
export const PEER_FAMILY_RULE = td.families.find((row) => row.id === 'peer_set')?.rule

export function fmt(value) {
  return value == null ? '—' : Number(value).toFixed(2)
}

export function decadesConclusion(metric) {
  const label = metric.label
  const desirable = metric.desirable_direction
  const isPeer = metric.id.startsWith('peer_')
  if (label === 'Not sufficiently comparable') {
    return 'No conclusion — the two decades cannot be compared fairly on this measure.'
  }
  if (label === 'Mixed across indicators') {
    return 'No single decade comes out ahead — the underlying indicators point in different directions.'
  }
  if (label === 'Broadly similar') {
    return isPeer
      ? 'India moved with its peers to about the same degree in both decades.'
      : 'About the same in both decades — the difference is too small to matter.'
  }
  const laterHigher = label === 'Later period higher'
  if (!desirable) {
    return `The ${laterHigher ? 'later' : 'earlier'} decade was higher — but neither higher nor lower is inherently better here, so no decade is called better.`
  }
  const laterBetter = laterHigher === (desirable === 'higher')
  const period = laterBetter ? 'later decade (FY2015–24)' : 'earlier decade (FY2005–14)'
  if (desirable === 'lower') {
    const higherPeriod = laterHigher ? 'later' : 'earlier'
    return isPeer
      ? `India stood higher relative to its peers in the ${higherPeriod} decade — and on this measure lower is better — so against its peers India did better in the ${period}.`
      : `The ${higherPeriod} decade had the higher number — and on this measure lower is better — so the ${period} did better.`
  }
  return isPeer
    ? `Relative to its peers, India did better in the ${period}.`
    : `The ${period} did better on this measure.`
}

export function wgiConsistencyText(metric) {
  const above = metric.consistency.later_years_above_earlier_mean
  if (above === 10) return 'All 10 later-decade years were above the earlier-decade average'
  if (above === 0) return 'All 10 later-decade years were below the earlier-decade average'
  return `${above} of 10 later-decade years were above the earlier-decade average`
}

export const DECADES_COUNTS = [
  ['Later period higher', td.metrics.filter((m) => m.label === 'Later period higher').length],
  ['Earlier period higher', td.metrics.filter((m) => m.label === 'Earlier period higher').length],
  ['Broadly similar', td.metrics.filter((m) => m.label === 'Broadly similar').length],
  ['Mixed or not comparable', td.metrics.filter((m) => !['Later period higher', 'Earlier period higher', 'Broadly similar'].includes(m.label)).length],
]

const wgiMetrics = td.metrics
  .filter((m) => m.id.startsWith('wgi_'))
  .sort((a, b) => WGI_PRESENTATION[a.id].order - WGI_PRESENTATION[b.id].order)

export const WGI_DIRECTION_COUNTS = wgiMetrics.reduce((counts, metric) => {
  const key = metric.direction_classification.includes('higher') ? 'higher'
    : metric.direction_classification.includes('lower') ? 'lower' : 'similar'
  counts[key] += 1
  return counts
}, { higher: 0, similar: 0, lower: 0 })

export const WGI_GLANCE = wgiMetrics
export { WGI_PRESENTATION }

function displayName(metric) {
  return metric.name.replace(/^WGI:\s*/, '')
}

export const DECADES_DOMAINS = TWO_DECADES_GROUPS.map(([id, label, copy]) => ({ id, label, copy }))

const metricItems = td.metrics.map((metric) => {
  const domainId = metric.id.startsWith('wgi_') ? 'governance'
    : metric.id.startsWith('peer_') ? 'peers'
      : TWO_DECADES_GROUP_OF[metric.id]
  const wgi = WGI_PRESENTATION[metric.id]
  return {
    id: metric.id,
    domainId,
    cluster: DECADES_DOMAINS.find((row) => row.id === domainId)?.label,
    kind: metric.id.startsWith('wgi_') ? 'wgi' : metric.id.startsWith('peer_') ? 'peer' : 'metric',
    short: displayName(metric),
    title: metric.name,
    label: wgi ? wgi.pattern : metric.label,
    comparisonLabel: metric.label,
    explainer: TWO_DECADES_EXPLAINERS[metric.id],
    metric,
    wgi,
    notes: (metric.notes || []).map(publicLanguage),
  }
})

export const DECADES_ITEMS = metricItems

export function decadesItemsFor(domainId) {
  return DECADES_ITEMS.filter((item) => item.domainId === domainId)
}

export function decadesClusters(items) {
  const order = []
  const by = new Map()
  for (const item of items) {
    if (!by.has(item.cluster)) {
      by.set(item.cluster, [])
      order.push(item.cluster)
    }
    by.get(item.cluster).push(item)
  }
  return order.map((name) => ({ name, items: by.get(name) }))
}
