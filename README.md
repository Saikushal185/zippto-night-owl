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
