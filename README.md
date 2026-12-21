# Zippto Night Owl

India AI Open Round 2 · Data Analyst (Gen AI) · Build

Do deliveries from midnight to 4 a.m. IST cover their costs? What does the randomized delivery fee waiver change for customers? These questions require separate analyses. The experiment randomizes the waiver, while the launch itself is observational.

## Data handling

Keep the official dataset and all customer-level records outside the checkout. Only approved aggregates may feed the public dashboard. Install the pinned Python dependencies in an isolated environment.

## Run the Phase 1 inspection

Use Python 3.14 and the official v1.1 ZIP supplied with the Round 2 brief. Leave it unchanged in a private directory outside Git. Set `ZIPPTO_ARCHIVE` to its full path. On Windows the default is `%LOCALAPPDATA%\ZipptoNightOwl\private\zippto_night_owl_v1.1.zip`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe inspect_phase1.py
```

The [runner](inspect_phase1.py) verifies the ZIP checksum and [official questions](questions.md), reads CSVs one at a time through a temporary directory and runs [DuckDB checks](checks.sql) in memory. If the original v1 ZIP is alongside v1.1, the runner also checks the seven original data files byte for byte. Output contains aggregate diagnostics. Group ordering can vary.

## Phase 1 findings

Read the [source review and proposed rules](Phase-1-review.md) alongside the [aggregate diagnostics](diagnostics-v1.1.txt). The review covers duplicate and test overlap, clock conversion, refund attribution, fixed costs and assignment coverage. The proposed accounting rules still need review before the margin analysis.

## Rebuild Phase 2

Use the same environment and private ZIP as above. Run `.\.venv\Scripts\python.exe build.py` from the project root (or `python build.py` in the activated environment). The build checks the input hash and validation rules, then writes aggregate Markdown reports. Customer records stay out of Git.

- [M1 · Cleaning audit](reports/01-audit.md) and [SQL](sql/01_clean.sql)
- [M2 · Unit economics](reports/02-economics.md) and [SQL](sql/02_margin.sql)
- [M3 · All 12 answers with executed SQL](reports/03-answers.md)
- [M4 · Experiment readout](reports/04-experiment.md), [customer-week SQL](sql/04_experiment.sql) and [statistical methods](experiment.py)

Run `python -m unittest -v` in the activated environment for the small synthetic tests. The full build also checks join cardinality, IST boundaries, refund signs, monetary totals, store-night coverage, zero-order customers and agreement between Q12 and M4. The [Phase 1 source review](Phase-1-review.md) records the original proposals. Phase 2 uses the signed-refund approach and reports the alternatives separately.

- [M5 · Streamlit dashboard](dashboard/app.py) and [aggregate SQL](sql/05_dashboard.sql)

## Local dashboard

From the repo root run `python -m streamlit run dashboard/app.py --server.port 8517` and open [Night Owl on this computer](http://127.0.0.1:8517). The app uses only [aggregate.json](dashboard/aggregate.json). It does not need access to the archive. The checked-in aggregate is for private review pending approval for public use.

Start with the night view. Switch to All hours for totals, choose one city and a week to see daily results, or clear a filter to test the empty state. The city chart keeps peer cities in view. The time chart and top totals follow all four filters. The drill-down table can independently compare another city. Expand Metric definitions for denominators.

The [exporter](export_dashboard.py) checks keys, minimum cell size, fixed costs and seven SQL comparisons before writing 2,925 aggregate rows. Repeat counts use the full selected period at each grain. Buyers can recur across days. Never sum daily buyer counts to infer eight-week repeat. The nightly allocation follows M2. If a future archive contains empty store-nights, the export stops for an explicit group allocation decision.

Run `python -m unittest -v` for the [dashboard smoke test](test_dashboard.py) and synthetic analytics tests. A hosted signed-out test is still pending deployment approval.

## M6 · CFO recommendation

The [one-page memo](output/pdf/CFO-memo.pdf) links directly to M2 and M4. The [PDF generator](memo.py) uses unrounded SQL results. The break-even volume increase is total scheduled store cost divided by contribution before store costs, minus one. This assumes unchanged order mix, fees, capacity and fixed spend. It is a scenario, not a demand forecast.
