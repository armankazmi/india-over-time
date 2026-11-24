import { useEffect, useMemo, useState } from 'react'
import { createPortal } from 'react-dom'
import { WorldBars, WorldLines, paletteFor } from './Chart.jsx'
import {
  formatPlayValue,
  playClock,
  playOrder,
} from './worldModel.js'

const YEAR_MS = 480

export function WorldPlay({ item, selected, names }) {
  const order = useMemo(() => playOrder(selected), [selected])
  const colours = useMemo(() => paletteFor(order), [order])
  const pack = useMemo(() => playClock(item, order), [item, order])
  const { clock, maps, min, max } = pack
  const last = Math.max(clock.length - 1, 0)
  const [index, setIndex] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [shape, setShape] = useState('lines')
  const [expanded, setExpanded] = useState(false)
  // The roster is the country list down the right of the expanded view. It is
  // useful and it is also half the width, so it can be put away when the chart
  // is what you came to watch. Only offered when expanded, because inline the
  // roster is not drawn at all.
  const [showRoster, setShowRoster] = useState(true)
  const year = clock[index] ?? null
  const atEnd = clock.length > 0 && index >= last

  useEffect(() => {
    setIndex(0)
    setPlaying(false)
  }, [item.id, order.join('|'), clock.length])

  useEffect(() => {
    if (!playing || clock.length < 2) return undefined
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const id = window.setInterval(() => {
      setIndex((current) => {
        if (current >= clock.length - 1) {
          setPlaying(false)
          return current
        }
        return current + 1
      })
    }, reduced ? 900 : YEAR_MS)
    return () => window.clearInterval(id)
  }, [playing, clock.length])

  useEffect(() => {
    if (!expanded) return undefined
    function onKey(event) {
      if (event.key === 'Escape') setExpanded(false)
    }
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    document.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = previous
      document.removeEventListener('keydown', onKey)
    }
  }, [expanded])

  if (!selected.length) {
    return <p className="place-note">Add a country from the list to play.</p>
  }
  if (!clock.length) {
    return <p className="place-note">None of the selected countries have a published point on this measure.</p>
  }

  const playLabel = playing ? 'Pause' : (atEnd ? 'Play again' : 'Play')

  function togglePlay() {
    if (playing) {
      setPlaying(false)
      return
    }
    if (atEnd) setIndex(0)
    setPlaying(true)
  }

  const toolbar = (
    <div className="world-play-toolbar">
      <div className="world-play-actions">
        <button type="button" aria-pressed={playing} onClick={togglePlay}>
          {playLabel}
        </button>
        <div className="world-view" role="group" aria-label="Play drawing">
          <button type="button" aria-pressed={shape === 'lines'} onClick={() => setShape('lines')}>
            Lines
          </button>
          <button type="button" aria-pressed={shape === 'bars'} onClick={() => setShape('bars')}>
            Bars
          </button>
        </div>
        {expanded && (
          <button
            type="button"
            className="world-play-expand"
            aria-pressed={showRoster}
            onClick={() => setShowRoster((on) => !on)}
          >
            {showRoster ? 'Hide list' : 'Show list'}
          </button>
        )}
        <button
          type="button"
          className="world-play-expand"
          aria-pressed={expanded}
          onClick={() => setExpanded((on) => !on)}
        >
          {expanded ? 'Close' : 'Expand'}
        </button>
      </div>
      <label className="world-play-scrub">
        <span className="world-play-year-label">Year</span>
        <input
          type="range"
          min={0}
          max={last}
          value={index}
          onChange={(event) => {
            setPlaying(false)
            setIndex(Number(event.target.value))
          }}
          aria-valuetext={String(year)}
        />
        <strong className="world-play-year">{year}</strong>
      </label>
    </div>
  )

  // 1.45 rather than a ratio of the two canvas widths: the modal is roughly
  // three times the inline area, and scaling type by that would swamp the
  // chart. This is the size the labels read at across the widths the panel
  // actually takes, checked on the page rather than derived.
  const chartScale = expanded ? 1.45 : 1
  const chart = (
    <div className="world-play-frame">
      {shape === 'bars' ? (
        <WorldBars
          item={item}
          selected={order}
          names={names}
          year={year}
          colours={colours}
          floor={min}
          ceiling={max}
          scale={chartScale}
        />
      ) : (
        <WorldLines
          item={item}
          selected={order}
          names={names}
          throughYear={year}
          colours={colours}
          scale={chartScale}
        />
      )}
    </div>
  )

  const roster = (
    <ol className="world-play-roster" aria-label={`Published figures in ${year}`}>
      {order.map((iso) => {
        const value = year == null ? null : maps[iso].get(year)
        return (
          <li key={iso} className={iso === 'IND' ? 'is-india' : undefined}>
            <i style={{ background: colours[iso] }} aria-hidden="true" />
            <span>{names[iso] || iso}</span>
            <strong>{value == null ? 'No figure' : formatPlayValue(value)}</strong>
          </li>
        )
      })}
    </ol>
  )

  const rosterOn = expanded && showRoster
  const board = (
    <div className={`world-play${expanded ? ' is-expanded' : ''}${rosterOn ? '' : ' is-solo'}`}>
      {toolbar}
      <div className="world-play-stage">
        {chart}
        {rosterOn ? roster : null}
      </div>
    </div>
  )

  return (
    <>
      {!expanded && board}
      {expanded && createPortal(
        <div className="world-play-modal" role="dialog" aria-modal="true" aria-label={`${item.title} live run`}>
          <div className="world-play-modal-panel">
            <header className="world-play-modal-head">
              <div>
                <p className="world-play-year-label">Live run</p>
                <h2>{item.title}</h2>
                <p>{item.unit} · {year}</p>
              </div>
              <button type="button" onClick={() => setExpanded(false)}>Close</button>
            </header>
            {board}
          </div>
        </div>,
        document.body,
      )}
    </>
  )
}
