import { MEASURE_TITLES } from '../dashboardModel.js'
import { Text, t } from '../i18n.jsx'
import { Link } from '../router.jsx'
import { measurePath } from '../routes.js'
import { UNANSWERED, study } from '../studyModel.js'
import { StudyChapter } from '../studyParts.jsx'

export default function UnansweredPage() {
  return (
    <StudyChapter id={UNANSWERED.id}>
      <h1>{UNANSWERED.title}</h1>
      <p className="reading-lead">
        {UNANSWERED.short} {t('We list them because leaving them out would make the study look more complete than it is.')}
      </p>
      {study.unanswered.map((id) => {
        const { question, missing, measure } = UNANSWERED.questions[id]
        return (
          <section key={id} className="part">
            <h2>{question}</h2>
            <p>{missing}</p>
            {measure && <p><Text of="What we do have: <a>{measure}</a>." tags={{ a: (text) => <Link to={measurePath(measure)}>{text}</Link> }} values={{ measure: MEASURE_TITLES[measure] }} /></p>}
          </section>
        )
      })}
    </StudyChapter>
  )
}
