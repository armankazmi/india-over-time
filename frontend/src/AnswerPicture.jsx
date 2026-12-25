const PEOPLE = 10
const SPACE = 50
const BODY = 36
const HEIGHT = 96

const person = (index) => {
  const middle = index * SPACE + SPACE / 2
  return `M${middle - 13} 13a13 13 0 1 0 26 0a13 13 0 1 0-26 0Z`
    + `M${middle - BODY / 2} ${HEIGHT}V50a18 20 0 0 1 ${BODY} 0V${HEIGHT}Z`
}
const ROW = Array.from({ length: PEOPLE }, (_, index) => person(index)).join('')

// The gaps between people are skipped, so that 46% fills four people and six tenths of the fifth.
function edgeOf(filled) {
  const count = Math.min(PEOPLE - 1, Math.floor(filled * PEOPLE))
  const part = filled * PEOPLE - count
  return (count * SPACE + (SPACE - BODY) / 2 + part * BODY) / (PEOPLE * SPACE)
}

const clip = (share) => ({ clipPath: `inset(0 ${((1 - share) * 100).toFixed(2)}% 0 0)` })

function PeopleRow({ filled }) {
  return (
    <div className="people-row" aria-hidden="true">
      <svg viewBox={`0 0 ${PEOPLE * SPACE} ${HEIGHT}`}><path d={ROW} /></svg>
      <svg viewBox={`0 0 ${PEOPLE * SPACE} ${HEIGHT}`} className="is-filled" style={clip(edgeOf(filled))}>
        <path d={ROW} />
      </svg>
    </div>
  )
}

function Bar({ filled, isShare }) {
  return (
    <div className={isShare ? 'answer-bar is-share' : 'answer-bar'} aria-hidden="true">
      <i style={{ width: `${filled * 100}%` }} />
    </div>
  )
}

// `rows` holds the earlier and latest figures as { period, value }.
export function AnswerPicture({ picture, rows }) {
  const people = picture?.kind === 'people'
  return (
    <ul className={people ? 'then-and-now has-people' : 'then-and-now'}>
      {rows.map(({ period, value }, index) => (
        <li key={period} className={index === rows.length - 1 ? 'is-latest' : undefined}>
          <span>{period}</span>
          {people && <PeopleRow filled={picture.filled[index]} />}
          <strong>{value}</strong>
          {picture && !people && <Bar filled={picture.filled[index]} isShare={picture.kind === 'share'} />}
        </li>
      ))}
    </ul>
  )
}
