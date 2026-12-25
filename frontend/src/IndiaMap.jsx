import { useMemo, useState } from 'react'
import { t } from './i18n.jsx'
import { INSETS, STATES, VIEWBOX } from './indiaStates.js'
import { dotsInLand, landPath, shareFromReading } from './projection.js'

const LAND = landPath(STATES)
const CLIP = 'india-land-clip'

export default function IndiaMap({
  selectedId,
  onSelect,
  reading,
  mode = 'share',
  fills = {},
  kinds = {},
  caption,
  hoverTips = {},
}) {
  const [hoverId, setHoverId] = useState(null)
  const [tipPos, setTipPos] = useState(null)
  const hover = STATES.find((row) => row.id === hoverId)
  const selected = STATES.find((row) => row.id === selectedId)
  const share = mode === 'share' ? shareFromReading(reading) : null
  const dots = useMemo(() => dotsInLand(LAND, 100, VIEWBOX, 18), [])
  const fillTop = share ? 560 * (1 - share.published / 100) : 560
  const place = hover?.name || selected?.name
  const values = mode === 'values'
  const tip = hover && {
    name: hoverTips[hover.id]?.name || hover.name,
    value: hoverTips[hover.id]?.value,
  }

  function moveTip(event) {
    const box = event.currentTarget.closest('.map-canvas')?.getBoundingClientRect()
    if (!box) return
    setTipPos({
      x: Math.max(8, Math.min(event.clientX - box.left + 12, box.width - 168)),
      y: Math.max(event.clientY - box.top - 48, 8),
    })
  }

  return (
    <figure className={values ? 'india-map is-values' : 'india-map'}>
      <div className="map-canvas">
        <svg
          viewBox={VIEWBOX}
          preserveAspectRatio={values ? 'xMidYMid meet' : 'xMidYMax meet'}
          role="img"
          aria-label={values
            ? t('Map of India. Each state is coloured by its figure')
            : 'India with the selected national figure projected on the country'}
        >
        <defs>
          <clipPath id={CLIP}>
            <path d={LAND} />
          </clipPath>
          <pattern id="mixed-hatch" width="4" height="4" patternUnits="userSpaceOnUse">
            <path d="M0,4 L4,0" stroke="#8a918c" strokeWidth="0.7" />
          </pattern>
        </defs>

        <path className="land-base" d={LAND} />
        {share && (
          <rect
            className="land-share"
            x="0"
            y={fillTop}
            width="420"
            height={560 - fillTop}
            clipPath={`url(#${CLIP})`}
          />
        )}

        {Object.values(INSETS).map((box) => (
          <g key={box.label} className="inset">
            <rect x={box.x} y={box.y} width={box.w} height={box.h} />
            <text x={box.x + box.w / 2} y={box.y + 11} textAnchor="middle">{t(box.label)}</text>
          </g>
        ))}

        {STATES.map((row) => {
          const active = row.id === selectedId
          const hot = row.id === hoverId
          const kind = kinds[row.id]
          const fill = fills[row.id]
          return (
            <path
              key={row.id}
              d={row.d}
              className={[
                'state',
                values && 'is-valued',
                active && 'is-selected',
                hot && 'is-hover',
                kind === 'empty' && 'is-empty',
              ].filter(Boolean).join(' ')}
              style={values ? { fill: kind === 'mixed' ? 'url(#mixed-hatch)' : (fill || '#e6e1d8') } : undefined}
              onPointerEnter={(event) => {
                setHoverId(row.id)
                moveTip(event)
              }}
              onPointerMove={moveTip}
              onPointerLeave={() => {
                setHoverId(null)
                setTipPos(null)
              }}
              onClick={() => onSelect(active ? null : row)}
            />
          )
        })}

        {share && (
          <g className="dots" pointerEvents="none">
            {dots.map((dot, i) => (
              <circle
                key={i}
                cx={dot.x}
                cy={dot.y}
                r="2.15"
                className={i < share.lit ? 'is-lit' : undefined}
              />
            ))}
          </g>
        )}
      </svg>
        {values && tip && tipPos && (
          <div className="map-tip" style={{ left: tipPos.x, top: tipPos.y }}>
            <strong>{tip.name}</strong>
            <span>{tip.value || t('No figure')}</span>
          </div>
        )}
      </div>
      {!values && (
        <p className="map-caption">
          {caption
            || (share
              ? `${share.lit} of 100 dots mark the published ${share.published}%${place ? ` · ${place}` : ''}. The fill is India, not a state.`
              : `The figure sits on India as a whole${place ? ` · ${place}` : ''}.`)}
        </p>
      )}
    </figure>
  )
}

export function MiniIndia({ id, reading }) {
  const share = shareFromReading(reading)
  const fillTop = share ? 560 * (1 - share.published / 100) : 560
  const clipId = `mini-${id}`
  return (
    <svg className="mini-india" viewBox={VIEWBOX} aria-hidden="true">
      <defs>
        <clipPath id={clipId}><path d={LAND} /></clipPath>
      </defs>
      <path className="mini-base" d={LAND} />
      {share && (
        <rect className="mini-share" x="0" y={fillTop} width="420" height={560 - fillTop} clipPath={`url(#${clipId})`} />
      )}
    </svg>
  )
}
