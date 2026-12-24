import { useEffect, useMemo, useRef, useState } from 'react'
import { LEVEL_ANCHOR_LABELS } from './content/public.js'
import {
  CategoryRoundChart,
  ContextLine,
  EducationEmploymentChart,
  FullPeriodTrend,
  GroupedYearBars,
  LatestPlfsChart,
  LongRecordLines,
  SinceLines,
  PointBars,
  SurveyRoundChart,
  TwoDecadesTrend,
  WorldLines,
} from './Chart.jsx'
import IndiaMap, { MiniIndia } from './IndiaMap.jsx'
import { SiteFooter } from './SiteFooter.jsx'
import { WorldPlay } from './WorldPlay.jsx'
import {
  DECADES_COPY,
  DECADES_COUNTS,
  DECADES_DOMAINS,
  PEER_FAMILY_RULE,
  WGI_DIRECTION_COUNTS,
  WGI_GLANCE,
  WGI_PRESENTATION,
  decadesClusters,
  decadesConclusion,
  decadesItemsFor,
  fmt,
  wgiConsistencyText,
} from './decadesModel.js'
import {
  FINDINGS_COPY,
  FINDINGS_COUNTS,
  FINDINGS_DOMAINS,
  findingsClusters,
  findingsItemsFor,
} from './findingsModel.js'
import {
  LONGRUN_COPY,
  LONGRUN_ITEMS,
} from './longrunModel.js'
import {
  SINCE_COPY,
  SINCE_DOMAINS,
  sinceClusters,
  sinceItemsFor,
} from './sinceModel.js'
import {
  COPY,
  DOMAINS,
  GENERATED,
  clusterIndex,
  itemsForDomain,
  readingOf,
} from './todayModel.js'
import {
  FINANCING_LINES,
  FINANCING_NAMES,
} from './domainContext.js'
import {
  STATE_COPY,
  STATE_DOMAINS,
  formatStateValue,
  mapIdFor,
  mapPaint,
  colourStops,
  readingOf as stateReadingOf,
  rowsForMapId,
  scaleOf,
  stateClusters,
  stateItemsFor,
  valueOn,
  vintagesOf,
} from './statesModel.js'
import {
  COUNTRY_NAME,
  DEFAULT_ISOS,
  LMIC,
  WORLD_COPY,
  WORLD_DOMAINS,
  WORLD_FETCHED,
  WORLD_RECENT_FROM,
  availableIsos,
  displayName,
  groupLabel,
  isLmic,
  worldItemsFor,
} from './worldModel.js'
import {
  CATALOG,
  CATALOG_GROUPS,
  EVIDENCE,
  METHOD_COPY,
  METHOD_GLOSSARY,
  METHOD_RESULTS,
  OPEN_GAPS,
  RESOLVED_GAPS,
  RESULT_GUIDE,
  SERIES_COUNT,
  STATE_ROWS,
  STATE_SUPPORTED,
  STRUCTURAL_GAPS,
} from './methodsModel.js'
import { RBI_COPY, RBI_DATASETS, RBI_INVENTORY, RBI_COLUMN_LABELS, RBI_METRIC_LABELS } from './rbiModel.js'

const PAGES = [
  { id: 'today', label: 'India today', component: TodayPage },
  { id: 'since', label: 'Since 2005', component: SincePage },
  { id: 'decades', label: 'Before & after 2014', component: DecadesPage },
  { id: 'world', label: 'India & the world', component: WorldPage },
  { id: 'states', label: 'Across states', component: StatesPage },
  { id: 'longrun', label: 'The long record', component: LongRecordPage },
  // Kept in the build but left out of the navigation.
  { id: 'rbi', label: 'RBI data explorer', component: RbiExplorerPage, hidden: true },
  { id: 'findings', label: 'Findings', component: FindingsPage },
  { id: 'method', label: 'Method & sources', component: MethodPage },
]

export default function App() {
  const [page, setPage] = useState('today')
  const Page = PAGES.find((entry) => entry.id === page)?.component ?? TodayPage
  return <Page page={page} onPage={setPage} />
}

function Shell({ children, article = false }) {
  return (
    <div className={article ? 'app is-article' : 'app'}>
      {children}
      <SiteFooter generated={GENERATED} />
    </div>
  )
}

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

// Number(null) is 0 and Number('') is 0, so a missing observation would pass a
// bare Number.isFinite check and be drawn, summarised and formatted as a real
// zero. RBI publishes no inflation for the first twelve months of a rebased
// CPI; those months are absent, not zero, and must stay absent everywhere.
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

// Options come from the rows the publisher actually delivered, so a cut that
// is absent from a table never appears as a dead control.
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

function RbiExplorerPage({ page, onPage }) {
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
  // Latest and previous are the last two rows that actually carry this measure,
  // not the last two rows of the table: a row can exist with the measure absent.
  const reported = fullRows.filter((row) => rbiNum(row[measure.key]) != null)
  const latest = reported.at(-1)
  const previous = reported.at(-2)
  const change = latest && previous
    ? (rbiNum(latest[measure.key]) - rbiNum(previous[measure.key])) * scale
    : null
  // Keep row and value together. Locating the extreme by indexOf on a filtered
  // list and then reading that index out of the unfiltered rows returns a
  // different row whenever anything has been filtered out.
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
        <Spine page={page} onPage={onPage} />
        <div className="brand"><p className="kicker">{RBI_COPY.eyebrow}</p><h1>{RBI_COPY.title}</h1></div>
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

function MenuBars() {
  return (
    <span className="menu-bars" aria-hidden="true">
      <span /><span /><span />
    </span>
  )
}

function Spine({ page, onPage }) {
  const [open, setOpen] = useState(false)
  const current = PAGES.find((row) => row.id === page)
  return (
    <div className="chrome">
      <button
        type="button"
        className="wordmark"
        onClick={() => {
          setOpen(false)
          onPage('today')
        }}
        aria-label="India Over Time, home"
      >
        <span className="brand-mark" aria-hidden="true">भा</span>
        <span>India<br />Over Time</span>
      </button>
      <button
        type="button"
        className="menu-toggle"
        aria-expanded={open}
        aria-controls="page-nav"
        onClick={() => setOpen((was) => !was)}
      >
        <MenuBars />
        <span>{current ? current.label : 'Pages'}</span>
      </button>
      <nav
        id="page-nav"
        className={open ? 'spine is-open' : 'spine'}
        aria-label="Pages"
      >
        {PAGES.filter((row) => !row.hidden).map((row) => (
          <button
            key={row.id}
            type="button"
            aria-current={row.id === page ? 'page' : undefined}
            onClick={() => {
              setOpen(false)
              onPage(row.id)
            }}
          >
            {row.label}
          </button>
        ))}
      </nav>
      {open && (
        <button
          type="button"
          className="nav-scrim"
          aria-label="Close the page menu"
          onClick={() => setOpen(false)}
        />
      )}
    </div>
  )
}

function IndexShell({ label, current, figure = null, charts = false, children }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <div className="index-bar">
        <button
          type="button"
          className="index-toggle"
          aria-expanded={open}
          aria-controls="measure-index"
          onClick={() => setOpen((was) => !was)}
        >
          <MenuBars />
          <span>{current}</span>
        </button>
        {figure && figure.value && (
          <p className="index-figure" aria-hidden="true">
            <b>{figure.value}</b>
            {figure.unit && <span>{figure.unit}</span>}
          </p>
        )}
      </div>
      <nav
        id="measure-index"
        className={[
          'index',
          charts ? 'is-charts' : null,
          open ? 'is-open' : null,
        ].filter(Boolean).join(' ')}
        aria-label={label}
        onClick={(event) => {
          if (event.target.closest('button')) setOpen(false)
        }}
      >
        {children}
      </nav>
      {open && (
        <button
          type="button"
          className="nav-scrim"
          aria-label={`Close the ${label} list`}
          onClick={() => setOpen(false)}
        />
      )}
    </>
  )
}

function TodayPage({ page, onPage }) {
  const [domainId, setDomainId] = useState(DOMAINS[0].id)
  const domain = DOMAINS.find((row) => row.id === domainId) || DOMAINS[0]
  const items = useMemo(() => itemsForDomain(domain.id), [domain.id])
  const clusters = useMemo(() => clusterIndex(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const [variant, setVariant] = useState(items[0].defaultVariant || null)
  const [place, setPlace] = useState(null)

  const item = items.find((row) => row.id === activeId) || items[0]
  const reading = readingOf(item, variant)
  const variantKeys = item.variants ? Object.keys(item.variants) : []

  function openDomain(next) {
    const first = itemsForDomain(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
    setVariant(first.defaultVariant || null)
  }

  function openItem(next) {
    setActiveId(next.id)
    setVariant(next.defaultVariant || null)
  }

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{COPY.indiaToday.eyebrow}</p>
          <h1>{COPY.indiaToday.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{itemsForDomain(row.id).length}</em>
            </button>
          ))}
        </nav>
        {domain.kind === 'placed' && (
          <p className="standfirst">{COPY.indiaToday.standfirst}</p>
        )}
        {domain.kind === 'snapshot' && (
          <p className="standfirst">
            Latest published figures from the domain pages’ additional context — civic indexes, prisons and road safety — not used in a finding.
          </p>
        )}
      </header>

      <main className="stage">
        <IndexShell
          label={domain.label}
          current={item.short}
          figure={{ value: reading.value, unit: reading.unit }}
        >
          {clusters.map((cluster) => (
            <div key={cluster.name} className="index-cluster">
              <p className="index-cluster-name">{cluster.name}</p>
              {cluster.items.map((row) => {
                const shown = readingOf(row, row.id === item.id ? variant : row.defaultVariant || null)
                return (
                  <button
                    key={row.id}
                    type="button"
                    className={row.id === item.id ? 'is-active' : undefined}
                    aria-current={row.id === item.id ? 'true' : undefined}
                    onClick={() => openItem(row)}
                  >
                    <MiniIndia id={row.id.replace(/[^a-z0-9-]/gi, '')} reading={shown} />
                    <span>{row.short}</span>
                    <strong>{shown.value}</strong>
                    <em>{shown.indexAsOf || shown.asOf}</em>
                  </button>
                )
              })}
            </div>
          ))}
        </IndexShell>

        <IndiaMap selectedId={place?.id || null} onSelect={setPlace} reading={reading} />

        <article className="detail" aria-live="polite">
          {item.kind !== 'placed' && (
            <p className="context-flag">{item.contextLabel}</p>
          )}
          <p className="reading-kicker">{item.group}</p>
          <h2>{item.label}</h2>
          <p className="figure">
            <b>{reading.value}</b>
            <span>{reading.unit}</span>
          </p>
          {variantKeys.length > 0 && (
            <div className="variants" role="group" aria-label={item.variantAriaLabel || 'series'}>
              {variantKeys.map((key) => (
                <button key={key} type="button" aria-pressed={variant === key} onClick={() => setVariant(key)}>
                  {item.variants[key].label}
                </button>
              ))}
            </div>
          )}
          {reading.smallSample && (
            <p className="place-note">Small sample: the survey flags this figure as resting on few cases.</p>
          )}
          {place && (
            <p className="place-note">
              Map shows <strong>{place.name}</strong>. The number is still for India as a whole — this page does not publish a {place.name} figure for this measure.
            </p>
          )}
          <dl className="meta">
            <div>
              <dt>As of</dt>
              <dd>{reading.asOf}</dd>
            </div>
            <div>
              <dt>Source</dt>
              <dd>
                {item.sourceUrl
                  ? <a href={item.sourceUrl} target="_blank" rel="noreferrer">{reading.source || item.source}</a>
                  : (reading.source || item.source)}
              </dd>
            </div>
            {(reading.designNote || item.designNote) && (
              <div>
                <dt>Series</dt>
                <dd>{reading.designNote || item.designNote}</dd>
              </div>
            )}
          </dl>
          <section className="ticket ticket-what">
            <h3>What this measures</h3>
            <p>{item.plain.what}</p>
          </section>
          <section className="ticket ticket-how">
            <h3>How it is measured</h3>
            <p>{reading.how || item.plain.how}</p>
          </section>
          {(item.kind === 'placed' || item.kind === 'finance') && (
            <section className="ticket ticket-anchor">
              <h3>{LEVEL_ANCHOR_LABELS[reading.anchorType]}</h3>
              <p>{reading.anchor}</p>
            </section>
          )}
          {item.kind === 'survey' && reading.earlier && (
            <section className="ticket ticket-earlier">
              <h3>The same wording, earlier round</h3>
              <p>
                {reading.earlier.label} published {reading.earlier.value}. That is a second published number, not a change worked out from the pair, and not a before-and-after-2014 comparison.
              </p>
            </section>
          )}
          {item.contentNote && (
            <section className="ticket ticket-note">
              <h3>Note</h3>
              <p>{item.contentNote}</p>
            </section>
          )}
          {item.kind !== 'placed' && (
            <footer className="detail-foot">
              <p>{item.kind === 'finance' ? item.contextFooter : item.kind === 'snapshot' ? 'Shown as additional context from the domain pages, not as a finding.' : domainStandfirst(domain)}</p>
              {item.kind === 'survey' && <p>{COPY.surveyDropped}</p>}
            </footer>
          )}
        </article>
      </main>
    </Shell>
  )
}

function SincePage({ page, onPage }) {
  const [domainId, setDomainId] = useState(SINCE_DOMAINS[0].id)
  const domain = SINCE_DOMAINS.find((row) => row.id === domainId) || SINCE_DOMAINS[0]
  const items = useMemo(() => sinceItemsFor(domain.id), [domain.id])
  const clusters = useMemo(() => sinceClusters(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const [education, setEducation] = useState('higher_secondary')

  const item = items.find((row) => row.id === activeId) || items[0]

  function openDomain(next) {
    const first = sinceItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
  }

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{SINCE_COPY.eyebrow}</p>
          <h1>{SINCE_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {SINCE_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{sinceItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{SINCE_COPY.standfirst}</p>
      </header>

      <main className="stage">
        <IndexShell label={domain.label} current={item.short} charts>
          {clusters.map((cluster) => (
            <div key={cluster.name} className="index-cluster">
              <p className="index-cluster-name">{cluster.name}</p>
              {cluster.items.map((row) => (
                <button
                  key={row.id}
                  type="button"
                  className={row.id === item.id ? 'is-active' : undefined}
                  aria-current={row.id === item.id ? 'true' : undefined}
                  onClick={() => setActiveId(row.id)}
                >
                  <span>{row.short}</span>
                </button>
              ))}
            </div>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main">
            <p className="plot-kicker">{item.cluster}</p>
            <h2 className="plot-title">{item.title}</h2>
            <MeasureCanvas item={item} education={education} onEducation={setEducation} />
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-context">
                <h3>Years before 2005 are context</h3>
                <p>{SINCE_COPY.contextRule}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>Shape, not judgement</h3>
                <p>{SINCE_COPY.roleRule}</p>
              </article>
              <article className="rule-card rule-excluded">
                <h3>What cannot appear here</h3>
                <p>{SINCE_COPY.excluded}</p>
              </article>
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">{item.cluster}</p>
          <h2>{item.title}</h2>
          {item.standfirst && <p className="place-note">{item.standfirst}</p>}
          {item.stops && (
            <p className="place-note"><strong>Why these charts stop at 2017-18.</strong> {item.stops}</p>
          )}
          <section className="ticket ticket-what">
            <h3>What this measures</h3>
            <p>{item.what}</p>
          </section>
          {item.how && (
            <section className="ticket ticket-how">
              <h3>How it is measured</h3>
              <p>{item.how}</p>
            </section>
          )}
          {item.shape && (
            <section className="ticket ticket-shape">
              <h3>The shape of the run</h3>
              <p>{item.shape}</p>
            </section>
          )}
          {item.caveat && (
            <section className="ticket ticket-care">
              <h3>Read with care</h3>
              <p>{item.caveat}</p>
            </section>
          )}
          {item.note && (
            <section className="ticket ticket-note">
              <h3>Note</h3>
              <p>{item.note}</p>
            </section>
          )}
          {item.breakNote && (
            <section className="ticket ticket-gap">
              <h3>Why there is a gap</h3>
              <p>{item.breakNote}</p>
            </section>
          )}
        </article>
      </main>
    </Shell>
  )
}

function MeasureCanvas({ item, education, onEducation }) {
  const series = item.series
  if (item.kind === 'trend') {
    return <FullPeriodTrend {...series} />
  }
  if (item.kind === 'survey-sex') {
    return (
      <SurveyRoundChart
        rows={series.rows}
        unit={series.unit}
        sexes={series.sexes}
        rounds={series.rounds}
      />
    )
  }
  if (item.kind === 'unemployment') {
    return (
      <div className="paired-charts">
        {[['rural', series.rural], ['urban', series.urban]].map(([key, rows]) => (
          <div key={key}>
            <p className="plot-kicker">{key === 'rural' ? 'Rural' : 'Urban'}</p>
            <SurveyRoundChart
              rows={rows}
              unit={series.unit}
              sexes={series.sexes}
              rounds={series.rounds}
              height={280}
            />
          </div>
        ))}
      </div>
    )
  }
  if (item.kind === 'quality') {
    return (
      <div className="paired-charts">
        {[['female', 'Rural women', series.female], ['male', 'Rural men', series.male]].map(
          ([key, heading, rows]) => (
            <div key={key}>
              <p className="plot-kicker">{heading}</p>
              <CategoryRoundChart
                rows={rows}
                labels={series.labels}
                unit={series.unit}
                height={280}
              />
            </div>
          ),
        )}
      </div>
    )
  }
  if (item.kind === 'category') {
    return (
      <CategoryRoundChart
        rows={series.rows}
        labels={series.labels}
        unit={series.unit}
      />
    )
  }
  if (item.kind === 'education') {
    return (
      <div className="chart-stack">
        <p className="plot-kicker">Literacy, everyone aged 7 and above</p>
        <SurveyRoundChart
          rows={series.literacy}
          unit="% of people aged 7+"
          sexes={['person', 'female', 'male']}
          rounds={series.literacyRounds}
          height={280}
        />
        <div className="paired-charts">
          {[['women', 'Rural women aged 15 and above', series.women],
            ['men', 'Rural men aged 15 and above', series.men]].map(([key, heading, rows]) => (
            <div key={key}>
              <p className="plot-kicker">{heading}</p>
              <CategoryRoundChart
                rows={rows}
                labels={series.labels}
                unit="% of persons aged 15+"
                height={280}
              />
            </div>
          ))}
        </div>
      </div>
    )
  }
  if (item.kind === 'edu-employment') {
    return (
      <EducationEmploymentChart
        rows={series.rows}
        education={education}
        onEducation={onEducation}
        labels={series.labels}
      />
    )
  }
  if (item.kind === 'latest') {
    return <LatestPlfsChart annual={series.annual} monthly={series.monthly} />
  }
  if (item.kind === 'lines') {
    return (
      <SinceLines
        key={item.id}
        rows={series.rows}
        xKey={series.xKey}
        lines={series.lines}
        unit={series.unit}
        log={series.log || false}
        gridLeft={series.gridLeft}
        picker={series.picker}
      />
    )
  }
  if (item.kind === 'run') {
    return <ContextLine {...series} />
  }
  if (item.kind === 'points') {
    if (series.groups) {
      return <GroupedYearBars groups={series.groups} years={series.years} unit={series.unit} />
    }
    return <PointBars points={series.points} unit={series.unit} />
  }
  if (item.kind === 'grouped') {
    return <GroupedYearBars groups={series.groups} years={series.years} unit={series.unit} />
  }
  if (item.kind === 'nha') {
    return <NhaCanvas item={item} />
  }
  if (item.kind === 'groups') {
    return <GroupCanvas item={item} />
  }
  if (item.kind === 'industry') {
    return <IndustryCanvas item={item} />
  }
  if (item.kind === 'earnings') {
    return <EarningsCanvas item={item} />
  }
  if (item.kind === 'prices') {
    return <PriceCanvas item={item} />
  }
  if (item.kind === 'prices-current') {
    return <NewBasePriceCanvas item={item} />
  }
  if (item.kind === 'prices-states') {
    return <StatePriceCanvas item={item} />
  }
  if (item.kind === 'wages') {
    return <WageCanvas item={item} />
  }
  if (item.kind === 'debt') {
    return <DebtCanvas item={item} />
  }
  if (item.kind === 'clinics') {
    return <ClinicCanvas item={item} />
  }
  if (item.kind === 'facts') {
    return <FactCanvas item={item} />
  }
  if (item.kind === 'line') {
    return <FullPeriodTrend {...item.series} />
  }
  return null
}

// One question, one chart, one measure at a time — the form Amendment N14
// arrived at after three worse ones. Every measure under a panel shares a
// denominator, so switching the control never silently changes what the axis
// means, and the unit is read from the selected measure rather than from the
// panel.
function GroupCanvas({ item }) {
  const { rows, measures, sexes, dimensions, orders, order, omit = [] } = item.series
  const [measureKey, setMeasure] = useState(measures[0][0])
  const [sexKey, setSex] = useState('person')
  const [dimensionKey, setDimension] = useState(dimensions ? dimensions[0][0] : null)

  // Every control is *derived* rather than trusted, because the panels share
  // this component and React runs an effect only after the render that follows
  // a switch. Reading the raw state directly meant that for one frame after
  // moving to the shares panel, `dimension` still held the previous panel's
  // null and `orders[null]` threw. Falling back to the first valid option
  // makes the first frame correct instead of merely non-fatal.
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const active = valid(measures, measureKey) ? measures.find(([k]) => k === measureKey) : measures[0]
  const dimension = dimensions
    ? (valid(dimensions, dimensionKey) ? dimensionKey : dimensions[0][0])
    : null
  const sex = sexes && valid(sexes, sexKey) ? sexKey : 'person'

  const names = (orders ? orders[dimension] : order).filter(([key]) => !omit.includes(key))
  const shown = rows.filter((row) => row.metric === active[0]
    // Panels without a sex control are the publisher's persons rows. Matching
    // on 'person' is not a default here, it is the filter: the social-group
    // shares are published for men, women and persons alike, and without this
    // all three land on one key and the chart silently keeps whichever was last.
    && row.sex === sex
    && (dimension ? row.group_type === dimension : true))
  // Rounds come from the rows actually present, never from a fixed list: the
  // religious participation series carries 2017-18 and the other two measures
  // do not, so a shared list would draw an empty column on two of three.
  const years = [...new Set(shown.map((row) => row.round))].sort()
  const groups = names
    .map(([key, label]) => ({
      name: label,
      values: Object.fromEntries(
        shown.filter((row) => row.group === key).map((row) => [row.round, row.value]),
      ),
    }))
    .filter((row) => Object.keys(row.values).length)

  return (
    <div className="chart-stack">
      {dimensions && (
        <div className="variants" role="group" aria-label="Group dimension">
          {dimensions.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={dimension === key}
              onClick={() => setDimension(key)}>{label}</button>
          ))}
        </div>
      )}
      {measures.length > 1 && (
        <div className="variants" role="group" aria-label="Measure">
          {measures.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={active[0] === key}
              onClick={() => setMeasure(key)}>{label}</button>
          ))}
        </div>
      )}
      {sexes && (
        <div className="variants" role="group" aria-label="Who is counted">
          {sexes.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={sex === key}
              onClick={() => setSex(key)}>{label}</button>
          ))}
        </div>
      )}
      <GroupedYearBars
        groups={groups} years={years} unit={active[2]}
        zeroBased horizontal height={320}
      />
      <p className="place-note">
        {`${active[1]}, all-India, rural and urban together. `}
        {years.length > 1
          ? `Each bar is one survey round, ${years[0]} to ${years[years.length - 1]}.`
          : `One survey round, ${years[0]}.`}
      </p>
    </div>
  )
}

// Measures published a handful of times, years apart, in units that do not
// share an axis. Bars, never lines: a line between two readings a decade apart
// draws the nine years in between, which nobody reported. The model hands over
// a finished spec, so this only picks one and renders it.
function FactCanvas({ item }) {
  const { measures } = item.series
  const [pickKey, setPick] = useState(measures[0][0])
  const picked = measures.find(([key]) => key === pickKey) || measures[0]
  const spec = picked[2]

  return (
    <div className="chart-stack">
      {measures.length > 1 && (
        <div className="variants is-wrap" role="group" aria-label="Which measure">
          {measures.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={picked[0] === key}
              onClick={() => setPick(key)}>{label}</button>
          ))}
        </div>
      )}
      <GroupedYearBars
        groups={spec.groups} years={spec.years} unit={spec.unit}
        zeroBased height={spec.groups.length > 4 ? 300 : 240}
      />
      <p className="place-note">
        {`${picked[1]}, in ${spec.unit}. `}
        {spec.groups.length <= 3
          ? 'Each bar is a separate published reading; no line is drawn between them.'
          : 'One bar per year, as published.'}
      </p>
    </div>
  )
}

// Two views of one wage in two units, so the unit travels with the view rather
// than sitting in the panel heading. The real view carries output per person
// for scale; see the panel's caveat for why that comparison is not exact.
function WageCanvas({ item }) {
  const { nominal, real, views, nominalKeys, realKeys } = item.series
  const [viewKey, setView] = useState(views[0][0])
  const view = views.find(([key]) => key === viewKey) || views[0]
  const isReal = view[0] === 'real'
  const keys = isReal ? realKeys : nominalKeys

  // Reshaped for the axis only. The nominal table is long (one row per
  // occupation per year) and the real table is wide, so they are unpacked
  // differently — but in both cases the value written is the value read.
  const drawn = isReal
    ? real.flatMap((row) => keys
      .filter(([key]) => row[key] != null)
      .map(([key]) => ({
        round: `FY${row.fy}`, round_end_year: row.fy, category: key, value: row[key], instrument: 'LB',
      })))
    : nominal.map((row) => ({
      round: `FY${row.fy}`,
      round_end_year: row.fy,
      category: row.occupation,
      value: row.wage_rs_per_day,
      instrument: 'LB',
    }))

  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="Rupees or after price rises">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <CategoryRoundChart
        rows={drawn} labels={Object.fromEntries(keys)} unit={view[2]} height={300}
      />
      <p className="place-note">
        {isReal
          ? 'Set to 100 in 2014-15. Wages are divided by the price index for agricultural labourers; output per person is the national accounts\u2019 own constant-price series, so the two are not adjusted by the same measure.'
          : 'The daily rate as paid, in rupees of each year, with nothing taken out for price rises.'}
      </p>
    </div>
  )
}

// Two publishers counting two different governments. One at a time, always,
// because a single axis would show the gap between "the Union" and "the Union
// and the states" as though the two were disagreeing about one number.
function DebtCanvas({ item }) {
  const { union, general, views } = item.series
  const [viewKey, setView] = useState(views[0][0])
  const view = views.find(([key]) => key === viewKey) || views[0]

  const drawn = view[0] === 'union'
    ? union.map((row) => ({
      round: `FY${row.fy}`, round_end_year: row.fy,
      category: 'union', value: row.union_debt_pct_gdp, instrument: 'RBI',
    }))
    // The forecast years are their own series, so the reader sees where the
    // record stops and the publisher's expectation starts. The last reported
    // year appears in both so the lines meet rather than leaving a false gap.
    : general.flatMap((row) => {
      const reported = general.filter((other) => !other.projection)
      const lastReported = reported[reported.length - 1]?.year
      const shared = { round: String(row.year), round_end_year: row.year, instrument: 'IMF' }
      const points = []
      if (!row.projection) points.push({ ...shared, category: 'reported', value: row.value })
      if (row.projection || row.year === lastReported) {
        points.push({ ...shared, category: 'projection', value: row.value })
      }
      return points
    })

  const labels = view[0] === 'union'
    ? { union: 'Union government (Reserve Bank)' }
    : { reported: 'Union and states, reported', projection: 'IMF forecast' }

  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="Which government">
        {views.map(([key, label, publisher]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)} title={publisher}>{label}</button>
        ))}
      </div>
      <CategoryRoundChart rows={drawn} labels={labels} unit="% of national output" height={300} />
      <p className="place-note">
        {view[0] === 'union'
          ? 'The Union government alone, by financial year, as the Reserve Bank publishes it. It stops at 2024-25.'
          : 'The Union and the states together, by calendar year, as the IMF publishes it. Years from 2026 are that publisher\u2019s forecasts, drawn separately.'}
      </p>
    </div>
  )
}

// Two questions on two different denominators. The headline is out of all
// households; the reasons are out of only those who stay away, a group that is
// itself shrinking, and they are a multiple-response question — so they are
// never stacked and never share an axis with the headline.
function ClinicCanvas({ item }) {
  const { rows, views, reasons, rounds } = item.series
  const [viewKey, setView] = useState(views[0][0])
  const view = views.find(([key]) => key === viewKey) || views[0]
  const at = (metric, label) => rows.find(
    (row) => row.metric === metric && row.round_label === label,
  )?.value_pct ?? null

  const groups = view[0] === 'use'
    ? [{
      name: 'Do not generally use a government facility',
      values: Object.fromEntries(rounds.map((label) => [label, at('households_not_generally_using', label)])),
    }]
    : reasons.map(([metric, label]) => ({
      name: label,
      values: Object.fromEntries(rounds.map((round) => [round, at(metric, round)])),
    }))

  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="Which question">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <GroupedYearBars
        groups={groups} years={rounds}
        unit={view[0] === 'use' ? '% of all households' : '% of households who stay away'}
        zeroBased horizontal height={view[0] === 'use' ? 220 : 320}
      />
      <p className="place-note">
        {view[0] === 'use'
          ? 'Out of every hundred households in India. Rounds are 2005-06, 2015-16 and 2019-21.'
          : 'Out of every hundred households that said they do not generally use one — a group that shrank across these rounds. A household can give more than one reason, so these do not add to a hundred.'}
      </p>
    </div>
  )
}

// An index chart, not a rate chart: how far prices have travelled since the
// base year rather than how fast they were moving. The baseline series is
// always drawn; where a panel offers options the reader adds exactly one to
// it, because five sub-indices against a four-colour palette is unreadable and
// the question a reader actually has is whether one thing outran the rest.
// Every price panel carries the base it is drawn on, read from the export's own
// description of that base rather than typed here. Two consumer-price records
// run side by side on this page — 2012=100 to December 2025, 2024=100 from
// January 2025 — and a reader who cannot see which one they are looking at will
// compare a level on one with a level on the other.
//
// There is no "rebased to" line any more, and there is no rebasing to describe:
// the panels below draw the published index on the published base. The earlier
// version divided each series by its own 2014-15 value, which put two base
// years on one screen and left the banner explaining a transformation instead
// of a source.
const MONTH_ABBREV = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

function BaseBanner({ base }) {
  if (!base || !base.base_label) return null
  const span = `${base.first_month} to ${base.latest_month} · ${
    base.status === 'closed' ? 'closed' : 'current'}`
  return (
    <p className="design-boundary">{`As published by MoSPI · base ${base.base_label} · ${span}`}</p>
  )
}

// The base-2012 panels. Each line is one published series, found by the sector
// and measure its entry names; the only work done here is looking a row up by
// date and handing it to the axis.
function PriceCanvas({ item }) {
  const { rows, baseline, options, views, base } = item.series
  const [pickKey, setPick] = useState(options.length ? options[0][0] : null)
  const [viewKey, setView] = useState(views[0][0])
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const pick = options.length
    ? (options.find(([key]) => key === pickKey) || options[0])
    : null
  const view = valid(views, viewKey) ? views.find(([key]) => key === viewKey) : views[0]
  const shown = [...baseline, ...(pick ? [pick] : [])]

  const byKey = new Map()
  for (const row of rows) byKey.set(`${row.sector}|${row.measure}|${row.date}`, row)
  const dates = [...new Set(rows
    .filter((row) => shown.some(([, , sector, measure]) =>
      row.sector === sector && row.measure === measure))
    .map((row) => row.date))].sort()

  // Reshaped so the existing line chart can draw it: the month becomes the
  // axis category and each published series becomes a line. Every value is the
  // one already in the export; nothing is rebased or combined here.
  const drawn = dates.map((date) => {
    const point = { date, label: `${MONTH_ABBREV[Number(date.slice(5)) - 1]} ${date.slice(0, 4)}` }
    for (const [key, , sector, measure] of shown) {
      const row = byKey.get(`${sector}|${measure}|${date}`)
      point[key] = row ? row[view[0]] : null
    }
    return point
  })
  const unit = view[0] === 'inflation_yoy' ? view[2] : `index, ${base.base_label}`

  return (
    <div className="chart-stack">
      <BaseBanner base={base} />
      <div className="variants" role="group" aria-label="What to show">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      {options.length > 0 && (
        <div className="variants is-wrap" role="group" aria-label="Which essential">
          {options.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={pick[0] === key}
              onClick={() => setPick(key)}>{label}</button>
          ))}
        </div>
      )}
      <ContextLine
        rows={drawn}
        xKey="label"
        yKey={shown[0][0]}
        unit={unit}
        leadName={shown[0][1]}
        extra={shown.slice(1).map(([key, label]) => [key, label])}
      />
      <p className="place-note">
        {view[0] === 'inflation_yoy'
          ? 'MoSPI’s own year-on-year figure for each month, printed as published. '
          : `The published index for each month. 100 is the price level of ${
            base.base_label.split(' =')[0]}, so 200 means prices are about twice what they were then. `}
        {`Last month on this base: `}
        <strong>{base.latest_month}</strong>
        {'.'}
      </p>
    </div>
  )
}

// One state's whole published run. The state list is read off the rows of the
// selected base rather than written down, because the two bases do not carry
// the same list: Ladakh exists only on the 2024 base, and the 2012 base still
// prints Dadra & Nagar Haveli and Daman & Diu separately.
function StatePriceCanvas({ item }) {
  const { legacy, current, bases, views } = item.series
  const [baseKey, setBase] = useState(bases[0][0])
  const [viewKey, setView] = useState(views[0][0])
  const [state, setState] = useState('Uttar Pradesh')
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const activeBase = valid(bases, baseKey) ? bases.find(([key]) => key === baseKey) : bases[0]
  const view = valid(views, viewKey) ? views.find(([key]) => key === viewKey) : views[0]
  const rows = activeBase[0] === 'legacy' ? legacy : current
  const names = [...new Set(rows.map((row) => row.state))].sort()
  const chosen = names.includes(state) ? state : names[0]

  const drawn = rows
    .filter((row) => row.state === chosen)
    .map((row) => ({
      date: `${MONTH_ABBREV[Number(row.date.slice(5)) - 1]} ${row.date.slice(0, 4)}`,
      value: row[view[0]],
    }))
    .filter((row) => row.value != null)
  const unit = view[0] === 'inflation_yoy' ? view[2] : `index, ${activeBase[2].base_label}`

  return (
    <div className="chart-stack">
      <BaseBanner base={activeBase[2]} />
      <div className="variants" role="group" aria-label="Which index">
        {bases.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={activeBase[0] === key}
            onClick={() => setBase(key)}>{label}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="What to show">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <label className="select-label">State or union territory
        <select value={chosen} onChange={(event) => setState(event.target.value)}>
          {names.map((name) => (
            <option key={name} value={name}>{name}</option>
          ))}
        </select>
      </label>
      <ContextLine rows={drawn} xKey="date" yKey="value" unit={unit} />
      <p className="place-note">
        <strong>{chosen}</strong>
        {`, all-sector combined, as published. ${activeBase[1]} runs from `}
        {activeBase[2].first_month}
        {' to '}
        {activeBase[2].latest_month}
        {'. The two bases are separate records. MoSPI links them for prices as a whole; it publishes no linked history for a state, so neither run is drawn across the other here.'}
      </p>
    </div>
  )
}

// The base-2024 record. Separate component, not a mode of PriceCanvas: this one
// is monthly rather than annual, carries the publisher's own inflation rate as
// well as a level, and must never share an axis with the panel above it.
function NewBasePriceCanvas({ item }) {
  const { rows, divisions, views, sectors, base } = item.series
  const [divisionKey, setDivision] = useState(divisions[0][0])
  const [viewKey, setView] = useState(views[0][0])
  const [sectorKey, setSector] = useState(sectors[0][0])
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const division = valid(divisions, divisionKey) ? divisionKey : divisions[0][0]
  const view = valid(views, viewKey) ? views.find(([key]) => key === viewKey) : views[0]
  const sector = valid(sectors, sectorKey) ? sectorKey : sectors[0][0]

  // Selection and relabelling only. The index and the year-on-year rate are
  // both the publisher's own columns; nothing here derives one from the other.
  const shown = rows
    .filter((row) => row.division === division && row.sector === sector)
    .map((row) => ({
      month: `${row.month.slice(0, 3)} ${String(row.year).slice(2)}`,
      value: row[view[0]],
    }))
  const drawn = view[0] === 'inflation_yoy'
    ? shown.filter((row) => row.value != null)
    : shown

  return (
    <div className="chart-stack">
      <BaseBanner base={base} />
      <div className="variants" role="group" aria-label="What to show">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="Villages or towns">
        {sectors.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={sector === key}
            onClick={() => setSector(key)}>{label}</button>
        ))}
      </div>
      <div className="variants is-wrap" role="group" aria-label="Which division">
        {divisions.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={division === key}
            onClick={() => setDivision(key)}>{label}</button>
        ))}
      </div>
      <ContextLine
        rows={drawn}
        xKey="month"
        yKey="value"
        unit={view[0] === 'inflation_yoy' ? view[2] : `index, ${base.base_label}`}
      />
      <p className="place-note">
        {division === 'CPI (General)'
          ? 'The general index, all items. '
          : <>{'Published as '}<strong>{division}</strong>{'. '}</>}
        {view[0] === 'inflation_yoy'
          ? `The publisher’s own year-on-year figure, which begins in ${base.first_inflation_label} — the first month with a matching month a year earlier on this base.`
          : `Monthly index, ${base.base_label}. A reading of 108 means prices are about 8 per cent above the 2024 average.`}
        {' Latest published month: '}
        <strong>{base.latest_month}</strong>
        {'. The publisher links the older record onto this base for prices as a whole only, so no category here reaches back before January 2025.'}
      </p>
    </div>
  )
}

// The two survey years are six years apart and nothing was surveyed in
// between, so they are two charts rather than one line with a long flat
// stretch through years nobody measured. Within a year the four quarters are
// contiguous and are drawn as a run.
function EarningsCanvas({ item }) {
  const { rows, measures, sectors, quarters, rounds, labels } = item.series
  const [measureKey, setMeasure] = useState(measures[0][0])
  const [sectorKey, setSector] = useState(sectors[0][0])
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const measure = valid(measures, measureKey) ? measures.find(([k]) => k === measureKey) : measures[0]
  const sector = valid(sectors, sectorKey) ? sectorKey : sectors[0][0]

  // Reshaped, not computed: the quarter becomes the axis category and the sex
  // becomes the series, so the existing round chart can draw it. No value is
  // derived, combined or rescaled on the way through.
  const forRound = (round) => rows
    .filter((row) => row.metric === measure[0] && row.sector === sector && row.round === round)
    .map((row) => {
      const suffix = `Q${row.quarter.slice(-1)}`
      const index = quarters.findIndex(([key]) => key === suffix)
      return {
        ...row,
        round: (quarters[index] || [suffix, suffix])[1],
        category: row.sex,
        round_end_year: index,
        instrument: 'PLFS',
      }
    })

  return (
    <div className="chart-stack">
      <div className="variants is-wrap" role="group" aria-label="Kind of worker">
        {measures.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={measure[0] === key}
            onClick={() => setMeasure(key)}>{label}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="Villages or towns">
        {sectors.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={sector === key}
            onClick={() => setSector(key)}>{label}</button>
        ))}
      </div>
      <div className="paired-charts">
        {rounds.map(([round, heading]) => (
          <div key={round}>
            <p className="plot-kicker">{heading}</p>
            <CategoryRoundChart
              rows={forRound(round)} labels={labels} unit={measure[2]} height={280}
            />
          </div>
        ))}
      </div>
      <p className="place-note">
        {`${measure[1]}, ${sector === 'rural' ? 'villages' : 'towns and cities'}, in ${measure[2]}. `}
        The two survey years are six years apart and are never joined into one line.
      </p>
    </div>
  )
}

// Eight kinds of work will not fit a four-colour palette; drawn together they
// reuse each colour twice and stop being readable. The reader picks one kind
// instead, and sees women and men within it across the whole run.
function IndustryCanvas({ item }) {
  const { rows, labels, sectors, rounds, sexes, unit } = item.series
  const keys = Object.keys(labels)
  const [categoryKey, setCategory] = useState(keys[0])
  const [sectorKey, setSector] = useState(sectors[0][0])
  const category = keys.includes(categoryKey) ? categoryKey : keys[0]
  const sector = sectors.some(([key]) => key === sectorKey) ? sectorKey : sectors[0][0]
  const shown = rows.filter((row) => row.category === category && row.sector === sector)

  return (
    <div className="chart-stack">
      <div className="variants is-wrap" role="group" aria-label="Kind of work">
        {keys.map((key) => (
          <button key={key} type="button" aria-pressed={category === key}
            onClick={() => setCategory(key)}>{labels[key]}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="Villages or towns">
        {sectors.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={sector === key}
            onClick={() => setSector(key)}>{label}</button>
        ))}
      </div>
      <SurveyRoundChart rows={shown} unit={unit} sexes={sexes} rounds={rounds} height={320} />
      <p className="place-note">
        {`${labels[category]}, ${sector === 'rural' ? 'villages' : 'towns and cities'}. `}
        Each point is one survey round, 1977-78 to 2023-24. The gap is the change of survey.
      </p>
    </div>
  )
}

function NhaCanvas({ item }) {
  const slugs = item.series.slugs
  const [slug, setSlug] = useState(slugs[0])
  useEffect(() => { setSlug(slugs[0]) }, [item.id])
  const rows = item.series.bySlug[slug] || []
  const unit = rows[0]?.unit || item.series.unit
  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="measure">
        {slugs.map((key) => (
          <button key={key} type="button" aria-pressed={slug === key} onClick={() => setSlug(key)}>
            {FINANCING_NAMES[key]}
          </button>
        ))}
      </div>
      <ContextLine rows={rows} xKey="fy_label" yKey="value" unit={unit} />
      <p className="plot-kicker">{rows[0]?.indicator}</p>
      {FINANCING_LINES[slug] && <p className="place-note">{FINANCING_LINES[slug]}</p>}
    </div>
  )
}

function domainStandfirst(domain) {
  if (domain.kind === 'survey') return COPY.surveyToday.standfirst
  if (domain.kind === 'facilities') return COPY.facilitiesToday.standfirst
  if (domain.kind === 'snapshot') {
    return 'These figures appear on the domain pages as additional context. They are not findings.'
  }
  return COPY.indiaToday.standfirst
}

function DecadesPage({ page, onPage }) {
  const [domainId, setDomainId] = useState(DECADES_DOMAINS[0].id)
  const domain = DECADES_DOMAINS.find((row) => row.id === domainId) || DECADES_DOMAINS[0]
  const items = useMemo(() => decadesItemsFor(domain.id), [domain.id])
  const clusters = useMemo(() => decadesClusters(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const item = items.find((row) => row.id === activeId) || items[0]

  function openDomain(next) {
    const first = decadesItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
  }

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">Section 3 · FY2005–14 versus FY2015–24</p>
          <h1>{DECADES_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {DECADES_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{decadesItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{DECADES_COPY.standfirst}</p>
      </header>

      <main className="stage">
        <IndexShell label={domain.label} current={item.short} charts>
          {clusters.map((cluster) => (
            <div key={cluster.name} className="index-cluster">
              <p className="index-cluster-name">{cluster.name}</p>
              {cluster.items.map((row) => (
                <button
                  key={row.id}
                  type="button"
                  className={row.id === item.id ? 'is-active' : undefined}
                  aria-current={row.id === item.id ? 'true' : undefined}
                  onClick={() => setActiveId(row.id)}
                >
                  <span>{row.short}</span>
                  <em>{row.label}</em>
                </button>
              ))}
            </div>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main">
            <p className="plot-kicker">{item.cluster}</p>
            <h2 className="plot-title">{item.title}</h2>
            <DecadeCanvas item={item} />
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-context">
                <h3>How to interpret 2014</h3>
                <p>{DECADES_COPY.interpret2014}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>No overall score</h3>
                <p>{DECADES_COPY.noScore}</p>
              </article>
              <article className="rule-card rule-excluded">
                <h3>COVID sits in one period</h3>
                <p>{DECADES_COPY.covid}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>What this cannot show</h3>
                <p>{DECADES_COPY.selection}</p>
              </article>
              <dl className="decade-counts">
                {DECADES_COUNTS.map(([label, count]) => (
                  <div key={label}><dt>{label}</dt><dd>{count}</dd></div>
                ))}
              </dl>
              <p className="rule-card-note">{DECADES_COPY.countsNote}</p>
              {domain.id === 'governance' && (
                <>
                  <p className="rule-card-note">
                    Published decade averages: {WGI_DIRECTION_COUNTS.higher} higher · {WGI_DIRECTION_COUNTS.similar} broadly similar · {WGI_DIRECTION_COUNTS.lower} lower. These are counts, not a composite governance score. The admitted World Bank series currently ends in 2024.
                  </p>
                  <div className="glance-wrap">
                    <table className="glance">
                      <thead>
                        <tr>
                          <th>Dimension</th>
                          <th>2005–14</th>
                          <th>2015–24</th>
                          <th>Change</th>
                          <th>Pattern</th>
                        </tr>
                      </thead>
                      <tbody>
                        {WGI_GLANCE.map((metric) => (
                          <tr key={metric.id}>
                            <th scope="row">{metric.name.replace('WGI: ', '')}</th>
                            <td>{fmt(metric.earlier.statistic)}</td>
                            <td>{fmt(metric.later.statistic)}</td>
                            <td>{metric.delta > 0 ? '+' : ''}{fmt(metric.delta)}</td>
                              <td>{WGI_PRESENTATION[metric.id].pattern}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
              {domain.id === 'peers' && PEER_FAMILY_RULE && (
                <p className="rule-card-note">{PEER_FAMILY_RULE}</p>
              )}
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">Period comparison · not a question finding</p>
          <h2>{item.title}</h2>
          <p className={`label-pill${item.comparisonLabel === 'Not sufficiently comparable' ? ' is-na' : ''}`}>{item.label}</p>
          {item.explainer && (
            <section className="ticket ticket-what">
              <h3>What this measures</h3>
              <p>{item.explainer}</p>
            </section>
          )}
          {item.metric && (
            <section className="ticket ticket-how">
              <h3>How the comparison is made</h3>
              <p>
                {item.metric.basis === 'FY' ? 'Fiscal years' : 'Calendar years'}
                {' · '}{item.metric.classification}
                {item.metric.unit ? ` · ${item.metric.unit.replaceAll('_', ' ')}` : ''}
                {item.metric.desirable_direction
                  ? `. Desirable direction: ${item.metric.desirable_direction}.`
                  : '. No desirable direction is declared — neither higher nor lower is inherently better.'}
              </p>
            </section>
          )}
          {item.wgi && (
            <section className="ticket ticket-shape">
              <h3>What this means</h3>
              <p><strong>{item.wgi.headline}</strong> {item.wgi.support}</p>
            </section>
          )}
          {item.wgi && (
            <section className="ticket ticket-note">
              <h3>Pattern over time</h3>
              <p>{item.wgi.trend}. {wgiConsistencyText(item.metric)}</p>
            </section>
          )}
          {item.metric?.sensitivity_ex_covid && (
            <section className={`ticket ${item.metric.label_changes_ex_covid ? 'ticket-care' : 'ticket-note'}`}>
              <h3>Excluding FY2021–FY2022 (COVID)</h3>
              <p>
                Later period {fmt(item.metric.sensitivity_ex_covid.later_statistic)}, difference {item.metric.sensitivity_ex_covid.delta > 0 ? '+' : ''}{fmt(item.metric.sensitivity_ex_covid.delta)} → {item.metric.sensitivity_ex_covid.label}
                {item.metric.label_changes_ex_covid ? ' — this changes the answer, so both are published.' : ''}
              </p>
            </section>
          )}
          {item.metric?.sensitivity_documented_one_offs && (
            <section className={`ticket ${item.metric.label_changes_excluding_one_offs ? 'ticket-care' : 'ticket-note'}`}>
              <h3>Excluding {item.metric.sensitivity_documented_one_offs.excluded_years.join(' and ')}</h3>
              <p>
                {item.metric.sensitivity_documented_one_offs.reason}. Earlier period {fmt(item.metric.sensitivity_documented_one_offs.earlier_statistic)}, difference {item.metric.sensitivity_documented_one_offs.delta > 0 ? '+' : ''}{fmt(item.metric.sensitivity_documented_one_offs.delta)} → {item.metric.sensitivity_documented_one_offs.label}
              </p>
            </section>
          )}
          {item.metric?.recent_update?.length > 0 && (
            <section className="ticket ticket-earlier">
              <h3>Latest available, outside the decade averages</h3>
              <p>
                {item.metric.recent_update.map((row) => `${row.period} ${fmt(row.value)}`).join(' · ')}
                {item.metric.recent_update_assessment
                  ? `. Latest movement: ${item.metric.recent_update_assessment.classification} (${item.metric.recent_update_assessment.from.period} ${fmt(item.metric.recent_update_assessment.from.value)} → ${item.metric.recent_update_assessment.to.period} ${fmt(item.metric.recent_update_assessment.to.value)}). This is a two-observation update, not a fitted trend or a change to the two-decade result.`
                  : ''}
              </p>
            </section>
          )}
          {item.kind === 'wgi' && item.metric.anchor_uncertainty && (
            <section className="ticket ticket-gap">
              <h3>Annual uncertainty</h3>
              <p>
                The shaded area is the World Bank’s published 90% confidence interval around each annual score. It is not a confidence interval for the decade average.
                {item.metric.anchor_uncertainty.intervals_overlap
                  ? ' The published 2014 and 2024 annual intervals overlap, so those two individual years are not clearly separated. That check does not invalidate the full two-decade pattern.'
                  : ''}
              </p>
            </section>
          )}
          {item.metric?.reading && (
            <section className="ticket ticket-note">
              <h3>How to read the peer gap</h3>
              <p>{item.metric.reading}</p>
            </section>
          )}
          {item.metric?.uncertainty_qualification && item.kind !== 'wgi' && (
            <section className="ticket ticket-gap">
              <h3>Uncertainty</h3>
              <p>{item.metric.uncertainty_qualification}</p>
            </section>
          )}
          {item.notes?.map((note) => (
            <section className="ticket ticket-note" key={note}>
              <h3>Note</h3>
              <p>{note}</p>
            </section>
          ))}
        </article>
      </main>
    </Shell>
  )
}

function DecadeCanvas({ item }) {
  const metric = item.metric
  const isPeer = item.kind === 'peer'
  const e = metric.earlier
  const l = metric.later
  const comparable = metric.label !== 'Not sufficiently comparable'
  return (
    <div className="result-board">
      {item.kind === 'wgi' ? (
        <div className="result-figures">
          <div>
            <span>2005–14 average</span>
            <strong>{fmt(e.statistic)}</strong>
          </div>
          <div>
            <span>2015–24 average</span>
            <strong>{fmt(l.statistic)}</strong>
          </div>
          <div>
            <span>Difference</span>
            <strong>{metric.delta > 0 ? '+' : ''}{fmt(metric.delta)}</strong>
            <small>later minus earlier</small>
          </div>
        </div>
      ) : (
        <div className="result-figures">
          <div>
            <span>FY2005–FY2014</span>
            <strong>{fmt(isPeer ? e.india_minus_peer_median : e.statistic)}</strong>
            <small>{isPeer ? `India mean ${fmt(e.india_mean)} vs peer median mean ${fmt(e.peer_median_mean)}` : `${e.n_years} of 10 years`}</small>
          </div>
          <div>
            <span>FY2015–FY2024</span>
            <strong>{fmt(isPeer ? l.india_minus_peer_median : l.statistic)}</strong>
            <small>{isPeer ? `India mean ${fmt(l.india_mean)} vs peer median mean ${fmt(l.peer_median_mean)}` : `${l.n_years} of 10 years`}</small>
          </div>
          <div>
            <span>Difference</span>
            <strong>{metric.delta > 0 ? '+' : ''}{fmt(metric.delta)}</strong>
            <small>later minus earlier</small>
          </div>
        </div>
      )}
      <p className={`label-pill${comparable ? '' : ' is-na'}`}>{item.label}</p>
      {item.kind !== 'wgi' && (
        <p className={`bottom-line${comparable ? '' : ' is-na'}`}>{decadesConclusion(metric)}</p>
      )}
      {item.kind === 'wgi' && (
        <p className="bottom-line">{item.wgi.headline}</p>
      )}
      <TwoDecadesTrend metric={metric} />
      <p className="chart-caption">
        {item.kind === 'wgi'
          ? 'The line shows the annual score. The shaded area is the published 90% uncertainty range for each year. Dotted lines are the two period averages.'
          : isPeer
            ? 'Each point is one year. The solid line is India, the dashed line the middle of the peer group, and the shaded band the earlier decade.'
            : 'Each point is one year’s value; the shaded band is the earlier decade (FY2005–14).'}
      </p>
    </div>
  )
}

function WorldPage({ page, onPage }) {
  const [domainId, setDomainId] = useState(WORLD_DOMAINS[0].id)
  const domain = WORLD_DOMAINS.find((row) => row.id === domainId) || WORLD_DOMAINS[0]
  const items = useMemo(() => worldItemsFor(domain.id), [domain.id])
  const [activeId, setActiveId] = useState(items[0].id)
  const [selected, setSelected] = useState(DEFAULT_ISOS)
  const [listFilter, setListFilter] = useState('all')
  const [view, setView] = useState('chart')
  const [span, setSpan] = useState('recent')
  const item = items.find((row) => row.id === activeId) || items[0]
  const present = useMemo(() => availableIsos(item), [item])
  const choices = useMemo(
    () => (listFilter === 'lmic' ? present.filter(isLmic) : present),
    [listFilter, present],
  )
  const drawn = selected.filter((iso) => present.some((row) => row.iso === iso))
  // Each measure runs back as far as its own publisher goes and no further:
  // 1961 for World Bank GDP growth, 1980 for the IMF series, 1996 for the
  // governance scores, 1861 for India's government revenue. Nothing is clipped
  // to a year they share, because a common floor would throw away most of the
  // record to make the measures look alike.
  const spanned = useMemo(() => {
    if (span === 'full') return item
    const series = {}
    for (const [iso, points] of Object.entries(item.series)) {
      const kept = points.filter(([year]) => year >= WORLD_RECENT_FROM)
      if (kept.length) series[iso] = kept
    }
    return { ...item, series }
  }, [item, span])
  const earliest = useMemo(() => {
    const years = drawn.flatMap((iso) => (item.series[iso] || []).map(([year]) => year))
    return years.length ? Math.min(...years) : null
  }, [item, drawn])
  const chartNames = useMemo(
    () => Object.fromEntries(selected.map((iso) => [iso, displayName(iso, COUNTRY_NAME)])),
    [selected],
  )

  function openDomain(next) {
    const first = worldItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
  }

  function toggle(iso) {
    setSelected((current) => (
      current.includes(iso) ? current.filter((code) => code !== iso) : [...current, iso]
    ))
  }

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{WORLD_COPY.eyebrow}</p>
          <h1>{WORLD_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {WORLD_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{worldItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{WORLD_COPY.standfirst}</p>
      </header>

      <main className="stage">
        <IndexShell label={domain.label} current={item.short} charts>
          {items.map((row) => (
            <button
              key={row.id}
              type="button"
              className={row.id === item.id ? 'is-active' : undefined}
              aria-current={row.id === item.id ? 'true' : undefined}
              onClick={() => setActiveId(row.id)}
            >
              <span>{row.short}</span>
              <em>{row.unit}</em>
            </button>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main is-world">
            <div className="world-board">
              <div className="world-picker">
                <div className="world-picker-row">
                  <div className="world-presets" role="group" aria-label="Filter the country list">
                    <button type="button" aria-pressed={listFilter === 'all'} onClick={() => setListFilter('all')}>
                      All
                    </button>
                    <button type="button" aria-pressed={listFilter === 'lmic'} onClick={() => setListFilter('lmic')}>
                      LMIC
                    </button>
                  </div>
                  <CountrySearch
                    item={item}
                    choices={choices}
                    listFilter={listFilter}
                    selected={selected}
                    onToggle={toggle}
                  />
                </div>
                <div className="country-chips" aria-label="On the chart">
                  {selected.map((iso) => {
                    const missing = !present.some((row) => row.iso === iso)
                    return (
                      <button
                        key={iso}
                        type="button"
                        className={`country-chip${iso === 'IND' ? ' is-india' : ''}${iso === 'XN' ? ' is-avg' : ''}${missing ? ' is-missing' : ''}`}
                        onClick={() => toggle(iso)}
                        title={missing ? `${COUNTRY_NAME[iso]} has no points on this measure` : `Remove ${COUNTRY_NAME[iso]}`}
                      >
                        {displayName(iso, COUNTRY_NAME)}
                        <span aria-hidden="true">×</span>
                      </button>
                    )
                  })}
                </div>
              </div>
              <div className="world-plot">
                <div className="world-plot-head">
                  <p className="world-measure">
                    {item.title}
                    <span>{item.unit}</span>
                  </p>
                  <div className="world-controls">
                    <div className="world-view" role="group" aria-label="How far back">
                      <button type="button" aria-pressed={span === 'recent'} onClick={() => setSpan('recent')}>
                        {`From ${WORLD_RECENT_FROM}`}
                      </button>
                      <button
                        type="button"
                        aria-pressed={span === 'full'}
                        onClick={() => setSpan('full')}
                        title={earliest ? `This measure begins in ${earliest}` : undefined}
                      >
                        {earliest && earliest < WORLD_RECENT_FROM ? `Back to ${earliest}` : 'Full record'}
                      </button>
                    </div>
                    <div className="world-view" role="group" aria-label="Chart or play">
                      <button type="button" aria-pressed={view === 'chart'} onClick={() => setView('chart')}>
                        Chart
                      </button>
                      <button type="button" aria-pressed={view === 'play'} onClick={() => setView('play')}>
                        Play
                      </button>
                    </div>
                  </div>
                </div>
                {view === 'play'
                  ? <WorldPlay item={spanned} selected={drawn} names={chartNames} />
                  : <WorldLines item={spanned} selected={drawn} names={chartNames} />}
              </div>
            </div>
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-context">
                <h3>Named peers stay named</h3>
                <p>{WORLD_COPY.peers}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>What LMIC means</h3>
                <p>{LMIC.definition} {LMIC.namedOutside}</p>
                <p className="rule-card-note">{LMIC.source}.</p>
              </article>
              <article className="rule-card rule-excluded">
                <h3>Nothing here is scored</h3>
                <p>{WORLD_COPY.noVerdict}</p>
              </article>
              <article className="rule-card rule-context">
                <h3>Play</h3>
                <p>{WORLD_COPY.play}</p>
              </article>
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">International series · not a finding</p>
          <h2>{item.title}</h2>
          <p className="official-name">{item.officialName}</p>
          {item.definition && (
            <section className="ticket ticket-what">
              <h3>What this measures</h3>
              <p>{item.definition}</p>
            </section>
          )}
          <section className="ticket ticket-how">
            <h3>How it is measured</h3>
            <p>
              {item.unit}
              {item.scaleNote ? ` ${item.scaleNote}` : ''}
              {item.compiledBy ? ` Compiled by ${item.compiledBy}.` : ''}
            </p>
          </section>
          <section className="ticket ticket-note">
            <h3>Source</h3>
            <p>{item.dataset}. Pulled {WORLD_FETCHED} from the publisher, not recomputed here.</p>
          </section>
          <section className="ticket ticket-shape">
            <h3>On the chart</h3>
            <p>
              {drawn.length} {drawn.length === 1 ? 'country' : 'countries'} of {present.length} with published points on this measure.
              {selected.length - drawn.length > 0
                ? ` ${selected.length - drawn.length} selected ${selected.length - drawn.length === 1 ? 'country has' : 'countries have'} no published points here.`
                : ''}
              Play draws those same published annual points forward through time; a missing year stays empty.
            </p>
          </section>
        </article>
      </main>
    </Shell>
  )
}

function StatesPage({ page, onPage }) {
  const [domainId, setDomainId] = useState(STATE_DOMAINS[0].id)
  const domain = STATE_DOMAINS.find((row) => row.id === domainId) || STATE_DOMAINS[0]
  const items = useMemo(() => stateItemsFor(domain.id), [domain.id])
  const clusters = useMemo(() => stateClusters(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const [vintage, setVintage] = useState('latest')
  const [view, setView] = useState('map')
  const [sort, setSort] = useState({ key: 'latest', dir: 'asc' })
  const [selectedNames, setSelectedNames] = useState([])
  const [mapNote, setMapNote] = useState(null)
  const [month, setMonth] = useState(null)
  const baseItem = items.find((row) => row.id === activeId) || items[0]
  // Measures published every month offer every month, not two of them. The map
  // can only colour one number per shape, so the month control is how the whole
  // record is reachable; the earlier vintage stays the first month the source
  // ever published, which is what the comparison is against.
  const months = baseItem.months || null
  const activeMonth = months
    ? (months.some(([id]) => id === month) ? month : months[0][0])
    : null
  const item = months
    ? { ...baseItem, latestLabel: months.find(([id]) => id === activeMonth)[1] }
    : baseItem
  const reading = useMemo(() => stateReadingOf(item, activeMonth), [item, activeMonth])
  const vintages = vintagesOf(item)
  const activeVintage = vintages.some((row) => row.id === vintage) ? vintage : 'latest'
  const currentVintage = vintages.find((row) => row.id === activeVintage) || vintages[0]
  const scale = useMemo(() => scaleOf(reading.rows, activeVintage), [reading, activeVintage])
  const paint = useMemo(() => mapPaint(reading.rows, activeVintage, scale), [reading, activeVintage, scale])
  const stops = useMemo(() => colourStops(scale), [scale])
  const selectedRows = reading.rows.filter((row) => selectedNames.includes(row.state))
  const selectedMapId = selectedRows.length === 1 ? mapIdFor(selectedRows[0].state) : (
    selectedRows.length > 1 ? mapIdFor(selectedRows[0].state) : null
  )
  const hoverTips = useMemo(() => {
    const grouped = new Map()
    for (const row of reading.rows) {
      const id = mapIdFor(row.state)
      const list = grouped.get(id) || []
      list.push(row)
      grouped.set(id, list)
    }
    const tips = {}
    for (const [id, list] of grouped) {
      tips[id] = {
        name: list.map((row) => row.state).join(' / '),
        value: list
          .map((row) => (
            list.length > 1
              ? `${row.state}: ${formatStateValue(item, valueOn(row, activeVintage))}`
              : formatStateValue(item, valueOn(row, activeVintage))
          ))
          .join(' · '),
      }
    }
    return tips
  }, [reading, item, activeVintage])

  const tableRows = useMemo(() => {
    const rows = [...reading.rows]
    const dir = sort.dir === 'asc' ? 1 : -1
    rows.sort((a, b) => {
      if (sort.key === 'state') return dir * a.state.localeCompare(b.state)
      const av = valueOn(a, sort.key)
      const bv = valueOn(b, sort.key)
      if (av == null && bv == null) return a.state.localeCompare(b.state)
      if (av == null) return 1
      if (bv == null) return -1
      if (av === bv) return a.state.localeCompare(b.state)
      return dir * (av - bv)
    })
    return rows
  }, [reading, sort])

  function toggleSort(key) {
    setSort((current) => (
      current.key === key
        ? { key, dir: current.dir === 'asc' ? 'desc' : 'asc' }
        : { key, dir: key === 'state' ? 'asc' : (item.desirable === 'lower' ? 'asc' : 'desc') }
    ))
  }

  function pickTable(name) {
    setSelectedNames(selectedNames.length === 1 && selectedNames[0] === name ? [] : [name])
    setMapNote(null)
  }

  function openDomain(next) {
    const first = stateItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
    setVintage('latest')
    setView('map')
    setSort({ key: 'latest', dir: first.desirable === 'higher' ? 'desc' : 'asc' })
    setSelectedNames([])
    setMapNote(null)
  }

  function openItem(next) {
    setActiveId(next.id)
    setVintage('latest')
    setSort({ key: 'latest', dir: next.desirable === 'higher' ? 'desc' : 'asc' })
    setSelectedNames([])
    setMapNote(null)
  }

  function pickMap(shape) {
    if (!shape) {
      setSelectedNames([])
      setMapNote(null)
      return
    }
    const matches = rowsForMapId(reading.rows, shape.id)
    if (!matches.length) {
      setSelectedNames([])
      setMapNote(
        item.kind === 'srs-compare'
          ? `${shape.name} is not in this comparison. The publisher keeps Andhra Pradesh/Telangana and Jammu & Kashmir/Ladakh in the table but excludes them where boundaries changed.`
          : `No published row for ${shape.name} on this measure.`,
      )
      return
    }
    const names = matches.map((row) => row.state)
    const same = names.length === selectedNames.length && names.every((name) => selectedNames.includes(name))
    setSelectedNames(same ? [] : names)
    setMapNote(
      matches.length > 1
        ? `${shape.name} is one outline covering ${names.join(' and ')} in the published table.`
        : null,
    )
  }

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{STATE_COPY.eyebrow}</p>
          <h1>{STATE_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {STATE_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{stateItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{STATE_COPY.standfirst}</p>
      </header>

      <main className="stage">
        <IndexShell
          label={domain.label}
          current={item.short}
          figure={selectedRows.length
            ? {
              value: selectedRows
                .map((row) => formatStateValue(item, valueOn(row, activeVintage)))
                .join(' · '),
              unit: item.unit,
            }
            : null}
          charts
        >
          {clusters.map((cluster) => (
            <div key={cluster.name} className="index-cluster">
              <p className="index-cluster-name">{cluster.name}</p>
              {cluster.items.map((row) => (
                <button
                  key={row.id}
                  type="button"
                  className={row.id === item.id ? 'is-active' : undefined}
                  aria-current={row.id === item.id ? 'true' : undefined}
                  onClick={() => openItem(row)}
                >
                  <span>{row.short}</span>
                  <em>{row.unit}</em>
                </button>
              ))}
            </div>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main is-states">
            <div className="states-tools">
              <div className="variants" role="group" aria-label="Canvas view">
                <button type="button" aria-pressed={view === 'map'} onClick={() => setView('map')}>Map</button>
                <button type="button" aria-pressed={view === 'table'} onClick={() => setView('table')}>Table</button>
              </div>
              {months && (
                <label className="select-label">Published month
                  <select value={activeMonth} onChange={(event) => setMonth(event.target.value)}>
                    {months.map(([id, label]) => (
                      <option key={id} value={id}>{label}</option>
                    ))}
                  </select>
                </label>
              )}
              <div className="variants" role="group" aria-label="Published vintage">
                {vintages.map((row) => (
                  <button
                    key={row.id}
                    type="button"
                    aria-pressed={row.id === activeVintage}
                    onClick={() => setVintage(row.id)}
                  >
                    {row.id === 'latest' ? `${row.label} · latest` : row.label}
                  </button>
                ))}
              </div>
            </div>
            {view === 'table' ? (
              <StateTable
                item={item}
                rows={tableRows}
                national={reading.national}
                selectedNames={selectedNames}
                sort={sort}
                onSort={toggleSort}
                onSelect={pickTable}
              />
            ) : (
              <div className="states-stage">
                <IndiaMap
                  mode="values"
                  fills={paint.fills}
                  kinds={paint.kind}
                  selectedId={selectedMapId}
                  onSelect={pickMap}
                  hoverTips={hoverTips}
                />
                {scale && (
                  <div className="state-scale" aria-label="Colour scale for the published figure">
                    <span>{formatStateValue(item, scale.min)}</span>
                    <div
                      className="state-scale-bar"
                      style={{ background: `linear-gradient(90deg, ${stops.join(', ')})` }}
                    />
                    <span>{formatStateValue(item, scale.max)}</span>
                  </div>
                )}
              </div>
            )}
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-role">
                <h3>Spread, not judgement</h3>
                <p>{STATE_COPY.role}</p>
              </article>
              <article className="rule-card rule-context">
                <h3>The map shows a published figure, not people</h3>
                <p>
                  Each state is coloured by its published value for the year on the toggle. Large states are not more people. A missing or hatched shape means this vintage has no comparable published row.
                </p>
              </article>
              <article className="rule-card rule-excluded">
                <h3>What is not shown</h3>
                <p>{STATE_COPY.excluded}</p>
              </article>
              <article className="rule-card rule-context">
                <h3>{STATE_COPY.boundaryTitle}</h3>
                <p>{STATE_COPY.boundaryIntro} {STATE_COPY.whyLimited}</p>
              </article>
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">State spread · not a finding</p>
          <h2>{item.title}</h2>
          {selectedRows.length === 1 ? (
            <p className="figure">
              <b>{formatStateValue(item, valueOn(selectedRows[0], activeVintage))}</b>
              <span>{item.unit}</span>
            </p>
          ) : selectedRows.length > 1 ? (
            <p className="figure">
              <b>{selectedRows.map((row) => formatStateValue(item, valueOn(row, activeVintage))).join(' · ')}</b>
              <span>{item.unit}</span>
            </p>
          ) : (
            <p className="place-note">Click a state on the map to read its {currentVintage.label} figure.</p>
          )}
          {selectedRows.length > 0 ? (
            <section className="ticket ticket-how">
              <h3>{selectedRows.map((row) => row.state).join(' and ')}</h3>
              {selectedRows.map((row) => (
                <p key={row.state}>
                  {selectedRows.length > 1 ? `${row.state}. ` : ''}
                  {item.firstLabel ? `${item.firstLabel}: ${formatStateValue(item, row.first)}. ` : ''}
                  {item.latestLabel}: {formatStateValue(item, row.latest)}.
                </p>
              ))}
            </section>
          ) : null}
          {mapNote && (
            <p className="place-note">{mapNote}</p>
          )}
          <section className="ticket ticket-what">
            <h3>What this measures</h3>
            <p>{item.what}</p>
          </section>
          <section className="ticket ticket-how">
            <h3>How it is measured</h3>
            <p>{item.how}</p>
          </section>
          {(reading.national.first != null || reading.national.latest != null) && (
          <section className="ticket ticket-anchor">
            <h3>All India (reference)</h3>
            <p>
              {item.firstLabel ? `${item.firstLabel}: ${formatStateValue(item, reading.national.first)}. ` : ''}
              {item.latestLabel}: {formatStateValue(item, reading.national.latest)}.
              The national figure is a reference, not a state on the map.
            </p>
          </section>
          )}
          <section className="ticket ticket-note">
            <h3>Limits</h3>
            <p>{item.note}</p>
          </section>
        </article>
      </main>
    </Shell>
  )
}

function StateTable({ item, rows, national, selectedNames, sort, onSort, onSelect }) {
  const mark = (key) => (sort.key === key ? (sort.dir === 'asc' ? ' ↑' : ' ↓') : '')
  return (
    <div className="state-table-wrap">
      <table className="state-table">
        <thead>
          <tr>
            <th>
              <button type="button" onClick={() => onSort('state')}>State{mark('state')}</button>
            </th>
            {item.firstLabel && (
              <th>
                <button type="button" onClick={() => onSort('first')}>{item.firstLabel}{mark('first')}</button>
              </th>
            )}
            <th>
              <button type="button" onClick={() => onSort('latest')}>{item.latestLabel}{mark('latest')}</button>
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={row.state}
              className={selectedNames.includes(row.state) ? 'is-selected' : undefined}
              onClick={() => onSelect(row.state)}
            >
              <td>{row.state}</td>
              {item.firstLabel && <td>{formatStateValue(item, row.first)}</td>}
              <td>{formatStateValue(item, row.latest)}</td>
            </tr>
          ))}
        </tbody>
        {national.first != null || national.latest != null ? (
        <tfoot>
          <tr>
            <td>All India (reference)</td>
            {item.firstLabel && <td>{formatStateValue(item, national.first)}</td>}
            <td>{formatStateValue(item, national.latest)}</td>
          </tr>
        </tfoot>
        ) : null}
      </table>
    </div>
  )
}

function FindingsPage({ page, onPage }) {
  const [domainId, setDomainId] = useState(FINDINGS_DOMAINS[0].id)
  const domain = FINDINGS_DOMAINS.find((row) => row.id === domainId) || FINDINGS_DOMAINS[0]
  const items = useMemo(() => findingsItemsFor(domain.id), [domain.id])
  const clusters = useMemo(() => findingsClusters(items), [items])
  const [activeId, setActiveId] = useState(items[0]?.id || null)
  const item = items.find((row) => row.id === activeId) || items[0]

  function openDomain(next) {
    const first = findingsItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first?.id || null)
  }

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{FINDINGS_COPY.eyebrow}</p>
          <h1>{FINDINGS_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {FINDINGS_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{findingsItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{FINDINGS_COPY.standfirst}</p>
      </header>

      <main className="stage">
        <IndexShell label={domain.label} current={item.short} charts>
          {clusters.map((cluster) => (
            <div key={cluster.name} className="index-cluster">
              <p className="index-cluster-name">{cluster.name}</p>
              {cluster.items.map((row) => (
                <button
                  key={row.id}
                  type="button"
                  className={row.id === item.id ? 'is-active' : undefined}
                  aria-current={row.id === item.id ? 'true' : undefined}
                  onClick={() => setActiveId(row.id)}
                >
                  <span>{row.short}</span>
                  <em>{row.verdictLabel}</em>
                </button>
              ))}
            </div>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className={`plot-main is-finding is-${item.tone}`}>
            <article className="finding-plate">
              <h2>{item.title}</h2>
              {item.headline && (
                <p className="finding-number">
                  <b>{item.headline.value}</b>
                  <span>{item.headline.label}</span>
                </p>
              )}
              <p className="finding-result">{item.result}</p>
            </article>
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-role">
                <h3>Only this page states a finding</h3>
                <p>{FINDINGS_COPY.onlyHere}</p>
              </article>
              <article className="rule-card rule-context">
                <h3>What these findings do not say</h3>
                <p>{FINDINGS_COPY.attribution}</p>
              </article>
              <dl className="decade-counts finding-counts">
                {FINDINGS_COUNTS.map(([label, count]) => (
                  <div key={label}><dt>{label}</dt><dd>{count}</dd></div>
                ))}
              </dl>
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">{item.cluster}</p>
          <h2>{item.title}</h2>
          <p className={`label-pill is-${item.tone}`}>{item.verdictLabel}</p>
          {item.conclusion && <p className="bottom-line">{item.conclusion}</p>}
          {item.what && (
            <section className="ticket ticket-what">
              <h3>What this measures</h3>
              <p>{item.what}</p>
            </section>
          )}
          {item.lookingFor && (
            <section className="ticket ticket-how">
              <h3>What the test looks for</h3>
              <p>{item.lookingFor}</p>
            </section>
          )}
          {item.why && (
            <section className="ticket ticket-shape">
              <h3>Why it matters</h3>
              <p>{item.why}</p>
            </section>
          )}
          {item.baseline && (
            <section className="ticket ticket-earlier">
              <h3>Compared with</h3>
              <p>{item.baseline}</p>
            </section>
          )}
          {item.headline && (
            <section className="ticket ticket-note">
              <h3>The number</h3>
              <p><strong>{item.headline.value}</strong> — {item.headline.label}{item.headline.unit ? ` (${item.headline.unit})` : ''}.</p>
            </section>
          )}
          {item.counter && (
            <section className="ticket ticket-care">
              <h3>Read it alongside</h3>
              <p><strong>{item.counter.value}</strong> — {item.counter.label}{item.counter.note ? `. ${item.counter.note}` : ''}</p>
            </section>
          )}
          {item.comparison && (
            <section className="ticket ticket-note">
              <h3>Kind of comparison</h3>
              <p><strong>{item.comparison.short}.</strong> {item.comparison.detail}</p>
            </section>
          )}
          {item.confidence && (
            <section className="ticket ticket-note">
              <h3>Confidence</h3>
              <p>{item.confidence}. This is a statement about the kinds of source behind the finding, not a second finding.</p>
            </section>
          )}
          {!item.computed && item.missing.length > 0 && (
            <section className="ticket ticket-gap">
              <h3>What is still needed</h3>
              <p>The available figures do not form a complete, comparable test. Still needed: {item.missing.join('; ')}.</p>
            </section>
          )}
          {!item.robust && (
            <section className="ticket ticket-care">
              <h3>Depends on method</h3>
              <p>
                Tested another registered way, this question reads differently.
                {item.alternatives.map((row) => (
                  ` ${row.label}${row.statistic ? ` (${row.statistic})` : ''} would read: ${row.verdict}.`
                )).join('')}
              </p>
            </section>
          )}
          {item.provisional && (
            <section className="ticket ticket-note">
              <h3>Provisional</h3>
              <p>{item.provisional}</p>
            </section>
          )}
        </article>
      </main>
    </Shell>
  )
}

function MethodPage({ page, onPage }) {
  const [pillar, setPillar] = useState('all')
  const [query, setQuery] = useState('')
  const groups = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return CATALOG_GROUPS
      .filter((group) => pillar === 'all' || group.id === pillar)
      .map((group) => ({
        ...group,
        items: group.items.filter((item) => {
          if (!needle) return true
          return [item.name, item.source, item.series_id, item.last_updated]
            .join(' ')
            .toLowerCase()
            .includes(needle)
        }),
      }))
      .filter((group) => group.items.length)
  }, [pillar, query])
  const visibleCount = groups.reduce((n, group) => n + group.items.length, 0)

  function jump(id) {
    document.getElementById(`method-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <Shell article>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{METHOD_COPY.eyebrow}</p>
          <h1>{METHOD_COPY.title}</h1>
        </div>
        <p className="standfirst">{METHOD_COPY.standfirst}</p>
      </header>

      <main className="method-page">
        <nav className="method-toc" aria-label="On this page">
          {METHOD_COPY.toc.map(([id, label]) => (
            <button key={id} type="button" onClick={() => jump(id)}>{label}</button>
          ))}
        </nav>

        <article className="method-article">
          <section id="method-made" className="method-block">
            <p className="kicker">Process</p>
            <h2>How a finding is made</h2>
            <p>{METHOD_COPY.madeIntro}</p>
            <ol className="method-steps">
              {METHOD_COPY.steps.map(([title, detail], index) => (
                <li key={title}>
                  <span>{String(index + 1).padStart(2, '0')}</span>
                  <div>
                    <strong>{title}</strong>
                    <p>{detail}</p>
                  </div>
                </li>
              ))}
            </ol>
            <h3>What a question has to clear</h3>
            <div className="method-grid">
              {METHOD_COPY.criteria.map(([title, detail]) => (
                <div key={title}>
                  <strong>{title}</strong>
                  <p>{detail}</p>
                </div>
              ))}
            </div>
            <h3>What the five areas currently cover</h3>
            <div className="table-wrap">
              <table className="method-table">
                <thead>
                  <tr><th>Area</th><th>Intended</th><th>Currently covered</th></tr>
                </thead>
                <tbody>
                  {METHOD_COPY.coverage.map(([area, intended, covered]) => (
                    <tr key={area}>
                      <td>{area}</td>
                      <td>{intended}</td>
                      <td>{covered}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <article className="method-callout">
              <h3>{METHOD_COPY.owners.title}</h3>
              <p>{METHOD_COPY.owners.body}</p>
              <p>{METHOD_COPY.owners.why}</p>
            </article>
          </section>

          <section id="method-words" className="method-block">
            <p className="kicker">Vocabulary</p>
            <h2>The five words</h2>
            <p>{METHOD_RESULTS.resultsIntro}</p>
            <div className="method-words">
              {RESULT_GUIDE.map((row) => (
                <article key={row.verdict}>
                  <p className="method-word-label">{row.label}</p>
                  <p>{row.meaning}</p>
                </article>
              ))}
            </div>
            <div className="method-split">
              <article>
                <h3>{METHOD_RESULTS.confidence.title}</h3>
                <p>{METHOD_RESULTS.confidence.intro}</p>
                {METHOD_RESULTS.confidence.items.map(([term, detail]) => (
                  <p key={term}><strong>{term}.</strong> {detail}</p>
                ))}
              </article>
              <article>
                <h3>{METHOD_RESULTS.counterMetric.title}</h3>
                <p>{METHOD_RESULTS.counterMetric.body}</p>
                <h3>{METHOD_RESULTS.attribution.title}</h3>
                <p>{METHOD_RESULTS.attribution.body}</p>
              </article>
            </div>
          </section>

          <section id="method-rules" className="method-block">
            <p className="kicker">Safeguards</p>
            <h2>What is never done</h2>
            <p>{EVIDENCE.role}</p>
            <ul className="method-rules">
              {EVIDENCE.boundaries.items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
            <div className="method-grid">
              {METHOD_COPY.safeguards.map(([title, detail]) => (
                <div key={title}>
                  <strong>{title}</strong>
                  <p>{detail}</p>
                </div>
              ))}
            </div>
            <h3>How source quality is described</h3>
            <p>{METHOD_COPY.qualityNote}</p>
            <div className="method-grid">
              {METHOD_COPY.quality.map(([title, detail]) => (
                <div key={title}>
                  <strong>{title}</strong>
                  <p>{detail}</p>
                </div>
              ))}
            </div>
          </section>

          <section id="method-sources" className="method-block">
            <p className="kicker">Register</p>
            <h2>{SERIES_COUNT} documented data series</h2>
            <p>{METHOD_COPY.catalogIntro}</p>
            <div className="method-filters">
              <div className="method-pillars" role="tablist" aria-label="Series by area">
                <button
                  type="button"
                  aria-pressed={pillar === 'all'}
                  onClick={() => setPillar('all')}
                >
                  All <em>{CATALOG.length}</em>
                </button>
                {CATALOG_GROUPS.map((group) => (
                  <button
                    key={group.id}
                    type="button"
                    aria-pressed={pillar === group.id}
                    onClick={() => setPillar(group.id)}
                  >
                    {group.label} <em>{group.items.length}</em>
                  </button>
                ))}
              </div>
              <label className="method-search">
                <span>Search the register</span>
                <input
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Name, publisher or series id"
                />
              </label>
            </div>
            <p className="method-count">{visibleCount} series shown.</p>
            {groups.map((group) => (
              <section key={group.id} className="method-catalog">
                <h3>{group.label}</h3>
                <ul>
                  {group.items.map((item) => (
                    <li key={item.series_id}>
                      <details>
                        <summary>
                          <span>
                            <strong>{item.name}</strong>
                            <em>{item.source}</em>
                          </span>
                          <b>{item.strengthLabel}</b>
                        </summary>
                        <dl>
                          <div><dt>Publisher</dt><dd><a href={item.source_url} target="_blank" rel="noreferrer">{item.source}</a></dd></div>
                          <div><dt>Accessed</dt><dd>{item.access_date}</dd></div>
                          <div><dt>Period</dt><dd>{item.last_updated}{item.reporting_lag ? ` · ${item.reporting_lag}` : ''}</dd></div>
                          <div><dt>Coverage</dt><dd>{item.coverage} · {item.frequency} · {item.fy_or_cy} · {item.unit}</dd></div>
                          <div><dt>Revisions</dt><dd>{item.revision_policy}</dd></div>
                          {item.reconstructed && <div><dt>Assembly</dt><dd>Combined from more than one official file. The underlying figures remain official.</dd></div>}
                        </dl>
                        {item.caveats.length > 0 && (
                          <ul className="method-notes">
                            {item.caveats.map((note) => <li key={note}>{note}</li>)}
                          </ul>
                        )}
                      </details>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </section>

          <section id="method-missing" className="method-block">
            <p className="kicker">Limits</p>
            <h2>What is still missing</h2>
            <p>{EVIDENCE.standfirst}</p>
            <p>{EVIDENCE.role}</p>
            <h3>{EVIDENCE.structural.title}</h3>
            <p>{EVIDENCE.structural.intro}</p>
            <ul className="method-rules">
              {STRUCTURAL_GAPS.map((item) => <li key={item}>{item}</li>)}
            </ul>
            <h3>{EVIDENCE.register.title}</h3>
            <p>{EVIDENCE.register.intro} {OPEN_GAPS.length} entries remain open.</p>
            <ul className="method-gaps">
              {OPEN_GAPS.map((item) => (
                <li key={item.id}>
                  <details>
                    <summary>
                      <strong>{item.label}</strong>
                      <em>{item.source}</em>
                    </summary>
                    <p>{item.reason}</p>
                    <p>No replacement value is estimated. Where this source is required for a question, that question stays open.</p>
                  </details>
                </li>
              ))}
            </ul>
            <details className="method-fold">
              <summary>{EVIDENCE.register.resolvedTitle} ({RESOLVED_GAPS.length})</summary>
              <p>{EVIDENCE.register.resolvedIntro}</p>
              <ul className="method-gaps">
                {RESOLVED_GAPS.map((item) => (
                  <li key={item.id}>
                    <details>
                      <summary>
                        <strong>{item.label}</strong>
                        <em>{item.source}</em>
                      </summary>
                      <p>{item.reason}</p>
                      {item.resolution && <p>{item.resolution}</p>}
                    </details>
                  </li>
                ))}
              </ul>
            </details>
            <details className="method-fold">
              <summary>State comparison, question by question ({STATE_SUPPORTED} of {STATE_ROWS.length} can be compared)</summary>
              <p>{METHOD_COPY.stateIntro}</p>
              <div className="table-wrap">
                <table className="method-table">
                  <thead>
                    <tr><th>Question</th><th>State comparison</th><th>Coverage or reason</th></tr>
                  </thead>
                  <tbody>
                    {STATE_ROWS.map((row) => (
                      <tr key={row.id}>
                        <td>{row.id}</td>
                        <td>{row.supported ? 'Available' : 'Not available'}</td>
                        <td>{row.note}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </section>

          <section id="method-glossary" className="method-block">
            <p className="kicker">Terms</p>
            <h2>Glossary</h2>
            <div className="method-grid">
              {Object.entries(METHOD_GLOSSARY).map(([term, definition]) => (
                <div key={term}>
                  <strong>{term}</strong>
                  <p>{definition}</p>
                </div>
              ))}
            </div>
          </section>
        </article>
      </main>
    </Shell>
  )
}

function LongRecordPage({ page, onPage }) {
  const [activeId, setActiveId] = useState(LONGRUN_ITEMS[0].id)
  const item = LONGRUN_ITEMS.find((row) => row.id === activeId) || LONGRUN_ITEMS[0]
  const spec = item.series

  return (
    <Shell>
      <header className="top">
        <Spine page={page} onPage={onPage} />
        <div className="brand">
          <p className="kicker">{LONGRUN_COPY.eyebrow}</p>
          <h1>{LONGRUN_COPY.title}</h1>
        </div>
        <p className="standfirst">{LONGRUN_COPY.standfirst}</p>
      </header>

      <main className="stage">
        <IndexShell label="Long official series" current={item.short} charts>
          {LONGRUN_ITEMS.map((row) => (
            <button
              key={row.id}
              type="button"
              className={row.id === item.id ? 'is-active' : undefined}
              aria-current={row.id === item.id ? 'true' : undefined}
              onClick={() => setActiveId(row.id)}
            >
              <span>{row.short}</span>
              <em>{row.span}</em>
            </button>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main is-longrun">
            <p className="plot-kicker">{item.source}</p>
            <div className="longrun-plot">
              <LongRecordLines
                rows={spec.rows}
                xKey={spec.xKey}
                lines={spec.lines}
                unit={item.unit}
                log={spec.log}
                gridLeft={spec.gridLeft}
              />
            </div>
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              {LONGRUN_COPY.rules.map(([term, detail]) => (
                <article key={term} className="rule-card rule-context">
                  <h3>{term}</h3>
                  <p>{detail}</p>
                </article>
              ))}
              <article className="rule-card rule-role">
                <h3>The line marked 2005</h3>
                <p>{LONGRUN_COPY.boundaryNote}</p>
              </article>
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">Published values · not a finding</p>
          <h2>{item.title}</h2>
          <p className="place-note">{item.span} · {item.unit}</p>
          <section className="ticket ticket-what">
            <h3>What this measures</h3>
            <p>{item.what}</p>
          </section>
          <section className="ticket ticket-note">
            <h3>How to read the axis</h3>
            <p>{item.note}</p>
          </section>
          <footer className="detail-foot">
            <p>{item.source}</p>
            <p>{LONGRUN_COPY.closing}</p>
          </footer>
        </article>
      </main>
    </Shell>
  )
}

function CountrySearch({ item, choices, listFilter, selected, onToggle }) {
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)
  const root = useRef(null)
  const matches = choices.filter((row) => {
    const hay = `${row.name} ${row.iso}`.toLowerCase()
    return hay.includes(query.trim().toLowerCase())
  })

  useEffect(() => {
    if (!open) return undefined
    function onPointer(event) {
      if (!root.current?.contains(event.target)) {
        setOpen(false)
        setQuery('')
      }
    }
    function onKey(event) {
      if (event.key === 'Escape') {
        setOpen(false)
        setQuery('')
      }
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  return (
    <div className="country-add" ref={root}>
      <input
        value={query}
        onChange={(event) => {
          setQuery(event.target.value)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        placeholder={listFilter === 'lmic' ? 'Add an LMIC country' : 'Add a country'}
        aria-expanded={open}
        aria-controls="country-menu"
        aria-label={`Add a country to ${item.title}`}
      />
      {open && (
        <ul className="country-menu" id="country-menu" role="listbox">
          {matches.map((row) => {
            const on = selected.includes(row.iso)
            return (
              <li key={row.iso}>
                <button
                  type="button"
                  className={on ? 'is-on' : undefined}
                  onClick={() => onToggle(row.iso)}
                >
                  <strong>{row.name}</strong>
                  <em>{groupLabel(row)}</em>
                </button>
              </li>
            )
          })}
          {matches.length === 0 && <li className="country-empty">No match in this series.</li>}
        </ul>
      )}
    </div>
  )
}
