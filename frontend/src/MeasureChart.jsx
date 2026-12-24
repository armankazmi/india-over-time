import { useMemo } from 'react'
import { EChart, axis, tooltip } from './Chart.jsx'
import { formatNumber, formatValue, unitText } from './dashboardModel.js'

const COLOUR = '#155f45'

export default function MeasureChart({ measure, fromZero = false }) {
  const option = useMemo(() => {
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
          return `<b>${formatValue(measure, value)}</b> ${unitText(measure)}<br/>${labels.get(when)}`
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
  }, [measure, fromZero])
  return <EChart option={option} height={280} />
}
