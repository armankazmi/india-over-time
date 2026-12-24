import { useEffect, useState } from 'react'
import {
  CategoryRoundChart,
  ContextLine,
  GroupedYearBars,
  SurveyRoundChart,
} from '../Chart.jsx'
import { FINANCING_LINES, FINANCING_NAMES } from '../domainContext.js'

export function GroupCanvas({ item }) {
  const { rows, measures, sexes, dimensions, orders, order, omit = [] } = item.series
  const [measureKey, setMeasure] = useState(measures[0][0])
  const [sexKey, setSex] = useState('person')
  const [dimensionKey, setDimension] = useState(dimensions ? dimensions[0][0] : null)

  // Panels share this component, so on the first render after a switch the state
  // still belongs to the previous panel. Fall back to the first valid option.
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const active = valid(measures, measureKey) ? measures.find(([k]) => k === measureKey) : measures[0]
  const dimension = dimensions
    ? (valid(dimensions, dimensionKey) ? dimensionKey : dimensions[0][0])
    : null
  const sex = sexes && valid(sexes, sexKey) ? sexKey : 'person'

  const names = (orders ? orders[dimension] : order).filter(([key]) => !omit.includes(key))
  const shown = rows.filter((row) => row.metric === active[0]
    // Panels without a sex control still have rows for men, women and persons.
    // Without this filter they overwrite each other under one key.
    && row.sex === sex
    && (dimension ? row.group_type === dimension : true))
  // Rounds differ between measures, so take them from the rows.
  const years = [...new Set(shown.map((row) => row.round))].sort()
  const groups = names
    .map(([key, label]) => ({
      name: label,
      values: Object.fromEntries(
        shown.filter((row) => row.group === key).map((row) => [row.round, row.value]),
      ),
    }))
    .filter((row) => Object.keys(row.values).length)

  return (
    <div className="chart-stack">
      {dimensions && (
        <div className="variants" role="group" aria-label="Group dimension">
          {dimensions.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={dimension === key}
              onClick={() => setDimension(key)}>{label}</button>
          ))}
        </div>
      )}
      {measures.length > 1 && (
        <div className="variants" role="group" aria-label="Measure">
          {measures.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={active[0] === key}
              onClick={() => setMeasure(key)}>{label}</button>
          ))}
        </div>
      )}
      {sexes && (
        <div className="variants" role="group" aria-label="Who is counted">
          {sexes.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={sex === key}
              onClick={() => setSex(key)}>{label}</button>
          ))}
        </div>
      )}
      <GroupedYearBars
        groups={groups} years={years} unit={active[2]}
        zeroBased horizontal height={320}
      />
      <p className="place-note">
        {`${active[1]}, all-India, rural and urban together. `}
        {years.length > 1
          ? `Each bar is one survey round, ${years[0]} to ${years[years.length - 1]}.`
          : `One survey round, ${years[0]}.`}
      </p>
    </div>
  )
}

// Bars, because a line would suggest values for the years between surveys.

export function FactCanvas({ item }) {
  const { measures } = item.series
  const [pickKey, setPick] = useState(measures[0][0])
  const picked = measures.find(([key]) => key === pickKey) || measures[0]
  const spec = picked[2]

  return (
    <div className="chart-stack">
      {measures.length > 1 && (
        <div className="variants is-wrap" role="group" aria-label="Which measure">
          {measures.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={picked[0] === key}
              onClick={() => setPick(key)}>{label}</button>
          ))}
        </div>
      )}
      <GroupedYearBars
        groups={spec.groups} years={spec.years} unit={spec.unit}
        zeroBased height={spec.groups.length > 4 ? 300 : 240}
      />
      <p className="place-note">
        {`${picked[1]}, in ${spec.unit}. `}
        {spec.groups.length <= 3
          ? 'Each bar is a separate published reading; no line is drawn between them.'
          : 'One bar per year, as published.'}
      </p>
    </div>
  )
}

// The two views use different units, so each view sets its own.

export function WageCanvas({ item }) {
  const { nominal, real, views, nominalKeys, realKeys } = item.series
  const [viewKey, setView] = useState(views[0][0])
  const view = views.find(([key]) => key === viewKey) || views[0]
  const isReal = view[0] === 'real'
  const keys = isReal ? realKeys : nominalKeys

  // The nominal table has a row per occupation and year. The real table has a
  // column per measure.
  const drawn = isReal
    ? real.flatMap((row) => keys
      .filter(([key]) => row[key] != null)
      .map(([key]) => ({
        round: `FY${row.fy}`, round_end_year: row.fy, category: key, value: row[key], instrument: 'LB',
      })))
    : nominal.map((row) => ({
      round: `FY${row.fy}`,
      round_end_year: row.fy,
      category: row.occupation,
      value: row.wage_rs_per_day,
      instrument: 'LB',
    }))

  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="Rupees or after price rises">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <CategoryRoundChart
        rows={drawn} labels={Object.fromEntries(keys)} unit={view[2]} height={300}
      />
      <p className="place-note">
        {isReal
          ? 'Set to 100 in 2014-15. Wages are divided by the price index for agricultural labourers; output per person is the national accounts\u2019 own constant-price series, so the two are not adjusted by the same measure.'
          : 'The daily rate as paid, in rupees of each year, with nothing taken out for price rises.'}
      </p>
    </div>
  )
}

// The two publishers cover different governments, so never share an axis.

export function DebtCanvas({ item }) {
  const { union, general, views } = item.series
  const [viewKey, setView] = useState(views[0][0])
  const view = views.find(([key]) => key === viewKey) || views[0]

  const drawn = view[0] === 'union'
    ? union.map((row) => ({
      round: `FY${row.fy}`, round_end_year: row.fy,
      category: 'union', value: row.union_debt_pct_gdp, instrument: 'RBI',
    }))
    // Forecasts are a separate series. The last reported year is in both so that the
    // lines meet.
    : general.flatMap((row) => {
      const reported = general.filter((other) => !other.projection)
      const lastReported = reported[reported.length - 1]?.year
      const shared = { round: String(row.year), round_end_year: row.year, instrument: 'IMF' }
      const points = []
      if (!row.projection) points.push({ ...shared, category: 'reported', value: row.value })
      if (row.projection || row.year === lastReported) {
        points.push({ ...shared, category: 'projection', value: row.value })
      }
      return points
    })

  const labels = view[0] === 'union'
    ? { union: 'Union government (Reserve Bank)' }
    : { reported: 'Union and states, reported', projection: 'IMF forecast' }

  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="Which government">
        {views.map(([key, label, publisher]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)} title={publisher}>{label}</button>
        ))}
      </div>
      <CategoryRoundChart rows={drawn} labels={labels} unit="% of national output" height={300} />
      <p className="place-note">
        {view[0] === 'union'
          ? 'The Union government alone, by financial year, as the Reserve Bank publishes it. It stops at 2024-25.'
          : 'The Union and the states together, by calendar year, as the IMF publishes it. Years from 2026 are that publisher\u2019s forecasts, drawn separately.'}
      </p>
    </div>
  )
}

// The headline covers all households. The reasons cover only households that stay
// away and allow several answers, so do not stack them or share an axis.

export function ClinicCanvas({ item }) {
  const { rows, views, reasons, rounds } = item.series
  const [viewKey, setView] = useState(views[0][0])
  const view = views.find(([key]) => key === viewKey) || views[0]
  const at = (metric, label) => rows.find(
    (row) => row.metric === metric && row.round_label === label,
  )?.value_pct ?? null

  const groups = view[0] === 'use'
    ? [{
      name: 'Do not generally use a government facility',
      values: Object.fromEntries(rounds.map((label) => [label, at('households_not_generally_using', label)])),
    }]
    : reasons.map(([metric, label]) => ({
      name: label,
      values: Object.fromEntries(rounds.map((round) => [round, at(metric, round)])),
    }))

  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="Which question">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <GroupedYearBars
        groups={groups} years={rounds}
        unit={view[0] === 'use' ? '% of all households' : '% of households who stay away'}
        zeroBased horizontal height={view[0] === 'use' ? 220 : 320}
      />
      <p className="place-note">
        {view[0] === 'use'
          ? 'Out of every hundred households in India. Rounds are 2005-06, 2015-16 and 2019-21.'
          : 'Out of every hundred households that said they do not generally use one — a group that shrank across these rounds. A household can give more than one reason, so these do not add to a hundred.'}
      </p>
    </div>
  )
}

// Price index chart. The general index is always drawn, and the reader can add one
// other. The base year label comes from the data because two bases are on the page.

const MONTH_ABBREV = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

function BaseBanner({ base }) {
  if (!base || !base.base_label) return null
  const span = `${base.first_month} to ${base.latest_month} · ${
    base.status === 'closed' ? 'closed' : 'current'}`
  return (
    <p className="design-boundary">{`As published by MoSPI · base ${base.base_label} · ${span}`}</p>
  )
}

// Base 2012 panels.

export function PriceCanvas({ item }) {
  const { rows, baseline, options, views, base } = item.series
  const [pickKey, setPick] = useState(options.length ? options[0][0] : null)
  const [viewKey, setView] = useState(views[0][0])
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const pick = options.length
    ? (options.find(([key]) => key === pickKey) || options[0])
    : null
  const view = valid(views, viewKey) ? views.find(([key]) => key === viewKey) : views[0]
  const shown = [...baseline, ...(pick ? [pick] : [])]

  const byKey = new Map()
  for (const row of rows) byKey.set(`${row.sector}|${row.measure}|${row.date}`, row)
  const dates = [...new Set(rows
    .filter((row) => shown.some(([, , sector, measure]) =>
      row.sector === sector && row.measure === measure))
    .map((row) => row.date))].sort()

  // One row per month, with a column per series.
  const drawn = dates.map((date) => {
    const point = { date, label: `${MONTH_ABBREV[Number(date.slice(5)) - 1]} ${date.slice(0, 4)}` }
    for (const [key, , sector, measure] of shown) {
      const row = byKey.get(`${sector}|${measure}|${date}`)
      point[key] = row ? row[view[0]] : null
    }
    return point
  })
  const unit = view[0] === 'inflation_yoy' ? view[2] : `index, ${base.base_label}`

  return (
    <div className="chart-stack">
      <BaseBanner base={base} />
      <div className="variants" role="group" aria-label="What to show">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      {options.length > 0 && (
        <div className="variants is-wrap" role="group" aria-label="Which essential">
          {options.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={pick[0] === key}
              onClick={() => setPick(key)}>{label}</button>
          ))}
        </div>
      )}
      <ContextLine
        rows={drawn}
        xKey="label"
        yKey={shown[0][0]}
        unit={unit}
        leadName={shown[0][1]}
        extra={shown.slice(1).map(([key, label]) => [key, label])}
      />
      <p className="place-note">
        {view[0] === 'inflation_yoy'
          ? 'MoSPI’s own year-on-year figure for each month, printed as published. '
          : `The published index for each month. 100 is the price level of ${
            base.base_label.split(' =')[0]}, so 200 means prices are about twice what they were then. `}
        {`Last month on this base: `}
        <strong>{base.latest_month}</strong>
        {'.'}
      </p>
    </div>
  )
}

// Take the states from the rows: the two bases list different states and
// territories.

export function StatePriceCanvas({ item }) {
  const { legacy, current, bases, views } = item.series
  const [baseKey, setBase] = useState(bases[0][0])
  const [viewKey, setView] = useState(views[0][0])
  const [state, setState] = useState('Uttar Pradesh')
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const activeBase = valid(bases, baseKey) ? bases.find(([key]) => key === baseKey) : bases[0]
  const view = valid(views, viewKey) ? views.find(([key]) => key === viewKey) : views[0]
  const rows = activeBase[0] === 'legacy' ? legacy : current
  const names = [...new Set(rows.map((row) => row.state))].sort()
  const chosen = names.includes(state) ? state : names[0]

  const drawn = rows
    .filter((row) => row.state === chosen)
    .map((row) => ({
      date: `${MONTH_ABBREV[Number(row.date.slice(5)) - 1]} ${row.date.slice(0, 4)}`,
      value: row[view[0]],
    }))
    .filter((row) => row.value != null)
  const unit = view[0] === 'inflation_yoy' ? view[2] : `index, ${activeBase[2].base_label}`

  return (
    <div className="chart-stack">
      <BaseBanner base={activeBase[2]} />
      <div className="variants" role="group" aria-label="Which index">
        {bases.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={activeBase[0] === key}
            onClick={() => setBase(key)}>{label}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="What to show">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <label className="select-label">State or union territory
        <select value={chosen} onChange={(event) => setState(event.target.value)}>
          {names.map((name) => (
            <option key={name} value={name}>{name}</option>
          ))}
        </select>
      </label>
      <ContextLine rows={drawn} xKey="date" yKey="value" unit={unit} />
      <p className="place-note">
        <strong>{chosen}</strong>
        {`, all-sector combined, as published. ${activeBase[1]} runs from `}
        {activeBase[2].first_month}
        {' to '}
        {activeBase[2].latest_month}
        {'. The two bases are separate records. MoSPI links them for prices as a whole; it publishes no linked history for a state, so neither run is drawn across the other here.'}
      </p>
    </div>
  )
}

// Base 2024 is monthly and includes the published inflation rate. Do not share an
// axis with base 2012.

export function NewBasePriceCanvas({ item }) {
  const { rows, divisions, views, sectors, base } = item.series
  const [divisionKey, setDivision] = useState(divisions[0][0])
  const [viewKey, setView] = useState(views[0][0])
  const [sectorKey, setSector] = useState(sectors[0][0])
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const division = valid(divisions, divisionKey) ? divisionKey : divisions[0][0]
  const view = valid(views, viewKey) ? views.find(([key]) => key === viewKey) : views[0]
  const sector = valid(sectors, sectorKey) ? sectorKey : sectors[0][0]

  // The index and the rate are both published columns. Do not derive one from the
  // other.
  const shown = rows
    .filter((row) => row.division === division && row.sector === sector)
    .map((row) => ({
      month: `${row.month.slice(0, 3)} ${String(row.year).slice(2)}`,
      value: row[view[0]],
    }))
  const drawn = view[0] === 'inflation_yoy'
    ? shown.filter((row) => row.value != null)
    : shown

  return (
    <div className="chart-stack">
      <BaseBanner base={base} />
      <div className="variants" role="group" aria-label="What to show">
        {views.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={view[0] === key}
            onClick={() => setView(key)}>{label}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="Villages or towns">
        {sectors.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={sector === key}
            onClick={() => setSector(key)}>{label}</button>
        ))}
      </div>
      <div className="variants is-wrap" role="group" aria-label="Which division">
        {divisions.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={division === key}
            onClick={() => setDivision(key)}>{label}</button>
        ))}
      </div>
      <ContextLine
        rows={drawn}
        xKey="month"
        yKey="value"
        unit={view[0] === 'inflation_yoy' ? view[2] : `index, ${base.base_label}`}
      />
      <p className="place-note">
        {division === 'CPI (General)'
          ? 'The general index, all items. '
          : <>{'Published as '}<strong>{division}</strong>{'. '}</>}
        {view[0] === 'inflation_yoy'
          ? `The publisher’s own year-on-year figure, which begins in ${base.first_inflation_label} — the first month with a matching month a year earlier on this base.`
          : `Monthly index, ${base.base_label}. A reading of 108 means prices are about 8 per cent above the 2024 average.`}
        {' Latest published month: '}
        <strong>{base.latest_month}</strong>
        {'. The publisher links the older record onto this base for prices as a whole only, so no category here reaches back before January 2025.'}
      </p>
    </div>
  )
}

// The two survey years are six years apart, so draw them as separate charts.

export function EarningsCanvas({ item }) {
  const { rows, measures, sectors, quarters, rounds, labels } = item.series
  const [measureKey, setMeasure] = useState(measures[0][0])
  const [sectorKey, setSector] = useState(sectors[0][0])
  const valid = (list, key) => list.some(([candidate]) => candidate === key)
  const measure = valid(measures, measureKey) ? measures.find(([k]) => k === measureKey) : measures[0]
  const sector = valid(sectors, sectorKey) ? sectorKey : sectors[0][0]

  // One row per quarter, with a column per sex.
  const forRound = (round) => rows
    .filter((row) => row.metric === measure[0] && row.sector === sector && row.round === round)
    .map((row) => {
      const suffix = `Q${row.quarter.slice(-1)}`
      const index = quarters.findIndex(([key]) => key === suffix)
      return {
        ...row,
        round: (quarters[index] || [suffix, suffix])[1],
        category: row.sex,
        round_end_year: index,
        instrument: 'PLFS',
      }
    })

  return (
    <div className="chart-stack">
      <div className="variants is-wrap" role="group" aria-label="Kind of worker">
        {measures.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={measure[0] === key}
            onClick={() => setMeasure(key)}>{label}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="Villages or towns">
        {sectors.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={sector === key}
            onClick={() => setSector(key)}>{label}</button>
        ))}
      </div>
      <div className="paired-charts">
        {rounds.map(([round, heading]) => (
          <div key={round}>
            <p className="plot-kicker">{heading}</p>
            <CategoryRoundChart
              rows={forRound(round)} labels={labels} unit={measure[2]} height={280}
            />
          </div>
        ))}
      </div>
      <p className="place-note">
        {`${measure[1]}, ${sector === 'rural' ? 'villages' : 'towns and cities'}, in ${measure[2]}. `}
        The two survey years are six years apart and are never joined into one line.
      </p>
    </div>
  )
}

// Eight kinds of work are too many for the palette, so show one at a time.

export function IndustryCanvas({ item }) {
  const { rows, labels, sectors, rounds, sexes, unit } = item.series
  const keys = Object.keys(labels)
  const [categoryKey, setCategory] = useState(keys[0])
  const [sectorKey, setSector] = useState(sectors[0][0])
  const category = keys.includes(categoryKey) ? categoryKey : keys[0]
  const sector = sectors.some(([key]) => key === sectorKey) ? sectorKey : sectors[0][0]
  const shown = rows.filter((row) => row.category === category && row.sector === sector)

  return (
    <div className="chart-stack">
      <div className="variants is-wrap" role="group" aria-label="Kind of work">
        {keys.map((key) => (
          <button key={key} type="button" aria-pressed={category === key}
            onClick={() => setCategory(key)}>{labels[key]}</button>
        ))}
      </div>
      <div className="variants" role="group" aria-label="Villages or towns">
        {sectors.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={sector === key}
            onClick={() => setSector(key)}>{label}</button>
        ))}
      </div>
      <SurveyRoundChart rows={shown} unit={unit} sexes={sexes} rounds={rounds} height={320} />
      <p className="place-note">
        {`${labels[category]}, ${sector === 'rural' ? 'villages' : 'towns and cities'}. `}
        Each point is one survey round, 1977-78 to 2023-24. The gap is the change of survey.
      </p>
    </div>
  )
}

export function NhaCanvas({ item }) {
  const slugs = item.series.slugs
  const [slug, setSlug] = useState(slugs[0])
  useEffect(() => { setSlug(slugs[0]) }, [item.id])
  const rows = item.series.bySlug[slug] || []
  const unit = rows[0]?.unit || item.series.unit
  return (
    <div className="chart-stack">
      <div className="variants" role="group" aria-label="measure">
        {slugs.map((key) => (
          <button key={key} type="button" aria-pressed={slug === key} onClick={() => setSlug(key)}>
            {FINANCING_NAMES[key]}
          </button>
        ))}
      </div>
      <ContextLine rows={rows} xKey="fy_label" yKey="value" unit={unit} />
      <p className="plot-kicker">{rows[0]?.indicator}</p>
      {FINANCING_LINES[slug] && <p className="place-note">{FINANCING_LINES[slug]}</p>}
    </div>
  )
}
