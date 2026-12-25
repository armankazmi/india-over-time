import payload from './data/worldSeries.json'

export const WORLD_COPY = {
  title: 'India and the world',
  standfirst: 'India, the six named comparison economies and the lower-middle-income average start on the chart. Use All or LMIC to filter the country list, then add anyone you want. Chart is the default. Play is optional. A line is not a finding.',
  peers: 'The named comparison group is India, China, Indonesia, Vietnam, Bangladesh, Brazil, South Africa, and the World Bank lower-middle-income average. Those six peers were fixed in advance; adding other countries here is for looking, not for substituting that group.',
  source: 'World Bank World Development Indicators and Worldwide Governance Indicators, and the IMF World Economic Outlook via DataMapper. Missing years are gaps in the publisher’s series, not interpolated.',
  playHint: 'Lines writes the chart forward through time. Bars shows that year’s published figure on each country, with the number on the tip. Expand opens a larger window. A break, or “No figure”, is a year the publisher did not report.',
  play: 'Play is optional. The page opens on the ordinary chart. In Play, Lines draws that chart one year at a time; Bars shows each selected country as a labelled bar with its published figure on the tip. Expand opens the same live run in a larger window. A missing publisher year is never filled in or carried forward. This view does not score or average anyone.',
  noVerdict: 'This page does not score India against anyone, does not compute a peer median, and does not carry a result label. Those comparisons live on the question cards and the two-decade section.',
}

export const WORLD_DOMAINS = [
  { id: 'economy', label: 'Economy' },
  { id: 'social', label: 'Health & school' },
  { id: 'living', label: 'Homes & services' },
  { id: 'environment', label: 'Air & energy' },
  { id: 'governance', label: 'Governance' },
]

export const NAMED_ISOS = ['IND', 'CHN', 'IDN', 'VNM', 'BGD', 'BRA', 'ZAF', 'XN']

const SHORT = {
  'NY.GDP.MKTP.KD.ZG': 'GDP growth',
  'FP.CPI.TOTL.ZG': 'Inflation, World Bank',
  'NV.IND.MANF.ZS': 'Manufacturing',
  'GC.TAX.TOTL.GD.ZS': 'Tax revenue',
  'SL.UEM.TOTL.ZS': 'Unemployment, ILO estimate',
  'SH.XPD.GHED.GD.ZS': 'Health spending, government',
  'SE.XPD.TOTL.GD.ZS': 'Education spending',
  'EN.ATM.PM25.MC.M3': 'PM2.5',
  'EG.ELC.RNEW.ZS': 'Renewable power',
  'GOV_WGI_CC.SC': 'Corruption',
  'GOV_WGI_GE.SC': 'Effectiveness',
  'GOV_WGI_PV.SC': 'Stability',
  'GOV_WGI_RL.SC': 'Rule of law',
  'GOV_WGI_RQ.SC': 'Regulation',
  'GOV_WGI_VA.SC': 'Voice',
  GGXWDG_NGDP: 'Public debt',
  GGXCNL_NGDP: 'Net lending',
  BCA_NGDPD: 'Current account',
  NGDP_RPCH: 'GDP growth, with IMF forecast',
  PCPIPCH: 'Inflation, IMF',
  LUR: 'Unemployment, national',
  rev: 'Government revenue',
  'SP.DYN.LE00.IN': 'Life expectancy, UN estimate',
  'SP.DYN.IMRT.IN': 'Infant deaths, UN estimate',
  'SH.DYN.MORT': 'Under-five deaths, UN estimate',
  'SH.STA.MMRT': 'Maternal deaths, UN estimate',
  // Tells this apart from what households pay.
  'SH.XPD.OOPC.CH.ZS': 'Health spending, out of pocket',
  'SH.STA.STNT.ZS': 'Child stunting',
  'SE.ADT.LITR.ZS': 'Adult literacy',
  'SE.SEC.ENRR': 'Secondary enrolment',
  'NY.GDP.PCAP.KD': 'Output per person',
  'NE.GDI.TOTL.ZS': 'Investment',
  'NE.EXP.GNFS.ZS': 'Exports',
  'SL.TLF.CACT.FE.ZS': 'Women in the labour force',
  'IT.NET.USER.ZS': 'Internet use',
  'EN.GHG.CO2.PC.CE.AR5': 'Carbon dioxide per person',
  'EG.USE.PCAP.KG.OE': 'Energy use per person',
  'EG.ELC.ACCS.ZS': 'Electricity at home',
  'SH.H2O.BASW.ZS': 'Drinking water',
  'SH.STA.BASS.ZS': 'Sanitation',
  'SP.URB.TOTL.IN.ZS': 'Living in towns',
  'SE.TER.ENRR': 'College enrolment',
  'SP.DYN.TFRT.IN': 'Births per woman',
  'SH.TBS.INCD': 'Tuberculosis',
  'AG.YLD.CREL.KG': 'Cereal yield',
  'GB.XPD.RSDV.GD.ZS': 'Research spending',
  'BX.TRF.PWKR.DT.GD.ZS': 'Money sent home',
  'AG.LND.FRST.ZS': 'Forest area',
  'EG.CFT.ACCS.ZS': 'Clean cooking',
  'FX.OWN.TOTL.ZS': 'Bank accounts',
  'SG.GEN.PARL.ZS': 'Women in parliament',
  'VC.IHR.PSRC.P5': 'Homicides',
  'BX.KLT.DINV.WD.GD.ZS': 'Foreign investment',
  'SL.AGR.EMPL.ZS': 'Jobs in farming',
  'SH.IMM.IDPT': 'Vaccinated children',
  'SH.ANM.ALLW.ZS': 'Anaemia among women',
  'SN.ITK.DEFC.ZS': 'Undernourishment',
  'SP.POP.TOTL': 'Population',
  'EG.USE.ELEC.KH.PC': 'Electricity use per person',
  'EG.ELC.LOSS.ZS': 'Electricity lost in supply',
}

// Default range. The full record is available through a control.
export const WORLD_RECENT_FROM = 2000

export const WORLD_COUNTRIES = payload.countries
export const LMIC = payload.lmic

export const COUNTRY_NAME = Object.fromEntries(
  payload.countries.map((row) => [row.iso, row.name]),
)

export const DEFAULT_ISOS = NAMED_ISOS.filter((iso) => COUNTRY_NAME[iso])

const GROUP_LABEL = {
  india: 'India',
  named: 'Named peer',
  lmic: 'LMIC',
  umic: 'Upper middle',
  hic: 'High income',
  lic: 'Low income',
  aggregate: 'Average',
  other: '',
}

export function groupLabel(row) {
  return GROUP_LABEL[row.group] || GROUP_LABEL[row.income] || row.iso
}

export function isLmic(row) {
  if (!row) return false
  if (row.iso === 'XN' || row.iso === 'IND' || row.iso === 'BGD') return true
  return row.income === 'lmic' || row.group === 'lmic'
}

function publisherLine(text) {
  if (!text) return null
  return cleanText(text.split(/,\s*uri:/i)[0])
}

function cleanText(text) {
  if (!text) return null
  return text
    .replace(/[\u0096\u0097\u2013]/g, '–')
    .replace(/\s+/g, ' ')
    .trim()
}

export function findMeasure(id) {
  const metric = payload.metrics[id]
  return metric ? { id, domain: metric.cluster } : null
}

export function worldItemsFor(domainId) {
  return Object.entries(payload.metrics)
    .filter(([, metric]) => metric.cluster === domainId)
    .map(([id, metric]) => ({
      id,
      short: SHORT[id] || metric.name,
      title: metric.name,
      officialName: metric.officialName || metric.name,
      unit: metric.unit,
      definition: cleanText(metric.definition),
      compiledBy: publisherLine(metric.compiledBy),
      dataset: metric.dataset || metric.source,
      fetched: metric.fetched,
      scaleNote: metric.scaleNote || null,
      source: metric.source,
      seriesId: metric.series_id,
      projectionFrom: metric.projection_from || null,
      series: metric.series,
    }))
}

export function availableIsos(item) {
  return WORLD_COUNTRIES.filter((row) => (item.series[row.iso] || []).length > 0)
}

export function displayName(iso, names) {
  if (iso === 'XN') return 'LMIC average'
  return names[iso] || iso
}

export function playOrder(selected) {
  const rest = selected.filter((iso) => iso !== 'IND')
  return selected.includes('IND') ? ['IND', ...rest] : [...selected]
}

export function formatPlayValue(value) {
  if (value == null || Number.isNaN(value)) return '—'
  const abs = Math.abs(value)
  if (abs >= 100) return value.toFixed(1)
  if (abs >= 10) return value.toFixed(1)
  return value.toFixed(2)
}

export function playClock(item, selected) {
  const maps = {}
  const years = new Set()
  const held = []
  for (const iso of selected) {
    const map = new Map()
    for (const row of item.series[iso] || []) {
      if (row[1] == null) continue
      map.set(row[0], row[1])
      years.add(row[0])
      held.push(row[1])
    }
    maps[iso] = map
  }
  const clock = [...years].sort((a, b) => a - b)
  let min = held.length ? held.reduce((a, b) => (a < b ? a : b)) : 0
  let max = held.length ? held.reduce((a, b) => (a > b ? a : b)) : 1
  if (min === max) {
    min -= 1
    max += 1
  }
  return { clock, maps, min, max }
}
