# Data sources and reuse

The code is licensed under [Apache 2.0](../LICENSE). The data is not: each publisher sets its own terms. Read them before you reuse the figures or add a source.

`data/catalog.json` lists every series with its source link, unit, access date and known limits. The [data schedule](DATA_SCHEDULE.md) shows when each one is updated.

| Publisher | Used for | How it arrives | Reuse terms |
| --- | --- | --- | --- |
| World Bank: World Development Indicators and Worldwide Governance Indicators | Long-run social and economic measures, governance scores, other countries | Public API | [CC BY 4.0](https://datacatalog.worldbank.org/public-licenses) unless a dataset says otherwise. Credit the World Bank |
| International Monetary Fund: World Economic Outlook | Government debt and balance, current account, forecasts | Public API | [IMF terms](https://www.imf.org/en/About/copyright-and-terms). Credit the IMF. Commercial use and bulk copying need its permission |
| Reserve Bank of India | Public finance, reserves, banking, payments | Files from the maintainer | [RBI terms](https://www.rbi.org.in/Scripts/Disclaimer.aspx). Credit RBI, do not alter the material and do not imply that RBI endorses it |
| Ministry of Statistics and Programme Implementation (MoSPI) | GDP, prices, industrial output, jobs, household spending | Public API and reports | Not confirmed |
| Goods and Services Tax Network | GST collections | Monthly PDF files | Not confirmed |
| Union Budget | Deficits and spending | Budget documents | Not confirmed |
| Registrar General of India: Sample Registration System | Births, deaths and life expectancy | Bulletins and reports | Not confirmed |
| Health ministry and its institutes | National Family Health Survey, National Health Accounts, health facilities | Reports and fact sheets | Not confirmed |
| Ministry of Education: UDISE+ | Schools and pupils | Reports and press releases | Not confirmed |
| Other ministries, Parliament and NITI Aayog | Schemes, courts, crime, roads, poverty | Reports and answers in Parliament | Not confirmed |
| ASER Centre, PRS Legislative Research, V-Dem, Freedom House, Reporters Without Borders | Reading and arithmetic, Parliament, civic indices | Reports and datasets | Not confirmed |

"Not confirmed" means that this project has not yet recorded the publisher's reuse terms. It does not mean that reuse is free.

## Credit

Name the publisher, the publication and the period. If you use this site's calculation, such as a change or an average, also name India Over Time and say that it is calculated.

## Add a source

1. Use the body that collects the figures, not a site that repeats them.
2. Find its reuse terms and add a row above. If the terms do not allow reuse, do not commit the data.
3. Ask the maintainer before committing data from a new publisher.
4. Write an adapter in `pipeline/sources/` with `fetch`, `tidy` and `register`, and add its name to `pipeline/sources/__init__.py`.
5. Add the release to `pipeline/schedule.toml`, then run `python3 -m pipeline.schedule --write-docs`.
6. Send an honest, generic user agent. Do not work around a site that blocks scripts.
