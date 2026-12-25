import { useRef, useState } from 'react'
import { AnswerPicture } from '../AnswerPicture.jsx'
import { Shell, Spine } from '../layout.jsx'
import { TopicPicture } from '../TopicPicture.jsx'
import { TrendLine } from '../TrendLine.jsx'
import { MEASURE_TEXT } from '../content/measures.js'
import { Answer, Text, longDate, t } from '../i18n.jsx'
import { Link, useQuery } from '../router.jsx'
import { measurePath, topicPath } from '../routes.js'
import { GENERATED, GROUPS, MEASURES, formatValue, trendOf } from '../dashboardModel.js'

// The styles hide questions after the fourth on a phone until the reader asks for all of them.
const SHOWN_FIRST = 6
const SHOWN_FIRST_ON_PHONE = 4

function History({ measure }) {
  const [low, high] = trendOf(measure).range
  return (
    <div className="question-history">
      <p><span>{t('Highest {value}', { value: formatValue(measure, high) })}</span><span>{t('Lowest {value}', { value: formatValue(measure, low) })}</span></p>
      <TrendLine measure={measure} />
      <p>{t(MEASURE_TEXT[measure.id].tells)}</p>
      <small>{measure.breakNote} {t('Source: {source}.', { source: measure.source })}</small>
      <Link to={measurePath(measure.id)}>
        {t('Read the full explanation')}<span className="visually-hidden">: {measure.title}</span>
      </Link>
    </div>
  )
}

function ThenAndNow({ measure }) {
  const { change, latest, picture } = measure
  const rows = [{ period: latest[1], value: formatValue(measure, latest[2]) }]
  if (change) rows.unshift({ period: change.since, value: formatValue(measure, change.from) })
  return (
    <>
      <AnswerPicture picture={picture} rows={rows} />
      {!change && <p className="not-compared">{t('Earlier surveys asked in a different way, so we do not compare.')}</p>}
    </>
  )
}

function Question({ measure }) {
  const [open, setOpen] = useState(false)
  return (
    <li className="question">
      <h2>{measure.question}</h2>
      <p><Answer {...measure.answer} /></p>
      <div className="question-figures">
        {open ? <History measure={measure} /> : <ThenAndNow measure={measure} />}
        <button type="button" aria-expanded={open} onClick={() => setOpen((was) => !was)}>
          {open ? t('Close') : t('See how it changed')}
          <span className="visually-hidden">: {measure.question}</span>
        </button>
      </div>
    </li>
  )
}

function Questions({ topic, next, onNext }) {
  const [all, setAll] = useState(false)
  const measures = MEASURES.filter((measure) => measure.group === topic.id)
  const onlyOnPhone = measures.length <= SHOWN_FIRST
  return (
    <>
      <ul className={all ? 'questions' : 'questions is-short'}>
        {measures.slice(0, all ? undefined : SHOWN_FIRST).map((measure) => (
          <Question key={measure.id} measure={measure} />
        ))}
      </ul>
      <div className="question-links">
        {!all && measures.length > SHOWN_FIRST_ON_PHONE && (
          <button type="button" className={onlyOnPhone ? 'only-on-phone' : undefined} onClick={() => setAll(true)}>
            {t('Show all {count} questions', { count: measures.length })}
          </button>
        )}
        <Link to={topicPath(next.id)} onClick={onNext}>{t('Next: {topic}', { topic: next.label })}</Link>
      </div>
    </>
  )
}

export default function DashboardPage() {
  const page = useRef(null)
  const chosen = useQuery('topic')
  const index = Math.max(0, GROUPS.findIndex((group) => group.id === chosen))
  const topic = GROUPS[index]

  return (
    <Shell>
      <header className="top is-menu-only"><Spine /></header>
      <main className="dashboard" ref={page}>
        <div>
          <h1>{t('How is India doing?')}</h1>
          <p>{t('Choose a topic. Every answer comes from official figures.')}</p>
          <nav className="topics" aria-label={t('Topics')}>
            {GROUPS.map((group) => (
              <Link key={group.id} to={topicPath(group.id)} aria-current={group === topic ? 'true' : undefined}>
                <TopicPicture id={group.id} />
                {group.label}
              </Link>
            ))}
          </nav>
          <Questions
            key={topic.id}
            topic={topic}
            next={GROUPS[(index + 1) % GROUPS.length]}
            onNext={() => page.current.scrollTo(0, 0)}
          />
          <p className="more-pages">
            <Text
              of="More ways to look at the figures: <today>India today</today>, <since>Since 2005</since> and <long>The long record</long>. Last checked on {date}."
              tags={{
                today: (text) => <Link to="/today">{text}</Link>,
                since: (text) => <Link to="/since-2005">{text}</Link>,
                long: (text) => <Link to="/long-record">{text}</Link>,
              }}
              values={{ date: longDate(GENERATED) }}
            />
          </p>
        </div>
      </main>
    </Shell>
  )
}
