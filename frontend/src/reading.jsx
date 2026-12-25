import { formatNumber } from './dashboardModel.js'
import { Text, longDate, period as localPeriod, t } from './i18n.jsx'
import { Shell, Spine } from './layout.jsx'

export function ReadingPage({ children, className = '' }) {
  return (
    <Shell article>
      <header className="top"><Spine /></header>
      <main className={`reading ${className}`}><article>{children}</article></main>
    </Shell>
  )
}

export function Bars({ rows, label, decimals = 0, scale = rows }) {
  const largest = Math.max(...scale.map((row) => row[1]))
  return (
    <ul className="bars" aria-label={label}>
      {rows.map(([name, value, highlighted]) => (
        <li key={name} className={highlighted ? 'is-highlighted' : undefined}>
          <span>{name}</span>
          <i aria-hidden="true"><b style={{ width: `${Math.max(0, (value / largest) * 100)}%` }} /></i>
          <strong>{formatNumber(value, decimals)}</strong>
        </li>
      ))}
    </ul>
  )
}

// A small column chart for each row. All columns start at zero, and rows with the same
// unit share one scale.
export function Compare({ rows, label }) {
  const largestIn = (list) => Math.max(...list.flatMap((row) => row.points.map((point) => point[1])))
  const sameUnit = rows.every((row) => row.unit === rows[0].unit) && rows[0].unit !== ''
  return (
    <ul className={`compare${rows.some((row) => row.points.length > 3) ? ' is-long' : ''}`} aria-label={label}>
      {rows.map((row) => (
        <li key={row.name} style={{ '--columns': row.points.length }}>
          <h4>{row.name}</h4>
          <ul className="columns">
            {row.points.map(([period, value, isAfter]) => (
              <li key={period} className={isAfter ? 'is-after' : 'is-before'}>
                <div>
                  <strong>{formatNumber(value, row.decimals)}<small>{t(row.unit)}</small></strong>
                  <i aria-hidden="true" style={{ '--share': value / largestIn(sameUnit ? rows : [row]) }} />
                </div>
                <span>{localPeriod(period)}</span>
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  )
}

export function DotGrid({ total, period, value, decimals, oneIn }) {
  const columns = total === 1000 ? 40 : 20
  const filled = Math.round(value)
  return (
    <figure className="dots">
      <figcaption>
        <strong>{period}</strong> {t(oneIn ? '{value} in {total}, about 1 in {part}' : '{value} in {total}', {
          value: formatNumber(value, decimals), total: formatNumber(total, 0), part: oneIn,
        })}
      </figcaption>
      <svg viewBox={`0 0 ${columns * 10} ${(total / columns) * 10}`} role="img" aria-label={t('{period}: {count} of {total} dots are filled in', { count: filled, total, period })}>
        {Array.from({ length: total }, (_, index) => (
          <circle
            key={index}
            cx={(index % columns) * 10 + 5}
            cy={Math.floor(index / columns) * 10 + 5}
            r={index < filled ? 4.2 : 2.8}
            className={index < filled ? 'is-counted' : undefined}
          />
        ))}
      </svg>
    </figure>
  )
}

// A source with its link and the day it was read. `of` holds the wording.
export function Source({ of, href, source, on }) {
  return <Text of={of} tags={{ a: (text) => <SourceLink href={href}>{text}</SourceLink> }} values={{ source, date: longDate(on) }} />
}

export function SourceLink({ href, children }) {
  return <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>
}
