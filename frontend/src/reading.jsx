import { Shell, Spine } from './layout.jsx'

export function ReadingPage({ children }) {
  return (
    <Shell article>
      <header className="top"><Spine /></header>
      <main className="reading"><article>{children}</article></main>
    </Shell>
  )
}

export function Bars({ rows, label, decimals = 0 }) {
  const largest = Math.max(...rows.map((row) => row[1]))
  return (
    <ul className="bars" aria-label={label}>
      {rows.map(([name, value, highlighted]) => (
        <li key={name} className={highlighted ? 'is-highlighted' : undefined}>
          <span>{name}</span>
          <i aria-hidden="true"><b style={{ width: `${(value / largest) * 100}%` }} /></i>
          <strong>{value.toFixed(decimals)}</strong>
        </li>
      ))}
    </ul>
  )
}

export function SourceLink({ href, children }) {
  return <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>
}
