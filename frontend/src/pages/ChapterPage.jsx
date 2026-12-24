import { CHAPTERS } from '../content/study.js'
import study from '../data/study.json'
import { formatNumber, longDate } from '../dashboardModel.js'
import { Bars, Compare, SourceLink } from '../reading.jsx'
import { usePath } from '../router.jsx'
import { chapterPath } from '../routes.js'
import { PeriodKey, markClass, StudyChapter } from '../studyParts.jsx'

const onlyAfter = ({ rows }) => rows?.every((row) => row.points.every((point) => point[2]))

function Table({ head, table }) {
  return (
    <table>
      <thead><tr>{head.map((name) => <th key={name}>{name}</th>)}</tr></thead>
      <tbody>
        {table.map(([name, ...values]) => (
          <tr key={name} className={name === 'India' ? 'is-highlighted' : undefined}>
            <td>{name}</td>
            {values.map((value, index) => <td key={head[index + 1]}>{formatNumber(value, 1)}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Figure({ figure, title, unit, note, label }) {
  const { bars, rows, table, head, period } = figure
  const notes = [
    bars && [unit, period].filter(Boolean).join(', ').concat('.'),
    note,
    onlyAfter(figure) && 'Both ends of this comparison come after 2014, so it shows recent change and not before against after.',
  ].filter(Boolean)
  return (
    <>
      {title && <h3>{title}</h3>}
      {bars && <Bars rows={bars} decimals={1} label={label} />}
      {rows && <Compare rows={rows} label={label} />}
      {table && <Table head={head} table={table} />}
      {notes.length > 0 && <p className="reading-note">{notes.join(' ')}</p>}
    </>
  )
}

export default function ChapterPage() {
  const path = usePath()
  const chapter = CHAPTERS.find((row) => chapterPath(row.id) === path)
  const { figures, findings, sources } = study.chapters[chapter.id]
  return (
    <StudyChapter id={chapter.id} measures={chapter.measures}>
      <h1>{chapter.title}</h1>
      <div className="answer">
        <h2>The short answer</h2>
        <p><strong>{chapter.short}</strong></p>
        {chapter.more && <p>{chapter.more}</p>}
      </div>
      <PeriodKey />

      {chapter.parts.map((part) => (
        <section key={part.title} className="part">
          <h2>{part.title}</h2>
          {part.answer && (
            <p className={`part-answer ${markClass(findings[part.finding].verdict)}`}>{part.answer}</p>
          )}
          <p>{part.text}</p>
          {part.figures.map(({ key, ...words }) => (
            <Figure key={key} figure={figures[key]} label={words.title ?? part.title} {...words} />
          ))}
          {part.caution && <p><strong>Be careful:</strong> {part.caution}</p>}
          {part.rule && (
            <details className="judged">
              <summary>How we decided. Confidence: {findings[part.finding].confidence.toLowerCase()}</summary>
              <p>{part.rule}</p>
            </details>
          )}
        </section>
      ))}

      <h2>What this cannot tell you</h2>
      <ul>{chapter.limits.map((limit) => <li key={limit}>{limit}</li>)}</ul>

      <h2>Sources</h2>
      <ul>
        {sources.map((source) => (
          <li key={source.name}>
            <SourceLink href={source.url}>{source.name}</SourceLink>. Checked on {longDate(source.accessed)}.
          </li>
        ))}
      </ul>
    </StudyChapter>
  )
}
