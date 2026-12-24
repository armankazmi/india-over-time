import { useState } from 'react'
import { LongRecordLines } from '../Chart.jsx'
import { LONGRUN_COPY, LONGRUN_ITEMS } from '../longrunModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'

export default function LongRecordPage() {
  const [activeId, setActiveId] = useState(LONGRUN_ITEMS[0].id)
  const item = LONGRUN_ITEMS.find((row) => row.id === activeId) || LONGRUN_ITEMS[0]
  const spec = item.series

  return (
    <Shell>
      <header className="top">
        <Spine />
        <div className="brand">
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
