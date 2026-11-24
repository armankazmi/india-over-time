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

const axis = {
  axisLine: { lineStyle: { color: LINE } },
  axisTick: { show: false },
  axisLabel: { color: MUTED, fontSize: 11 },
  splitLine: { lineStyle: { color: LINE, type: 'dashed' } },
}

const tooltip = {
  trigger: 'axis',
  confine: true,
  backgroundColor: '#fffefa',
  borderColor: LINE,
  textStyle: { color: INK, fontSize: 12 },
}

export function EChart({ option, height = 380, fill = false }) {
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
    chart.current?.setOption(option, true)
  }, [option])
  return <div ref={ref} className="chart-host" style={fill ? { height: '100%' } : { height }} role="img" />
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

const PAINT = [
  '#155f45', '#c28b2a', '#3d6ea8', '#8b3d7a', '#a04a3f', '#1d7a6c', '#b45a1a',
  '#5c5c7a', '#2f6b2f', '#8c1d3a', '#1f4e79', '#c46b1a', '#4a3f73', '#0e6b8a',
  '#7a4c2e', '#6b2d5c', '#2a6f7c', '#9a4e1a', '#355c7d', '#6a4c2b',
  '#d45d7a', '#3d8b6e', '#7d5a1a', '#4e6fa8', '#a33d5c', '#2d6b4a',
  '#c45c32', '#5a4e8c', '#1a7a8c', '#8c3a32', '#4a6b2f', '#7a3d6b',
  '#2a5f8c', '#b87a1a', '#5c3d2a', '#3a6b7a', '#8c5a1a', '#4d5c8a',
  '#6b1d3a', '#1d6b5a', '#a05a3a', '#3d4a7a', '#7a6b1a', '#5a2d4a',
]

export function paletteFor(selected) {
  const map = {}
  const taken = new Set()
  let next = 1
  if (selected.includes('IND')) {
    map.IND = PAINT[0]
    taken.add(PAINT[0])
  }
  for (const iso of selected) {
    if (iso === 'IND') continue
    while (taken.has(PAINT[next % PAINT.length])) next += 1
    const colour = PAINT[next % PAINT.length]
    map[iso] = colour
    taken.add(colour)
    next += 1
  }
  return map
}

export function colourOf(iso) {
  return paletteFor([iso])[iso]
}

// `scale` exists because the same chart is drawn in a 300px panel and in a
// full-screen modal. ECharts sizes text in absolute pixels, so an 11px axis
// label that reads correctly inline is unreadably small once the canvas is
// four times the size. Everything measured in px scales together — labels,
// legend and the gutters that hold them — rather than the text alone growing
// into a grid that no longer fits it.
export function WorldLines({ item, selected, names, throughYear, colours, scale = 1 }) {
  const key = selected.join('|')
  const paints = useMemo(() => colours || paletteFor(selected), [colours, key])
  const option = useMemo(() => {
    const years = [...new Set(
      selected.flatMap((iso) => (item.series[iso] || []).map((row) => row[0])),
    )].sort((a, b) => a - b)
    const playing = throughYear != null
    const found = playing ? years.indexOf(throughYear) : -2
    const until = found < 0 ? years.length - 1 : found
    const year = years[until]
    return {
      color: selected.map((iso) => paints[iso]),
      textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
      tooltip: {
        ...tooltip,
        trigger: 'axis',
        valueFormatter: (value) => (
          value == null ? '—' : `${Number(value).toFixed(2)} ${item.unit}`
        ),
      },
      legend: {
        show: true,
        type: 'scroll',
        bottom: 0,
        textStyle: {
          color: MUTED, fontSize: Math.round(11 * scale), fontFamily: 'Bricolage Grotesque, sans-serif',
        },
      },
      grid: {
        left: Math.round(48 * scale),
        right: Math.round(18 * scale),
        top: Math.round(10 * scale),
        bottom: Math.round(52 * scale),
      },
      xAxis: { ...axis, axisLabel: { ...axis.axisLabel, fontSize: Math.round(11 * scale) }, type: 'category', data: years },
      yAxis: {
        ...axis, axisLabel: { ...axis.axisLabel, fontSize: Math.round(11 * scale) }, type: 'value', scale: true,
      },
      series: selected.map((iso, seriesIndex) => {
        const map = new Map(item.series[iso] || [])
        const colour = paints[iso]
        const india = iso === 'IND'
        const aggregate = iso === 'XN'
        return {
          type: 'line',
          name: names[iso] || iso,
          data: years.map((at, i) => (i <= until ? (map.get(at) ?? null) : null)),
          connectNulls: false,
          showSymbol: playing,
          symbol: 'circle',
          symbolSize: (value, params) => (
            playing && params.dataIndex === until && value != null ? (india ? 9 : 7) : 0
          ),
          z: india ? 6 : aggregate ? 5 : 2,
          lineStyle: {
            width: india ? 3.2 : 1.6,
            color: colour,
            type: aggregate ? 'dashed' : 'solid',
          },
          itemStyle: { color: colour },
          ...(seriesIndex === 0 && playing && year != null ? {
            markLine: {
              silent: true,
              symbol: 'none',
              animation: false,
              label: {
                formatter: String(year),
                color: INK,
                fontSize: 11,
                fontWeight: 700,
                fontFamily: 'Bricolage Grotesque, sans-serif',
              },
              lineStyle: { color: colour, type: 'dashed', width: 1.4 },
              data: [{ xAxis: year }],
            },
          } : {}),
        }
      }),
    }
  }, [item, selected, names, throughYear, paints])

  if (!selected.length) {
    return <p className="place-note">Add a country from the list to draw a line.</p>
  }
  return <EChart option={option} fill />
}

export function WorldBars({ item, selected, names, year, colours, floor, ceiling, scale = 1 }) {
  const key = selected.join('|')
  const paints = useMemo(() => colours || paletteFor(selected), [colours, key])
  const option = useMemo(() => {
    const labels = selected.map((iso) => names[iso] || iso)
    const values = selected.map((iso) => {
      const map = new Map(item.series[iso] || [])
      return year == null ? null : (map.get(year) ?? null)
    })
    return {
      color: selected.map((iso) => paints[iso]),
      textStyle: { fontFamily: 'Bricolage Grotesque, sans-serif' },
      tooltip: {
        ...tooltip,
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        valueFormatter: (value) => (
          value == null ? 'No figure' : `${Number(value).toFixed(2)} ${item.unit}`
        ),
      },
      grid: {
        left: Math.round(152 * scale),
        right: Math.round(64 * scale),
        top: Math.round(8 * scale),
        bottom: Math.round(32 * scale),
      },
      xAxis: {
        ...axis,
        axisLabel: { ...axis.axisLabel, fontSize: Math.round(11 * scale) },
        type: 'value',
        scale: true,
        min: floor,
        max: ceiling,
      },
      yAxis: {
        ...axis,
        type: 'category',
        data: labels,
        inverse: true,
        axisLabel: {
          color: INK,
          fontSize: Math.round(12 * scale),
          interval: 0,
          width: Math.round(140 * scale),
          overflow: 'truncate',
        },
      },
      series: [{
        type: 'bar',
        data: values.map((value, i) => ({
          value,
          itemStyle: { color: paints[selected[i]] },
        })),
        barMaxWidth: Math.round(28 * scale),
        label: {
          show: true,
          position: 'right',
          color: INK,
          fontSize: Math.round(11 * scale),
          fontWeight: 650,
          fontFamily: 'Bricolage Grotesque, sans-serif',
          formatter: (params) => (
            params.value == null ? 'No figure' : Number(params.value).toFixed(Math.abs(params.value) >= 10 ? 1 : 2)
          ),
        },
      }],
    }
  }, [item, selected, names, year, paints, floor, ceiling, scale])

  if (!selected.length) {
    return <p className="place-note">Add a country from the list to draw a bar.</p>
  }
  return <EChart option={option} fill />
}

const NARRATIVE_START = 2005

// Since 2005 shows several lines on one axis, and the narrative period still
// begins in 2005. FullPeriodTrend's rule — earlier years hidden by default,
// revealed on request, and drawn as context rather than as the subject —
// applies here too, but its single grey dashed line does not: greying four
// series would merge them into one indistinguishable band. Each line keeps its
// own colour and its pre-2005 span is dashed instead, which carries the same
// "this is context, not the subject" signal without collapsing the series.
export function SinceLines({ rows, xKey, lines, unit, log = false, gridLeft, picker }) {
  const [showHistory, setShowHistory] = useState(false)
  // Each drawn series holds a palette slot for as long as it is drawn. Slots are
  // allocated, never derived from a position: taking `SERIES_PALETTE[rank]` would
  // cycle the hues for anything ranked past the eighth — the ninth category would
  // be painted the same green as the first — and taking `SERIES_PALETTE[index in
  // selection]` would repaint every survivor whenever one line was removed. Both
  // are forbidden. Allocation gives a stable colour per series and guarantees the
  // drawn set never repeats a hue.
  // MeasureCanvas reuses this component when the reader switches measures, so
  // React keeps the slots belonging to the chart that was here before. Those
  // keys belong to a different series set: they match nothing, so the chart
  // renders empty, and they still occupy the eight slots. Slots are therefore
  // reconciled against the option set during render, the way derived state has
  // to be, rather than only when the component first mounts.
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
  const chosen = useMemo(() => [...slots.keys()], [slots])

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
    // Top clears the y-axis name, which sits above the plot and was being
    // clipped by the figure frame. Bottom clears a scrolling legend row.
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

// `leadName` names the first line. Without it the first series is named by the
// unit, which is right for a single-line chart and wrong the moment a second
// line arrives: the legend then reads "index, 2012 = 100" beside "Food", as
// though the unit were one of the things being compared.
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

// `zeroBased` is not decoration. A bar encodes magnitude in its length, so a
// truncated axis overstates every difference between the bars — which matters
// most where the bars are groups of people rather than years.
// Group names are long ("Other Backward Classes") and there are five of them.
// Down a category axis they collide: ECharts either drops labels silently or,
// with `interval: 0`, overprints them — verified at 390px, where four of the
// five ran together into one smear. `horizontal` puts the names on the value
// axis's cross axis instead, where a label has a whole row to itself and the
// chart reads the same at 390px as at desktop with no responsive branch.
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
