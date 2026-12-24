import { useState } from 'react'
import { Shell, Spine } from '../layout.jsx'
import { TrendLine } from '../TrendLine.jsx'
import { Link } from '../router.jsx'
import { measurePath } from '../routes.js'
import {
  GENERATED,
  GROUPS,
  MEASURES,
  changeText,
  formatValue,
  longDate,
  unitText,
} from '../dashboardModel.js'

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

export default function DashboardPage() {
  const [groupId, setGroupId] = useState('all')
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
        <p className="more-pages">
          More ways to look at the figures: <Link to="/today">India today</Link>,{' '}
          <Link to="/since-2005">Since 2005</Link> and <Link to="/long-record">The long record</Link>.
        </p>
      </main>
    </Shell>
  )
}
