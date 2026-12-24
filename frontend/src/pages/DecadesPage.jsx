import { useMemo, useState } from 'react'
import { TwoDecadesTrend } from '../Chart.jsx'
import {
  DECADES_COPY,
  DECADES_COUNTS,
  DECADES_DOMAINS,
  PEER_FAMILY_RULE,
  WGI_DIRECTION_COUNTS,
  WGI_GLANCE,
  WGI_PRESENTATION,
  decadesClusters,
  decadesConclusion,
  decadesItemsFor,
  fmt,
  wgiConsistencyText,
} from '../decadesModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'

export default function DecadesPage() {
  const [domainId, setDomainId] = useState(DECADES_DOMAINS[0].id)
  const domain = DECADES_DOMAINS.find((row) => row.id === domainId) || DECADES_DOMAINS[0]
  const items = useMemo(() => decadesItemsFor(domain.id), [domain.id])
  const clusters = useMemo(() => decadesClusters(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const item = items.find((row) => row.id === activeId) || items[0]

  function openDomain(next) {
    const first = decadesItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
  }

  return (
    <Shell>
      <header className="top">
        <Spine />
        <div className="brand">
          <h1>{DECADES_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {DECADES_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{decadesItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{DECADES_COPY.standfirst}</p>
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
                  <em>{row.label}</em>
                </button>
              ))}
            </div>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main">
            <p className="plot-kicker">{item.cluster}</p>
            <h2 className="plot-title">{item.title}</h2>
            <DecadeCanvas item={item} />
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-context">
                <h3>How to interpret 2014</h3>
                <p>{DECADES_COPY.interpret2014}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>No overall score</h3>
                <p>{DECADES_COPY.noScore}</p>
              </article>
              <article className="rule-card rule-excluded">
                <h3>COVID sits in one period</h3>
                <p>{DECADES_COPY.covid}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>What this cannot show</h3>
                <p>{DECADES_COPY.selection}</p>
              </article>
              <dl className="decade-counts">
                {DECADES_COUNTS.map(([label, count]) => (
                  <div key={label}><dt>{label}</dt><dd>{count}</dd></div>
                ))}
              </dl>
              <p className="rule-card-note">{DECADES_COPY.countsNote}</p>
              {domain.id === 'governance' && (
                <>
                  <p className="rule-card-note">
                    Published decade averages: {WGI_DIRECTION_COUNTS.higher} higher · {WGI_DIRECTION_COUNTS.similar} broadly similar · {WGI_DIRECTION_COUNTS.lower} lower. These are counts, not a composite governance score. The comparison ends in 2024, and any later score is shown only as a recent update.
                  </p>
                  <div className="glance-wrap">
                    <table className="glance">
                      <thead>
                        <tr>
                          <th>Dimension</th>
                          <th>2005–14</th>
                          <th>2015–24</th>
                          <th>Change</th>
                          <th>Pattern</th>
                        </tr>
                      </thead>
                      <tbody>
                        {WGI_GLANCE.map((metric) => (
                          <tr key={metric.id}>
                            <th scope="row">{metric.name.replace('WGI: ', '')}</th>
                            <td>{fmt(metric.earlier.statistic)}</td>
                            <td>{fmt(metric.later.statistic)}</td>
                            <td>{metric.delta > 0 ? '+' : ''}{fmt(metric.delta)}</td>
                              <td>{WGI_PRESENTATION[metric.id].pattern}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
              {domain.id === 'peers' && PEER_FAMILY_RULE && (
                <p className="rule-card-note">{PEER_FAMILY_RULE}</p>
              )}
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">Period comparison · not a question finding</p>
          <h2>{item.title}</h2>
          <p className={`label-pill${item.comparisonLabel === 'Not sufficiently comparable' ? ' is-na' : ''}`}>{item.label}</p>
          {item.explainer && (
            <section className="ticket ticket-what">
              <h3>What this measures</h3>
              <p>{item.explainer}</p>
            </section>
          )}
          {item.metric && (
            <section className="ticket ticket-how">
              <h3>How the comparison is made</h3>
              <p>
                {item.metric.basis === 'FY' ? 'Fiscal years' : 'Calendar years'}
                {' · '}{item.metric.classification}
                {item.metric.unit ? ` · ${item.metric.unit.replaceAll('_', ' ')}` : ''}
                {item.metric.desirable_direction
                  ? `. Desirable direction: ${item.metric.desirable_direction}.`
                  : '. No desirable direction is declared — neither higher nor lower is inherently better.'}
              </p>
            </section>
          )}
          {item.wgi && (
            <section className="ticket ticket-shape">
              <h3>What this means</h3>
              <p><strong>{item.wgi.headline}</strong> {item.wgi.support}</p>
            </section>
          )}
          {item.wgi && (
            <section className="ticket ticket-note">
              <h3>Pattern over time</h3>
              <p>{item.wgi.trend}. {wgiConsistencyText(item.metric)}</p>
            </section>
          )}
          {item.metric?.sensitivity_ex_covid && (
            <section className={`ticket ${item.metric.label_changes_ex_covid ? 'ticket-care' : 'ticket-note'}`}>
              <h3>Excluding FY2021–FY2022 (COVID)</h3>
              <p>
                Later period {fmt(item.metric.sensitivity_ex_covid.later_statistic)}, difference {item.metric.sensitivity_ex_covid.delta > 0 ? '+' : ''}{fmt(item.metric.sensitivity_ex_covid.delta)} → {item.metric.sensitivity_ex_covid.label}
                {item.metric.label_changes_ex_covid ? ' — this changes the answer, so both are published.' : ''}
              </p>
            </section>
          )}
          {item.metric?.sensitivity_documented_one_offs && (
            <section className={`ticket ${item.metric.label_changes_excluding_one_offs ? 'ticket-care' : 'ticket-note'}`}>
              <h3>Excluding {item.metric.sensitivity_documented_one_offs.excluded_years.join(' and ')}</h3>
              <p>
                {item.metric.sensitivity_documented_one_offs.reason}. Earlier period {fmt(item.metric.sensitivity_documented_one_offs.earlier_statistic)}, difference {item.metric.sensitivity_documented_one_offs.delta > 0 ? '+' : ''}{fmt(item.metric.sensitivity_documented_one_offs.delta)} → {item.metric.sensitivity_documented_one_offs.label}
              </p>
            </section>
          )}
          {item.metric?.recent_update?.length > 0 && (
            <section className="ticket ticket-earlier">
              <h3>Latest available, outside the decade averages</h3>
              <p>
                {item.metric.recent_update.map((row) => `${row.period} ${fmt(row.value)}${row.forecast ? ' (forecast)' : ''}`).join(' · ')}
                {item.metric.recent_update_assessment
                  ? `. Latest movement: ${item.metric.recent_update_assessment.classification} (${item.metric.recent_update_assessment.from.period} ${fmt(item.metric.recent_update_assessment.from.value)} → ${item.metric.recent_update_assessment.to.period} ${fmt(item.metric.recent_update_assessment.to.value)}). This is a two-observation update, not a fitted trend or a change to the two-decade result.`
                  : ''}
              </p>
            </section>
          )}
          {item.kind === 'wgi' && item.metric.anchor_uncertainty && (
            <section className="ticket ticket-gap">
              <h3>Annual uncertainty</h3>
              <p>
                The shaded area is the World Bank’s published 90% confidence interval around each annual score. It is not a confidence interval for the decade average.
                {item.metric.anchor_uncertainty.intervals_overlap
                  ? ' The published 2014 and 2024 annual intervals overlap, so those two individual years are not clearly separated. That check does not invalidate the full two-decade pattern.'
                  : ''}
              </p>
            </section>
          )}
          {item.metric?.reading && (
            <section className="ticket ticket-note">
              <h3>How to read the peer gap</h3>
              <p>{item.metric.reading}</p>
            </section>
          )}
          {item.metric?.uncertainty_qualification && item.kind !== 'wgi' && (
            <section className="ticket ticket-gap">
              <h3>Uncertainty</h3>
              <p>{item.metric.uncertainty_qualification}</p>
            </section>
          )}
          {item.notes?.map((note) => (
            <section className="ticket ticket-note" key={note}>
              <h3>Note</h3>
              <p>{note}</p>
            </section>
          ))}
        </article>
      </main>
    </Shell>
  )
}

function DecadeCanvas({ item }) {
  const metric = item.metric
  const isPeer = item.kind === 'peer'
  const e = metric.earlier
  const l = metric.later
  const comparable = metric.label !== 'Not sufficiently comparable'
  return (
    <div className="result-board">
      {item.kind === 'wgi' ? (
        <div className="result-figures">
          <div>
            <span>2005–14 average</span>
            <strong>{fmt(e.statistic)}</strong>
          </div>
          <div>
            <span>2015–24 average</span>
            <strong>{fmt(l.statistic)}</strong>
          </div>
          <div>
            <span>Difference</span>
            <strong>{metric.delta > 0 ? '+' : ''}{fmt(metric.delta)}</strong>
            <small>later minus earlier</small>
          </div>
        </div>
      ) : (
        <div className="result-figures">
          <div>
            <span>FY2005–FY2014</span>
            <strong>{fmt(isPeer ? e.india_minus_peer_median : e.statistic)}</strong>
            <small>{isPeer ? `India mean ${fmt(e.india_mean)} vs peer median mean ${fmt(e.peer_median_mean)}` : `${e.n_years} of 10 years`}</small>
          </div>
          <div>
            <span>FY2015–FY2024</span>
            <strong>{fmt(isPeer ? l.india_minus_peer_median : l.statistic)}</strong>
            <small>{isPeer ? `India mean ${fmt(l.india_mean)} vs peer median mean ${fmt(l.peer_median_mean)}` : `${l.n_years} of 10 years`}</small>
          </div>
          <div>
            <span>Difference</span>
            <strong>{metric.delta > 0 ? '+' : ''}{fmt(metric.delta)}</strong>
            <small>later minus earlier</small>
          </div>
        </div>
      )}
      <p className={`label-pill${comparable ? '' : ' is-na'}`}>{item.label}</p>
      {item.kind !== 'wgi' && (
        <p className={`bottom-line${comparable ? '' : ' is-na'}`}>{decadesConclusion(metric)}</p>
      )}
      {item.kind === 'wgi' && (
        <p className="bottom-line">{item.wgi.headline}</p>
      )}
      <TwoDecadesTrend metric={metric} />
      <p className="chart-caption">
        {item.kind === 'wgi'
          ? 'The line shows the annual score. The shaded area is the published 90% uncertainty range for each year. Dotted lines are the two period averages.'
          : isPeer
            ? 'Each point is one year. The solid line is India, the dashed line the middle of the peer group, and the shaded band the earlier decade.'
            : 'Each point is one year’s value; the shaded band is the earlier decade (FY2005–14).'}
      </p>
    </div>
  )
}
