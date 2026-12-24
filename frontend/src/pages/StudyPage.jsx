import { ANSWERS, CHAPTERS, STUDY, UNANSWERED } from '../content/study.js'
import study from '../data/study.json'
import { Compare, ReadingPage } from '../reading.jsx'
import { Link } from '../router.jsx'
import { chapterPath } from '../routes.js'
import { AnswerMark, DraftNote, PeriodKey } from '../studyParts.jsx'

const GROWTH = study['economic-growth']
const growthRow = (id, name) => {
  const way = GROWTH.ways.find((row) => row.id === id)
  return {
    name,
    unit: '%',
    decimals: 1,
    points: [['2004-05 to 2013-14', way.before, false], [`2014-15 to ${GROWTH.last}`, way.after, true]],
  }
}
const GROWTH_COVER = {
  rows: [growthRow('all', 'Every year counted'), growthRow('crises', 'Without the crisis years')],
  caption: 'Average economic growth a year',
}

function coverOf({ id, cover }) {
  if (!cover) return GROWTH_COVER
  const rows = [cover.figure].flat().flatMap((key) => study.chapters[id].figures[key].rows)
  return {
    caption: cover.caption,
    rows: cover.rows.map((name, index) => ({
      ...rows.find((row) => row.name === name), name: cover.names?.[index] ?? name,
    })),
  }
}

function ChapterCard({ chapter, number }) {
  const { rows, caption } = coverOf(chapter)
  const scored = (chapter.parts ?? []).filter((part) => part.finding)
  return (
    <li className="chapter-card">
      <div>
        <p className="kicker">Chapter {number} · {chapter.topic}</p>
        <h3><Link to={chapterPath(chapter.id)}>{chapter.title}</Link></h3>
        <p className="chapter-short">{chapter.short}</p>
        {scored.length > 0 && (
          <ul className="chapter-answers">
            {scored.map((part) => (
              <li key={part.finding}>
                <AnswerMark verdict={study.chapters[chapter.id].findings[part.finding].verdict} />
                <span>{part.title}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="chapter-figure">
        {caption && <p>{caption}</p>}
        <Compare rows={rows} label={caption ?? chapter.topic} />
      </div>
    </li>
  )
}

export default function StudyPage() {
  return (
    <ReadingPage className="study-cover">
      <DraftNote />
      <header className="study-hero">
        <div>
          <h1>{STUDY.title}</h1>
          <p className="reading-lead">{STUDY.lead}</p>
        </div>
        <div className="study-key">
          <h2>How to read it</h2>
          <PeriodKey />
          <p className="answer-key">
            {Object.keys(ANSWERS).map((verdict) => <AnswerMark key={verdict} verdict={verdict} />)}
          </p>
          <p>Each mark answers the question beside it. The chapter explains the rule behind it.</p>
        </div>
      </header>

      <h2 className="visually-hidden">Chapters</h2>
      <ol className="chapters">
        {CHAPTERS.map((chapter, index) => <ChapterCard key={chapter.id} chapter={chapter} number={index + 1} />)}
        <li className="chapter-card is-unanswered">
          <div>
            <p className="kicker">{UNANSWERED.topic}</p>
            <h3><Link to={chapterPath(UNANSWERED.id)}>{UNANSWERED.title}</Link></h3>
            <p className="chapter-short">{UNANSWERED.short}</p>
          </div>
          <ul>
            {study.unanswered.map((id) => <li key={id}>{UNANSWERED.questions[id].question}</li>)}
          </ul>
        </li>
      </ol>

      <div className="study-notes">
        <section>
          <h2>Why 2014?</h2>
          <p>{STUDY.why}</p>
          <h2>See all the details</h2>
          <ul>
            <li><Link to="/findings">Every question</Link>, with its rule, result and figures.</li>
            <li><Link to="/before-after-2014">Every ten-year comparison</Link>, year by year.</li>
            <li><Link to="/method">Our method and sources</Link>.</li>
          </ul>
        </section>
        <section>
          <h2>How we worked it out</h2>
          <ul>{STUDY.how.map((step) => <li key={step}>{step}</li>)}</ul>
        </section>
        <section>
          <h2>What this cannot tell you</h2>
          <ul>{STUDY.limits.map((limit) => <li key={limit}>{limit}</li>)}</ul>
        </section>
      </div>
    </ReadingPage>
  )
}
