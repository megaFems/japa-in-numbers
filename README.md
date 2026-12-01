# Japa in Numbers

How many UK visas were granted to Nigerians from 2015 to 2026, on which routes, how many went to family members,
how approval rates changed, and how Nigeria compares with similar countries. Remittances (money sent home) are
included as context.

Built from official UK Home Office statistics and World Bank data, with a reproducible pipeline
(Python, DuckDB, dbt) and checks that stop the run if the numbers don't add up.

**Live dashboard:** https://public.tableau.com/app/profile/foluso.oluwafemi/viz/JapainNumbers/Dashboard1

![UK visas issued to Nigerian nationals, study and work, 2015-2026](docs/images/nigeria_study_work_visas.png)

## What the data shows

All figures are visas **issued** (granted) to Nigerian nationals, main applicants and dependants together, unless
stated. Calendar 2026 covers January to September only and is provisional.

- **Work visas rose sharply and fell just as fast:** 33,944 in 2022, **82,325 in 2023**, 24,464 in 2024 and
  **11,758 in 2025**, down 86% in two years.
- **Study visas peaked a year earlier:** **118,917 in 2022**, then 95,500 in 2023, 27,171 in 2024 and 36,922 in 2025.
- **Family members outnumbered students.** In 2022, 60,195 student dependants were granted visas, against
  58,722 students. On the work route, dependants outnumbered workers every year from 2022 to 2025
  (52,726 dependants and 29,599 workers in 2023).
- **Approval rates fell.** Across all routes, the grant rate was 79.0% in 2023 and 67.4% in 2025.
  For study visas, it was 95.4% in the year to September 2025 and 81.1% in the year to September 2026.
- **Nigeria compared with other countries:** in the year to September 2026, Nigeria was the third-largest source of
  sponsored study applications to the UK (34,800). Its grant rate (81%) was the lowest of the top four
  (China over 99%, India 94%, Nepal 94%).
- **Remittances rose in dollar terms:** Nigeria received US$19.6 billion in 2023 and US$22.8 billion in 2025.

### Grant rates, year ending September 2026

| Country | Study | Work |
|---|---|---|
| India | 94.2% | 92.6% |
| Zimbabwe | 91.9% | 65.7% |
| Kenya | 85.4% | 89.8% |
| **Nigeria** | **81.1%** | **65.1%** |
| Ghana | 68.4% | 55.8% |
| Pakistan | 68.1% | 80.3% |

"Study" here covers all study visas (sponsored and other study), so Nigeria's figure differs slightly from the
sponsored-study-only figure above.

## Rule changes in the period

The falls coincide with changes to UK immigration rules. This project reports the dates; it does not measure the
effect of each change.

| Date | Change | Official source |
|---|---|---|
| 1 January 2024 | Most international students can no longer bring family members (exceptions include postgraduate research courses) | [GOV.UK news, 2 Jan 2024](https://www.gov.uk/government/news/tough-government-action-on-student-visas-comes-into-effect) |
| 11 March 2024 | Care workers restricted from bringing dependants | [GOV.UK news, 11 Mar 2024](https://www.gov.uk/government/news/new-laws-to-cut-migration-and-tackle-care-worker-visa-abuse) |
| 22 July 2025 | Entry clearance closed for new care workers and senior care workers sponsored from overseas; higher skill and salary thresholds for Skilled Workers | [Statement of changes HC 997](https://www.gov.uk/government/publications/statement-of-changes-to-the-immigration-rules-hc-997-1-july-2025) |

## How it works

```
gov.uk data tables page ──► ingest_homeoffice.py ──► parquet ─┐
World Bank API ───────────► ingest_worldbank.py  ──► parquet ─┤
                                                              ▼
                       dbt (DuckDB): staging ──► intermediate ──► marts
                                         49 tests: any failure stops the run
                                                              ▼
                       dashboard/data/*.csv  +  docs/images/*.png
```

- **Ingest.** The Home Office file link changes every quarter, so the script reads the
  [data tables page](https://www.gov.uk/government/statistical-data-sets/immigration-system-statistics-data-tables)
  and finds the latest file by its title. Downloads resume if the connection drops. Each download is recorded in
  `data/raw/manifest.json` with its release period, size and checksum, because the Home Office revises past figures.
- **Models** (`dbt/models`). Staging models tidy names and types. `int_visa_quarterly` keeps Nigeria and the five
  comparison countries (Ghana, Kenya, Zimbabwe, India, Pakistan). Four marts answer the questions:

  | Table | One row per |
  |---|---|
  | `fct_visa_quarterly` | quarter × country × route × visa type × applicant type |
  | `mart_route_year` | country × calendar year × route |
  | `mart_route_year_ending_sep` | country × year ending September × route (like-for-like while 2026 is partial) |
  | `mart_country_year` | country × calendar year, all routes, with remittances |

- **Metrics** are defined once, in [`dbt/macros/visa_metrics.sql`](dbt/macros/visa_metrics.sql), so every table
  agrees:

  | Metric | Definition |
  |---|---|
  | Grant rate | issued ÷ (issued + refused). Withdrawn and lapsed applications are excluded, as in the Home Office summary tables. |
  | Dependant share | dependants issued ÷ (main applicants + dependants issued) |
  | Dependants per main applicant | dependants issued ÷ main applicants issued |

## Checks

`dbt build` runs 49 tests. If any fails, the run stops before the dashboard data and chart are written.

| Check | What it catches |
|---|---|
| Summary tables reconcile | Every row of the official summary tables (20 nationalities × work, sponsored study, family, visitor) must match the detailed data **exactly**: applications, issued and refused. All 80 match. |
| No missing quarters | A quarter missing overall, or for any of the six countries |
| Nigeria row count in range | The file changing shape (for example, a renamed nationality) |
| Single release | Files from two different releases being mixed |
| Headline figures | The figures quoted in this README no longer coming out of the models ([`expected_headlines.csv`](dbt/seeds/expected_headlines.csv), pinned to the September 2026 release) |
| Marts add up | A yearly table dropping or double-counting rows |
| Unique keys, no negative counts, rates between 0 and 1 | Duplicates and impossible values |
| Remittances coverage | Missing years in Nigeria's remittance series |

## Caveats

- **2026 is partial and provisional** (January to September). Charts show it separately, and comparisons with
  earlier years use the year ending September.
- **Past figures are revised** in each quarterly release. Every number here comes from the release for the
  year ending September 2026 (published 26 November 2026). The next release is planned for 25 February 2027.
- **"All" is not a total.** The Home Office applicant type "All" marks routes that are not split into main
  applicants and dependants (such as Visitor and Family). The models rename it "Not split" and add every row once.
- **Remittances as a share of GDP move with exchange rates.** Nigeria's share rose from 4.0% (2023) to 8.8% (2024)
  while dollar remittances rose about 13%, because GDP measured in US dollars fell after the naira's devaluation.
- **Visas issued are not people arriving.** A visa may go unused, and one person can hold more than one visa over the years.

### Why numbers differ between sources

Visa figures for the same year can differ between reports, and both can be correct. For example, the 2025 refusal
count for Nigerian nationals in this data is 75,848 (32.6% of issued plus refused), while a figure of 77,571 (33.1%)
has appeared in the press. Two things usually explain gaps like this:

1. **Revisions.** Each quarterly release updates earlier quarters, so a figure taken from an older release can differ.
2. **Definitions.** What is counted (all routes or some, main applicants only or dependants too) and what a rate is
   divided by (issued plus refused, or all decisions including withdrawn and lapsed) change both the count and the
   percentage.

This project uses one definition throughout (see Metrics above) and records which release every figure comes from.

## Run it

Requires Python 3.10 or later.

```
python -m venv .venv
.venv\Scripts\activate              # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python run_pipeline.py              # download the latest data, build the models, run the checks, export
python run_pipeline.py --no-download    # rebuild from files already downloaded
```

The first run downloads about 34 MB from gov.uk and a few KB from the World Bank. To run only the models and tests:

```
dbt build --project-dir dbt --profiles-dir dbt
```

## Project structure

```
pipeline/          ingest_homeoffice.py, ingest_worldbank.py, make_charts.py
dbt/               models (staging, intermediate, marts), tests, seeds, metric macro
dashboard/data/    the marts as CSV, for the dashboard
docs/images/       the chart above
run_pipeline.py    runs everything in order
```

## Data and licences

| Source | What | Licence |
|---|---|---|
| UK Home Office, [Immigration system statistics data tables](https://www.gov.uk/government/statistical-data-sets/immigration-system-statistics-data-tables): entry clearance visa applications and outcomes detailed datasets, and visas summary tables, year ending September 2026 | Visa applications and outcomes by quarter, nationality, visa type and applicant type, 2005 to 2026 | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |
| World Bank, World Development Indicators: [BX.TRF.PWKR.CD.DT](https://data.worldbank.org/indicator/BX.TRF.PWKR.CD.DT) and [BX.TRF.PWKR.DT.GD.ZS](https://data.worldbank.org/indicator/BX.TRF.PWKR.DT.GD.ZS) | Personal remittances received, current US$ and % of GDP | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

## Credits

Source: UK Home Office, Immigration System Statistics (Open Government Licence v3.0); World Bank (CC BY 4.0).
