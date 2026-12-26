import { MEASURE_TITLES } from './dashboardModel.js'
import { t } from './i18n.jsx'
import { ShareRow } from './ShareRow.jsx'
import { ReadingPage } from './reading.jsx'
import { Link } from './router.jsx'
import { chapterPath, measurePath } from './routes.js'
import { ANSWERS, CHAPTERS, UNANSWERED } from './studyModel.js'

const ALL = [...CHAPTERS, UNANSWERED]
const MARKS = {
  Supported: 'yes', 'Partially supported': 'partly', 'Broadly unchanged': 'same', 'Not supported': 'no',
}

export function DraftNote() {
  return (
    <p className="draft-note">
      <strong>{t('Draft')}</strong> {t('This study is being reviewed. Its text and answers may still change.')}
    </p>
  )
}

export const markClass = (verdict) => `answer-mark is-${MARKS[verdict]}`

export function AnswerMark({ verdict }) {
  return <span className={markClass(verdict)}>{ANSWERS[verdict]}</span>
}

export function PeriodKey() {
  return (
    <p className="period-key">
      <span className="is-before">{t('Up to 2014')}</span>
      <span className="is-after">{t('After 2014')}</span>
    </p>
  )
}

export function StudyChapter({ id, measures = [], files, children }) {
  const place = ALL.findIndex((chapter) => chapter.id === id)
  const [previous, next] = [ALL[place - 1], ALL[place + 1]]
  return (
    <ReadingPage className="study-chapter">
      <aside>
        <Link to="/study">{t('India before and after 2014')}</Link>
        <ol>
          {ALL.map((chapter) => (
            <li key={chapter.id}>
              <Link to={chapterPath(chapter.id)} aria-current={chapter.id === id ? 'page' : undefined}>{chapter.topic}</Link>
            </li>
          ))}
        </ol>
      </aside>
      <div>
        <p className="reading-back"><Link to="/study">{t('← All chapters')}</Link></p>
        <DraftNote />
        <p className="kicker">{id === UNANSWERED.id ? ALL[place].topic : t('Chapter {number} · {topic}', { number: place + 1, topic: ALL[place].topic })}</p>
        {children}
        <ShareRow title={ALL[place].title} text={`${ALL[place].title} ${ALL[place].short}`} path={chapterPath(id)} files={files} />
        {measures.length > 0 && (
          <>
            <h2>{t('Latest figures')}</h2>
            <ul>
              {measures.map((measure) => (
                <li key={measure}><Link to={measurePath(measure)}>{MEASURE_TITLES[measure]}</Link></li>
              ))}
            </ul>
          </>
        )}
        <nav className="chapter-links" aria-label={t('Previous and next chapter')}>
          {previous ? <Link to={chapterPath(previous.id)}>← {previous.topic}</Link> : <span />}
          {next && <Link to={chapterPath(next.id)}>{next.topic} →</Link>}
        </nav>
      </div>
    </ReadingPage>
  )
}
