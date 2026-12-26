// Files that a reader can take from a measure page. The CSV takes the English data from
// overview.json, so it is the same in every language.

const COLUMNS = ['measure', 'period', 'value', 'unit', 'series', 'note', 'source', 'source_url', 'checked_on', 'page']
const NO_FIGURE = 'No figure for this period on this site.'

// The dashboard's '%' measures are changes from a year earlier, not shares.
const unitOf = ({ unit }) => (unit === '%' ? '% change from a year earlier' : unit)

const cell = (value) => {
  const text = value ?? ''
  return /[",\r\n]/.test(text) ? `"${String(text).replaceAll('"', '""')}"` : String(text)
}

// One row per period, oldest first. Each run is its own series, because runs are not comparable.
export function measureCsv(measure, page) {
  const rows = measure.runs.flatMap((run, series) => run.map(([, period, value], index) => {
    const note = value === null ? NO_FIGURE : (series > 0 && index === 0 ? measure.breakNote : '')
    return [measure.title, period, value, unitOf(measure), series + 1, note, measure.source, measure.sourceUrl, measure.accessed, page]
  }))
  return [COLUMNS, ...rows].map((row) => row.map(cell).join(',')).join('\r\n').concat('\r\n')
}

export function saveFile(blob, name) {
  const address = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = address
  link.download = name
  link.click()
  URL.revokeObjectURL(address)
}
