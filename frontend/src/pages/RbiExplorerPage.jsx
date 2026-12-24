import { useState } from 'react'
import {
  RBI_COPY,
  RBI_DATASETS,
  RBI_INVENTORY,
  RBI_COLUMN_LABELS,
  RBI_METRIC_LABELS,
} from '../rbiModel.js'
import { Shell, Spine } from '../layout.jsx'

function rbiYear(value) {
  const match = String(value).match(/^(\d{4})/)
  return match ? Number(match[1]) : null
}

function rbiNumber(value, decimals) {
  return value.toLocaleString('en-IN', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

// Number(null) and Number('') are 0, so a plain Number.isFinite check would
// draw a missing value as zero.

function rbiNum(raw) {
  if (raw == null || raw === '') return null
  const value = Number(raw)
  return Number.isFinite(value) ? value : null
}

function rbiValue(measure, raw, unit = true) {
  const base = rbiNum(raw)
  if (base == null) return '—'
  const value = base * (measure.scale || 1)
  if (!Number.isFinite(value)) return '—'
  const formatted = rbiNumber(value, measure.decimals ?? 2)
  if (!unit) return formatted
  return measure.unit === '%' || measure.unit.startsWith('%') || measure.unit === '₹'
    ? `${measure.unit === '₹' ? '₹' : ''}${formatted}${measure.unit === '₹' ? '' : measure.unit}`
    : `${formatted} ${measure.unit}`
}

function rbiCell(column, value) {
  if (value == null || value === '') return '—'
  if (column === 'metric') return RBI_METRIC_LABELS[value] || value
  return typeof value === 'number'
    ? value.toLocaleString('en-IN', { maximumFractionDigits: 4 })
    : String(value)
}

function rbiFacetLabel(facet, value) {
  return facet.optionLabels?.[value] || RBI_METRIC_LABELS[value] || value
}

// Offer only the options that have rows.

function rbiOptions(rows, key) {
  return [...new Set(rows.map((row) => row[key]))].filter((value) => value != null)
}

function rbiCsv(dataset, rows) {
  const head = dataset.columns.map((column) => RBI_COLUMN_LABELS[column] || column)
  const body = rows.map((row) => dataset.columns.map((column) => {
    const value = row[column]
    const text = value == null ? '' : String(value)
    return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text
  }))
  return [head, ...body].map((line) => line.join(',')).join('\n')
}

function RbiChart({ dataset, measure, rows, active, onActive }) {
  const points = rows.filter((row) => rbiNum(row[measure.key]) != null)
  if (points.length < 2) return <p className="place-note">This cut has fewer than two numeric observations, so it is shown as a table only.</p>

  const width = 780
  const height = 300
  const edge = { left: 72, right: 20, top: 20, bottom: 44 }
  const plotWidth = width - edge.left - edge.right
  const plotHeight = height - edge.top - edge.bottom
  const scale = measure.scale || 1
  const values = points.map((row) => rbiNum(row[measure.key]) * scale)
  const rawLow = Math.min(...values)
  const rawHigh = Math.max(...values)
  const pad = (rawHigh - rawLow || Math.abs(rawHigh) || 1) * 0.08
  let low = rawLow - pad
  let high = rawHigh + pad
  if (rawLow < 0 && rawHigh > 0) {
    low = Math.min(low, 0)
    high = Math.max(high, 0)
  }
  const span = high - low || 1
  const xy = points.map((row, index) => ({
    row,
    x: edge.left + (points.length === 1 ? 0 : index / (points.length - 1) * plotWidth),
    y: edge.top + (high - rbiNum(row[measure.key]) * scale) / span * plotHeight,
  }))
  const line = xy.map((point) => `${point.x.toFixed(1)},${point.y.toFixed(1)}`).join(' ')
  const baseline = rawLow < 0 && rawHigh > 0 ? edge.top + high / span * plotHeight : edge.top + plotHeight
  const area = `${edge.left},${baseline} ${line} ${edge.left + plotWidth},${baseline}`
  const index = active == null || active >= points.length ? points.length - 1 : active
  const cursor = xy[index]
  const grid = Array.from({ length: 5 }, (_, step) => high - step / 4 * span)
  const ticks = Array.from(new Set([0, Math.round((points.length - 1) / 2), points.length - 1]
    .concat(points.length > 8 ? [Math.round((points.length - 1) / 4), Math.round((points.length - 1) * 3 / 4)] : [])))
    .sort((a, b) => a - b)

  const move = (step) => onActive(Math.max(0, Math.min(points.length - 1, index + step)))

  return (
    <div className="rbi-chart">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="application"
        tabIndex={0}
        aria-label={`${dataset.title}. ${measure.label} from ${points[0][dataset.x]} to ${points[points.length - 1][dataset.x]}. Use the arrow keys to step through observations.`}
        onPointerMove={(event) => {
          const box = event.currentTarget.getBoundingClientRect()
          const localX = (event.clientX - box.left) / box.width * width
          const nearest = Math.round((localX - edge.left) / plotWidth * (points.length - 1))
          onActive(Math.max(0, Math.min(points.length - 1, nearest)))
        }}
        onPointerLeave={() => onActive(null)}
        onKeyDown={(event) => {
          if (event.key === 'ArrowRight') { move(1); event.preventDefault() }
          if (event.key === 'ArrowLeft') { move(-1); event.preventDefault() }
          if (event.key === 'Home') { onActive(0); event.preventDefault() }
          if (event.key === 'End') { onActive(points.length - 1); event.preventDefault() }
        }}
      >
        {grid.map((value, step) => {
          const y = edge.top + step / 4 * plotHeight
          return (
            <g key={value} className="rbi-chart-grid">
              <line x1={edge.left} x2={edge.left + plotWidth} y1={y} y2={y} />
              <text x={edge.left - 10} y={y + 4} textAnchor="end">{rbiNumber(value, measure.decimals ?? 2)}</text>
            </g>
          )
        })}
        {rawLow < 0 && rawHigh > 0 && (
          <line className="rbi-chart-zero" x1={edge.left} x2={edge.left + plotWidth} y1={baseline} y2={baseline} />
        )}
        <polygon className="rbi-chart-area" points={area} />
        <polyline className="rbi-chart-line" points={line} />
        <line className="rbi-chart-guide" x1={cursor.x} x2={cursor.x} y1={edge.top} y2={edge.top + plotHeight} />
        <circle className="rbi-chart-point" cx={cursor.x} cy={cursor.y} r="5" />
        <g className="rbi-chart-axis">
          {ticks.map((tick) => (
            <text
              key={tick}
              x={xy[tick].x}
              y={height - 14}
              textAnchor={tick === 0 ? 'start' : tick === points.length - 1 ? 'end' : 'middle'}
            >
              {String(points[tick][dataset.x])}
            </text>
          ))}
        </g>
      </svg>
      <p className="rbi-chart-unit">{measure.unit}</p>
      <div
        className={`rbi-chart-tooltip${cursor.x > width * 0.72 ? ' is-right' : ''}`}
        style={{ left: `${cursor.x / width * 100}%`, top: `${cursor.y / height * 100}%` }}
      >
        <span>{String(cursor.row[dataset.x])}</span>
        <strong>{rbiValue(measure, cursor.row[measure.key])}</strong>
      </div>
    </div>
  )
}

export default function RbiExplorerPage() {
  const [datasetId, setDatasetId] = useState(RBI_DATASETS[0].id)
  const [span, setSpan] = useState('all')
  const [measureKey, setMeasureKey] = useState(RBI_DATASETS[0].measures[0].key)
  const [cuts, setCuts] = useState({})
  const [active, setActive] = useState(null)
  const [query, setQuery] = useState('')
  const [family, setFamily] = useState('All')

  const dataset = RBI_DATASETS.find((row) => row.id === datasetId) || RBI_DATASETS[0]
  const measure = dataset.measures.find((row) => row.key === measureKey) || dataset.measures[0]
  const cut = (facet) => cuts[`${dataset.id}.${facet.key}`] ?? facet.default

  const selectDataset = (next) => {
    setDatasetId(next.id)
    setMeasureKey(next.measures[0].key)
    setSpan('all')
    setActive(null)
  }

  const facetRows = dataset.facets.reduce(
    (rows, facet) => rows.filter((row) => row[facet.key] === cut(facet)), dataset.rows)
  const fullRows = [...facetRows].sort((a, b) => String(a[dataset.x]).localeCompare(String(b[dataset.x])))
  const newestYear = rbiYear(fullRows.at(-1)?.[dataset.x])
  const rows = span === 'all' || newestYear == null
    ? fullRows
    : fullRows.filter((row) => rbiYear(row[dataset.x]) > newestYear - Number(span))
  const tableRows = [...rows].reverse()
  const scale = measure.scale || 1
  // A row can exist without this measure, so skip rows that lack it.
  const reported = fullRows.filter((row) => rbiNum(row[measure.key]) != null)
  const latest = reported.at(-1)
  const previous = reported.at(-2)
  const change = latest && previous
    ? (rbiNum(latest[measure.key]) - rbiNum(previous[measure.key])) * scale
    : null
  // Keep each row with its value. An index into the filtered list does not match
  // the unfiltered rows.
  const shown = rows
    .map((row) => ({ row, value: rbiNum(row[measure.key]) }))
    .filter((item) => item.value != null)
  const extreme = (pick) => (shown.length
    ? shown.reduce((best, item) => (pick(item.value, best.value) ? item : best)).row
    : null)
  const high = extreme((value, best) => value > best)
  const low = extreme((value, best) => value < best)
  const changeUnit = measure.unit.startsWith('%') ? 'pp' : measure.unit

  const download = () => {
    const blob = new Blob([rbiCsv(dataset, tableRows)], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `rbi-${dataset.id}-${dataset.table.toLowerCase().replace(' ', '')}.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  const inventory = RBI_INVENTORY.filter((row) =>
    (family === 'All' || row.family === family)
    && `${row.family} ${row.number} ${row.title}`.toLowerCase().includes(query.trim().toLowerCase()))

  return (
    <Shell article>
      <header className="top">
        <Spine />
        <div className="brand"><h1>{RBI_COPY.title}</h1></div>
        <p className="standfirst">{RBI_COPY.standfirst}</p>
      </header>
      <main className="rbi-page">
        <div className="rbi-explorer">
          <nav className="rbi-series-nav" aria-label="RBI datasets">
            <p className="rbi-section-label">Choose a series</p>
            {RBI_DATASETS.map((row) => (
              <button key={row.id} type="button" aria-pressed={dataset.id === row.id} onClick={() => selectDataset(row)}>
                <span>{row.group}</span><strong>{row.label}</strong>
              </button>
            ))}
          </nav>

          <section className="rbi-workspace" aria-label="Selected series">
            <div className="rbi-workspace-head">
              <div>
                <p className="rbi-section-label">{dataset.group}</p>
                <h2>{dataset.title}</h2>
                <p>{dataset.description}</p>
                <ul className="rbi-meta">
                  <li>{dataset.table}</li>
                  <li>{dataset.frequency}</li>
                  <li>{fullRows.length.toLocaleString('en-IN')} observations</li>
                </ul>
              </div>
              <div className="rbi-range" aria-label="Chart period">
                {[['5', '5y'], ['10', '10y'], ['all', 'Full record']].map(([key, label]) => (
                  <button key={key} type="button" aria-pressed={span === key} onClick={() => { setSpan(key); setActive(null) }}>{label}</button>
                ))}
              </div>
            </div>

            {(dataset.measures.length > 1 || dataset.facets.length > 0) && (
              <div className="rbi-controls">
                {dataset.measures.length > 1 && (
                  <div className="rbi-control">
                    <p className="rbi-section-label">Measure</p>
                    <div className="rbi-family" aria-label="Measure">
                      {dataset.measures.map((row) => (
                        <button key={row.key} type="button" aria-pressed={measure.key === row.key} onClick={() => { setMeasureKey(row.key); setActive(null) }}>{row.label}</button>
                      ))}
                    </div>
                  </div>
                )}
                {dataset.facets.map((facet) => {
                  const options = rbiOptions(dataset.rows, facet.key)
                  return (
                    <div className="rbi-control" key={facet.key}>
                      <p className="rbi-section-label">{facet.label}</p>
                      {options.length > 4 ? (
                        <select
                          className="rbi-select"
                          aria-label={facet.label}
                          value={cut(facet)}
                          onChange={(event) => { setCuts({ ...cuts, [`${dataset.id}.${facet.key}`]: event.target.value }); setActive(null) }}
                        >
                          {options.map((option) => <option key={option} value={option}>{rbiFacetLabel(facet, option)}</option>)}
                        </select>
                      ) : (
                        <div className="rbi-family" aria-label={facet.label}>
                          {options.map((option) => (
                            <button key={option} type="button" aria-pressed={cut(facet) === option} onClick={() => { setCuts({ ...cuts, [`${dataset.id}.${facet.key}`]: option }); setActive(null) }}>{rbiFacetLabel(facet, option)}</button>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}

            <div className="rbi-summary">
              <div className="rbi-latest">
                <span>Latest · {String(latest?.[dataset.x] ?? '—')}</span>
                <strong>{rbiValue(measure, latest?.[measure.key])}</strong>
                <small>{measure.label}</small>
              </div>
              <div>
                <span>Change from previous</span>
                <strong>{change == null || !Number.isFinite(change) ? '—' : `${change > 0 ? '+' : ''}${rbiNumber(change, measure.decimals ?? 2)} ${changeUnit}`}</strong>
                <small>Against {String(previous?.[dataset.x] ?? '—')}</small>
              </div>
              <div>
                <span>Highest shown</span>
                <strong>{high ? rbiValue(measure, high[measure.key]) : '—'}</strong>
                <small>{high ? String(high[dataset.x]) : '—'}</small>
              </div>
              <div>
                <span>Lowest shown</span>
                <strong>{low ? rbiValue(measure, low[measure.key]) : '—'}</strong>
                <small>{low ? String(low[dataset.x]) : '—'}</small>
              </div>
            </div>

            <figure className="rbi-chart-panel">
              <RbiChart dataset={dataset} measure={measure} rows={rows} active={active} onActive={setActive} />
              <figcaption>
                {dataset.xLabel}. {dataset.source}. Hover, tap or focus the chart and use the arrow keys to step through observations.
              </figcaption>
            </figure>

            <p className="rbi-note">{dataset.note}</p>

            <div className="rbi-table-head">
              <div>
                <p className="rbi-section-label">Published observations</p>
                <h3>{tableRows.length.toLocaleString('en-IN')} rows, newest first</h3>
              </div>
              <button type="button" className="rbi-download" onClick={download}>Download CSV</button>
            </div>
            <div className="state-table-wrap rbi-table-wrap">
              <table className="state-table">
                <thead>
                  <tr>{dataset.columns.map((column) => <th key={column}>{RBI_COLUMN_LABELS[column] || column.replaceAll('_', ' ')}</th>)}</tr>
                </thead>
                <tbody>
                  {tableRows.map((row, index) => (
                    <tr key={`${row[dataset.x]}-${index}`}>
                      {dataset.columns.map((column) => <td key={column}>{rbiCell(column, row[column])}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="rbi-table-foot">Values are exactly as supplied by RBI. Nothing on this page is rebased, spliced or seasonally adjusted.</p>
          </section>

          <section className="rbi-library" aria-label="Source library">
            <div className="rbi-library-head">
              <div>
                <p className="rbi-section-label">Source library</p>
                <h2>All {RBI_INVENTORY.length} delivered tables</h2>
                <p>Search the full subscription delivery. A table appearing here does not make it a headline measure — the seven above are the ones read into this site.</p>
              </div>
              <label className="rbi-search">
                <span>Search tables</span>
                <input placeholder="Try inflation, payments or HBS 50" value={query} onChange={(event) => setQuery(event.target.value)} />
              </label>
            </div>
            <div className="rbi-library-tools">
              <div className="rbi-family" aria-label="Workbook family">
                {['All', 'HBS', 'RBIB', 'WSS'].map((key) => (
                  <button key={key} type="button" aria-pressed={family === key} onClick={() => setFamily(key)}>{key}</button>
                ))}
              </div>
              <span>{inventory.length} {inventory.length === 1 ? 'table' : 'tables'}</span>
            </div>
            <div className="rbi-inventory">
              {inventory.map((row) => (
                <p key={`${row.family}-${row.number}`}>
                  <strong>{row.family} {row.number}</strong>
                  <span>{row.title}</span>
                </p>
              ))}
              {inventory.length === 0 && <p className="rbi-inventory-empty"><span>No delivered table matches that search.</span></p>}
            </div>
          </section>
        </div>
      </main>
    </Shell>
  )
}
