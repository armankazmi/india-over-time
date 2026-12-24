import { Suspense, lazy } from 'react'
import pages from '../data/measurePages.json'
import { MEASURES, formatNumber, longDate, publishedRows } from '../dashboardModel.js'
import { Bars, ReadingPage, SourceLink } from '../reading.jsx'
import { Link } from '../router.jsx'

const MeasureChart = lazy(() => import('../MeasureChart.jsx'))

const MEASURE = MEASURES.find((row) => row.id === 'infant-deaths')
const PAGE = pages['infant-deaths']
const { bulletin: BULLETIN } = PAGE

const COLUMNS = 40
const BABIES = Array.from({ length: 1000 }, (_, index) => index)

function BabyGrid({ year, deaths, oneIn }) {
  return (
    <figure className="babies">
      <figcaption><strong>{year}</strong> {deaths} in 1,000, about 1 in {oneIn}</figcaption>
      <svg viewBox={`0 0 ${COLUMNS * 10} 250`} role="img" aria-label={`${deaths} of 1,000 dots are filled in for ${year}`}>
        {BABIES.map((index) => (
          <circle
            key={index}
            cx={(index % COLUMNS) * 10 + 5}
            cy={Math.floor(index / COLUMNS) * 10 + 5}
            r={index < deaths ? 4.2 : 2.8}
            className={index < deaths ? 'is-counted' : undefined}
          />
        ))}
      </svg>
    </figure>
  )
}

export default function InfantDeathsPage() {
  const rows = publishedRows(MEASURE)
  const [firstYear, first] = PAGE.first
  return (
    <ReadingPage>
      <p className="reading-back"><Link to="/">← All measures</Link></p>
      <h1>Infant deaths</h1>
      <p className="reading-lead">
        Of every 1,000 babies born in India in {PAGE.year}, <strong>{PAGE.value}</strong> died before their first birthday.
      </p>
      <div className="baby-grids">
        <BabyGrid year={PAGE.earlierYear} deaths={PAGE.earlier} oneIn={PAGE.earlierOneIn} />
        <BabyGrid year={PAGE.year} deaths={PAGE.value} oneIn={PAGE.oneIn} />
      </div>
      <p className="reading-note">Each dot is one baby out of 1,000 born. The large dark dots are babies who died before turning one.</p>

      <h2>What does this tell us?</h2>
      <p>
        It is a rough sign of how healthy a whole population is, not only its babies. A lower number is better.
        This number is also called the infant mortality rate, or IMR.
      </p>

      <h2>How has it changed?</h2>
      <p>
        It was {first} in {firstYear}, {PAGE.earlier} in {PAGE.earlierYear} and {PAGE.value} in {PAGE.year}.
        For every 1,000 births, that is {PAGE.fewer} fewer deaths than in {PAGE.earlierYear}.
      </p>
      <Suspense fallback={<div className="measure-wait" />}>
        <MeasureChart measure={MEASURE} fromZero />
      </Suspense>
      <p className="reading-note">Deaths before the first birthday, for every 1,000 births.</p>

      <h2>How is it calculated?</h2>
      <p className="formula">
        <span>babies who died before turning one</span> ÷ <span>babies born alive</span> × 1,000
      </p>
      <p>
        Both are counted for the same year. For example, with made-up numbers: if 5,000 babies were born and 120 died,
        the rate would be 120 ÷ 5,000 × 1,000 = 24.
      </p>

      {BULLETIN && (
        <>
          <h2>Where does the number come from?</h2>
          <p>
            It comes from a survey, not from a count of every birth in the country. The Registrar General of India runs
            it every year. In {PAGE.year} it covered {formatNumber(BULLETIN.peopleCovered / 1e5, 1)} lakh people in{' '}
            {formatNumber(BULLETIN.sampleUnits, 0)} sample areas across every state and union territory.
          </p>

          <h2>How exact is it?</h2>
          <p>
            A survey cannot be perfectly exact. The Registrar General’s range for {PAGE.year} is{' '}
            <strong>{BULLETIN.range[0]} to {BULLETIN.range[1]}</strong>, and the true rate is very likely to be inside it.
            So a change of 1 from one year to the next may not be a real change.
          </p>
        </>
      )}

      <h2>Is the risk the same for every baby?</h2>
      <p>No. The rate is much higher in villages than in towns. For boys and girls it is almost the same.</p>
      <Bars rows={PAGE.groups} label={`Infant deaths per 1,000 births by group, ${PAGE.year}`} />

      <h2>Which states have the lowest and highest rates?</h2>
      <Bars rows={PAGE.states} label={`Infant deaths per 1,000 births by state, ${PAGE.year}`} />
      <p className="reading-note">
        Deaths per 1,000 births in {PAGE.year}. Smaller states and union territories are not listed, because
        their figures are averages of three years.
        {BULLETIN && (
          <>
            {' '}State figures are less exact than the national one. The range for {BULLETIN.stateExample.name}, for
            example, is {BULLETIN.stateExample.range[0]} to {BULLETIN.stateExample.range[1]}, so do not read much into
            a small gap between two states.
          </>
        )}
        {' '}<Link to="/states">See more measures by state</Link>.
      </p>

      <h2>How does India compare?</h2>
      <Bars rows={PAGE.countries} label={`Infant deaths per 1,000 births by country, ${PAGE.year}`} decimals={1} />
      <p className="reading-note">
        India’s neighbours and a few other large developing countries, {PAGE.year}. These are United Nations estimates,
        made the same way for every country, so India’s figure is slightly different from the one above.
        {' '}<Link to="/world?measure=SP.DYN.IMRT.IN">Compare more countries</Link>.
      </p>

      <h2>What does it not tell us?</h2>
      <ul>
        <li>Why the babies died, or which policy or event made the rate change.</li>
        <li>What happens inside a state. One district can be very different from the next.</li>
      </ul>

      <h2>Sources</h2>
      <ul>
        <li>
          India and states: <SourceLink href={MEASURE.sourceUrl}>Registrar General of India, Sample Registration System report {PAGE.year}</SourceLink>.
          Checked on {longDate(MEASURE.accessed)}.
        </li>
        {BULLETIN && (
          <li>
            Survey size and ranges: <SourceLink href={BULLETIN.url}>Sample Registration System bulletin {PAGE.year}</SourceLink>.
            Checked on {longDate(BULLETIN.accessed)}.
          </li>
        )}
        <li>
          Other countries: <SourceLink href="https://data.worldbank.org/indicator/SP.DYN.IMRT.IN">World Bank</SourceLink>.
          Checked on {longDate(PAGE.countriesAccessed)}.
        </li>
      </ul>
      <details>
        <summary>All {rows.length} yearly figures for India</summary>
        <table>
          <thead><tr><th>Year</th><th>Deaths per 1,000 births</th></tr></thead>
          <tbody>
            {rows.map((row) => <tr key={row.label}><td>{row.label}</td><td>{row.value}</td></tr>)}
          </tbody>
        </table>
      </details>
    </ReadingPage>
  )
}
