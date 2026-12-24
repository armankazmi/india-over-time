import { useMemo, useState } from 'react'
import {
  FINDINGS_COPY,
  FINDINGS_COUNTS,
  FINDINGS_DOMAINS,
  findingsClusters,
  findingsItemsFor,
} from '../findingsModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'

export default function FindingsPage() {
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
        <Spine />
        <div className="brand">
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
