import { useEffect, useMemo, useRef, useState } from 'react'
import { WorldLines } from '../Chart.jsx'
import { WorldPlay } from '../WorldPlay.jsx'
import {
  COUNTRY_NAME,
  DEFAULT_ISOS,
  LMIC,
  WORLD_COPY,
  WORLD_DOMAINS,
  WORLD_RECENT_FROM,
  availableIsos,
  displayName,
  findMeasure,
  groupLabel,
  isLmic,
  worldItemsFor,
} from '../worldModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'

export default function WorldPage() {
  const [asked] = useState(() => findMeasure(new URLSearchParams(window.location.search).get('measure')))
  const [domainId, setDomainId] = useState(asked?.domain ?? WORLD_DOMAINS[0].id)
  const domain = WORLD_DOMAINS.find((row) => row.id === domainId) || WORLD_DOMAINS[0]
  const items = useMemo(() => worldItemsFor(domain.id), [domain.id])
  const [activeId, setActiveId] = useState(asked?.id ?? items[0].id)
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
  // Each measure starts where its publisher's record starts.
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
        <Spine />
        <div className="brand">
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
                    <span>
                      {item.unit}
                      {item.projectionFrom ? ` · IMF forecasts from ${item.projectionFrom}` : ''}
                    </span>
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
            <p>{item.dataset}. Pulled {item.fetched} from the publisher, not recomputed here.</p>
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
