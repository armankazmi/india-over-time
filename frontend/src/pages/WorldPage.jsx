import { useEffect, useMemo, useRef, useState } from 'react'
import { YEAR_MS, WorldChart } from '../WorldChart.jsx'
import { longDate } from '../dashboardModel.js'
import { Shell, Spine } from '../layout.jsx'
import { Link, navigate, useQuery } from '../router.jsx'
import { measurePath, worldPath } from '../routes.js'
import {
  AVERAGES,
  COUNTRIES,
  COUNTRY_SETS,
  INDIA,
  MOST_COUNTRIES,
  RECENT_FROM,
  WORLD_GROUPS,
  WORLD_MEASURES,
  chartData,
  chosenFrom,
  coloursFor,
  figuresIn,
  formatFigure,
  isAverage,
  measureFor,
  nameOf,
  plainText,
  seriesOf,
} from '../worldModel.js'

// So that "cote" finds Côte d’Ivoire.
const searchable = (text) => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
const WIDE_SCREEN = '(min-width: 761px)'

function useWideScreen() {
  const [wide, setWide] = useState(() => window.matchMedia(WIDE_SCREEN).matches)
  useEffect(() => {
    const screen = window.matchMedia(WIDE_SCREEN)
    const update = () => setWide(screen.matches)
    screen.addEventListener('change', update)
    return () => screen.removeEventListener('change', update)
  }, [])
  return wide
}

// Keeps the last chart on screen until the figures of the next measure arrive.
function useFigures(measure) {
  const [loaded, setLoaded] = useState(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let current = true
    setFailed(false)
    seriesOf(measure.id)
      .then((file) => current && setLoaded({ measure, series: file.series, definition: file.definition }))
      .catch(() => current && setFailed(true))
    return () => { current = false }
  }, [measure])
  return { loaded, failed }
}

function QuestionSelect({ measure, onChange }) {
  return (
    <label className="state-select">
      Question
      <select value={measure.id} onChange={(event) => onChange(event.target.value)}>
        {WORLD_GROUPS.map((group) => (
          <optgroup key={group.id} label={group.label}>
            {WORLD_MEASURES.filter((row) => row.group === group.id).map(({ id, question }) => (
              <option key={id} value={id}>{question}</option>
            ))}
          </optgroup>
        ))}
      </select>
    </label>
  )
}

function AddCountry({ measure, series, chosen, onAdd }) {
  const [text, setText] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const full = chosen.filter((id) => !isAverage(id)).length >= MOST_COUNTRIES
  const typed = searchable(text.trim())
  const found = [...(measure.isTotal ? [] : AVERAGES), ...COUNTRIES]
    .filter(({ id, name }) => id !== INDIA && !chosen.includes(id) && searchable(name).includes(typed))
    .map((row) => ({ ...row, reason: !series[row.id] ? 'no figure' : full && !isAverage(row.id) ? 'remove one first' : '' }))
  const starts = ({ name }) => searchable(name).startsWith(typed)
  const matches = typed ? [...found.filter(starts), ...found.filter((row) => !starts(row))] : found
  const current = Math.min(active, matches.length - 1)

  function show(next) {
    setOpen(true)
    setActive(next)
    document.getElementById(`add-${matches[next]?.id}`)?.scrollIntoView({ block: 'nearest' })
  }

  function add(row) {
    if (!row || row.reason) return
    onAdd(row.id)
    setText('')
    setOpen(false)
    setActive(0)
  }

  function onKeyDown(event) {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key]
    if (step) {
      event.preventDefault()
      show(open ? Math.max(0, Math.min(matches.length - 1, current + step)) : 0)
    } else if (event.key === 'Enter' && open) {
      add(matches[current])
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className="state-select world-add">
      <label htmlFor="add-country">Add a country</label>
      <input
        id="add-country"
        role="combobox"
        autoComplete="off"
        placeholder={full ? 'Remove one to add another' : 'Type a name, such as Japan'}
        value={text}
        aria-expanded={open}
        aria-controls="add-list"
        aria-activedescendant={open && matches.length ? `add-${matches[current].id}` : undefined}
        onChange={(event) => { setText(event.target.value); setOpen(true); setActive(0) }}
        onClick={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={onKeyDown}
      />
      {open && (
        // Pressing the mouse button would close the list before the click arrives.
        <ul id="add-list" role="listbox" aria-label="Countries" onMouseDown={(event) => event.preventDefault()}>
          {matches.map((row, index) => (
            <li
              key={row.id}
              id={`add-${row.id}`}
              role="option"
              aria-selected={index === current}
              aria-disabled={row.reason ? true : undefined}
              onClick={() => add(row)}
            >
              {row.name}{row.reason && <small> {row.reason}</small>}
            </li>
          ))}
          {matches.length === 0 && <li>No country with this name</li>}
        </ul>
      )}
    </div>
  )
}

function Choice({ label, options, value, onChange }) {
  return (
    <div className="world-choice" role="group" aria-label={label}>
      {options.map(([id, text]) => (
        <button key={id} type="button" aria-pressed={value === id} onClick={() => onChange(id)}>{text}</button>
      ))}
    </div>
  )
}

function Player({ years, year, onYear }) {
  const [playing, setPlaying] = useState(false)
  const latest = years.length - 1
  const index = year === null ? latest : years.indexOf(year)
  const goTo = (next) => onYear(next >= latest ? null : years[next])

  useEffect(() => {
    if (!playing) return undefined
    if (year === null) {
      setPlaying(false)
      return undefined
    }
    const timer = window.setTimeout(() => goTo(index + 1), YEAR_MS)
    return () => window.clearTimeout(timer)
  }, [playing, year])

  function toggle() {
    if (!playing && year === null) goTo(0)
    setPlaying((was) => !was)
  }

  return (
    <div className="world-player">
      <button type="button" onClick={toggle} disabled={latest < 1}>
        <svg viewBox="0 0 12 12" aria-hidden="true">
          <path d={playing ? 'M2 1h3v10H2zM7 1h3v10H7z' : 'M2 0.5l9 5.5-9 5.5z'} />
        </svg>
        {playing ? 'Pause' : 'Play'}
      </button>
      <input
        type="range"
        aria-label="Year"
        min={0}
        max={latest}
        value={index}
        aria-valuetext={year === null ? 'Latest' : String(year)}
        onChange={(event) => {
          setPlaying(false)
          goTo(Number(event.target.value))
        }}
      />
      <strong>{year ?? 'Latest'}</strong>
    </div>
  )
}

function CountryList({ measure, data, year, colours, onFocus, onRemove }) {
  const rows = figuresIn(measure, data, year)
  const newest = Math.max(...rows.filter(({ value }) => value !== null).map((row) => row.year))
  return (
    <div className="world-list">
      <h3>{year ?? `Latest figures${Number.isFinite(newest) ? `, ${newest}` : ''}`}</h3>
      <ul>
        {rows.map(({ id, value, year: at }) => (
          <li
            key={id}
            className={id === INDIA ? 'is-india' : undefined}
            onMouseEnter={() => onFocus(id)}
            onMouseLeave={() => onFocus(null)}
          >
            <i className={isAverage(id) ? 'is-average' : undefined} style={{ color: colours[id] }} />
            <span>{nameOf(id)}</span>
            {value === null
              ? <em>No figure</em>
              : <strong>{formatFigure(measure, value)}{at !== newest && year === null && <small>{at}</small>}</strong>}
            {id !== INDIA && (
              <button type="button" onClick={() => onRemove(id)} aria-label={`Remove ${nameOf(id)}`}>×</button>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

function Explanation({ measure, definition, countries }) {
  const others = WORLD_MEASURES.filter((row) => row.group === measure.group)
  const at = others.findIndex((row) => row.id === measure.id)
  const next = Array.from({ length: Math.min(4, others.length - 1) }, (_, step) => others[(at + step + 1) % others.length])
  const topic = WORLD_GROUPS.find((group) => group.id === measure.group)
  return (
    <div className="world-notes">
      <section>
        <h2>About these figures</h2>
        <p>{measure.careful}</p>
        <p>
          International agencies adjust figures so that countries can be compared. They can differ from India’s own.
          {measure.ownPage && <> <Link to={measurePath(measure.ownPage)}>See this measure for India</Link>.</>}
        </p>
        {definition && (
          <details>
            <summary>The publisher’s definition</summary>
            <p>{plainText(definition)}</p>
          </details>
        )}
        <p className="state-note">
          Source: <a href={measure.sourceUrl}>{measure.source}</a>, read on {longDate(measure.accessed)}. A year without
          a figure is left empty.
        </p>
      </section>
      <nav aria-label="More questions">
        <h2>More on {topic.label.toLowerCase()}</h2>
        <ul>
          {next.map(({ id, question }) => <li key={id}><Link to={worldPath(id, countries)}>{question}</Link></li>)}
        </ul>
      </nav>
    </div>
  )
}

function Board({ loaded, chosen, onChange }) {
  const { measure, series } = loaded
  const wide = useWideScreen()
  const [shape, setShape] = useState('lines')
  const [from, setFrom] = useState(RECENT_FROM)
  const [year, setYear] = useState(null)
  const [focus, setFocus] = useState(null)
  const held = useRef({})
  const shown = chosen.filter((id) => !(measure.isTotal && isAverage(id))).join()
  const colours = useMemo(() => {
    held.current = coloursFor(shown.split(','), held.current)
    return held.current
  }, [shown])
  const data = useMemo(
    () => chartData(measure, series, [INDIA, ...shown.split(',').filter(Boolean)], from),
    [measure, series, shown, from],
  )
  const drawnYear = data.playable.includes(year) ? year : null
  const firstYear = Math.min(...Object.values(series).map((points) => points[0][0]))

  useEffect(() => setYear(null), [measure, from])

  return (
    <section className="world-board" aria-label={measure.question}>
      <header>
        <h2>{measure.question}</h2>
        <p>{measure.what}</p>
        <div className="world-choices">
          <Choice label="Chart" value={shape} onChange={setShape} options={[['lines', 'Lines'], ['bars', 'Bars']]} />
          {firstYear < RECENT_FROM && (
            <Choice
              label="Years"
              value={from}
              onChange={setFrom}
              options={[[RECENT_FROM, `Since ${RECENT_FROM}`], [0, `Since ${firstYear}`]]}
            />
          )}
        </div>
      </header>
      <div className="world-view">
        {data.years.length > 0 ? (
          <div>
            <WorldChart
              shape={shape}
              measure={measure}
              data={data}
              year={drawnYear}
              colours={colours}
              focus={focus}
              wide={wide}
              height={wide ? 380 : shape === 'bars' ? 44 * data.lines.length : 300}
            />
            <Player key={`${measure.id} ${from}`} years={data.playable} year={drawnYear} onYear={setYear} />
          </div>
        ) : <p>These countries have no figure for these years.</p>}
        <CountryList
          measure={measure}
          data={data}
          year={drawnYear}
          colours={colours}
          onFocus={setFocus}
          onRemove={(id) => { setFocus(null); onChange(chosen.filter((held) => held !== id)) }}
        />
      </div>
    </section>
  )
}

export default function WorldPage() {
  const measure = measureFor(useQuery('measure'))
  const address = useQuery('with')
  const chosen = chosenFrom(address)
  const { loaded, failed } = useFigures(measure)
  const open = (countries) => navigate(worldPath(measure.id, countries.join() || 'none'), { replace: true })

  return (
    <Shell>
      <header className="top is-menu-only"><Spine /></header>
      <main className="dashboard">
        <div>
          <h1>How does India compare?</h1>
          <p>Choose a question, add any country and press Play to watch the years go by.</p>
          <div className="world-pickers">
            <QuestionSelect measure={measure} onChange={(id) => navigate(worldPath(id, address))} />
            <AddCountry
              measure={measure}
              series={loaded?.series ?? {}}
              chosen={chosen}
              onAdd={(id) => open([...chosen, id])}
            />
          </div>
          <div className="world-sets" role="group" aria-label="Countries to show with India">
            <span>Compare India with</span>
            {COUNTRY_SETS.map(({ id, label, countries }) => {
              const picked = [...chosen.filter(isAverage), ...countries]
              return (
                <button
                  key={id}
                  type="button"
                  aria-pressed={countries.length === chosen.filter((row) => !isAverage(row)).length
                    && countries.every((row) => chosen.includes(row))}
                  onClick={() => open(picked)}
                >
                  {label}
                </button>
              )
            })}
          </div>
          {failed && <p role="alert">The figures could not be loaded. Check your connection and open the page again.</p>}
          {loaded && <Board loaded={loaded} chosen={chosen} onChange={open} />}
          {loaded && <Explanation measure={loaded.measure} definition={loaded.definition} countries={address} />}
        </div>
      </main>
    </Shell>
  )
}
