import { useEffect } from 'react'
import { METHOD, PUBLISHERS, STUDY_METHOD } from '../content/method.js'
import { ReadingPage } from '../reading.jsx'
import { Link } from '../router.jsx'
import { AnswerMark } from '../studyParts.jsx'

const REPOSITORY = 'https://github.com/armankazmi/india-over-time'

function Terms({ rows }) {
  return (
    <dl className="method-terms">
      {rows.map(([term, meaning]) => (
        <div key={term}><dt>{term}</dt><dd>{meaning}</dd></div>
      ))}
    </dl>
  )
}

export default function MethodPage() {
  useEffect(() => {
    if (window.location.hash === '#study') document.getElementById('study').scrollIntoView()
  }, [])

  return (
    <ReadingPage>
      <h1>{METHOD.title}</h1>
      <p className="reading-lead">{METHOD.lead}</p>
      <p><a href="#study">Skip to how we made the study</a></p>

      <ol className="method-steps">
        {METHOD.steps.map(([title, detail]) => (
          <li key={title}><strong>{title}</strong><p>{detail}</p></li>
        ))}
      </ol>

      <h2>How to read the figures</h2>
      <Terms rows={METHOD.reading} />

      <h2>What we do not do</h2>
      <ul>{METHOD.never.map((rule) => <li key={rule}>{rule}</li>)}</ul>

      <h2>Where the figures come from</h2>
      <ul className="method-publishers">
        {PUBLISHERS.map(({ name, url, what }) => (
          <li key={name}>
            <a href={url} target="_blank" rel="noopener noreferrer">{name}</a>
            <span>{what}</span>
          </li>
        ))}
      </ul>

      <section id="study" className="method-study">
        <h2>How we made the study</h2>
        <p>{STUDY_METHOD.lead}</p>
        <ol>{STUDY_METHOD.steps.map((step) => <li key={step}>{step}</li>)}</ol>
        <h3>The four answers</h3>
        <Terms rows={Object.entries(STUDY_METHOD.answers).map(([verdict, meaning]) => [<AnswerMark key={verdict} verdict={verdict} />, meaning])} />
        <h3>How sure we are</h3>
        <Terms rows={STUDY_METHOD.confidence} />
        <p><Link to="/study">Read the study</Link>, or see <Link to="/findings">every question with its rule and figures</Link>.</p>
      </section>

      <h2>Check our work</h2>
      <p>
        The figures, the code and the rules are public <a href={REPOSITORY} target="_blank" rel="noopener noreferrer">on GitHub</a>.
        If you find a mistake, write to <a href="mailto:indiaoutcomes@gmail.com">indiaoutcomes@gmail.com</a>.
      </p>
    </ReadingPage>
  )
}
