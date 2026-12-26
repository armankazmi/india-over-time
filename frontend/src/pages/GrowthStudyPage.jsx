import { Suspense, lazy, useState } from 'react'
import prepared from '../data/study.json'
import { formatNumber } from '../dashboardModel.js'
import { csvFile, growthCsv } from '../downloads.js'
import { Text, t } from '../i18n.jsx'
import { Source, SourceLink } from '../reading.jsx'
import { study } from '../studyModel.js'
import { StudyChapter } from '../studyParts.jsx'

const GrowthYears = lazy(() => import('../GrowthYears.jsx'))

const PAGE = study['economic-growth']
const [ALL, COVID, CRISES] = PAGE.ways
const [ECONOMY, PERSON] = PAGE.tenYears
const PRESS_NOTE = 'https://mospi.gov.in/uploads/release_calendar/1772190058170_Press_Note_on_New_Series_of_GDP_Estimates_with_Base_Year_2022-23_27022026.pdf'

const WHY = {
  all: t('This is the growth that actually happened. Nothing is left out.'),
  covid: t('The pandemic was an unusual shock, so this leaves out the year of the fall, 2020-21, and the year of the rebound, 2021-22. Only the later period loses years.'),
  crises: t('The earlier period had a shock too: the global financial crisis of 2008-09. This leaves out the unusual years on both sides.'),
}

const percent = (value) => `${formatNumber(value, 1)}%`
const yearCalled = (label) => PAGE.years.find((year) => year.label === label)
const bold = { b: (text) => <strong>{text}</strong> }
const YEARS_BEFORE = t('{from} to {to}', { from: '2004-05', to: '2013-14' })
const YEARS_AFTER = t('{from} to {to}', { from: '2014-15', to: PAGE.last })

function gapText({ gap }) {
  if (gap === 0) return t('No difference')
  const points = formatNumber(Math.abs(gap), 1)
  return t(gap > 0 ? '{points} points faster after 2014' : '{points} points slower after 2014', { points })
}

export default function GrowthStudyPage() {
  const [way, setWay] = useState(ALL)
  const { before, after } = PAGE.typical
  return (
    <StudyChapter
      id="economic-growth"
      measures={['gdp-growth', 'output-per-person']}
      files={[{
        label: t('Download figures (CSV)'),
        name: 'india-over-time-study-economic-growth.csv',
        make: () => csvFile(growthCsv(prepared['economic-growth'], `${window.location.origin}/study/economic-growth`)),
      }]}
    >
      <h1>{t('Did India’s economy grow faster or slower after 2014?')}</h1>
      <div className="answer">
        <h2>{t('The short answer')}</h2>
        <p><strong>{t('Slower, if you count every year. About the same, if you set aside the years of crisis.')}</strong></p>
        <p>
          {t('The economy grew by {before} a year on average from 2004-05 to 2013-14, and by {after} a year from 2014-15 to {last}. The later years include the pandemic, when the economy shrank by {fall} in a single year.', {
            before: percent(ALL.before), after: percent(ALL.after), last: PAGE.last, fall: percent(Math.abs(yearCalled('2020-21').value)),
          })}
        </p>
      </div>

      <h2>{t('What is economic growth?')}</h2>
      <p>{t('It compares everything the country produced in a year with the year before, after removing the effect of rising prices. Growth of 7% means the country produced 7% more goods and services than in the previous year.')}</p>

      <h2>{t('Which years should count?')}</h2>
      <p>{t('The answer depends on this choice. Try each one.')}</p>
      <div className="ways" role="group" aria-label={t('Years to count')}>
        {PAGE.ways.map((row) => (
          <button key={row.id} type="button" aria-pressed={row === way} onClick={() => setWay(row)}>{row.label}</button>
        ))}
      </div>
      <div className="way-result" aria-live="polite">
        <dl>
          <div className="is-before"><dt>{YEARS_BEFORE}</dt><dd>{percent(way.before)}</dd></div>
          <div className="is-after"><dt>{YEARS_AFTER}</dt><dd>{percent(way.after)}</dd></div>
          <div><dt>{t('Difference')}</dt><dd>{gapText(way)}</dd></div>
        </dl>
        <p>{WHY[way.id]}</p>
      </div>
      <Suspense fallback={<div className="measure-wait" />}>
        <GrowthYears years={PAGE.years} way={way} newMethodFrom={PAGE.newMethodFrom} />
      </Suspense>
      <p className="reading-note">{t('Growth in each financial year, April to March. The dashed lines are the two averages. Pale bars are left out of them.')}</p>

      <h2>{t('Is that a big difference?')}</h2>
      <p>
        {t('At {before} a year, an economy doubles in about {yearsBefore} years. At {after}, it takes about {yearsAfter}. With the crisis years left out on both sides, the gap is {gap} points, which is smaller than the changes the ministry has made to a single year’s growth.', {
          before: percent(ALL.before), yearsBefore: PAGE.doubling.before, after: percent(ALL.after),
          yearsAfter: PAGE.doubling.after, gap: formatNumber(Math.abs(CRISES.gap), 1),
        })}
      </p>

      <h2>{t('Did other countries slow down too?')}</h2>
      <p>
        {t('Most did. We compared India with six large developing countries. Growth in the typical one fell from {before} to {after} a year. India was ahead by {leadBefore} points before and {leadAfter} points after, so its lead was about the same.', {
          before: percent(before.others), after: percent(after.others),
          leadBefore: formatNumber(before.lead, 1), leadAfter: formatNumber(after.lead, 1),
        })}
      </p>
      <table>
        <thead><tr><th>{t('Average growth a year')}</th><th>2005–2014</th><th>2015–2024</th></tr></thead>
        <tbody>
          {PAGE.countries.map(([name, first, second, isIndia]) => (
            <tr key={name} className={isIndia ? 'is-highlighted' : undefined}>
              <td>{name}</td><td>{percent(first)}</td><td>{percent(second)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="reading-note">{t('Calendar years, every year counted. “Typical” is the middle of the six other countries.')}</p>

      <h2>{t('What about growth per person?')}</h2>
      <p>
        {t('When the population grows, the same output is shared among more people. Growth per person slowed less: from {before} to {after} a year.', {
          before: percent(PERSON.before), after: percent(PERSON.after),
        })}
      </p>
      <table>
        <thead>
          <tr>
            <th>{t('Average growth a year')}</th><th>{YEARS_BEFORE}</th>
            <th>{t('{from} to {to}', { from: '2014-15', to: '2023-24' })}</th><th>{t('Without COVID years')}</th>
          </tr>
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
        {t('This table compares exactly ten years with ten years and uses the ministry’s older method throughout. That is why the whole economy shows {here} without the COVID years here, and {above} above.', {
          here: percent(ECONOMY.afterWithoutCovid), above: percent(COVID.after),
        })}
      </p>

      <h2>{t('What this cannot tell you')}</h2>
      <ul>
        <li>
          <Text
            of="<b>Why growth changed.</b> A new government took office in May 2014, and we use that as a dividing line, not as an explanation. World oil prices, the 2016 withdrawal of banknotes, GST in 2017 and the pandemic all fall in the later period, and these figures cannot separate them."
            tags={bold}
          />
        </li>
        <li>
          <Text
            of="<b>Who gained.</b> Growth does not show how the extra income was shared, or whether jobs grew with it."
            tags={bold}
          />
        </li>
      </ul>

      <h2>{t('How sure are we?')}</h2>
      <p>{t('Less sure than the exact numbers suggest, because growth figures are revised.')}</p>
      <ul>
        {PAGE.revisions.map((row) => (
          <li key={row.label}>
            {t('Growth in {year} changed from {old} to {new} when the ministry adopted a newer method.', {
              year: row.label, old: percent(row.old), new: percent(row.new),
            })}
          </li>
        ))}
        <li>{t('The figure for {year} is an early estimate and may still change.', { year: PAGE.last })}</li>
        <li>
          <Text
            of="The ministry said it <a>would publish</a> earlier years on the newer method by December 2026. This chapter does not use them, and they could change the answer."
            tags={{ a: (text) => <SourceLink href={PRESS_NOTE}>{text}</SourceLink> }}
          />
        </li>
      </ul>

      <h2>{t('How we worked it out')}</h2>
      <p>
        {t('We took the growth rate that the statistics ministry published for each year. The average is the one steady rate that would have produced the same total growth. Figures up to 2022-23 use the ministry’s older method and figures from {year} use the newer one. We never join the rupee amounts of the two.', {
          year: PAGE.newMethodFrom,
        })}
      </p>
      <details>
        <summary>{t('Growth in every year')}</summary>
        <table>
          <thead><tr><th>{t('Financial year')}</th><th>{t('Growth')}</th></tr></thead>
          <tbody>
            {PAGE.years.map((year) => <tr key={year.label}><td>{year.label}</td><td>{percent(year.value)}</td></tr>)}
          </tbody>
        </table>
      </details>

      <h2>{t('Sources')}</h2>
      <ul>
        {PAGE.sources.map((source) => (
          <li key={source.url}>
            <Source of="<a>{source}</a>. Checked on {date}." href={source.url} source={source.name} on={source.accessed} />
          </li>
        ))}
        <li>
          <Source
            of="Other countries: <a>World Bank</a>. Checked on {date}."
            href="https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG"
            on={PAGE.worldAccessed}
          />
        </li>
      </ul>
    </StudyChapter>
  )
}
