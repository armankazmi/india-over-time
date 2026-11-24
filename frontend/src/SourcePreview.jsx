import { FullPeriodTrend } from './Chart.jsx'
import { SiteFooter } from './SiteFooter.jsx'

const rows = Array.from({ length: 20 }, (_, index) => ({
  year: 2005 + index,
  value: 20 + index + 3 * Math.sin(index / 2),
}))

export default function SourcePreview() {
  return (
    <>
      <main style={{ width: 'min(100% - 2rem, 54rem)', margin: '4rem auto' }}>
        <h1>India Over Time</h1>
        <p>This source preview uses synthetic values. The live site presents the published analysis.</p>
        <p><a href="https://indiaovertime.com">Visit the live dashboard</a></p>
        <section aria-labelledby="example-heading">
          <h2 id="example-heading">Example time series</h2>
          <FullPeriodTrend rows={rows} xKey="year" yKey="value" unit="Illustrative index" />
        </section>
      </main>
      <SiteFooter />
    </>
  )
}
