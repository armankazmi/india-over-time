import { useMemo } from 'react'
import { EChart, axis, chartPicture, tooltip } from './Chart.jsx'
import { language, t } from './i18n.jsx'
import { INDIA, figuresIn, formatFigure, isAverage, isForecast, nameOf, plainNumber } from './worldModel.js'

const FONT = ['Bricolage Grotesque', language.font, 'sans-serif'].filter(Boolean).join(', ')
const INK = '#18201c'
const FADED = 0.15
export const YEAR_MS = 600

// ECharts measures joined letters one by one and breaks Indian words in the middle, so lines break here.
const inLines = (name, length) => name.split(' ').reduce((lines, word) => {
  const longer = `${lines.at(-1)} ${word}`
  return lines.length && longer.length <= length ? [...lines.slice(0, -1), longer] : [...lines, word]
}, []).join('\n')

const labels = { ...axis, axisLabel: { ...axis.axisLabel, fontSize: 13, fontFamily: FONT } }

function lineOption({ measure, data, year, colours, focus, wide }) {
  const until = year ?? Infinity
  const values = data.lines.flatMap(({ figures }) => [...figures.values()])
  const hasGaps = ({ figures }) => {
    const held = [...figures.keys()]
    return held.at(-1) - held[0] + 1 > held.length
  }
  const opacity = (id) => (focus && focus !== id ? FADED : 1)
  const width = (id) => (id === INDIA ? 4 : 2)
  const last = (figures) => Math.max(...[...figures.keys()].filter((at) => at <= until))
  const forecast = year === null && data.years.some((at) => isForecast(measure, at))
  return {
    textStyle: { fontFamily: FONT },
    grid: { left: 8, right: wide ? 138 : 14, top: 16, bottom: 4, containLabel: true },
    tooltip: {
      ...tooltip,
      textStyle: { color: INK, fontSize: 14, fontFamily: FONT },
      formatter: (points) => {
        const at = Number(points[0].axisValue)
        const rows = data.lines
          .filter(({ figures }) => figures.has(at) && at <= until)
          .sort((a, b) => b.figures.get(at) - a.figures.get(at))
          .map(({ id, figures }) => (
            `<tr><td><i style="display:inline-block;width:10px;height:10px;border-radius:5px;margin-right:8px;background:${colours[id]}"></i>${nameOf(id)}</td>`
            + `<td style="padding-left:16px;text-align:right"><b>${formatFigure(measure, figures.get(at))}</b></td></tr>`
          ))
        return rows.length > 0 && `<b>${isForecast(measure, at) ? t('{year}, forecast', { year: at }) : at}</b><table>${rows.join('')}</table>`
      },
    },
    xAxis: { ...labels, type: 'category', boundaryGap: false, data: data.years.map(String) },
    yAxis: { ...labels, type: 'value', scale: true, axisLabel: { ...labels.axisLabel, formatter: (value) => plainNumber(measure, value) } },
    animationDuration: 500,
    animationDurationUpdate: 250,
    series: [
      ...data.lines.filter(({ figures }) => figures.size).map((line) => ({
        id: line.id,
        name: nameOf(line.id),
        type: 'line',
        data: data.years.map((at) => (at <= until ? line.figures.get(at) ?? null : null)),
        symbol: 'circle',
        showAllSymbol: true,
        symbolSize: (_, { dataIndex }) => {
          if (hasGaps(line)) return 7
          return year !== null && data.years[dataIndex] === last(line.figures) ? 9 : 0
        },
        z: line.id === INDIA ? 6 : 3,
        lineStyle: { width: width(line.id), type: isAverage(line.id) ? 'dashed' : 'solid', opacity: opacity(line.id) },
        itemStyle: { color: colours[line.id], opacity: opacity(line.id) },
        endLabel: {
          show: wide, formatter: inLines(nameOf(line.id), 18), color: INK, fontSize: 13,
          fontWeight: line.id === INDIA ? 700 : 500, distance: 8, opacity: opacity(line.id),
        },
        labelLayout: { moveOverlap: 'shiftY' },
      })),
      // Dots show the published years. The dotted line only leads the eye from one to the next.
      ...data.lines.filter((line) => line.figures.size && hasGaps(line)).map((line) => ({
        id: `${line.id}-gaps`,
        type: 'line',
        silent: true,
        connectNulls: true,
        symbol: 'none',
        data: data.years.map((at) => (at <= until ? line.figures.get(at) ?? null : null)),
        lineStyle: { width: 1.5, type: 'dotted', color: colours[line.id], opacity: Math.min(0.6, opacity(line.id)) },
      })),
      // Keeps the scale still while the years play.
      {
        id: 'scale', type: 'line', silent: true, symbol: 'none', lineStyle: { opacity: 0 },
        data: [Math.min(...values), Math.max(...values)],
        markArea: forecast ? {
          silent: true,
          itemStyle: { color: 'rgba(24, 32, 28, 0.06)' },
          label: { color: '#66706a', fontSize: 13, fontFamily: FONT, position: 'insideTop' },
          data: [[{ name: t('Forecast'), xAxis: String(measure.forecastFrom) }, { xAxis: String(data.years.at(-1)) }]],
        } : { data: [] },
      },
    ],
  }
}

function barOption({ measure, data, year, colours, focus, wide }) {
  const rows = figuresIn(measure, data, year)
  const shown = data.lines.map(({ id }) => rows.find((row) => row.id === id))
  const held = data.lines.flatMap(({ figures }) => (
    [...figures].filter(([at]) => !isForecast(measure, at)).map(([, value]) => value)
  ))
  return {
    textStyle: { fontFamily: FONT },
    grid: { left: 8, right: wide ? 150 : 96, top: 4, bottom: 4, containLabel: true },
    tooltip: { show: false },
    xAxis: {
      ...labels, type: 'value', min: Math.min(0, ...held), max: Math.max(0, ...held),
      axisLabel: { show: false }, splitLine: { show: false },
    },
    yAxis: {
      ...labels, type: 'category', inverse: true, axisLine: { show: false },
      data: shown.map(({ id }) => inLines(nameOf(id), wide ? 22 : 13)),
      axisLabel: { ...labels.axisLabel, color: INK, fontSize: wide ? 15 : 13 },
      animationDuration: 300,
      animationDurationUpdate: 300,
    },
    animationDuration: 400,
    animationDurationUpdate: YEAR_MS,
    animationEasingUpdate: 'linear',
    series: [{
      id: 'bars',
      type: 'bar',
      realtimeSort: true,
      barCategoryGap: '28%',
      data: shown.map(({ id, value }) => ({
        value: value ?? 0,
        itemStyle: { color: colours[id], borderRadius: 4, opacity: focus && focus !== id ? FADED : 1 },
      })),
      label: {
        show: true, position: 'right', color: INK, fontSize: wide ? 15 : 13, fontWeight: 600, fontFamily: FONT,
        formatter: ({ dataIndex }) => (
          shown[dataIndex].value === null ? t('No figure') : formatFigure(measure, shown[dataIndex].value)
        ),
      },
    }],
  }
}

// The picture is drawn as on a wide screen, with no country picked out.
export function worldPicture(shape, view, words) {
  const option = (shape === 'bars' ? barOption : lineOption)({ ...view, focus: null, wide: true })
  return chartPicture(option, { ...words, height: shape === 'bars' ? Math.max(240, 44 * view.data.lines.length) : 420 })
}

export function WorldChart({ shape, height, ...view }) {
  const { measure, data, year, colours, focus, wide } = view
  const option = useMemo(
    () => (shape === 'bars' ? barOption : lineOption)({ measure, data, year, colours, focus, wide }),
    [shape, measure, data, year, colours, focus, wide],
  )
  return <EChart key={`${shape} ${measure.id}`} option={option} height={height} moving />
}
