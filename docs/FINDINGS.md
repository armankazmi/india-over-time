# How findings are decided

Each finding compares official figures with a rule that was fixed in advance. This page
is generated from `data/question_registry.json`. After changing a rule, run
`python -m analysis --write-docs`.

A rule change is a decision for the maintainer. New data can change a finding, but the rule
must not be adjusted to keep or avoid one. A finding says what the figures show, not who
caused it.

## E1

Has post-2014 real GDP growth matched or exceeded the 2004–2014 average?

Supported when ex-COVID post-2014 growth is at least the pre-2014 average; mixed when no more than 0.5 percentage points lower.

- Baseline: FY2005–FY2014 official annual real-GDP growth
- Highest confidence allowed: Medium
- Limit: Growth rates span an official base-year change; constant-price levels are not joined.

## E2

Has the post-FY21 capex push shifted the spending mix, and have deficit targets been met?

Both a capex-share rise of at least 5 points and deficit outcomes within 0.3 points of target in at least half the years are required.

- Baseline: FY2020 capex share and each year’s Budget deficit target
- Highest confidence allowed: Medium
- Limit: Union finances do not represent general-government finances.

## E3

Is formalization rising — do GST base, EPFO enrollment and PLFS regular-wage share point the same direction?

Supported when all three measures rise; mixed when exactly two rise.

- Baseline: FY2018 comparable window
- Highest confidence allowed: High
- Limit: PLFS redesigned from January 2025; the old-design window is scored.

## E4

Have rural real wages grown alongside GDP?

Supported when each real-wage growth rate is positive and at least half real per-capita GDP growth; mixed when positive but lower.

- Baseline: FY2015 rural wages and CPI-AL
- Highest confidence allowed: Medium
- Limit: FY2021 wage averages omit lockdown months.

## E7

Is the government's debt-servicing burden staying manageable as it borrows and spends more?

Supported when the interest-to-revenue ratio is no more than 2 points above its FY2020 baseline and tax-to-GDP is at or above baseline; mixed when exactly one holds.

- Baseline: FY2020 interest-to-revenue ratio and net tax-to-GDP
- Highest confidence allowed: Medium
- Limit: Scores the debt-servicing burden and revenue base. The outstanding Union debt-to-GDP stock is now integrated (RBI HBS Table 239) and reported as the counter-metric, but it is not a scored part: the thresholds were registered before that series was available.
- Limit: The Union debt series is Centre-only; IMF WEO general-government debt covers the wider Centre-plus-states perimeter and is shown as cross-country context, never joined in level.
- Limit: Nominal GDP is each budget document's own per-year assumption; COVID FY2021–22 are shown but excluded from the FY2020 baseline comparison.
- Limit: Union finances do not represent general-government finances.

## E5

Are as many people in the labour force and in work as before 2014?

Supported when LFPR and WPR at 15+ are both at or above their 2004-05 levels; partially supported when both are at or above 2011-12 but at least one is below 2004-05; not supported when either is below 2011-12.

- Baseline: NSS 68th round 2011-12 and NSS 61st round 2004-05, LFPR and WPR at age 15+
- Highest confidence allowed: Low
- Limit: The comparison crosses the 2017-18 replacement of the NSS Employment-Unemployment survey by PLFS. MoSPI publishes the rounds together and attaches its own note on comparability; confidence is capped at Low for that reason.
- Limit: The unemployment rate is deliberately excluded from the rule: across the same break rural male unemployment reads 1.7% (2011-12) and 5.8% (2017-18), so comparing it would measure the instrument.
- Limit: Participation is a count of people in or seeking work. It says nothing about what the work pays, how secure it is, or whether it is salaried — those are E11 and E12.

## E11

Is a larger share of workers in regular salaried jobs than before 2014?

Supported when the regular salaried share rose against 2011-12 in all four published groups; partially supported when two or three rose.

- Baseline: NSS 68th round 2011-12, regular salaried share of workers in four sector-and-sex groups
- Highest confidence allowed: Low
- Limit: The comparison crosses the 2017-18 survey redesign; confidence is capped at Low.
- Limit: This source publishes no all-India persons column before 2017-18, so the rule scores the four groups it does publish. One is not constructed by weighting them.
- Limit: Every published group rose while the all-India share fell, because employment shifted toward the groups with the lowest salaried shares. Both are published and neither is shown alone.

## E12

Are salaried jobs more secure than before 2014?

Supported when all three job-security measures improved against 2011-12; partially supported when one or two improved.

- Baseline: NSS 68th round 2011-12: shares of salaried employees with no written contract, no paid leave and no social security
- Highest confidence allowed: Low
- Limit: The comparison crosses the 2017-18 survey redesign; confidence is capped at Low.
- Limit: The survey puts these questions only to regular salaried employees outside agriculture — 21.7% of workers. No figure here describes the self-employed or casual labourers, who are the majority.
- Limit: The three measures are scored separately and are never combined into a job-security index.

## E6

Are wages keeping pace with the cost of essentials?

Supported when essential costs did not systematically outrun headline inflation (at least 3 of 4 sub-indices at or below headline) and nominal rural wages kept pace with every rural essential; mixed when exactly one part holds.

- Baseline: FY2015 CPI sub-indices (2012=100 base, all-India) and the FY2015 all-India agricultural rural wage rate
- Highest confidence allowed: Medium
- Limit: Measures wage purchasing power against the cost of essentials, not household income overall: comparable household consumption/income growth is unavailable because the HCES 2022-24 design is not a continuation of CES 2011-12 (hces_consumption_growth gap), and the two rounds are not joined.
- Limit: Core inflation is not published as a CPI group and is not derived from weights (cpi_core gap); each sub-index is compared as published and no composite 'essentials basket' is constructed.
- Limit: CPI Housing is collected for urban areas only, so it is excluded from both scored parts and shown as urban-only context.
- Limit: The wage series covers rural men only; there is no urban or female wage counterpart.
- Limit: Only the 2012=100 CPI base is used; the 2010-base rows are a 2013–14 legacy duplicate and no base splice is constructed.

## E9

Is growth being shared, or is inequality and deprivation widening?

A finding requires comparable inequality and deprivation evidence spanning a material part of the post-FY2014 window. The available one-year Gini pair and MPI pair ending in 2019-21 are descriptive only.

- Baseline: HCES 2022-23 consumption Gini (rural and urban); NITI National MPI headcount 2015-16
- Limit: No load-bearing input spans the FY2014-FY2025 window: Part A covers one year, Part B ends at 2019-21.
- Limit: The CES 2011-12 Gini is pre-break context and is never joined to the HCES pair (gap hces_consumption_growth).
- Limit: Gini and MPI measure different things and are never combined into a composite.
- Limit: No poverty line or consumption-poverty headcount is derived; income and wealth inequality are not measured.

## E10

Has the Centre's tax mix stayed at least as direct-weighted as in FY2014?

Direct-tax share of net central tax revenue, FY2014 vs FY2025 actuals, with E7's 2-point materiality band.

- Baseline: FY2014 direct-tax share of the Centre's net tax revenue (RBI Handbook Table 87 in the 2025-26 subscription edition)
- Highest confidence allowed: Medium
- Limit: Centre-only perimeter: state VAT/SGST are outside the table, so this is not India's total tax mix.
- Limit: Composition is not incidence; no claim is made about the burden on any income group.
- Limit: GST subsumed several central indirect taxes from FY2018, so only the aggregate indirect line is scored.
- Limit: Single source class (RBI Handbook compiles from the same accounts as the Union Budget), so confidence is capped at Medium.

## S1

Has MGNREGA employment provided tracked demand, and funding tracked employment?

Requires both registered unmet demand at or below 10% each year and non-rising year-end liabilities.

- Baseline: Annual registered demand and year-end liabilities, FY2015–FY2025
- Highest confidence allowed: High
- Limit: Available liability record is a mixed-period snapshot.

## S2

Does PM-KISAN reach its intended base with low leakage?

Requires a current state-level denominator of PM-KISAN-eligible cultivable-landholding farmer families after scheme exclusions. SAS agricultural households are descriptive context only.

- Baseline: 2019 Survey of Agricultural Households
- Limit: SAS agricultural households are broader than programme eligibility.

## S3

Does PM-JAY coverage translate into utilization across states?

Requires comparable cards and admissions per eligible person plus the top-five admissions share.

- Baseline: State eligible population by eligibility tier
- Highest confidence allowed: High
- Limit: Published state totals combine SECC, state-expanded and universal 70+ pools.

## D1

Are access gains (electricity, LPG, tap water, sanitation) confirmed by usage data, not just connection counts?

Requires comparable administrative and survey measures for electricity, cooking fuel, tap water and sanitation.

- Baseline: Official scheme claims matched to NFHS household measures
- Highest confidence allowed: High
- Limit: Every administrative/survey pair differs in denominator, date or measured concept; values are descriptive only.

## D2

Did nutrition indicators improve at a pace consistent with the prior trend?

Requires all five registered nutrition measures; support needs at least four to improve at the registered pace.

- Baseline: NFHS-4 to NFHS-5 pace
- Highest confidence allowed: High
- Limit: NFHS-6 omits both registered anaemia measures and excludes Manipur.

## D3a

Are children reaching and staying in school?

Higher-secondary GER direction from a comparable FY2015 baseline.

- Baseline: Comparable FY2015 UDISE+ higher-secondary GER
- Highest confidence allowed: Medium
- Limit: Current UDISE+ levels lack a comparable FY2015 baseline.

## D3b

Do schools have the facilities to teach in?

Three-indicator UDISE+ infrastructure composite direction, scored as one composite.

- Baseline: Comparable FY2015 UDISE+ infrastructure composite
- Highest confidence allowed: Medium
- Limit: Current UDISE+ levels lack a comparable FY2015 baseline.
- Limit: Scored as one composite of three indicators, as originally registered under D3.

## D3c

Are rural learning outcomes improving?

Both ASER Std-V measures non-declining vs 2014.

- Baseline: 2014 ASER Std-V reading and division
- Highest confidence allowed: Medium
- Limit: Single independent series (ASER); no second class corroborates it.
- Limit: 'Non-declining' is a weak bar over a decade; the decade change and the 2022 trough are displayed as the counter-metric.
- Limit: ASER covers rural children only; NAS rounds are context and are not substituted.

## D4

Are mortality and primary-health outcomes improving?

Supported when at least four of five components improve on the FY2014-era baseline: SRS infant mortality, maternal mortality and life expectancy; NFHS institutional births and full child vaccination. The IMR pace-of-decline comparison is the registered counter-metric.

- Baseline: SRS calendar 2014 (IMR), 2014-16 window (MMR), 2010-14 window (life expectancy); NFHS-4 (2015-16) for survey components
- Highest confidence allowed: High
- Limit: NFHS-6 values are provisional fact-sheet figures.
- Limit: SRS MMR and life-expectancy windows overlapping 2020-21 include COVID mortality and keep their native rolling-window labels.
- Limit: Under-five mortality is context only: no comparable SRS series is acquired (gap srs_u5mr) and NFHS-6 does not publish it.
- Limit: HMIS administrative immunisation is displayed beside NFHS survey coverage, never substituted.

## D5

Are men's and women's life expectancy improving together?

Supported when life expectancy rose for both sexes and all three annualized components — male gain, female gain and the change in the female−male gap — are at least as good as the 2004→2014 period. Partially supported when both rose but at least one component is worse. Not supported if either sex's life expectancy fell. The level of the gap in the latest window is the registered counter-metric.

- Baseline: SRS life-expectancy window ending 2004 for the earlier period; the 2010-14 window as the shared boundary anchor
- Highest confidence allowed: Medium
- Limit: SRS publishes life expectancy as overlapping five-year windows, so a single-year shock is spread across five published observations and no single-year value exists.
- Limit: Every window from 2016-20 onward contains at least one COVID year; the windows keep their native labels and are never converted to single years.
- Limit: One source class. SRS has no independent second estimate of life expectancy by sex, which is why confidence is capped at Medium where D4 reaches High.
- Limit: The gap between the sexes has large non-governmental determinants; the finding is descriptive and asserts no cause.

## D6

Is India putting more public money into health, and is it closing the gap with its peers?

Supported when India's annualized increase in government health spending is at least its own 2004→2014 pace and at least the median change of the six fixed peers over the same years. Partially supported when exactly one component passes. Not supported when neither. India's latest level against the peer median level is the registered counter-metric.

- Baseline: 2004 for the earlier period; 2014 as the shared boundary, for India and all six fixed peers alike
- Highest confidence allowed: Medium
- Limit: Measures money committed, not care delivered or health produced. No causal chain from spending to outcomes is asserted; D4 and D5 remain the outcome questions.
- Limit: A share of GDP moves with its denominator. India's GDP grew quickly, so a flat share would already imply rising real spending, and the 2020-21 rise partly reflects GDP contracting rather than budgets expanding — for every country in the comparison alike.
- Limit: One source class. WHO's Global Health Expenditure Database is a harmonised compilation rather than an independent second estimate, which is why confidence is capped at Medium.
- Limit: Registered post-exposure: the peer shifts, including India's position below the peer median, were recorded during scoping before the rule was written.

## D7

Has household health-insurance coverage widened, and did it reach rural households?

Supported when national coverage rose between NFHS-4 and NFHS-6 and the rural gain in percentage points is at least the urban gain. Partially supported when exactly one component passes. Not supported when neither. The level of out-of-pocket health spending is the registered counter-metric.

- Baseline: NFHS-4 (2015-16 fieldwork), the earliest round holding this indicator; no NFHS-3 equivalent exists
- Highest confidence allowed: Medium
- Limit: Self-reported coverage by any scheme, public or private. It measures neither use, adequacy nor financial protection, and it is not a measure of PM-JAY.
- Limit: Does not close S3: that question's registered input is an eligibility-matched denominator by state and tier, and this survey measure is not equivalent to it.
- Limit: 'Any usual member covered' is a household-level measure, so it is an upper bound on the share of individuals covered.
- Limit: National only by registered restriction. The NFHS-6 fact sheet's reprinted NFHS-5 figure runs up to 10.01 points above the eSankhyiki API's at state level while agreeing to 0.01 nationally, so no state comparison may be published for this question until the publisher explains the divergence.
- Limit: NFHS-6 values are provisional fact-sheet figures and exclude Manipur.
- Limit: Registered post-exposure for the coverage component; the rural-reach component was registered without inspecting it first.

## D8

Did household reliance on government health facilities increase?

Supported when the share of households whose members do not generally use a government health facility falls by more than 5 percentage points from NFHS-3 to NFHS-5; Broadly unchanged within 5 points; Not supported when it rises by more than 5 points. Long waiting time is the registered counter-metric.

- Baseline: NFHS-3 (2005-06), the earliest national final report with the comparable table
- Highest confidence allowed: Medium
- Limit: The finding is about self-reported general use, not clinical quality, observed waiting time or satisfaction among all households.
- Limit: Reasons are conditional on belonging to the shrinking group of non-user households and are multiple-response, so they neither sum to 100 nor decompose the change in all households.
- Limit: National final-report totals only. No state comparison is registered or published.
- Limit: NFHS-6 fact sheets do not publish this table and a comparable NFHS-6 endpoint is not currently available.
- Limit: Provider choice also reflects private supply, household resources and expectations; no government or programme is credited with the change.
- Limit: Registered post-exposure: all three national final-report tables were reviewed before the question was authorized.

## G1

Have institutional-capacity indicators (judicial/police vacancies, CIC pendency) improved?

Supported when at least two of three registered indicators improve.

- Baseline: Earliest comparable 2014/2015 observations
- Highest confidence allowed: Medium
- Limit: A current police-vacancy direction is not inferred from a different definition.

## G2

Has parliamentary scrutiny been maintained?

Requires a completed current-term comparison for sitting days, committee referrals and ordinances.

- Baseline: 15th and 16th Lok Sabha term averages
- Highest confidence allowed: High
- Limit: The 18th Lok Sabha is incomplete.

## G3

Has India's WGI trajectory improved relative to its income-peer group across the two decades?

Supported when India's shift from the CY2005–14 average to the CY2015–24 average meets or exceeds the fixed-peer median shift on at least four of six dimensions.

- Baseline: CY2005–14 average WGI scores for India and six named peers
- Highest confidence allowed: Medium
- Limit: WGI is a perception-based composite with annual confidence intervals.
- Limit: The period-average comparison is descriptive; no decade-mean confidence interval or formal significance test is inferred because cross-year covariance is not published.

## R1

Has exposure to harmful air pollution declined?

Exposure at or below its 2014 level, and India's change at or below the peer-median change. Strict direction tests, no materiality band.

- Baseline: 2014 population-weighted PM2.5 exposure, 51.7 micrograms per cubic metre
- Highest confidence allowed: Medium
- Limit: Modelled population-weighted exposure, not a monitoring reading; not comparable with CPCB station or city figures.
- Limit: India's own station network (CPCB CAAQMS / NCAP) is unacquired and registered as gap ncap_station_pm25; it is never substituted.
- Limit: National figure only: it supports no claim about any city or state.
- Limit: Scores direction; the counter-metric carries the level against the WHO guideline so no verdict reads as 'the air is safe'.
