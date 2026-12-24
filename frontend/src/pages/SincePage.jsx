import { useMemo, useState } from 'react'
import {
  CategoryRoundChart,
  ContextLine,
  EducationEmploymentChart,
  FullPeriodTrend,
  GroupedYearBars,
  LatestPlfsChart,
  SinceLines,
  PointBars,
  SurveyRoundChart,
} from '../Chart.jsx'
import { SINCE_COPY, SINCE_DOMAINS, sinceClusters, sinceItemsFor } from '../sinceModel.js'
import { Shell, Spine, IndexShell } from '../layout.jsx'
import {
  GroupCanvas,
  FactCanvas,
  WageCanvas,
  DebtCanvas,
  ClinicCanvas,
  PriceCanvas,
  StatePriceCanvas,
  NewBasePriceCanvas,
  EarningsCanvas,
  IndustryCanvas,
  NhaCanvas,
} from './sinceCanvases.jsx'

export default function SincePage() {
  const [domainId, setDomainId] = useState(SINCE_DOMAINS[0].id)
  const domain = SINCE_DOMAINS.find((row) => row.id === domainId) || SINCE_DOMAINS[0]
  const items = useMemo(() => sinceItemsFor(domain.id), [domain.id])
  const clusters = useMemo(() => sinceClusters(items), [items])
  const [activeId, setActiveId] = useState(items[0].id)
  const [education, setEducation] = useState('higher_secondary')

  const item = items.find((row) => row.id === activeId) || items[0]

  function openDomain(next) {
    const first = sinceItemsFor(next.id)[0]
    setDomainId(next.id)
    setActiveId(first.id)
  }

  return (
    <Shell>
      <header className="top">
        <Spine />
        <div className="brand">
          <h1>{SINCE_COPY.title}</h1>
        </div>
        <nav className="domains" aria-label="Areas">
          {SINCE_DOMAINS.map((row) => (
            <button
              key={row.id}
              type="button"
              aria-pressed={row.id === domain.id}
              onClick={() => openDomain(row)}
            >
              {row.label}
              <em>{sinceItemsFor(row.id).length}</em>
            </button>
          ))}
        </nav>
        <p className="standfirst">{SINCE_COPY.standfirst}</p>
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
                </button>
              ))}
            </div>
          ))}
        </IndexShell>

        <section className="plot-stage" aria-label={item.title}>
          <div className="plot-main">
            <p className="plot-kicker">{item.cluster}</p>
            <h2 className="plot-title">{item.title}</h2>
            <MeasureCanvas item={item} education={education} onEducation={setEducation} />
          </div>
          <details className="plot-rules">
            <summary>How to read this page</summary>
            <div className="plot-rules-body">
              <article className="rule-card rule-context">
                <h3>Years before 2005 are context</h3>
                <p>{SINCE_COPY.contextRule}</p>
              </article>
              <article className="rule-card rule-role">
                <h3>Shape, not judgement</h3>
                <p>{SINCE_COPY.roleRule}</p>
              </article>
              <article className="rule-card rule-excluded">
                <h3>What cannot appear here</h3>
                <p>{SINCE_COPY.excluded}</p>
              </article>
            </div>
          </details>
        </section>

        <article className="detail is-since" aria-live="polite">
          <p className="reading-kicker">{item.cluster}</p>
          <h2>{item.title}</h2>
          {item.standfirst && <p className="place-note">{item.standfirst}</p>}
          {item.stops && (
            <p className="place-note"><strong>Why these charts stop at 2017-18.</strong> {item.stops}</p>
          )}
          <section className="ticket ticket-what">
            <h3>What this measures</h3>
            <p>{item.what}</p>
          </section>
          {item.how && (
            <section className="ticket ticket-how">
              <h3>How it is measured</h3>
              <p>{item.how}</p>
            </section>
          )}
          {item.shape && (
            <section className="ticket ticket-shape">
              <h3>The shape of the run</h3>
              <p>{item.shape}</p>
            </section>
          )}
          {item.caveat && (
            <section className="ticket ticket-care">
              <h3>Read with care</h3>
              <p>{item.caveat}</p>
            </section>
          )}
          {item.note && (
            <section className="ticket ticket-note">
              <h3>Note</h3>
              <p>{item.note}</p>
            </section>
          )}
          {item.breakNote && (
            <section className="ticket ticket-gap">
              <h3>Why there is a gap</h3>
              <p>{item.breakNote}</p>
            </section>
          )}
        </article>
      </main>
    </Shell>
  )
}

function MeasureCanvas({ item, education, onEducation }) {
  const series = item.series
  if (item.kind === 'trend') {
    return <FullPeriodTrend {...series} />
  }
  if (item.kind === 'survey-sex') {
    return (
      <SurveyRoundChart
        rows={series.rows}
        unit={series.unit}
        sexes={series.sexes}
        rounds={series.rounds}
      />
    )
  }
  if (item.kind === 'unemployment') {
    return (
      <div className="paired-charts">
        {[['rural', series.rural], ['urban', series.urban]].map(([key, rows]) => (
          <div key={key}>
            <p className="plot-kicker">{key === 'rural' ? 'Rural' : 'Urban'}</p>
            <SurveyRoundChart
              rows={rows}
              unit={series.unit}
              sexes={series.sexes}
              rounds={series.rounds}
              height={280}
            />
          </div>
        ))}
      </div>
    )
  }
  if (item.kind === 'quality') {
    return (
      <div className="paired-charts">
        {[['female', 'Rural women', series.female], ['male', 'Rural men', series.male]].map(
          ([key, heading, rows]) => (
            <div key={key}>
              <p className="plot-kicker">{heading}</p>
              <CategoryRoundChart
                rows={rows}
                labels={series.labels}
                unit={series.unit}
                height={280}
              />
            </div>
          ),
        )}
      </div>
    )
  }
  if (item.kind === 'category') {
    return (
      <CategoryRoundChart
        rows={series.rows}
        labels={series.labels}
        unit={series.unit}
      />
    )
  }
  if (item.kind === 'education') {
    return (
      <div className="chart-stack">
        <p className="plot-kicker">Literacy, everyone aged 7 and above</p>
        <SurveyRoundChart
          rows={series.literacy}
          unit="% of people aged 7+"
          sexes={['person', 'female', 'male']}
          rounds={series.literacyRounds}
          height={280}
        />
        <div className="paired-charts">
          {[['women', 'Rural women aged 15 and above', series.women],
            ['men', 'Rural men aged 15 and above', series.men]].map(([key, heading, rows]) => (
            <div key={key}>
              <p className="plot-kicker">{heading}</p>
              <CategoryRoundChart
                rows={rows}
                labels={series.labels}
                unit="% of persons aged 15+"
                height={280}
              />
            </div>
          ))}
        </div>
      </div>
    )
  }
  if (item.kind === 'edu-employment') {
    return (
      <EducationEmploymentChart
        rows={series.rows}
        education={education}
        onEducation={onEducation}
        labels={series.labels}
      />
    )
  }
  if (item.kind === 'latest') {
    return <LatestPlfsChart annual={series.annual} monthly={series.monthly} />
  }
  if (item.kind === 'lines') {
    return (
      <SinceLines
        key={item.id}
        rows={series.rows}
        xKey={series.xKey}
        lines={series.lines}
        unit={series.unit}
        log={series.log || false}
        gridLeft={series.gridLeft}
        picker={series.picker}
      />
    )
  }
  if (item.kind === 'run') {
    return <ContextLine {...series} />
  }
  if (item.kind === 'points') {
    if (series.groups) {
      return <GroupedYearBars groups={series.groups} years={series.years} unit={series.unit} />
    }
    return <PointBars points={series.points} unit={series.unit} />
  }
  if (item.kind === 'grouped') {
    return <GroupedYearBars groups={series.groups} years={series.years} unit={series.unit} />
  }
  if (item.kind === 'nha') {
    return <NhaCanvas item={item} />
  }
  if (item.kind === 'groups') {
    return <GroupCanvas item={item} />
  }
  if (item.kind === 'industry') {
    return <IndustryCanvas item={item} />
  }
  if (item.kind === 'earnings') {
    return <EarningsCanvas item={item} />
  }
  if (item.kind === 'prices') {
    return <PriceCanvas item={item} />
  }
  if (item.kind === 'prices-current') {
    return <NewBasePriceCanvas item={item} />
  }
  if (item.kind === 'prices-states') {
    return <StatePriceCanvas item={item} />
  }
  if (item.kind === 'wages') {
    return <WageCanvas item={item} />
  }
  if (item.kind === 'debt') {
    return <DebtCanvas item={item} />
  }
  if (item.kind === 'clinics') {
    return <ClinicCanvas item={item} />
  }
  if (item.kind === 'facts') {
    return <FactCanvas item={item} />
  }
  if (item.kind === 'line') {
    return <FullPeriodTrend {...item.series} />
  }
  return null
}

// Shows one measure at a time. Each measure carries its own unit.
