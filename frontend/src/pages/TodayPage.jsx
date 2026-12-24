import { useMemo, useState } from 'react'
import { LEVEL_ANCHOR_LABELS } from '../content/public.js'
import IndiaMap, { MiniIndia } from '../IndiaMap.jsx'
import { COPY, DOMAINS, clusterIndex, itemsForDomain, readingOf } from '../todayModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'

function domainStandfirst(domain) {
  if (domain.kind === 'survey') return COPY.surveyToday.standfirst
  if (domain.kind === 'facilities') return COPY.facilitiesToday.standfirst
  if (domain.kind === 'snapshot') {
    return 'These figures appear on the domain pages as additional context. They are not findings.'
  }
  return COPY.indiaToday.standfirst
}

export default function TodayPage() {
  const [domainId, setDomainId] = useState(DOMAINS[0].id)
  const domain = DOMAINS.find((row) => row.id === domainId) || DOMAINS[0]
  const items = useMemo(() => itemsForDomain(domain.id), [domain.id])
  const clusters = useMemo(() => clusterIndex(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const [variant, setVariant] = useState(items[0].defaultVariant || null)
  const [place, setPlace] = useState(null)

  const item = items.find((row) => row.id === activeId) || items[0]
  const reading = readingOf(item, variant)
  const variantKeys = item.variants ? Object.keys(item.variants) : []

  function openDomain(next) {
    const first = itemsForDomain(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
    setVariant(first.defaultVariant || null)
  }

  function openItem(next) {
    setActiveId(next.id)
    setVariant(next.defaultVariant || null)
  }

  return (
    <Shell>
      <header className="top">
        <Spine />
        <div className="brand">
          <h1>{COPY.indiaToday.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{itemsForDomain(row.id).length}</em>
            </button>
          ))}
        </nav>
        {domain.kind === 'placed' && (
          <p className="standfirst">{COPY.indiaToday.standfirst}</p>
        )}
        {domain.kind === 'snapshot' && (
          <p className="standfirst">
            Latest published figures from the domain pages’ additional context — civic indexes, prisons and road safety — not used in a finding.
          </p>
        )}
      </header>

      <main className="stage">
        <IndexShell
          label={domain.label}
          current={item.short}
          figure={{ value: reading.value, unit: reading.unit }}
        >
          {clusters.map((cluster) => (
            <div key={cluster.name} className="index-cluster">
              <p className="index-cluster-name">{cluster.name}</p>
              {cluster.items.map((row) => {
                const shown = readingOf(row, row.id === item.id ? variant : row.defaultVariant || null)
                return (
                  <button
                    key={row.id}
                    type="button"
                    className={row.id === item.id ? 'is-active' : undefined}
                    aria-current={row.id === item.id ? 'true' : undefined}
                    onClick={() => openItem(row)}
                  >
                    <MiniIndia id={row.id.replace(/[^a-z0-9-]/gi, '')} reading={shown} />
                    <span>{row.short}</span>
                    <strong>{shown.value}</strong>
                    <em>{shown.indexAsOf || shown.asOf}</em>
                  </button>
                )
              })}
            </div>
          ))}
        </IndexShell>

        <IndiaMap selectedId={place?.id || null} onSelect={setPlace} reading={reading} />

        <article className="detail" aria-live="polite">
          {item.kind !== 'placed' && (
            <p className="context-flag">{item.contextLabel}</p>
          )}
          <p className="reading-kicker">{item.group}</p>
          <h2>{item.label}</h2>
          <p className="figure">
            <b>{reading.value}</b>
            <span>{reading.unit}</span>
          </p>
          {variantKeys.length > 0 && (
            <div className="variants" role="group" aria-label={item.variantAriaLabel || 'series'}>
              {variantKeys.map((key) => (
                <button key={key} type="button" aria-pressed={variant === key} onClick={() => setVariant(key)}>
                  {item.variants[key].label}
                </button>
              ))}
            </div>
          )}
          {reading.smallSample && (
            <p className="place-note">Small sample: the survey flags this figure as resting on few cases.</p>
          )}
          {place && (
            <p className="place-note">
              Map shows <strong>{place.name}</strong>. The number is still for India as a whole — this page does not publish a {place.name} figure for this measure.
            </p>
          )}
          <dl className="meta">
            <div>
              <dt>As of</dt>
              <dd>{reading.asOf}</dd>
            </div>
            <div>
              <dt>Source</dt>
              <dd>
                {item.sourceUrl
                  ? <a href={item.sourceUrl} target="_blank" rel="noreferrer">{reading.source || item.source}</a>
                  : (reading.source || item.source)}
              </dd>
            </div>
            {(reading.designNote || item.designNote) && (
              <div>
                <dt>Series</dt>
                <dd>{reading.designNote || item.designNote}</dd>
              </div>
            )}
          </dl>
          <section className="ticket ticket-what">
            <h3>What this measures</h3>
            <p>{item.plain.what}</p>
          </section>
          <section className="ticket ticket-how">
            <h3>How it is measured</h3>
            <p>{reading.how || item.plain.how}</p>
          </section>
          {(item.kind === 'placed' || item.kind === 'finance') && (
            <section className="ticket ticket-anchor">
              <h3>{LEVEL_ANCHOR_LABELS[reading.anchorType]}</h3>
              <p>{reading.anchor}</p>
            </section>
          )}
          {item.kind === 'survey' && reading.earlier && (
            <section className="ticket ticket-earlier">
              <h3>The same wording, earlier round</h3>
              <p>
                {reading.earlier.label} published {reading.earlier.value}. That is a second published number, not a change worked out from the pair, and not a before-and-after-2014 comparison.
              </p>
            </section>
          )}
          {item.contentNote && (
            <section className="ticket ticket-note">
              <h3>Note</h3>
              <p>{item.contentNote}</p>
            </section>
          )}
          {item.kind !== 'placed' && (
            <footer className="detail-foot">
              <p>{item.kind === 'finance' ? item.contextFooter : item.kind === 'snapshot' ? 'Shown as additional context from the domain pages, not as a finding.' : domainStandfirst(domain)}</p>
              {item.kind === 'survey' && <p>{COPY.surveyDropped}</p>}
            </footer>
          )}
        </article>
      </main>
    </Shell>
  )
}
