import { useMemo, useState } from 'react'
import IndiaMap from '../IndiaMap.jsx'
import {
  STATE_COPY,
  STATE_DOMAINS,
  formatStateValue,
  mapIdFor,
  mapPaint,
  colourStops,
  rowsForMapId,
  readingOf as stateReadingOf,
  scaleOf,
  stateClusters,
  stateItemsFor,
  valueOn,
  vintagesOf,
} from '../statesModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'

export default function StatesPage() {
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
  // The map shows one month at a time. The earlier value defaults to the first
  // published month.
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
        <Spine />
        <div className="brand">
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
