import { useEffect, useMemo, useRef, useState } from 'react'
import * as echarts from 'echarts'
import 'echarts/theme/v5'

const PALETTE = ['#166348', '#c28b2a', '#a04a3f', '#47728c']
// Keep each visible series in its assigned colour slot as the selection changes.
const SERIES_PALETTE = ['#0b7a52', '#c27a00', '#3266a8', '#b32d22',
  '#8f45b5', '#0d8ba0', '#7a7800', '#cc3f77']
export const MAX_SERIES = SERIES_PALETTE.length
const MUTED = '#66706a'
const LINE = '#d9ddd7'
const INK = '#18201c'
const WINDOWS = { earlier: [2005, 2014], later: [2015, 2024] }
const REDESIGN = ' '

export const axis = {
  axisLine: { lineStyle: { color: LINE } },
  axisTick: { show: false },
  axisLabel: { color: MUTED, fontSize: 11 },
  splitLine: { lineStyle: { color: LINE, type: 'dashed' } },
}

export const tooltip = {
  trigger: 'axis',
  confine: true,
  backgroundColor: '#fffefa',
  borderColor: LINE,
  textStyle: { color: INK, fontSize: 12 },
}

// `moving` animates from the figures already drawn instead of drawing a new chart.
export function EChart({ option, height = 380, fill = false, moving = false }) {
  const ref = useRef(null)
  const chart = useRef(null)
  useEffect(() => {
    const node = ref.current
    chart.current = echarts.init(node, 'v5')
    const ro = new ResizeObserver(() => chart.current?.resize())
    ro.observe(node)
    return () => {
      ro.disconnect()
      chart.current?.dispose()
      chart.current = null
    }
  }, [])
  useEffect(() => {
    chart.current?.setOption(option, moving ? { replaceMerge: ['series'] } : true)
  }, [option, moving])
  return <div ref={ref} className="chart-host" style={fill ? { height: '100%' } : { height }} role="img" />
}

function wrapped(context, text, width) {
  const lines = ['']
  for (const word of text.split(' ')) {
    const tried = lines.at(-1) ? `${lines.at(-1)} ${word}` : word
    if (lines.at(-1) && context.measureText(tried).width > width) lines.push(word)
    else lines[lines.length - 1] = tried
  }
  return lines
}

// A PNG of a chart drawn at a fixed size, so it looks the same from a phone or a desktop,
// with its title above and its notes below.
export async function chartPicture(option, { title, notes, height = 420 }) {
  const [width, margin, scale] = [900, 36, 2]
  const holder = document.createElement('div')
  const chart = echarts.init(holder, 'v5', { width, height })
  chart.setOption({ ...option, animation: false })
  const drawn = new Image()
  drawn.src = chart.getDataURL({ type: 'png', pixelRatio: scale, backgroundColor: '#fffefa' })
  await drawn.decode()
  chart.dispose()

  const family = getComputedStyle(document.body).fontFamily
  const fonts = { title: `600 26px ${family}`, note: `14px ${family}` }
  const canvas = document.createElement('canvas')
  const context = canvas.getContext('2d')
  context.font = fonts.note
  const noteLines = notes.flatMap((note) => wrapped(context, note, width))
  canvas.width = (width + margin * 2) * scale
  canvas.height = (margin * 2 + 44 + height + 16 + noteLines.length * 21) * scale
  context.scale(scale, scale)
  context.fillStyle = '#fffefa'
  context.fillRect(0, 0, canvas.width, canvas.height)
  context.fillStyle = INK
  context.font = fonts.title
  context.textBaseline = 'top'
  context.fillText(title, margin, margin)
  context.drawImage(drawn, margin, margin + 44, width, height)
  context.fillStyle = MUTED
  context.font = fonts.note
  noteLines.forEach((line, index) => context.fillText(line, margin, margin + 44 + height + 16 + index * 21))
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
}

function windowBand(rows, xKey, [from, to], basis) {
  const inside = rows.filter((row) => row[xKey] >= from && row[xKey] <= to)
  if (!inside.length) return null
  return {
    from: String(inside[0][xKey]),
    to: String(inside[inside.length - 1][xKey]),
    label: `${basis}${from}–${to}`,
  }
}

export function FullPeriodTrend({ rows, xKey, yKey, unit, basis = 'FY' }) {
  const [showHistory, setShowHistory] = useState(false)
  const all = useMemo(
    () => rows.filter((row) => row[yKey] != null).sort((a, b) => a[xKey] - b[xKey]),
    [rows, xKey, yKey],
  )
  const history = all.filter((row) => row[xKey] < WINDOWS.earlier[0])
  const clean = showHistory ? all : all.filter((row) => row[xKey] >= WINDOWS.earlier[0])
  const cutIndex = clean.findIndex((row) => row[xKey] >= WINDOWS.earlier[0])
  const bands = [
    windowBand(clean, xKey, WINDOWS.earlier, basis),
    windowBand(clean, xKey, WINDOWS.later, basis),
  ].filter(Boolean)
  const boundary = clean.some((row) => row[xKey] === WINDOWS.earlier[1])

  const option = useMemo(() => ({
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: { left: 52, right: 18, top: 28, bottom: 36 },
    tooltip,
    xAxis: { ...axis, type: 'category', data: clean.map((row) => row[xKey]) },
    yAxis: {
      ...axis, type: 'value', scale: true, name: unit,
      nameTextStyle: { color: MUTED, fontSize: 10 },
    },
    series: [
      ...(cutIndex > 0 ? [{
        type: 'line', name: `Before ${basis}${WINDOWS.earlier[0]}, context`,
        showSymbol: false, silent: true, z: 1,
        data: clean.map((row, i) => (i <= cutIndex ? row[yKey] : null)),
        lineStyle: { width: 2, type: 'dashed', color: MUTED },
        itemStyle: { color: MUTED },
      }] : []),
      {
        type: 'line', name: unit, showSymbol: false, z: 2,
        data: clean.map((row, i) => (cutIndex > 0 && i < cutIndex ? null : row[yKey])),
        lineStyle: { width: 2.2, color: PALETTE[0] },
        itemStyle: { color: PALETTE[0] },
        markArea: {
          silent: true,
          itemStyle: { color: LINE, opacity: 0.35 },
          data: bands.map((band) => ([
            { name: band.label, xAxis: band.from, label: { color: MUTED, fontSize: 10, position: 'insideTop' } },
            { xAxis: band.to },
          ])),
        },
        markLine: boundary ? {
          silent: true, symbol: 'none',
          data: [{
            xAxis: String(WINDOWS.earlier[1]),
            lineStyle: { color: MUTED, type: 'solid', width: 1.4 },
            label: { formatter: '2014', color: MUTED, fontSize: 10 },
          }],
        } : undefined,
      },
    ],
  }), [clean, cutIndex, bands, boundary, unit, basis])

  return (
    <div className="chart-stack">
      {history.length > 0 && (
        <button type="button" className="history-toggle" aria-pressed={showHistory}
          onClick={() => setShowHistory((on) => !on)}>
          {showHistory ? 'Hide years before 2005' : 'Show years before 2005 as context'}
        </button>
      )}
      <EChart option={option} />
    </div>
  )
}

function withRedesignGap(rounds, instrumentOf) {
  const out = []
  rounds.forEach((round, index) => {
    if (index > 0 && instrumentOf(rounds[index - 1]) !== instrumentOf(round)) out.push(REDESIGN)
    out.push(round)
  })
  return out
}

const SEX_LABELS = { person: 'All persons', female: 'Women', male: 'Men' }

function redesignMark() {
  return {
    markArea: {
      silent: true,
      itemStyle: { color: LINE, opacity: 0.35 },
      data: [[{
        name: 'Survey redesign',
        xAxis: REDESIGN,
        label: { color: MUTED, fontSize: 10, position: 'insideTop' },
      }, { xAxis: REDESIGN }]],
    },
  }
}

export function SurveyRoundChart({ rows, unit, sexes, rounds, height = 360 }) {
  const instrumentOf = (round) => rows.find((item) => item.round === round)?.instrument
  const present = (rounds || [...new Set(rows.map((row) => row.round))]).filter(
    (round) => rows.some((item) => item.round === round),
  )
  const categories = withRedesignGap(present, instrumentOf)
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: { left: 48, right: 16, top: 28, bottom: 52 },
    legend: { bottom: 0, textStyle: { color: MUTED } },
    tooltip: { ...tooltip, valueFormatter: (value) => (value == null ? '—' : `${value}`) },
    xAxis: { ...axis, type: 'category', data: categories },
    yAxis: { ...axis, type: 'value', scale: true, name: unit, nameTextStyle: { color: MUTED, fontSize: 10 } },
    series: sexes.map((sex, index) => ({
      type: 'line', name: SEX_LABELS[sex] || sex,
      symbol: 'circle', symbolSize: 7, connectNulls: false,
      lineStyle: { width: 2, color: PALETTE[index % PALETTE.length] },
      itemStyle: { color: PALETTE[index % PALETTE.length] },
      data: categories.map((round) => {
        const row = rows.find((item) => item.round === round && item.sex === sex)
        return row ? row.value : null
      }),
      ...(index === 0 && categories.includes(REDESIGN) ? redesignMark() : {}),
    })),
  }
  return <EChart option={option} height={height} />
}

export function CategoryRoundChart({ rows, labels, unit, height = 340 }) {
  const keys = Object.keys(labels)
  const instrumentOf = (round) => rows.find((item) => item.round === round)?.instrument
  const present = [...new Set(rows.map((row) => row.round))].sort(
    (a, b) => rows.find((r) => r.round === a).round_end_year - rows.find((r) => r.round === b).round_end_year,
  )
  const axisCats = withRedesignGap(present, instrumentOf)
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: { left: 48, right: 16, top: 28, bottom: 72 },
    legend: { bottom: 0, textStyle: { color: MUTED } },
    tooltip,
    xAxis: { ...axis, type: 'category', data: axisCats },
    yAxis: { ...axis, type: 'value', scale: true, name: unit, nameTextStyle: { color: MUTED, fontSize: 10 } },
    series: keys.map((key, index) => ({
      type: 'line', name: labels[key],
      symbol: 'circle', symbolSize: 7, connectNulls: false,
      lineStyle: { width: 2, color: PALETTE[index % PALETTE.length] },
      itemStyle: { color: PALETTE[index % PALETTE.length] },
      data: axisCats.map((round) => {
        const row = rows.find((item) => item.round === round && item.category === key)
        return row ? row.value : null
      }),
      ...(index === 0 && axisCats.includes(REDESIGN) ? redesignMark() : {}),
    })),
  }
  return <EChart option={option} height={height} />
}

export function EducationEmploymentChart({ rows, education, onEducation, labels }) {
  const filtered = rows.filter((row) => row.education_level === education)
  const rounds = [...new Set(filtered.map((row) => row.round))].sort(
    (a, b) => (filtered.find((row) => row.round === a)?.fy || 0)
      - (filtered.find((row) => row.round === b)?.fy || 0),
  )
  const metrics = [
    ['lfpr', 'In the labour force'],
    ['wpr', 'Working'],
    ['unemployment_rate', 'Unemployed'],
  ]
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    legend: { bottom: 0, textStyle: { color: MUTED } },
    tooltip: { ...tooltip, valueFormatter: (value) => (value == null ? '—' : `${Number(value).toFixed(1)}%`) },
    grid: { left: 46, right: 16, top: 24, bottom: 56 },
    xAxis: { ...axis, type: 'category', data: rounds },
    yAxis: { ...axis, type: 'value', name: '%', nameTextStyle: { color: MUTED, fontSize: 10 } },
    series: metrics.map(([metric, name], index) => ({
      type: 'line', name,
      symbol: 'circle', symbolSize: 7,
      lineStyle: { width: 2.2, color: PALETTE[index] },
      itemStyle: { color: PALETTE[index] },
      data: rounds.map((round) => filtered.find(
        (row) => row.round === round && row.metric === metric,
      )?.value ?? null),
    })),
  }
  return (
    <div className="chart-stack">
      <label className="select-label">Completed education
        <select value={education} onChange={(event) => onEducation(event.target.value)}>
          {Object.entries(labels).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </label>
      <EChart option={option} />
    </div>
  )
}

export function LatestPlfsChart({ annual, monthly }) {
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    tooltip: { ...tooltip, valueFormatter: (value) => `${Number(value).toFixed(1)}%` },
    grid: { left: 46, right: 16, top: 24, bottom: 36 },
    xAxis: {
      ...axis, type: 'category',
      data: monthly.map((row) => `${row.month.slice(0, 3)} ${String(row.year).slice(2)}`),
    },
    yAxis: { ...axis, type: 'value', scale: true, name: '% of labour force', nameTextStyle: { color: MUTED, fontSize: 10 } },
    series: [{
      type: 'line', name: 'Monthly unemployment',
      data: monthly.map((row) => row.value),
      symbol: 'circle', symbolSize: 7, lineStyle: { width: 2.4 },
    }],
  }
  const metricLabels = {
    lfpr: 'In the labour force', wpr: 'Working', unemployment_rate: 'Unemployed',
  }
  return (
    <div className="chart-stack">
      <p className="design-boundary">Separate design from January 2025</p>
      <dl className="latest-levels">
        {annual.map((row) => (
          <div key={row.metric}>
            <dt>{metricLabels[row.metric]}</dt>
            <dd>{row.value.toFixed(1)}%</dd>
          </div>
        ))}
      </dl>
      <EChart option={option} height={300} />
    </div>
  )
}

export function TwoDecadesTrend({ metric }) {
  const obs = metric.observations || []
  const isPeer = metric.id.startsWith('peer_')
  const isWgi = metric.id.startsWith('wgi_')
  const early = obs.filter((row) => row.window === 'earlier')
  const split = early.length ? early.length - 0.5 : 0
  const valueOf = (row) => (isPeer ? row.india : row.value)
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    tooltip: isWgi
      ? {
        ...tooltip,
        formatter: (params) => {
          const row = obs[params?.[0]?.dataIndex ?? 0]
          if (!row) return ''
          return `<strong>${row.period}</strong><br/>Point estimate: ${Number(row.value).toFixed(2)}<br/>90% interval: ${Number(row.lower).toFixed(2)}–${Number(row.upper).toFixed(2)}<br/>Underlying sources: ${row.source_count ?? 'not published'}`
        },
      }
      : { ...tooltip, valueFormatter: (value) => (value == null ? '—' : Number(value).toFixed(2)) },
    legend: isPeer ? { bottom: 0, textStyle: { color: MUTED } } : undefined,
    grid: { left: 48, right: isWgi ? 22 : 16, top: isWgi ? 36 : 20, bottom: isPeer ? 48 : 28 },
    xAxis: {
      ...axis, type: 'category', data: obs.map((row) => row.period),
      axisLabel: { ...axis.axisLabel, interval: 3, fontSize: 10 },
    },
    yAxis: { ...axis, type: 'value', scale: true },
    series: [
      ...(isWgi ? [
        {
          type: 'line', name: 'Lower bound', stack: 'wgi-interval',
          data: obs.map((row) => row.lower), symbol: 'none',
          lineStyle: { opacity: 0 }, areaStyle: { opacity: 0 }, silent: true, z: 1,
        },
        {
          type: 'line', name: '90% confidence interval', stack: 'wgi-interval',
          data: obs.map((row) => row.upper - row.lower), symbol: 'none',
          lineStyle: { opacity: 0 },
          areaStyle: { color: PALETTE[1], opacity: 0.12 }, silent: true, z: 1,
        },
      ] : []),
      {
        type: 'line', name: isPeer ? 'India' : metric.name,
        data: obs.map(valueOf), connectNulls: false,
        symbol: 'circle', symbolSize: isWgi ? 4 : 6, z: 4,
        lineStyle: { width: isWgi ? 3.2 : 2.4, color: PALETTE[0] },
        itemStyle: { color: PALETTE[0] },
        markArea: {
          silent: true, itemStyle: { color: PALETTE[3], opacity: 0.1 },
          data: [[{ xAxis: 0 }, { xAxis: split }]],
        },
        markLine: isWgi ? {
          silent: true, symbol: 'none',
          data: [
            { xAxis: split, lineStyle: { color: LINE, type: 'dashed' }, label: { show: false } },
            {
              yAxis: metric.earlier.statistic,
              lineStyle: { color: PALETTE[0], type: 'dotted', width: 1.5 },
              label: { formatter: '2005–14 average', position: 'insideStartTop', color: MUTED, fontSize: 9 },
            },
            {
              yAxis: metric.later.statistic,
              lineStyle: { color: PALETTE[2], type: 'dotted', width: 1.5 },
              label: { formatter: '2015–24 average', position: 'insideEndBottom', color: MUTED, fontSize: 9 },
            },
          ],
        } : undefined,
      },
      ...(isPeer ? [{
        type: 'line', name: 'Peer median',
        data: obs.map((row) => row.peer_median),
        connectNulls: false, symbol: 'none',
        lineStyle: { width: 2, type: 'dashed', opacity: 0.75, color: PALETTE[1] },
      }] : []),
    ],
  }
  if (!obs.length) return <p className="place-note">No annual series is published for this measure.</p>
  return <EChart option={option} height={isWgi ? 320 : 300} />
}

const NARRATIVE_START = 2005

// Years before 2005 are hidden by default and dashed when shown. Each line keeps
// its colour so that several lines stay distinguishable.
export function SinceLines({ rows, xKey, lines, unit, log = false, gridLeft, picker }) {
  const [showHistory, setShowHistory] = useState(false)
  // Each line keeps its colour slot while it is drawn, so removing one line does not
  // recolour the rest.
  // React reuses this component between measures, so drop slots that belong to the
  // previous one.
  const signature = useMemo(
    () => (picker ? picker.options : lines).map(([key]) => key).join('|'),
    [picker, lines],
  )
  const openingSlots = () => new Map(
    lines.slice(0, MAX_SERIES).map(([key], index) => [key, index]),
  )
  const [held, setHeld] = useState(() => ({ signature, slots: openingSlots() }))
  if (held.signature !== signature) setHeld({ signature, slots: openingSlots() })
  const slots = held.signature === signature ? held.slots : openingSlots()
  const setSlots = (update) => setHeld((current) => ({
    signature, slots: update(current.signature === signature ? current.slots : openingSlots()),
  }))

  const addSeries = (key) => setSlots((current) => {
    const taken = new Set(current.values())
    const free = SERIES_PALETTE.findIndex((_, index) => !taken.has(index))
    if (free === -1) return current
    return new Map(current).set(key, free)
  })
  const removeSeries = (key) => setSlots((current) => {
    if (current.size === 1) return current
    const next = new Map(current)
    next.delete(key)
    return next
  })

  const active = useMemo(() => {
    if (!picker) return lines
    return picker.options.filter(([key]) => slots.has(key))
  }, [picker, lines, slots])

  const all = useMemo(
    () => rows.filter((row) => row[xKey] != null).sort((a, b) => a[xKey] - b[xKey]),
    [rows, xKey],
  )
  const history = all.filter((row) => row[xKey] < WINDOWS.earlier[0])
  const clean = showHistory ? all : all.filter((row) => row[xKey] >= WINDOWS.earlier[0])
  const cutIndex = clean.findIndex((row) => row[xKey] >= WINDOWS.earlier[0])
  const split = cutIndex > 0

  const slotOf = useMemo(
    () => new Map(lines.map(([key], index) => [key, index])), [lines],
  )

  const option = useMemo(() => ({
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    // Leave room for the y-axis name above and the legend below.
    grid: { left: gridLeft || 64, right: 20, top: 38, bottom: active.length > 1 ? 56 : 30 },
    tooltip,
    ...(active.length > 1
      ? {
        legend: {
          type: 'scroll', bottom: 0, itemGap: 14,
          textStyle: { color: MUTED, fontSize: 11 },
          pageTextStyle: { color: MUTED, fontSize: 11 },
          pageIconColor: MUTED, pageIconInactiveColor: LINE, pageIconSize: 10,
          data: active.map(([, name]) => name),
        },
      }
      : {}),
    xAxis: { ...axis, type: 'category', data: clean.map((row) => String(row[xKey])) },
    yAxis: {
      ...axis, type: log ? 'log' : 'value', scale: !log, name: unit,
      nameGap: 14, nameTextStyle: { color: MUTED, fontSize: 10, align: 'left' },
    },
    series: active.flatMap(([key, name]) => {
      const colour = SERIES_PALETTE[picker ? slots.get(key) : (slotOf.get(key) % SERIES_PALETTE.length)]
      const solid = {
        type: 'line', name, showSymbol: false, connectNulls: false, z: 2,
        data: clean.map((row, i) => (split && i < cutIndex ? null : row[key] ?? null)),
        lineStyle: { width: 2, color: colour },
        itemStyle: { color: colour },
      }
      if (!split) return [solid]
      return [{
        type: 'line', name: `${name} before ${WINDOWS.earlier[0]}, context`,
        showSymbol: false, connectNulls: false, silent: true, z: 1,
        data: clean.map((row, i) => (i <= cutIndex ? row[key] ?? null : null)),
        lineStyle: { width: 1.4, type: 'dashed', color: colour, opacity: 0.6 },
        itemStyle: { color: colour, opacity: 0.6 },
      }, solid]
    }),
  }), [clean, cutIndex, split, active, slots, slotOf, picker, unit, log, gridLeft])

  const spare = picker ? picker.options.filter(([key]) => !slots.has(key)) : []
  const atLimit = slots.size >= MAX_SERIES

  return (
    <div className="chart-stack">
      {picker && (
        <div className="line-picker">
          <ul className="line-picker-chips">
            {active.map(([key, name]) => (
              <li key={key} style={{ '--chip': SERIES_PALETTE[slots.get(key)] }}>
                <span>{name}</span>
                <button type="button" aria-label={`Remove ${name}`}
                  disabled={slots.size === 1}
                  onClick={() => removeSeries(key)}>×</button>
              </li>
            ))}
          </ul>
          <label className="line-picker-add">
            <span className="visually-hidden">{picker.label}</span>
            <select
              value=""
              disabled={atLimit || spare.length === 0}
              onChange={(event) => addSeries(event.target.value)}
            >
              <option value="" disabled>
                {atLimit ? `Showing the most this chart can separate (${MAX_SERIES})` : picker.label}
              </option>
              {spare.map(([key, name]) => <option key={key} value={key}>{name}</option>)}
            </select>
          </label>
        </div>
      )}
      {history.length > 0 && (
        <button type="button" className="history-toggle" aria-pressed={showHistory}
          onClick={() => setShowHistory((on) => !on)}>
          {showHistory ? 'Hide years before 2005' : 'Show years before 2005 as context'}
        </button>
      )}
      <EChart option={option} />
    </div>
  )
}

export function LongRecordLines({ rows, xKey, lines, unit, log = false, gridLeft }) {
  const clean = rows.filter((row) => row[xKey] != null)
  const years = clean.map((row) => String(row[xKey]))
  const marked = years.includes(String(NARRATIVE_START))
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: {
      left: gridLeft || 62,
      right: 18,
      top: 18,
      bottom: lines.length > 1 ? 48 : 28,
    },
    tooltip,
    ...(lines.length > 1 ? { legend: { bottom: 0, textStyle: { color: MUTED, fontSize: 11 } } } : {}),
    xAxis: { ...axis, type: 'category', data: years },
    yAxis: {
      ...axis,
      type: log ? 'log' : 'value',
      scale: !log,
      name: unit,
      nameTextStyle: { color: MUTED, fontSize: 10 },
    },
    series: lines.map(([key, name], index) => ({
      type: 'line',
      name,
      showSymbol: false,
      connectNulls: false,
      data: clean.map((row) => row[key] ?? null),
      lineStyle: { width: index === 0 ? 2.4 : 1.8, color: PALETTE[index % PALETTE.length] },
      itemStyle: { color: PALETTE[index % PALETTE.length] },
      ...(index === 0 && marked ? {
        markLine: {
          silent: true,
          symbol: 'none',
          data: [{
            xAxis: String(NARRATIVE_START),
            lineStyle: { color: MUTED, type: 'solid', width: 1.5 },
            label: { formatter: String(NARRATIVE_START), color: MUTED, fontSize: 10, position: 'end' },
          }],
        },
      } : {}),
    })),
  }
  return <EChart option={option} fill />
}

// `leadName` names the first line. The default is the unit, which only makes sense
// for a single line.
export function ContextLine({ rows, xKey, yKey, unit, extra, leadName }) {
  const clean = rows.filter((row) => row[yKey] != null)
  const cats = clean.map((row) => String(row[xKey]))
  const lines = extra ? [[yKey, leadName || unit], ...extra] : [[yKey, leadName || unit]]
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: { left: 58, right: 18, top: 24, bottom: lines.length > 1 ? 48 : 28 },
    tooltip,
    ...(lines.length > 1 ? { legend: { bottom: 0, textStyle: { color: MUTED, fontSize: 11 } } } : {}),
    xAxis: { ...axis, type: 'category', data: cats },
    yAxis: {
      ...axis, type: 'value', scale: true, name: unit,
      nameTextStyle: { color: MUTED, fontSize: 10 },
    },
    series: lines.map(([key, name], index) => ({
      type: 'line',
      name,
      showSymbol: clean.length < 8,
      symbol: 'circle',
      symbolSize: 7,
      connectNulls: false,
      data: clean.map((row) => row[key] ?? null),
      lineStyle: { width: index === 0 ? 2.2 : 1.8, color: PALETTE[index % PALETTE.length] },
      itemStyle: { color: PALETTE[index % PALETTE.length] },
    })),
  }
  return <EChart option={option} />
}

export function PointBars({ points, unit }) {
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: { left: 52, right: 18, top: 24, bottom: 36 },
    tooltip,
    xAxis: { ...axis, type: 'category', data: points.map((row) => row.label) },
    yAxis: {
      ...axis, type: 'value', name: unit,
      nameTextStyle: { color: MUTED, fontSize: 10 },
    },
    series: [{
      type: 'bar',
      name: unit,
      data: points.map((row) => row.value),
      itemStyle: { color: PALETTE[0], borderRadius: [3, 3, 0, 0] },
      barMaxWidth: 56,
    }],
  }
  return <EChart option={option} />
}

// `zeroBased` starts bars at zero so that their lengths compare fairly.
// `horizontal` gives long group names a row each. They overlap on a phone
// otherwise.
export function GroupedYearBars({
  groups, years, unit, zeroBased = false, height = 380, horizontal = false,
}) {
  const names = groups.map((row) => row.name)
  const valueAxis = {
    ...axis,
    type: 'value',
    name: unit,
    nameTextStyle: { color: MUTED, fontSize: 10 },
    ...(zeroBased ? { min: 0 } : {}),
  }
  const categoryAxis = {
    ...axis,
    type: 'category',
    data: names,
    ...(horizontal
      ? { inverse: true, axisLabel: { interval: 0, fontSize: 11, width: 118, overflow: 'break' } }
      : {}),
  }
  const option = {
    color: PALETTE,
    textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
    grid: horizontal
      ? { left: 132, right: 22, top: 24, bottom: 52 }
      : { left: 52, right: 18, top: 24, bottom: 52 },
    tooltip,
    legend: { bottom: 0, textStyle: { color: MUTED, fontSize: 11 } },
    xAxis: horizontal ? valueAxis : categoryAxis,
    yAxis: horizontal ? categoryAxis : valueAxis,
    series: years.map((year, index) => ({
      type: 'bar',
      name: String(year),
      data: groups.map((row) => row.values[year] ?? null),
      itemStyle: { color: PALETTE[index % PALETTE.length], borderRadius: horizontal ? [0, 3, 3, 0] : [3, 3, 0, 0] },
      barMaxWidth: 36,
    })),
  }
  return <EChart option={option} height={height} />
}
