import { Suspense, lazy, useEffect, useRef, useState } from 'react'
import { Shell, Spine } from '../layout.jsx'
import { TrendLine } from '../TrendLine.jsx'
import { Link, navigate, usePath } from '../router.jsx'
import { measurePath } from '../routes.js'
import {
  GENERATED,
  GROUPS,
  MEASURES,
  changeText,
  formatValue,
  longDate,
  publishedRows,
  unitText,
} from '../dashboardModel.js'

const MeasureChart = lazy(() => import('../MeasureChart.jsx'))

function Change({ measure }) {
  const change = changeText(measure)
  if (!change) return <p className="tile-change">Not comparable with earlier surveys</p>
  return (
    <p className="tile-change">
      <span aria-hidden="true">{change.arrow}</span> {change.text}
    </p>
  )
}

function Tile({ measure }) {
  return (
    <li>
      <Link to={measurePath(measure.id)} className="tile">
        <h3>{measure.title}</h3>
        <p className="tile-value">
          <strong>{formatValue(measure, measure.latest[2])}</strong> <span>{unitText(measure)}</span>
        </p>
        <Change measure={measure} />
        <TrendLine measure={measure} />
      </Link>
    </li>
  )
}

function MeasureDialog({ measure }) {
  const ref = useRef(null)
  const rows = publishedRows(measure)
  const breaks = measure.runs.length > 1

  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  const leave = () => navigate('/')
  return (
    <dialog
      ref={ref}
      className="measure"
      aria-labelledby="measure-title"
      onCancel={(event) => {
        event.preventDefault()
        leave()
      }}
      onClick={(event) => event.target === ref.current && leave()}
    >
      <div className="measure-body">
        <header>
          <h2 id="measure-title">{measure.title}</h2>
          <button type="button" onClick={leave} aria-label="Close">×</button>
        </header>
        <p>{measure.what}</p>
        <p className="tile-value">
          <strong>{formatValue(measure, measure.latest[2])}</strong> <span>{unitText(measure)}, {measure.latest[1]}</span>
        </p>
        <Change measure={measure} />
        <Suspense fallback={<div className="measure-wait" />}>
          <MeasureChart measure={measure} />
        </Suspense>
        {breaks && <p className="measure-break">{measure.breakNote}</p>}
        {measure.provisional && <p>The publisher may still revise the newest figures.</p>}
        <p>
          Source: <a href={measure.sourceUrl} target="_blank" rel="noopener noreferrer">{measure.source}</a>.
          {' '}Checked on {longDate(measure.accessed)}.
          {measure.world && <> <Link to={`/world?measure=${measure.world}`}>Compare with other countries</Link></>}
        </p>
        <details>
          <summary>All {rows.length.toLocaleString('en-IN')} published figures</summary>
          <table>
            <thead><tr><th>Period</th><th>{measure.unit}</th></tr></thead>
            <tbody>
              {rows.map((row, index) => (
                <tr key={`${row.run}-${row.label}`} className={rows[index - 1] && rows[index - 1].run !== row.run ? 'is-break' : undefined}>
                  <td>{row.label}</td>
                  <td>{formatValue(measure, row.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      </div>
    </dialog>
  )
}

export default function DashboardPage() {
  const path = usePath()
  const [groupId, setGroupId] = useState('all')
  const opened = MEASURES.find((measure) => measurePath(measure.id) === path)
  const shown = GROUPS.filter((group) => groupId === 'all' || group.id === groupId)

  return (
    <Shell>
      <header className="top">
        <Spine />
        <div className="brand">
          <h1>India in {MEASURES.length} measures</h1>
        </div>
        <p className="standfirst">
          The latest official figures, and how each has changed. Lines start in 2005 or when the
          record begins, and break where the publisher changed how it measures.
          Last checked on {longDate(GENERATED)}.
        </p>
        <nav className="domains topics" aria-label="Topics">
          {[{ id: 'all', label: 'All' }, ...GROUPS].map((group) => (
            <button
              key={group.id}
              type="button"
              aria-pressed={group.id === groupId}
              onClick={() => setGroupId(group.id)}
            >
              {group.label}
            </button>
          ))}
        </nav>
      </header>
      <main className="dashboard">
        {shown.map((group) => (
          <section key={group.id} aria-labelledby={`group-${group.id}`}>
            <h2 id={`group-${group.id}`}>{group.label}</h2>
            <ul>
              {MEASURES.filter((measure) => measure.group === group.id).map((measure) => (
                <Tile key={measure.id} measure={measure} />
              ))}
            </ul>
          </section>
        ))}
      </main>
      {opened && <MeasureDialog key={opened.id} measure={opened} />}
    </Shell>
  )
}
