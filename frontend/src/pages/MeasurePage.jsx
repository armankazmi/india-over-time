import { Suspense, lazy } from 'react'
import { MEASURE_TEXT } from '../content/measures.js'
import pages from '../data/measurePages.json'
import {
  GROUPS,
  MEASURES,
  changeText,
  formatNumber,
  formatValue,
  longDate,
  measureAt,
  publishedRows,
  quantity,
  startsAtZero,
} from '../dashboardModel.js'
import { Bars, DotGrid, ReadingPage, SourceLink } from '../reading.jsx'
import { Link, usePath } from '../router.jsx'
import { measurePath, topicPath, worldPath } from '../routes.js'

const MeasureChart = lazy(() => import('../MeasureChart.jsx'))

const LONG_LIST = 22
const ENDS = 5

// Whole numbers read best, but 99.9 must not become 100 and 2.2 must not become 2.
const rounded = (value) => (
  formatNumber(value, Math.abs(value) < 10 || (value < 100 && Math.round(value) === 100) ? 1 : 0)
)
const unitNote = ({ unit }) => `Unit: ${unit === '%' ? '% change from a year earlier' : unit}`
const inPeriod = (label) => (/^\d+ [A-Z]/.test(label) ? `on ${label}` : `in ${label}`)

function Lead({ measure, text }) {
  const [, period, value] = measure.latest
  const fall = value < 0 && text.leadFall
  const shown = fall ? -value : value
  const parts = (fall || text.lead).replace('{period}', period).split(/(\{value\}|\{number\})/)
  return (
    <p className="reading-lead">
      {parts.map((part) => {
        if (part === '{value}') return <strong key={part}>{quantity(measure, shown)}</strong>
        if (part === '{number}') return <strong key={part}>{rounded(shown)}</strong>
        return part
      })}
    </p>
  )
}

function Dots({ measure, page, text }) {
  const { latest, change } = measure
  const total = page.oneIn ? 1000 : 100
  const points = [
    change && { period: change.since, value: change.from, oneIn: page.oneIn?.earlier },
    { period: latest[1], value: latest[2], oneIn: page.oneIn?.latest },
  ].filter(Boolean)
  return (
    <>
      <div className="dot-grids">
        {points.map((point) => <DotGrid key={point.period} total={total} decimals={measure.decimals} {...point} />)}
      </div>
      <p className="reading-note">
        {page.oneIn
          ? 'Each dot is one baby out of 1,000 born. The large dark dots are babies who died before turning one.'
          : `Each dot is ${text.dots}. The number of dark dots is rounded.`}
      </p>
    </>
  )
}

function History({ measure }) {
  const run = measure.runs.at(-1).filter(([, , value]) => value !== null)
  const { change, latest } = measure
  const points = [
    [run[0][1], run[0][2]],
    change && [change.since, change.from],
    [latest[1], latest[2]],
  ].filter((point, index, all) => point && all.findIndex((other) => other?.[0] === point[0]) === index)
  if (points.length === 1) {
    return <p>There is only one figure from the newest survey, so it cannot be compared with an earlier one yet.</p>
  }
  const said = points.map(([period, value]) => `${quantity(measure, value)} ${inPeriod(period)}`)
  return (
    <p>
      It was {said.slice(0, -1).join(', ')} and {said.at(-1)}.
      {change.kind === '%' && ` ${changeText(measure).text}.`}
    </p>
  )
}

function States({ states, measure, text }) {
  const bars = (rows, label) => (
    <Bars rows={rows} scale={states.rows} decimals={measure.decimals} label={`${measure.title} by state, ${label}`} />
  )
  return (
    <>
      <h2>Which states have the lowest and highest figures?</h2>
      {states.rows.length <= LONG_LIST ? bars(states.rows, 'all') : (
        <>
          <h3>Lowest</h3>
          {bars(states.rows.slice(0, ENDS), 'lowest')}
          <h3>Highest</h3>
          {bars(states.rows.slice(-ENDS), 'highest')}
          <details>
            <summary>All {states.rows.length} states and union territories</summary>
            {bars(states.rows, 'all')}
          </details>
        </>
      )}
      <p className="reading-note">
        {unitNote(measure)}, {states.period}. {text.statesNote}
        {states.national && ` The survey’s figure for all India was ${formatNumber(states.national, 1)}%.`}
        {' '}<Link to="/states">See more figures by state</Link>.
      </p>
    </>
  )
}

function Countries({ countries, measure, text }) {
  const decimals = measure.id === 'infant-deaths' ? 1 : measure.decimals
  return (
    <>
      <h2>How does India compare?</h2>
      <Bars rows={countries.rows} decimals={decimals} label={`${measure.title} by country, ${countries.year}`} />
      <p className="reading-note">
        {unitNote(measure)}, {countries.year}. India’s neighbours and a few other large developing countries.
        {countries.missing.length > 0 && ` No figure for that year: ${countries.missing.join(', ')}.`}
        {text.countriesNote && ` ${text.countriesNote}`}
        {' '}<Link to={worldPath(countries.code)}>Compare more countries</Link>.
      </p>
    </>
  )
}

export default function MeasurePage() {
  const measure = measureAt(usePath())
  const text = MEASURE_TEXT[measure.id]
  const page = pages[measure.id]
  const { bulletin, groups, states, countries } = page
  const rows = publishedRows(measure)
  const zero = startsAtZero(measure)
  const related = MEASURES.filter((row) => row.group === measure.group && row !== measure)
  return (
    <ReadingPage>
      <p className="reading-back"><Link to={topicPath(measure.group)}>← {GROUPS.find((group) => group.id === measure.group).label}</Link></p>
      <h1>{measure.title}</h1>
      <Lead measure={measure} text={text} />
      {(text.dots || page.oneIn) && <Dots measure={measure} page={page} text={text} />}

      <h2>What does this tell us?</h2>
      <p>{text.tells}</p>

      <h2>How has it changed?</h2>
      <History measure={measure} />
      <Suspense fallback={<div className="measure-wait" />}>
        <MeasureChart measure={measure} fromZero={zero} />
      </Suspense>
      <p className="reading-note">
        {unitNote(measure)}. {measure.breakNote && `${measure.breakNote} Do not compare figures from either side of a split. `}
        {!zero && 'The chart does not start at zero, so small changes look larger. '}
        {measure.provisional && 'The newest figures may still be revised.'}
      </p>

      <h2>How is it calculated?</h2>
      <p className="formula">{text.formula}</p>
      {text.how && <p>{text.how}</p>}

      <h2>Where does the number come from?</h2>
      <p>
        {text.from}
        {bulletin && ` In ${measure.latest[1]} it covered ${formatNumber(bulletin.peopleCovered / 1e5, 1)} lakh people in ${formatNumber(bulletin.sampleUnits, 0)} sample areas across every state and union territory.`}
      </p>

      {bulletin && (
        <>
          <h2>How exact is it?</h2>
          <p>
            A survey cannot be perfectly exact. The Registrar General’s range for {measure.latest[1]} is{' '}
            <strong>{bulletin.range[0]} to {bulletin.range[1]}</strong>, and the true rate is very likely to be inside it.
            So a change of 1 from one year to the next may not be a real change. State figures are less exact. The range
            for {bulletin.stateExample.name}, for example, is {bulletin.stateExample.range[0]} to {bulletin.stateExample.range[1]}.
          </p>
        </>
      )}

      {groups && (
        <>
          <h2>{text.groupsTitle}</h2>
          <p>{text.groupsText}</p>
          <Bars rows={groups.rows} decimals={measure.decimals} label={`${measure.title} by group, ${groups.period}`} />
          <p className="reading-note">
            {text.groupsNote ?? `${unitNote(measure)}, ${groups.period}.`}
            {states?.source && ' From the National Family Health Survey.'}
          </p>
        </>
      )}
      {states && <States states={states} measure={measure} text={text} />}
      {countries && <Countries countries={countries} measure={measure} text={text} />}

      <h2>What does it not tell us?</h2>
      <ul>{text.limits.map((limit) => <li key={limit}>{limit}</li>)}</ul>
      {text.careful && <p>{text.careful}</p>}

      <h2>Sources</h2>
      <ul>
        <li>
          <SourceLink href={measure.sourceUrl}>{measure.source}</SourceLink>. Checked on {longDate(measure.accessed)}.
        </li>
        {bulletin && (
          <li>
            Survey size and ranges: <SourceLink href={bulletin.url}>Sample Registration System bulletin</SourceLink>.
            Checked on {longDate(bulletin.accessed)}.
          </li>
        )}
        {states?.source && states.source.url !== measure.sourceUrl && (
          <li>
            States: <SourceLink href={states.source.url}>National Family Health Survey</SourceLink>.
            Checked on {longDate(states.source.accessed)}.
          </li>
        )}
        {countries && !measure.world && (
          <li>
            Other countries: <SourceLink href={`https://data.worldbank.org/indicator/${countries.code}`}>World Bank</SourceLink>.
            Checked on {longDate(countries.accessed)}.
          </li>
        )}
      </ul>
      <details>
        <summary>All {rows.length.toLocaleString('en-IN')} published figures for India</summary>
        <table>
          <thead><tr><th>Period</th><th>{measure.unit}</th></tr></thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={`${row.run}-${row.label}`} className={rows[index - 1] && rows[index - 1].run !== row.run ? 'is-break' : undefined}>
                <td>{row.label}</td><td>{formatNumber(row.value, measure.decimals)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>

      <nav aria-label="Related measures">
        <h2>Related measures</h2>
        <ul className="related">
          {related.map((row) => (
            <li key={row.id}>
              <Link to={measurePath(row.id)}>{row.title}</Link> <span>{formatValue(row, row.latest[2])}</span>
            </li>
          ))}
        </ul>
      </nav>
    </ReadingPage>
  )
}
