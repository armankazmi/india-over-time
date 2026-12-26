import { useEffect, useRef, useState } from 'react'
import IndiaMap from '../IndiaMap.jsx'
import { ShareRow } from '../ShareRow.jsx'
import { csvFile, stateCsv, stateMeasureCsv } from '../downloads.js'
import { TopicPicture } from '../TopicPicture.jsx'
import { Answer as Sentence, Text, answerParts, longDate, t } from '../i18n.jsx'
import { Shell, Spine } from '../layout.jsx'
import { Link, navigate, useQuery } from '../router.jsx'
import { measurePath, stateMapPath, statePath } from '../routes.js'
import {
  ENGLISH_STATES,
  MAP_MEASURES,
  STATES,
  STATE_GROUPS,
  STATE_MEASURES,
  askedIn,
  colourOf,
  columnsOf,
  englishMeasure,
  formatFigure,
  gapsOf,
  periodOf,
  valuesOf,
} from '../statesModel.js'

const SHOWN_FIRST = 'women-in-work'
const WIDE_SCREEN = '(min-width: 761px)'

function StateSelect({ label, value = '', className = '' }) {
  return (
    <label className={`state-select ${className}`}>
      {label}
      <select value={value} onChange={(event) => navigate(statePath(event.target.value))}>
        {!value && <option value="" disabled>{t('Choose a state')}</option>}
        {STATES.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
      </select>
    </label>
  )
}

function QuestionSelect({ measure }) {
  return (
    <label className="state-select">
      {t('Colour the map by')}
      <select value={measure.id} onChange={(event) => navigate(stateMapPath(event.target.value))}>
        {STATE_GROUPS.map((group) => {
          const measures = askedIn(group, MAP_MEASURES)
          return measures.length > 0 && (
            <optgroup key={group.id} label={group.label}>
              {measures.map(({ id, question }) => <option key={id} value={id}>{question}</option>)}
            </optgroup>
          )
        })}
      </select>
    </label>
  )
}

function AllStates({ measure }) {
  const rows = valuesOf(measure)
  const [highest, lowest] = [rows[0].value, rows.at(-1).value]
  const colour = (value) => colourOf(value, lowest, highest)
  const missing = STATES.filter(({ id }) => !(id in measure.states)).map(({ name }) => name)
  return (
    <div>
      <div className="state-choice">
        <div>
          <h1>{t('How is your state doing?')}</h1>
          <p>{t('Choose your state, or pick it on the map.')}</p>
          <StateSelect label={t('Your state')} className="is-first" />
          <QuestionSelect measure={measure} />
          <p className="state-key">
            {formatFigure(measure, lowest)}
            <i style={{ background: `linear-gradient(90deg, ${[lowest, (lowest + highest) / 2, highest].map(colour)})` }} />
            {formatFigure(measure, highest)}
          </p>
          <p className="state-note">{t('Darker means a higher figure, which is not always better.')}</p>
        </div>
        <IndiaMap
          mode="values"
          fills={Object.fromEntries(rows.map(({ id, value }) => [id, colour(value)]))}
          hoverTips={Object.fromEntries(rows.map(({ id, name, value }) => [id, { name, value: formatFigure(measure, value) }]))}
          onSelect={({ id }) => navigate(statePath(id))}
        />
      </div>
      <section className="state-figures">
        <h2>{measure.question}</h2>
        <p>
          {t('All India, {period}:', { period: measure.period })} <Sentence text={measure.answer} values={measure.indiaAnswer} /> {measure.note}
        </p>
        <ShareRow
          title={measure.question}
          text={`${measure.question} ${t('All India, {period}:', { period: measure.period })} ${answerParts(measure.answer, measure.indiaAnswer).join('')}`}
          path={stateMapPath(measure.id)}
          files={[{
            label: t('Download figures (CSV)'),
            name: `india-over-time-states-${measure.id}.csv`,
            make: () => csvFile(stateMeasureCsv(englishMeasure(measure.id), ENGLISH_STATES, `${window.location.origin}${stateMapPath(measure.id)}`)),
          }]}
        />
        <ul>
          {rows.map(({ id, name, value, otherPeriod }) => (
            <li key={id}>
              <Link to={statePath(id)}>
                <i style={{ background: colour(value) }} />
                <span>{name}</span>
                <strong>{formatFigure(measure, value)}{otherPeriod && <small> {otherPeriod}</small>}</strong>
              </Link>
            </li>
          ))}
        </ul>
        {missing.length > 0 && <p className="state-note">{t('No figure for {names}.', { names: missing.join(', ') })} {measure.gap}</p>}
        <p className="state-note"><Text of="Source: <a>{source}</a>." tags={{ a: (text) => <a href={measure.sourceUrl}>{text}</a> }} values={{ source: measure.source }} /></p>
      </section>
    </div>
  )
}

function Answer({ measure, state }) {
  const [open, setOpen] = useState(false)
  const { value, answer, earlier } = measure.states[state.id]
  const period = periodOf(measure, state.id)
  const compared = measure.india !== null
  const width = (figure) => ({ width: `${(figure / measure.full) * 100}%` })
  return (
    <li>
      <button type="button" className="state-answer" aria-expanded={open} onClick={() => setOpen((was) => !was)}>
        <span>{measure.question}</span>
        <strong>{formatFigure(measure, value)}</strong>
        <span className="state-bars" aria-hidden="true">
          {measure.full && <><i className="is-state" style={width(value)} /><i style={width(measure.india)} /></>}
        </span>
        <small>{compared ? t('India {value}', { value: formatFigure(measure, measure.india) }) : period}</small>
      </button>
      {open && (
        <div className="state-detail">
          <p><Sentence text={measure.answer} values={answer} /></p>
          {earlier !== undefined && (
            <p>{t('It was {value} in {period}.', { value: formatFigure(measure, earlier), period: measure.earlierPeriod })}</p>
          )}
          {measure.note && <p>{measure.note}</p>}
          <small>
            {compared && period !== measure.period
              ? t('Figure for {period}, and for {other} for India.', { period, other: measure.period })
              : t('Figure for {period}.', { period })}
            {' '}
            <Text
              of="Source: <a>{source}</a>, read on {date}."
              tags={{ a: (text) => <a href={measure.sourceUrl}>{text}</a> }}
              values={{ source: measure.source, date: longDate(measure.accessed) }}
            />
          </small>
          {!measure.isTotal && <Link to={stateMapPath(measure.id)}>{t('Compare all states')}</Link>}
          {measure.explained && <Link to={measurePath(measure.id)}>{t('See India over time')}</Link>}
        </div>
      )}
    </li>
  )
}

function Topic({ topic, state, open }) {
  return (
    <details open={open}>
      <summary>
        <TopicPicture id={topic.id} />
        <h2>{topic.label}</h2>
        <small>{topic.measures.length === 1 ? t('1 question') : t('{count} questions', { count: topic.measures.length })}</small>
      </summary>
      <ul>
        {topic.measures.map((measure) => <Answer key={measure.id} measure={measure} state={state} />)}
      </ul>
    </details>
  )
}

function OneState({ state }) {
  const heading = useRef(null)
  const [wide] = useState(() => window.matchMedia(WIDE_SCREEN).matches)
  const answered = STATE_MEASURES.filter((measure) => state.id in measure.states)
  const topics = STATE_GROUPS
    .map((group) => ({ ...group, measures: askedIn(group, answered) }))
    .filter((topic) => topic.measures.length > 0)
  const gaps = gapsOf(state.id)

  useEffect(() => heading.current.focus({ preventScroll: true }), [])

  return (
    <div>
      <div className="state-title">
        <div>
          <Link to="/states" className="state-back">{t('← Map of all states')}</Link>
          <h1 ref={heading} tabIndex={-1}>{t('How is {state} doing?', { state: state.name })}</h1>
          <p>{t('{count} questions, answered with official figures. Open one to read more.', { count: answered.length })}</p>
          <StateSelect label={t('Change state')} value={state.id} />
          <ShareRow
            title={t('How is {state} doing?', { state: state.name })}
            text={t('{count} questions about {state}, answered with official figures.', { count: answered.length, state: state.name })}
            path={statePath(state.id)}
            files={[{
              label: t('Download figures (CSV)'),
              name: `india-over-time-${state.id}.csv`,
              make: () => csvFile(stateCsv(
                ENGLISH_STATES.find(({ id }) => id === state.id),
                STATE_MEASURES.map(({ id }) => englishMeasure(id)),
                `${window.location.origin}${statePath(state.id)}`,
              )),
            }]}
          />
        </div>
        <IndiaMap
          mode="values"
          fills={{ [state.id]: 'var(--accent)' }}
          hoverTips={Object.fromEntries(STATES.map(({ id, name }) => [id, { name, value: t('Open this state') }]))}
          selectedId={state.id}
          onSelect={(shape) => shape && navigate(statePath(shape.id))}
        />
      </div>
      <p className="state-legend">
        <span><i className="is-state" />{state.name}</span>
        <span><i />{t('All India')}</span>
      </p>
      <div className="state-topics">
        {columnsOf(topics).map((column) => (
          <div key={column[0].id}>
            {column.map((topic) => (
              <Topic key={topic.id} topic={topic} state={state} open={wide || topic === topics[0]} />
            ))}
          </div>
        ))}
      </div>
      {gaps.length > 0 && (
        <section className="state-gaps">
          <h2>{t('No figure for {names}', { names: state.name })}</h2>
          {gaps.map(({ reason, questions }) => <p key={reason}>{reason} {questions.join(' ')}</p>)}
        </section>
      )}
    </div>
  )
}

export default function StatesPage() {
  const chosen = useQuery('state')
  const shown = useQuery('show')
  const state = STATES.find(({ id }) => id === chosen)
  const measure = MAP_MEASURES.find(({ id }) => id === shown) ?? MAP_MEASURES.find(({ id }) => id === SHOWN_FIRST)

  return (
    <Shell>
      <header className="top is-menu-only"><Spine /></header>
      <main className="dashboard" key={state?.id}>
        {state ? <OneState state={state} /> : <AllStates measure={measure} />}
      </main>
    </Shell>
  )
}
