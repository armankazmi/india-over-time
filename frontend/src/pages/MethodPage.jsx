import { useMemo, useState } from 'react'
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
} from '../methodsModel.js'
import { Shell, Spine } from '../layout.jsx'

export default function MethodPage() {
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
        <Spine />
        <div className="brand">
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
