# Data schedule

When each series on the site is updated, grouped by how often its publisher releases it.

This page is generated from [`pipeline/schedule.toml`](../pipeline/schedule.toml), so edit that file instead. To see what is overdue today, run `python3 -m pipeline.schedule`.

- **On the site:** the newest period or edition shown.
- **Next update:** when the first edition missing from the site came out or is expected. "Check by" means there is no known date, or that someone must first decide whether a newer edition is comparable.
- **Method:** *automatic* sources can be downloaded by an adapter, *supplied* sources arrive as files from the maintainer, and *manual* sources need someone to find the publication.

## Daily (0 series)

None yet.

## Weekly (2 series)

| Release | On the site | Next update | Method | Basis | Series |
| --- | --- | --- | --- | --- | --- |
| [RBI weekly table of foreign exchange reserves](https://www.rbi.org.in/Scripts/WSSView.aspx) | 2026-11-20 | 7 days after the period ends | supplied | Dated Fridays, with figures for the Friday before | `rbi_subscription.reserves` |
| [RBI weekly table of policy rates](https://www.rbi.org.in/Scripts/WSSView.aspx) | 2026-08-07 | 7 days after the period ends | supplied | Dated Fridays, with figures for the Friday before | `rbi_subscription.policy` |

## Monthly (10 series)

| Release | On the site | Next update | Method | Basis | Series |
| --- | --- | --- | --- | --- | --- |
| [GST gross and net collections](https://www.gst.gov.in/newsandupdates/) | 2026-11 | 1 day after the period ends | automatic | Published on the 1st of the next month | `gst.monthly_gross`, `gst.state_monthly_gross` |
| [Consumer Price Index, base 2024](https://api.mospi.gov.in/api/cpi/getCPIData) | 2026-11 | 12 days after the period ends | automatic | 12th of the next month, from the MoSPI release calendar | `mospi.cpi_2024_current`, `mospi.cpi_2024_full` |
| [Labour Force Survey monthly bulletin](https://api.mospi.gov.in/api/plfs/getData) | 2026-11 | 15 days after the period ends | automatic | 15th of the next month, from the MoSPI release calendar | `mospi.plfs_current`, `mospi.plfs_youth` |
| [Index of Industrial Production, base 2022-23](https://api.mospi.gov.in/api/iip/getIIPMonthly) | 2026-10 | 28 days after the period ends | automatic | 28th of the next month, from the MoSPI release calendar | `mospi.iip_2022_23_current` |
| [RBI table of inflation excluding food and fuel](https://data.rbi.org.in) | 2026-06 | 47 days after the period ends | supplied | Estimated: June 2026 was in the files supplied on 16 August 2026 | `rbi_subscription.core_cpi` |
| [RBI tables of merchandise trade and UPI payments](https://data.rbi.org.in) | 2026-05 | 77 days after the period ends | supplied | Estimated: May 2026 was the latest month in the files supplied on 16 August 2026 | `rbi_subscription.merchandise_trade`, `rbi_subscription.upi` |

## Quarterly (20 series)

| Release | On the site | Next update | Method | Basis | Series |
| --- | --- | --- | --- | --- | --- |
| [Balance of payments](https://data.rbi.org.in) | 2026-Q1 | 92 days after the period ends | supplied | Within three months of the quarter, from the RBI release calendar | `rbi_subscription.bop` |
| [National accounts, base 2022-23](https://api.mospi.gov.in/api/nas/getNASData) | 2026-Q3 | 60 days after the period ends | automatic | About two months after each quarter: 26 February 2027 for October to December, from the MoSPI release calendar. Yearly figures are revised in the same releases | `mospi_nas.gdp_2022_23_base`, `mospi_nas.gdp_base_overlap`, `mospi_nas.gdp_quarterly_growth` |
| [World Development Indicators](https://api.worldbank.org/v2/sources/2) | Update of 16 December 2026 | 2027-01-08 | automatic | Updated in April, July, October and December, from the World Bank release notes. The values are yearly | `wdi.EG.ELC.RNEW.ZS`, `wdi.EN.ATM.PM25.MC.M3`, `wdi.FP.CPI.TOTL.ZG`, `wdi.GC.TAX.TOTL.GD.ZS`, `wdi.NV.IND.MANF.ZS`, `wdi.NY.GDP.MKTP.KD.ZG`, `wdi.SE.XPD.TOTL.GD.ZS`, `wdi.SH.XPD.GHED.GD.ZS`, `wdi.SL.UEM.TOTL.ZS` |
| [World Economic Outlook](https://www.imf.org/external/datamapper/api/v1/) | As served on 25 December 2026 | 2027-01-13 | automatic | Editions in April and October, updates in January and July. The values are yearly | `weo.BCA_NGDPD`, `weo.GGXCNL_NGDP`, `weo.GGXWDG_NGDP`, `weo.LUR`, `weo.NGDP_RPCH`, `weo.PCPIPCH`, `weo.rev` |

## Yearly (70 series)

| Release | On the site | Next update | Method | Basis | Series |
| --- | --- | --- | --- | --- | --- |
| [Union Budget at a Glance](https://www.indiabudget.gov.in/) | Budget 2026-27 | 2027-02-01 | manual | Presented on 1 February | `budget_cga.deficits`, `budget_cga.expenditure_mix`, `budget_cga.receipts` |
| [RBI Handbook of Statistics on the Indian Economy, tables still on the 2024-25 edition](https://www.rbi.org.in/) | 2024-25 | 2026-07-31 | supplied | The 2024-25 edition came out on 29 August 2025 and the 2025-26 edition on 31 July 2026 | `mospi_nas.gdp_long_stitched`, `mospi_nas.hbs_t2_vintages`, `rbi_hbs.centre_capex_budgetary`, `rbi_hbs.centre_deficits`, `rbi_hbs.centre_expenditure`, `rbi_hbs.centre_fiscal_ratios`, `rbi_hbs.centre_liabilities`, `rbi_hbs.centre_receipts`, `rbi_hbs.cpi_annual`, `rbi_hbs.cpi_monthly`, `rbi_hbs.forex_reserves`, `rbi_hbs.gcf`, `rbi_hbs.govt_debt_ratios`, `rbi_hbs.growth_rates_constant`, `rbi_hbs.gva_components`, `rbi_hbs.inr_rates`, `rbi_hbs.macro_constant`, `rbi_hbs.scb_aggregates` |
| [RBI yearly banking, trade, fiscal and state income tables](https://data.rbi.org.in) | Files supplied on 16 August 2026 | 2027-08-31 | supplied | Expected with the next Handbook, which came out between late July and late August in 2025 and 2026. Foreign investment ends at FY2023 | `rbi_subscription.asset_quality`, `rbi_subscription.bank_branches`, `rbi_subscription.bank_growth`, `rbi_subscription.exports_commodity`, `rbi_subscription.fiscal`, `rbi_subscription.fiscal_ratios`, `rbi_subscription.foreign_investment`, `rbi_subscription.population_group_banking`, `rbi_subscription.state_income` |
| [RBI Handbook of Statistics on Indian States](https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=64075) | 2024-25 | 2026-11-30 | manual | The 2025-26 edition came out on 30 November 2026 | `rbi_states.rural_wages`, `rbi_states.srs_vitals` |
| [RBI Annual Report](https://www.rbi.org.in/) | 2024-25 | 2026-05-29 | manual | The 2025-26 report came out on 29 May 2026, according to press reports | `rbi.digital_fraud` |
| [Sample Registration System reports](https://censusindia.gov.in/) | 2024 and 2022-24 | 2027-05-20 | manual | Expected a year after the last reports, which came out on 18 and 20 May 2026 | `orgi.srs_health`, `orgi.srs_life_expectancy`, `orgi.srs_primary_vitals`, `orgi.srs_state_outcomes` |
| [UDISE+ school census](https://udiseplus.gov.in/#/en/page/publications) | 2025-26 | 2027-07-07 | manual | The 2025-26 report came out on 7 July 2026. Set the new press release in udise.py | `udise.national_trends` |
| [Road Accidents in India](https://morth.nic.in/) | 2023 | 2026-06-12 | manual | The 2024 report was out by 12 June 2026, according to press reports | `morth.road_safety` |
| [Crime in India](https://www.ncrb.gov.in/) | 2022 | 2026-05-06 | manual | The 2024 report came out on 6 May 2026, according to press reports | `ncrb.crime_disposal` |
| [Worldwide Governance Indicators](https://api.worldbank.org/v2/sources/3) | Update of 25 September 2026 | 2027-09-25 | automatic | The World Bank service reports an update on 25 September 2026 | `wdi.GOV_WGI_CC.SC`, `wdi.GOV_WGI_GE.SC`, `wdi.GOV_WGI_PV.SC`, `wdi.GOV_WGI_RL.SC`, `wdi.GOV_WGI_RQ.SC`, `wdi.GOV_WGI_VA.SC` |
| [Labour Force Survey yearly pay and state figures](https://api.mospi.gov.in/api/plfs/getData) | As served on 25 December 2026 | 2027-03-25 | automatic | The figures for 2026 are due with the yearly report on 25 March 2027. Checked with each monthly update | `mospi.plfs_yearly_pay`, `mospi.plfs_states` |
| [Labour Force Survey yearly results, from the MoSPI service](https://api.mospi.gov.in/api/plfs/getData) | 2023-24 | Check by 2026-12-31 | manual | The service now returns yearly results by calendar year only. The survey was redesigned in January 2025, so first check whether they can continue these series | `mospi.plfs_api_education`, `mospi.plfs_employment`, `mospi.plfs_regular_wage` |
| [Labour Force Survey yearly report](https://www.mospi.gov.in/) | 2023-24 | Check by 2026-12-31 | manual | The 2025 report is out and the 2026 report is due on 25 March 2027. The survey was redesigned in January 2025, so first check whether they can continue these series | `mospi.plfs_earnings`, `mospi.plfs_education`, `mospi.plfs_industry`, `mospi.plfs_job_quality`, `mospi.plfs_participation`, `mospi.plfs_social_groups`, `mospi.plfs_unemployment` |
| [National Health Accounts](https://nhsrcindia.org/) | 2022-23 | Check by 2027-05-31 | manual | No fixed date. The 2022-23 edition came out in May 2026 | `mohfw.health_accounts`, `nha.care_level_shares`, `nha.financing_indicators`, `nha.provider_shares` |
| [Health Dynamics of India](https://www.mohfw.gov.in/) | 2023-24 | Check by 2027-03-31 | manual | No fixed date. No newer edition found by 24 December 2026 | `mohfw.health_facilities`, `mohfw.health_workforce` |
| [MGNREGA implementation records](https://mnregaweb4.dord.gov.in/) | FY2025 | Check by 2026-12-31 | manual | Live system. Not yet checked for final FY2026 figures | `nrega.demand`, `nrega.finance`, `nrega.implementation`, `nrega.payment_timeliness` |
| [EPFO payroll data](https://labour.gov.in/en/payroll-data-epfo) | December 2024 release | Check by 2026-12-31 | manual | Published monthly, but the site uses yearly totals. Later releases exist | `epfo.net_payroll` |
| [RSF, V-Dem and Freedom House indices](https://www.v-dem.net/) | V-Dem 2024; RSF and Freedom House 2025 | Check by 2026-12-31 | manual | Yearly editions on different dates. Not yet checked for 2026 editions | `civic.rsf_vdem_freedom_house` |

## Irregular (25 series)

| Release | On the site | Next update | Method | Basis | Series |
| --- | --- | --- | --- | --- | --- |
| [Annual Status of Education Report](https://asercentre.org/) | 2024 | 2027-01-28 | manual | The 2026 survey is expected in January 2027. The 2024 report came out on 28 January 2025 | `aser.rural_learning` |
| [National Family Health Survey](https://www.nfhsiips.in/) | NFHS-6 fact sheets; NFHS-5 for facility use and immunisation | Check by 2027-02-28 | manual | Survey rounds. Detailed NFHS-6 tables were not available in August 2026 | `mohfw.immunization`, `nfhs.government_facility_use`, `nfhs.health_outcomes`, `nfhs.household_access`, `nfhs.key_indicators`, `nfhs.nutrition` |
| [Household Consumption Expenditure Survey](https://api.mospi.gov.in/) | 2023-24 | Check by 2027-03-31 | automatic | Survey rounds. None is listed in the MoSPI release calendar for 2026-27 | `mospi.hces_inequality`, `mospi.hces_mpce`, `mospi.hces_states` |
| [Situation Assessment Survey of agricultural households](https://www.mospi.gov.in/) | 2019 | Check by 2027-06-30 | manual | Survey rounds several years apart | `mospi.sas_agricultural_households` |
| [NITI Aayog poverty and SDG reports](https://www.niti.gov.in/) | Poverty review 2023; SDG India Index 2023-24 | Check by 2027-02-28 | manual | No fixed schedule | `niti.multidimensional_poverty`, `niti.sdg_index` |
| [Scheme figures from ministries and Parliament answers](https://sansad.in/) | Various dates, October 2019 to April 2026 | Check by 2027-02-28 | manual | No fixed schedule. Parliament sessions are the usual source | `gstn.taxpayer_base`, `jjm.tap_water_coverage`, `nrega.pending_liabilities`, `pmjay.cards_admissions`, `pmjay.vay_vandana`, `pmkisan.beneficiaries`, `pmuy.lpg_coverage`, `saubhagya.household_electrification`, `sbm.sanitation_coverage` |
| [Courts, police, prisons and Parliament records](https://www.doj.gov.in/) | Various dates, 2014 to March 2026 | Check by 2027-02-28 | manual | Several publications without a common schedule | `justice.institutional_capacity`, `ncrb.prisoners`, `prs.parliament_scrutiny` |

## Ended (8 series)

| Release | On the site | Next update | Method | Basis | Series |
| --- | --- | --- | --- | --- | --- |
| [UDISE+ higher secondary enrolment](https://dashboard.udiseplus.gov.in/) | 2023-24 | No further updates | manual | Later reports count Classes 9 to 12 as one stage | `udise.school_education` |
| [Consumer Price Index, base 2012](https://api.mospi.gov.in/) | 2025-12 | No further updates | automatic | December 2025 was the last month before the 2024 base replaced it | `mospi.cpi_monthly` |
| [Consumer Price Index weights, base 2024](https://www.mospi.gov.in/) | February 2026 | No further updates | manual | Published once, with the change of base | `mospi.cpi_2024_weights` |
| [National accounts back-series, base 2011-12](https://www.mospi.gov.in/) | November 2018 | No further updates | manual | Published once | `mospi_nas.backseries_gva_activity`, `mospi_nas.backseries_key_aggregates`, `mospi_nas.backseries_per_capita` |
| [RBI Handbook table of bank credit by major sector](https://data.rbi.org.in) | 2020-12 | No further updates | supplied | RBI stopped extending this table after December 2020 | `rbi_subscription.credit_deployment` |
| [CAG audit of PM-JAY](https://cag.gov.in/) | Report 11 of 2023 | No further updates | manual | A single audit report | `cag.pmjay_audit` |
