# Massachusetts public school enrollment, fall 2026

Code, data and write-ups behind two analyses of the newly released fall 2026 Massachusetts public school enrollment files:

* **`site/index.html`** (published on Netlify) is the forward-looking click-through page: enrollment, population and age structure, four arithmetic scenarios to fall 2030, the Edunomics Lab projection and school staffing.
* **`ma_enrollment_fall2026.html`** is the longer briefing: what changed by race and ethnicity, whether the population data show families leaving the state or the public schools, and what the data cannot yet tell.

Open either file in a browser (the briefing is built to `ma_enrollment_fall2026.html` in the repository root). Both are self-contained HTML (charts are inline SVG with a small amount of JavaScript for tooltips and navigation).

The scenarios are **cohort arithmetic on recent patterns, not forecasts**. Aging-alone figures are mechanical calculations from the July 2025 age distribution, not observed changes. Neither the data nor this analysis says why families moved or where students went.

## Year conventions

* DESE `sy` is the **school-year end year**: fall 2026 (October 1, 2026) is `sy = 2027`. "K-12" excludes preschool (PK) and ungraded special education (SP). "Total" includes them.
* Census estimates are dated **July 1** of the calendar year shown. Changes are always computed within one vintage: state totals and components use Vintage 2026 (through July 2026), age and race detail uses Vintage 2025 (through July 2025), and city estimates use Vintage 2025. The 2010-2019 population line comes from the intercensal series.

## Rebuild

```text
pip install -r requirements.txt
python projection/build_site.py site/index.html data/census/NST-EST2026-ALLDATA.csv
python briefing/build_briefing.py ma_enrollment_fall2026.html
python tests/test_checks.py
```

Run everything from the repository root. The builds read only files in `data/` and `projection/`; no network access, private directories or intermediate files are needed. The test script recomputes the key numbers independently, checks that the pages state them, and confirms that both builds reproduce the committed HTML byte for byte.

`scripts/fetch_census.py`, `scripts/fetch_leo.py`, `scripts/grab.py`, `scripts/staff.py` and `scripts/acs.py` re-download the inputs. Sources, vintages and retrieval dates are in [DATA_SOURCES.md](DATA_SOURCES.md).

## What is checked

`tests/test_checks.py` covers:

| Check | Expected |
|---|---|
| Fall 2026 total enrollment; two-year decline; K-12 | 881,095; 34,837; 848,461 |
| Fall 2030 K-12 under the four scenarios (fall 2026, fall 2025, falls 2018-19, falls 2023-25) | 794,178; 806,894; 827,934; 834,678 |
| First-year break-even gain in continuing grades, and the continuing-grades change under the fall 2026 pattern | +8,637 (grade 12 of 67,692 minus kindergarten of 59,055); -7,842. Together, the projected decline of 16,479 |
| DESE accounting of the annual change (K minus prior grade 12; grades 1-12 minus prior K-11; PK and SP) | fall 2025: -10,139, -4,449, -857 = -15,445; fall 2026: -11,330, -8,031, -31 = -19,392 |
| Census vintage | Vintage 2026 Massachusetts: 7,149,072 (July 2025, revised), 7,140,516 (July 2026), change -8,556 |
| Aging alone, years ending July 2026 to 2030 | -16,178; -9,118; -9,342; -7,770; -6,904 |
| Districts with at least 800 Hispanic students in fall 2024 | 48 districts, 31 with declines and 17 with increases; Boston 42,383 |
| Staffing | 134,258.7 FTE (2018-19) to 148,237.7 (2025-26) |
| Edunomics data file | Massachusetts K-12 867,822 in 2025-26 (equal to DESE fall 2025 K-12); state percentages match the map |

## Repository layout

```text
site/index.html                published page (served by Netlify, see netlify.toml), built by projection/build_site.py
ma_enrollment_fall2026.html    briefing, built by briefing/build_briefing.py
projection/                    outlook build: build_site.py, svgc.py (SVG chart helpers), site.css, site.js, small input files
briefing/                      briefing build: build_briefing.py and template.html
data/                          inputs (see DATA_SOURCES.md); data/census/ holds the Census files
scripts/                       data retrieval
tests/test_checks.py           validation
```

## Known limits and unverified items

* The Edunomics Massachusetts figures are not machine-verifiable from the LEO page itself. The page summary gives 867,822 (2025-26) and 849,222 (2030-31), while the data file embedded in the map gives 849,246 for 2030-31. The comparison with fall 2026 actual (848,461) holds either way. See [DATA_SOURCES.md](DATA_SOURCES.md).
* The briefing's Census-based "beyond aging" estimates are a secondary demographic calculation with an assumption about enrollment rates. They are not added to the DESE grade-based accounting, and aggregate grade counts cannot isolate transfers, retention, graduation, dropout or migration.
* City population estimates have wide margins of error, and the July 2026 age and race detail is not yet published, so the new statewide total cannot say how many children moved or why.
* The staffing series is all job classifications combined. Whether DESE changed any job codes over the period has not been checked.

## License

Code: MIT (see `LICENSE`). Data are public records from DESE, the Census Bureau, the Urban Institute and Edunomics Lab; see the sources for their terms.
