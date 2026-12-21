# Zippto Night Owl

**Pause expansion and end the blanket fee waiver.** During the eight launch weeks, night orders lost ₹24.36 per delivery after scheduled store costs. Waiving fees increased order frequency by 14.85% while reducing night contribution before common store costs by ₹12.73 per assigned customer. The experiment randomized fees. It cannot establish the causal effect of launching night service.

Start with the [CFO memo](output/pdf/CFO-memo.pdf), [12 business answers](reports/03-answers.md) or [local dashboard](http://127.0.0.1:8517). This repository is private for review. No hosted dashboard or public report has been released.

## Milestone map

| Area | Review material | Source or view |
|---|---|---|
| M1 · Data quality | [Audit and counts](reports/01-audit.md) | [Cleaning](sql/01_clean.sql) and [checks](build.py) |
| M2 · Unit economics | [Margin bridge and sensitivities](reports/02-economics.md) | [Store calendar, order fact and ledger](sql/02_margin.sql) |
| M3 · Business questions | [All 12 answers with SQL](reports/03-answers.md) | [Official wording](questions.md) and [q01–q12](sql/) |
| M4 · Randomized waiver | [Effects, intervals and timing](reports/04-experiment.md) | [User-week SQL](sql/04_experiment.sql) and [inference](experiment.py) |
| M5 · Dashboard | [Local view](http://127.0.0.1:8517) after startup | [Streamlit](dashboard/app.py), [aggregate SQL](sql/05_dashboard.sql), [export and reconciliation](export_dashboard.py), [UI tests](test_dashboard.py) |
| M6 · Decision | [One-page CFO memo](output/pdf/CFO-memo.pdf) | [PDF generator](memo.py) using M2 and M4 |
| M7 · AI judgment | [Decision log](reports/07-ai-judgment.md) and [20-minute walkthrough with quiz](reports/07-walkthrough.md) | [Denominator comparison](sql/07_zero_buyers.sql) and [standalone check](verify_denominator.py) |

## Setup

Use Python 3.14. The official v1.1 ZIP belongs outside the checkout in a private folder. Set `ZIPPTO_ARCHIVE` to its absolute path. On Windows the default is `%LOCALAPPDATA%\ZipptoNightOwl\private\zippto_night_owl_v1.1.zip`. Leave the ZIP unchanged. No raw files, row-level customer data or credentials belong in Git.

From the project root in PowerShell, create the environment once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

<a id="rebuild-phase-2"></a>

## Rebuild the analysis and deliverables

One command rebuilds Phase 2 and generates the Phase 3 analysis outputs, including the reports, dashboard extract and one-page memo. The authored AI log and rehearsal guide are maintained separately.

```powershell
.\.venv\Scripts\python.exe build.py
```

With the environment activated, `python build.py` is equivalent. The build verifies the archive hash, IST boundaries, join cardinality, refunds, totals, fixed costs including an empty-night fixture, experiment denominators, Q12 agreement and seven dashboard slices. It writes aggregate reports and the PDF. It does not deploy or submit anything.

Run `python -m unittest -v` in the activated environment for the [synthetic analysis tests](test_analysis.py) and [dashboard regression test](test_dashboard.py). Use `python verify_denominator.py` to reproduce the AI counting mistake and correction without exposing individual records.

## Local dashboard

With the environment activated, run the following command from the project root. The checked-in extract is sufficient for viewing. No ZIP is needed for this step.

```powershell
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8517
```

Open [Night Owl](http://127.0.0.1:8517). Reset shows night operations across all cities and weeks. Choose All hours for launch totals. Choose a city and week for a daily trend. The city comparison retains all four peers. A separate city selector in the detail table supports comparisons. Clear a filter to test the empty state. Expand the definitions to see how the six metrics are calculated.

The dashboard reads only [aggregate.json](dashboard/aggregate.json). All 2,925 cells contain at least 28 distinct buyers in v1.1. Buyer and repeat counts are recalculated for each supported period and band. Summing weekly distinct buyers would overcount customers. If a future archive has an empty store-night, M2 retains its cost and the dashboard export stops until the group attribution is resolved.

## Evidence and release checks

- [Phase 1 source review](Phase-1-review.md) records the original choices. Run `python inspect_phase1.py` to repeat the [diagnostics](diagnostics-v1.1.txt). If the original ZIP is alongside v1.1, the runner also compares the seven original files byte for byte.
- M2 uses signed refunds inside the 22% merchandise margin base and shows two alternative treatments. The break-even volume increase is total scheduled store cost divided by contribution before store costs, minus one. It holds order mix, fees, capacity and fixed spend constant.
- The dashboard was tested locally in a fresh browser session. A hosted signed-out smoke test remains pending. After approval, verify the report and dashboard links without signing in, check the default and filtered views against SQL, clear a filter and reset. Confirm the aggregate is approved for public use before changing repository visibility or deploying.
- Human review of the AI decision log remains open. The log records the assistant’s verified correction separately from participant actions.
