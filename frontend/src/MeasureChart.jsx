import { useMemo } from 'react'
import { EChart, axis, chartPicture, tooltip } from './Chart.jsx'
import { formatNumber, formatValue } from './dashboardModel.js'
import { t } from './i18n.jsx'

const COLOUR = '#155f45'

function optionFor(measure, fromZero) {
  const points = measure.runs.flat()
  const first = Math.floor(points[0][0])
  const last = Math.ceil(points.at(-1)[0])
  const step = [1, 2, 5, 10].find((years) => (last - first) / years <= 7) ?? 20
  const labels = new Map(points.map(([when, label]) => [when, label]))
  return {
    animation: false,
    grid: { left: 4, right: 18, top: 16, bottom: 4, containLabel: true },
    tooltip: {
      ...tooltip,
      formatter: ([row]) => {
        const [when, value] = row.value
        return `${labels.get(when)}<br/><b>${formatValue(measure, value)}</b><br/>${measure.unit === '%' ? '' : t(measure.unit)}`
      },
    },
    xAxis: {
      ...axis,
      type: 'value',
      min: first,
      max: last,
      interval: step,
      splitLine: { show: false },
      axisLabel: { ...axis.axisLabel, showMaxLabel: (last - first) % step === 0, formatter: (year) => String(year) },
    },
    yAxis: {
      ...axis,
      type: 'value',
      scale: !fromZero,
      splitLine: { lineStyle: { ...axis.splitLine.lineStyle, type: 'solid' } },
      axisLabel: {
        ...axis.axisLabel,
        formatter: (value) => formatNumber(value, Number.isInteger(value) ? 0 : Math.max(1, measure.decimals)),
      },
    },
    series: measure.runs.map((run) => ({
      type: 'line',
      data: run.map(([when, , value]) => [when, value]),
      showSymbol: points.length <= 40,
      symbol: 'circle',
      symbolSize: points.length <= 15 ? 8 : 5,
      color: COLOUR,
      lineStyle: { width: 2, color: COLOUR },
      connectNulls: false,
    })),
  }
}

export const measurePicture = (measure, fromZero, words) => chartPicture(optionFor(measure, fromZero), words)

export default function MeasureChart({ measure, fromZero = false }) {
  const option = useMemo(() => optionFor(measure, fromZero), [measure, fromZero])
  return <EChart option={option} height={280} />
}
