import { useMemo } from 'react'
import { EChart, axis, tooltip } from './Chart.jsx'
import { formatNumber } from './dashboardModel.js'
import { t } from './i18n.jsx'

const BEFORE = '#8f45b5'
const AFTER = '#0d8ba0'
const INK = '#18201c'

export default function GrowthYears({ years, way, newMethodFrom }) {
  const option = useMemo(() => {
    const isLeftOut = (year) => way.leftOut.includes(year.fy)
    const average = (after, value) => ({
      type: 'line',
      data: years.map((year) => (year.after === after ? value : null)),
      symbol: 'none',
      silent: true,
      lineStyle: { width: 2, type: 'dashed', color: INK },
    })
    return {
      animation: false,
      grid: { left: 4, right: 8, top: 12, bottom: 4, containLabel: true },
      tooltip: {
        ...tooltip,
        formatter: ([row]) => {
          const year = years[row.dataIndex]
          const notes = [
            isLeftOut(year) && t('Left out of the average'),
            year.label >= newMethodFrom && t('Newer method'),
          ].filter(Boolean)
          return [`<b>${formatNumber(year.value, 1)}%</b>`, year.label, ...notes].join('<br/>')
        },
      },
      xAxis: {
        ...axis,
        type: 'category',
        data: years.map((year) => year.label),
        axisLabel: { ...axis.axisLabel, hideOverlap: true },
        axisLine: { ...axis.axisLine, onZero: true },
        position: 'bottom',
      },
      yAxis: {
        ...axis,
        type: 'value',
        min: -8,
        max: 12,
        interval: 4,
        splitLine: { lineStyle: { ...axis.splitLine.lineStyle, type: 'solid' } },
        axisLabel: { ...axis.axisLabel, formatter: (value) => `${formatNumber(value, 0)}%` },
      },
      series: [
        {
          type: 'bar',
          barCategoryGap: '22%',
          data: years.map((year) => ({
            value: year.value,
            itemStyle: {
              color: year.after ? AFTER : BEFORE,
              opacity: isLeftOut(year) ? 0.2 : 0.85,
              borderRadius: year.value < 0 ? [0, 0, 3, 3] : [3, 3, 0, 0],
            },
          })),
        },
        average(false, way.before),
        average(true, way.after),
      ],
    }
  }, [years, way, newMethodFrom])
  return <EChart option={option} height={300} />
}
