import { Suspense, lazy, useState } from 'react'
import study from '../data/study.json'
import { formatNumber, longDate } from '../dashboardModel.js'
import { ReadingPage, SourceLink } from '../reading.jsx'
import { Link } from '../router.jsx'

const GrowthYears = lazy(() => import('../GrowthYears.jsx'))

const PAGE = study['economic-growth']
const [ALL, COVID, CRISES] = PAGE.ways
const [ECONOMY, PERSON] = PAGE.tenYears
const PRESS_NOTE = 'https://mospi.gov.in/uploads/release_calendar/1772190058170_Press_Note_on_New_Series_of_GDP_Estimates_with_Base_Year_2022-23_27022026.pdf'

const WHY = {
  all: 'This is the growth that actually happened. Nothing is left out.',
  covid: 'The pandemic was an unusual shock, so this leaves out the year of the fall, 2020-21, and the year of the rebound, 2021-22. Only the later period loses years.',
  crises: 'The earlier period had a shock too: the global financial crisis of 2008-09. This leaves out the unusual years on both sides.',
}

const percent = (value) => `${formatNumber(value, 1)}%`
const yearCalled = (label) => PAGE.years.find((year) => year.label === label)

function gapText({ gap }) {
  if (gap === 0) return 'No difference'
  return `${formatNumber(Math.abs(gap), 1)} points ${gap > 0 ? 'faster' : 'slower'} after 2014`
}

export default function GrowthStudyPage() {
  const [way, setWay] = useState(ALL)
  const { before, after } = PAGE.typical
  return (
    <ReadingPage>
      <p className="draft-note"><strong>Draft</strong> This is a sample chapter for review. It is not a published study.</p>
      <p className="kicker">Before and after 2014 · Economic growth</p>
      <h1>Did India’s economy grow faster or slower after 2014?</h1>
      <div className="answer">
        <h2>The short answer</h2>
        <p>
          <strong>Slower, if you count every year. About the same, if you set aside the years of crisis.</strong>
        </p>
        <p>
          The economy grew by {percent(ALL.before)} a year on average from 2004-05 to 2013-14, and
          by {percent(ALL.after)} a year from 2014-15 to {PAGE.last}. The later years include the pandemic, when
          the economy shrank by {percent(Math.abs(yearCalled('2020-21').value))} in a single year.
        </p>
      </div>

      <h2>What is economic growth?</h2>
      <p>
        It compares everything the country produced in a year with the year before, after removing the effect of
        rising prices. Growth of 7% means the country produced 7% more goods and services than in the previous year.
      </p>

      <h2>Which years should count?</h2>
      <p>The answer depends on this choice. Try each one.</p>
      <div className="ways" role="group" aria-label="Years to count">
        {PAGE.ways.map((row) => (
          <button key={row.id} type="button" aria-pressed={row === way} onClick={() => setWay(row)}>{row.label}</button>
        ))}
      </div>
      <div className="way-result" aria-live="polite">
        <dl>
          <div className="is-before"><dt>2004-05 to 2013-14</dt><dd>{percent(way.before)}</dd></div>
          <div className="is-after"><dt>2014-15 to {PAGE.last}</dt><dd>{percent(way.after)}</dd></div>
          <div><dt>Difference</dt><dd>{gapText(way)}</dd></div>
        </dl>
        <p>{WHY[way.id]}</p>
      </div>
      <Suspense fallback={<div className="measure-wait" />}>
        <GrowthYears years={PAGE.years} way={way} newMethodFrom={PAGE.newMethodFrom} />
      </Suspense>
      <p className="reading-note">
        Growth in each financial year, April to March. The dashed lines are the two averages. Pale bars are left out of them.
      </p>

      <h2>Is that a big difference?</h2>
      <p>
        At {percent(ALL.before)} a year, an economy doubles in about {PAGE.doubling.before} years. At {percent(ALL.after)},
        it takes about {PAGE.doubling.after}. With the crisis years left out on both sides, the gap
        is {formatNumber(Math.abs(CRISES.gap), 1)} points, which is smaller than the changes the ministry has made to
        a single year’s growth.
      </p>

      <h2>Did other countries slow down too?</h2>
      <p>
        Most did. We compared India with six large developing countries. Growth in the typical one fell
        from {percent(before.others)} to {percent(after.others)} a year. India was
        ahead by {formatNumber(before.lead, 1)} points before and {formatNumber(after.lead, 1)} points after, so its
        lead was about the same.
      </p>
      <table>
        <thead><tr><th>Average growth a year</th><th>2005–2014</th><th>2015–2024</th></tr></thead>
        <tbody>
          {PAGE.countries.map(([name, first, second, isIndia]) => (
            <tr key={name} className={isIndia ? 'is-highlighted' : undefined}>
              <td>{name}</td><td>{percent(first)}</td><td>{percent(second)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="reading-note">
        Calendar years, every year counted. “Typical” is the middle of the six other countries.
      </p>

      <h2>What about growth per person?</h2>
      <p>
        When the population grows, the same output is shared among more people. Growth per person slowed less: from{' '}
        {percent(PERSON.before)} to {percent(PERSON.after)} a year.
      </p>
      <table>
        <thead>
          <tr><th>Average growth a year</th><th>2004-05 to 2013-14</th><th>2014-15 to 2023-24</th><th>Without COVID years</th></tr>
        </thead>
        <tbody>
          {PAGE.tenYears.map((row) => (
            <tr key={row.measure}>
              <td>{row.measure}</td><td>{percent(row.before)}</td><td>{percent(row.after)}</td><td>{percent(row.afterWithoutCovid)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="reading-note">
        This table compares exactly ten years with ten years and uses the ministry’s older method throughout. That is why
        the whole economy shows {percent(ECONOMY.afterWithoutCovid)} without the COVID years here,
        and {percent(COVID.after)} above.
      </p>

      <h2>What this cannot tell you</h2>
      <ul>
        <li>
          <strong>Why growth changed.</strong> A new government took office in May 2014, and we use that as a dividing line,
          not as an explanation. World oil prices, the 2016 withdrawal of banknotes, GST in 2017 and the pandemic all
          fall in the later period, and these figures cannot separate them.
        </li>
        <li><strong>Who gained.</strong> Growth does not show how the extra income was shared, or whether jobs grew with it.</li>
      </ul>

      <h2>How sure are we?</h2>
      <p>Less sure than the exact numbers suggest, because growth figures are revised.</p>
      <ul>
        {PAGE.revisions.map((row) => (
          <li key={row.label}>
            Growth in {row.label} changed from {percent(row.old)} to {percent(row.new)} when the ministry adopted a newer method.
          </li>
        ))}
        <li>The figure for {PAGE.last} is an early estimate and may still change.</li>
        <li>
          The ministry said it <SourceLink href={PRESS_NOTE}>would publish</SourceLink> earlier years on the newer method
          by December 2026. This chapter does not use them, and they could change the answer.
        </li>
      </ul>

      <h2>How we worked it out</h2>
      <p>
        We took the growth rate that the statistics ministry published for each year. The average is the one steady rate
        that would have produced the same total growth. Figures up to 2022-23 use the ministry’s older method and figures
        from {PAGE.newMethodFrom} use the newer one. We never join the rupee amounts of the two.
      </p>
      <details>
        <summary>Growth in every year</summary>
        <table>
          <thead><tr><th>Financial year</th><th>Growth</th></tr></thead>
          <tbody>
            {PAGE.years.map((year) => <tr key={year.label}><td>{year.label}</td><td>{percent(year.value)}</td></tr>)}
          </tbody>
        </table>
      </details>

      <h2>Sources</h2>
      <ul>
        {PAGE.sources.map((source) => (
          <li key={source.url}>
            <SourceLink href={source.url}>{source.name}</SourceLink>. Checked on {longDate(source.accessed)}.
          </li>
        ))}
        <li>
          Other countries: <SourceLink href="https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG">World Bank</SourceLink>.
          Checked on {longDate(PAGE.worldAccessed)}.
        </li>
      </ul>
      <p><Link to="/measure/gdp-growth">See economic growth on the dashboard</Link></p>
    </ReadingPage>
  )
}
