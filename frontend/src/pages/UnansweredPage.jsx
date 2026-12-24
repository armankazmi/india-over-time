import { UNANSWERED } from '../content/study.js'
import study from '../data/study.json'
import { MEASURE_TITLES } from '../dashboardModel.js'
import { Link } from '../router.jsx'
import { measurePath } from '../routes.js'
import { StudyChapter } from '../studyParts.jsx'

export default function UnansweredPage() {
  return (
    <StudyChapter id={UNANSWERED.id}>
      <h1>{UNANSWERED.title}</h1>
      <p className="reading-lead">
        {UNANSWERED.short} We list them because leaving them out would make the study look more complete than it is.
      </p>
      {study.unanswered.map((id) => {
        const { question, missing, measure } = UNANSWERED.questions[id]
        return (
          <section key={id} className="part">
            <h2>{question}</h2>
            <p>{missing}</p>
            {measure && <p>What we do have: <Link to={measurePath(measure)}>{MEASURE_TITLES[measure]}</Link>.</p>}
          </section>
        )
      })}
    </StudyChapter>
  )
}
