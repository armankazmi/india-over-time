import { trendOf } from './dashboardModel.js'

const WIDTH = 240
const HEIGHT = 56
const PAD = 5

// A run is broken where the publisher left a value out.
function pathOf(run, x, y) {
  let pen = 'M'
  return run.map(([when, , value]) => {
    if (value === null) {
      pen = 'M'
      return ''
    }
    const step = `${pen}${x(when).toFixed(1)} ${y(value).toFixed(1)}`
    pen = 'L'
    return step
  }).join('')
}

export function TrendLine({ measure }) {
  const { runs, first, from: [start, end], range: [low, high] } = trendOf(measure)
  const x = (when) => PAD + ((when - start) / (end - start || 1)) * (WIDTH - 2 * PAD)
  const y = (value) => HEIGHT - PAD - ((value - low) / (high - low || 1)) * (HEIGHT - 2 * PAD)
  const [when, , value] = measure.latest
  const sparse = runs.flat().length <= 10
  return (
    <div className="trend" aria-hidden="true">
      <div>
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} preserveAspectRatio="none">
          {runs.map((run) => (
            <path key={run[0][0]} d={pathOf(run, x, y)} vectorEffect="non-scaling-stroke" />
          ))}
        </svg>
        {sparse && runs.flat().map((point) => (
          <i key={point[1]} style={{ left: `${(x(point[0]) / WIDTH) * 100}%`, top: `${(y(point[2]) / HEIGHT) * 100}%` }} />
        ))}
        <i className="is-latest" style={{ left: `${(x(when) / WIDTH) * 100}%`, top: `${(y(value) / HEIGHT) * 100}%` }} />
      </div>
      <p><span>{first[1]}</span><span>{measure.latest[1]}</span></p>
    </div>
  )
}
