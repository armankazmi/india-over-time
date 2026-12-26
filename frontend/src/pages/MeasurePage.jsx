import { Suspense, lazy, useState } from 'react'
import { MEASURE_TEXT } from '../content/measures.js'
import pages from '../data/measurePages.json'
import overview from '../data/overview.json'
import {
  GROUPS,
  MEASURES,
  changeText,
  formatNumber,
  formatValue,
  measureAt,
  publishedRows,
  quantity,
  startsAtZero,
} from '../dashboardModel.js'
import { measureCsv, saveFile } from '../downloads.js'
import {
  Text, answerParts, isEnglish, language, listed, longDate, period as localPeriod, t, translated,
} from '../i18n.jsx'
import { Bars, DotGrid, ReadingPage, Source } from '../reading.jsx'
import { Link, usePath } from '../router.jsx'
import { measurePath, topicPath, worldPath } from '../routes.js'

const MeasureChart = lazy(() => import('../MeasureChart.jsx'))

const PUBLISHED = Object.fromEntries(overview.measures.map((measure) => [measure.id, measure]))
const LONG_LIST = 22
const ENDS = 5

// Whole numbers read best, but 99.9 must not become 100 and 2.2 must not become 2.
const rounded = (value) => (
  formatNumber(value, Math.abs(value) < 10 || (value < 100 && Math.round(value) === 100) ? 1 : 0)
)
const unitOf = ({ unit }) => (unit === '%' ? t('% change from a year earlier') : t(unit))
const unitNote = (measure, period) => t('Unit: {unit}, {period}.', { unit: unitOf(measure), period })
// A single day starts with its number, such as "31 March 2025".
const valueIn = (value, period) => t(/^\d{1,2} /.test(period) ? '{value} on {period}' : '{value} in {period}', { value, period })

function Lead({ measure, text }) {
  const [, period, value] = measure.latest
  const fall = value < 0 && text.leadFall
  const shown = fall ? -value : value
  const parts = (fall || text.lead).replaceAll('{period}', period).split(/(\{value\}|\{number\})/)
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
          ? t('Each dot is one baby out of 1,000 born. The large dark dots are babies who died before turning one.')
          : t('Each dot is {what}. The number of dark dots is rounded.', { what: text.dots })}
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
    return <p>{t('There is only one figure from the newest survey, so it cannot be compared with an earlier one yet.')}</p>
  }
  const said = points.map(([period, value]) => valueIn(quantity(measure, value), period))
  return (
    <p>
      {t('It was {list}.', { list: listed(said) })}
      {change.kind === '%' && ` ${t('{text}.', { text: changeText(measure).text })}`}
    </p>
  )
}

function Actions({ measure, fromZero, notes }) {
  const [copied, setCopied] = useState(false)
  const address = `${window.location.origin}${measurePath(measure.id)}`
  const file = `india-over-time-${measure.id}`

  const share = async () => {
    const url = isEnglish() ? address : `${address}?lang=${language.code}`
    const text = `${measure.question} ${answerParts(measure.answer.text, measure.answer.values).join('')}`
    // Closing the share menu rejects the promise, which is not an error.
    if (navigator.share) return navigator.share({ title: measure.title, text, url }).catch(() => {})
    await navigator.clipboard.writeText(url)
    setCopied(true)
  }
  const picture = async () => {
    const { measurePicture } = await import('../MeasureChart.jsx')
    const page = `India Over Time · ${window.location.host}${measurePath(measure.id)}`
    saveFile(await measurePicture(measure, fromZero, { title: measure.title, notes: [...notes, page] }), `${file}.png`)
  }
  const figures = () => {
    const csv = measureCsv(PUBLISHED[measure.id], address)
    saveFile(new Blob([csv], { type: 'text/csv;charset=utf-8' }), `${file}.csv`)
  }

  return (
    <div className="measure-actions">
      <button type="button" onClick={share}>{t('Share')}</button>
      <button type="button" onClick={picture}>{t('Download chart')}</button>
      <button type="button" onClick={figures}>{t('Download figures (CSV)')}</button>
      <span role="status">{copied && t('Link copied')}</span>
    </div>
  )
}

function States({ states, measure, text }) {
  const bars = (rows, label) => (
    <Bars rows={rows} scale={states.rows} decimals={measure.decimals} label={`${t('{measure} by state', { measure: measure.title })}, ${label}`} />
  )
  return (
    <>
      <h2>{t('Which states have the lowest and highest figures?')}</h2>
      {states.rows.length <= LONG_LIST ? bars(states.rows, t('all')) : (
        <>
          <h3>{t('Lowest')}</h3>
          {bars(states.rows.slice(0, ENDS), t('lowest'))}
          <h3>{t('Highest')}</h3>
          {bars(states.rows.slice(-ENDS), t('highest'))}
          <details>
            <summary>{t('All {count} states and union territories', { count: states.rows.length })}</summary>
            {bars(states.rows, t('all'))}
          </details>
        </>
      )}
      <p className="reading-note">
        {unitNote(measure, localPeriod(states.period))} {text.statesNote}
        {states.national && ` ${t('The survey’s figure for all India was {value}.', { value: `${formatNumber(states.national, 1)}%` })}`}
        {' '}<Link to="/states">{t('See more figures by state')}</Link>
      </p>
    </>
  )
}

function Countries({ countries, measure, text }) {
  const decimals = measure.id === 'infant-deaths' ? 1 : measure.decimals
  return (
    <>
      <h2>{t('How does India compare?')}</h2>
      <Bars rows={countries.rows} decimals={decimals} label={`${t('{measure} by country', { measure: measure.title })}, ${countries.year}`} />
      <p className="reading-note">
        {unitNote(measure, countries.year)} {t('India’s neighbours and a few other large developing countries.')}
        {countries.missing.length > 0 && ` ${t('No figure for that year: {names}.', { names: countries.missing.join(', ') })}`}
        {text.countriesNote && ` ${text.countriesNote}`}
        {' '}<Link to={worldPath(countries.code)}>{t('Compare more countries')}</Link>
      </p>
    </>
  )
}

export default function MeasurePage() {
  const measure = measureAt(usePath())
  const text = translated(MEASURE_TEXT[measure.id])
  const page = translated(pages[measure.id])
  const { bulletin, groups, states, countries } = page
  const rows = publishedRows(measure)
  const zero = startsAtZero(measure)
  const related = MEASURES.filter((row) => row.group === measure.group && row !== measure)
  const chartNotes = [
    t('Unit: {unit}.', { unit: unitOf(measure) }),
    measure.breakNote,
    measure.breakNote && t('Do not compare figures from either side of a split.'),
    !zero && t('The chart does not start at zero, so small changes look larger.'),
    measure.provisional && t('The newest figures may still be revised.'),
  ].filter(Boolean)
  const sourceNote = t('Source: {source}. Checked on {date}.', { source: measure.source, date: longDate(measure.accessed) })
  return (
    <ReadingPage>
      <p className="reading-back"><Link to={topicPath(measure.group)}>← {GROUPS.find((group) => group.id === measure.group).label}</Link></p>
      <h1>{measure.title}</h1>
      <Lead measure={measure} text={text} />
      {(text.dots || page.oneIn) && <Dots measure={measure} page={page} text={text} />}

      <h2>{t('What does this tell us?')}</h2>
      <p>{text.tells}</p>

      <h2>{t('How has it changed?')}</h2>
      <History measure={measure} />
      <Suspense fallback={<div className="measure-wait" />}>
        <MeasureChart measure={measure} fromZero={zero} />
      </Suspense>
      <p className="reading-note">{chartNotes.join(' ')}</p>
      <Actions measure={measure} fromZero={zero} notes={[chartNotes.join(' '), sourceNote]} />

      <h2>{t('How is it calculated?')}</h2>
      <p className="formula">{text.formula}</p>
      {text.how && <p>{text.how}</p>}

      <h2>{t('Where does the number come from?')}</h2>
      <p>
        {text.from}
        {bulletin && ` ${t('In {period} it covered {people} lakh people in {areas} sample areas across every state and union territory.', {
          period: measure.latest[1], people: formatNumber(bulletin.peopleCovered / 1e5, 1), areas: formatNumber(bulletin.sampleUnits, 0),
        })}`}
      </p>

      {bulletin && (
        <>
          <h2>{t('How exact is it?')}</h2>
          <p>
            <Text
              of="A survey cannot be perfectly exact. The Registrar General’s range for {period} is <b>{low} to {high}</b>, and the true rate is very likely to be inside it. So a change of 1 from one year to the next may not be a real change. State figures are less exact. The range for {state}, for example, is {stateLow} to {stateHigh}."
              tags={{ b: (text) => <strong>{text}</strong> }}
              values={{
                period: measure.latest[1], low: bulletin.range[0], high: bulletin.range[1],
                state: bulletin.stateExample.name, stateLow: bulletin.stateExample.range[0], stateHigh: bulletin.stateExample.range[1],
              }}
            />
          </p>
        </>
      )}

      {groups && (
        <>
          <h2>{text.groupsTitle}</h2>
          <p>{text.groupsText}</p>
          <Bars rows={groups.rows} decimals={measure.decimals} label={`${t('{measure} by group', { measure: measure.title })}, ${localPeriod(groups.period)}`} />
          <p className="reading-note">
            {text.groupsNote ?? unitNote(measure, localPeriod(groups.period))}
            {states?.source && ` ${t('From the National Family Health Survey.')}`}
          </p>
        </>
      )}
      {states && <States states={states} measure={measure} text={text} />}
      {countries && <Countries countries={countries} measure={measure} text={text} />}

      <h2>{t('What does it not tell us?')}</h2>
      <ul>{text.limits.map((limit) => <li key={limit}>{limit}</li>)}</ul>
      {text.careful && <p>{text.careful}</p>}

      <h2>{t('Sources')}</h2>
      <ul>
        <li>
          <Source of="<a>{source}</a>. Checked on {date}." href={measure.sourceUrl} source={measure.source} on={measure.accessed} />
        </li>
        {bulletin && (
          <li>
            <Source of="Survey size and ranges: <a>Sample Registration System bulletin</a>. Checked on {date}." href={bulletin.url} on={bulletin.accessed} />
          </li>
        )}
        {states?.source && states.source.url !== measure.sourceUrl && (
          <li>
            <Source of="States: <a>National Family Health Survey</a>. Checked on {date}." href={states.source.url} on={states.source.accessed} />
          </li>
        )}
        {countries && !measure.world && (
          <li>
            <Source of="Other countries: <a>World Bank</a>. Checked on {date}." href={`https://data.worldbank.org/indicator/${countries.code}`} on={countries.accessed} />
          </li>
        )}
      </ul>
      <details>
        <summary>{t('All {count} published figures for India', { count: formatNumber(rows.length, 0) })}</summary>
        <table>
          <thead><tr><th>{t('Period')}</th><th>{t(measure.unit)}</th></tr></thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={`${row.run}-${row.label}`} className={rows[index - 1] && rows[index - 1].run !== row.run ? 'is-break' : undefined}>
                <td>{row.label}</td><td>{formatNumber(row.value, measure.decimals)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>

      <nav aria-label={t('Related measures')}>
        <h2>{t('Related measures')}</h2>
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
