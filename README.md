# Zippto Night Owl

**[Open the live Streamlit dashboard](https://zippto-night-owl-io.streamlit.app/)** · [Six-page report](output/pdf/Zippto-Night-Owl.pdf) · [One-page CFO memo](output/pdf/CFO-memo.pdf) · [12 answers and queries](reports/03-answers.md)

**Pause night expansion and end the blanket delivery-fee waiver.** Across 29,343 night deliveries, each order earned ₹45.87 before store charges and lost ₹24.36 after them. Test paid delivery in Bengaluru, the city closest to break-even. Before cutting shifts elsewhere, check which costs would actually disappear.

## Review the dashboard

[Launch the dashboard](https://zippto-night-owl-io.streamlit.app/) or [run it locally](#open-the-dashboard-locally). All three views use the included aggregate and reports.

1. **Overview** opens on 29,343 night deliveries. Switch to Day to compare contribution, then reset. Select Hyderabad, 16–22 November and Control. The 287 deliveries split across seven days. Open **City and date breakdown** to check the daily totals.
2. **Report, CFO memo and SQL** under Overview provides both PDFs and a selector for Q1–Q12. Choose Q12 to see why the denominator includes all 42,000 assignments. These answers stay fixed when the purchase filters change.
3. **Ask the Data** answers filtered questions and retrieves full-study results. Try “Did free delivery work?” to see the experiment with confidence intervals.
4. **Daytime & forecast** shows the combined effect and the four-week outlook. The forecast assumes unchanged fees and store coverage.

## Two decisions, two types of evidence

| Question | Finding | Interpretation |
|---|---|---|
| Do nights cover their costs? | ₹7.15 lakh loss across 896 scheduled store-nights. All four cities lost money in all three refund scenarios. | Accounting comparison. Cost allocation can change city rankings. The launch itself was observational. |
| Does waiving fees pay off? | +14.85% night orders per assigned user, but ₹12.73 less night contribution per assigned user before store costs. The 95% interval for the loss is ₹11.12–₹14.35. | Randomized comparison across 42,000 assigned users. The extra orders did not cover the lost fees. |
| Has a habit formed? | 85.72% of night buyers ordered again within the window. The weekly order effect fell 66.1% between halves. | Repeat is descriptive. The offer was still active in the final week. Persistence after withdrawal is unknown. |

Night includes 00:00 and excludes 04:00 IST, based on order placement. Launch results cover 28 September–22 November 2026. The full file covers 16 order weeks beginning 3 August and includes later refund postings.

## Evidence by milestone

| Area | Deliverable | Implementation |
|---|---|---|
| M1 · Data quality | [Audit trail](reports/01-audit.md) | [Cleaning SQL](sql/01_clean.sql) and [validation rules](build.py) |
| M2 · Unit economics | [Margin and sensitivity tables](reports/02-economics.md) | [Store calendar and ledger](sql/02_margin.sql) |
| M3 · Business questions | [12 answers and executed queries](reports/03-answers.md) | [Official questions](questions.md) and [individual SQL files](sql/) |
| M4 · Experiment | [Effects, uncertainty and novelty](reports/04-experiment.md) | [Customer-week SQL](sql/04_experiment.sql) and [inference](analysis/experiment.py) |
| M5 · Dashboard | [Dashboard walkthrough](#review-the-dashboard) | [App](dashboard/app.py), [aggregation](sql/05_dashboard.sql), [export](analysis/export_dashboard.py) and [UI tests](tests/test_dashboard.py) |
| M6 · CFO decision | [One-page memo](output/pdf/CFO-memo.pdf) | [Memo generator](analysis/memo.py) and [full report generator](analysis/report.py) |
| M7 · AI judgment | [Decision log](reports/07-ai-judgment.md) and [20-minute walkthrough](reports/07-walkthrough.md) | [Counting correction](sql/07_zero_buyers.sql) and [standalone check](verify_denominator.py) |

## Bonus analysis

The dashboard’s **Daytime & forecast** tab and page six of the report bring both studies together. These are full-study estimates. Use **Ask the Data** for filtered comparisons or any of the 12 official questions.

**[Daytime ordering and substitution](reports/10-daytime.md)** · [SQL panel](sql/10_daytime.sql) · [Statistical checks](analysis/daytime.py)

Night buyers and everyone else placed nearly identical numbers of daytime orders per person. The randomized fee waiver added 0.129 orders per assigned customer across both bands, yet reduced combined contribution before common store costs by ₹7.75 per assigned user (95% interval for the loss ₹1.57–₹13.93). These are eight-week effects. The experiment cannot isolate the effect of launching night service.

**[Four-week night demand forecast](reports/11-forecast.md)** · [Weekly volume SQL](sql/11_demand.sql) · [Backtesting and uncertainty](analysis/forecast.py)

Using only data through 22 November 2026, the forecast for 23 November–20 December is 14,152 night deliveries across all cities (model-based 95% prediction interval 12,585–15,719). This assumes the same fee policy and store coverage. Only one full four-week backtest was possible. The report separates the all-paid scenario from this forecast.

### Ask the Data

Open the **Ask the Data** tab in the [dashboard](#review-the-dashboard). Try this sequence with the default night filters.

| Ask | What to check |
|---|---|
| Which city loses the most per order? | Hyderabad has the lowest margin at −₹54.67 per order. |
| What about week 8 for control? | The same city comparison now covers 16–22 November and control purchases. |
| And Hyderabad? | The calculation uses 287 deliveries and gives −₹49.11 per order. |
| Did free delivery work? | The experiment uses the full assigned population. The response labels its scope and includes uncertainty. |
| Q12 | See both denominators and open the exact SQL. |

A new metric starts from the four dashboard filters. Explicit filters in a prompt override them for that answer. A follow-up can refine the preceding calculation. Compare one dimension at a time. Changing a dashboard filter or choosing **Clear chat** clears the session history. Up to eight exchanges are shown, newest first.

The [local question parser](dashboard/ask.py) uses supported English phrases and [the same calculations as Overview](dashboard/metrics.py). It can also retrieve [Q1–Q12](questions.md), unit economics, refund sensitivity, randomization checks, habit evidence, daytime spillover and the forecast from the checked-in reports. Those study answers ignore dashboard filters. Unsupported requests get guidance. The chat runs without a model, API key or raw archive. It does not execute submitted SQL or save transcripts to disk. Source links require repository access. [Answer and UI checks](tests/test_ask.py)

## Repository structure

| Path | Contents |
|---|---|
| [dashboard/](dashboard/) | Streamlit app, chat, metrics, styling and the aggregate used by the live viewer |
| [analysis/](analysis/) | Experiment and daytime estimates, forecast, validation, dashboard export and PDF generators |
| [sql/](sql/) | [Source checks](sql/00_checks.sql), cleaning, analysis and the twelve question queries |
| [docs/inspection/](docs/inspection/) | Original source review and diagnostic output |
| [reports/](reports/) | Generated findings, forecast graphic, AI judgment log and review notes |
| [output/pdf/](output/pdf/) | Downloadable report and CFO memo |
| [tests/](tests/) | Python unit tests and Streamlit interaction tests |

Run the inspection, build and verification scripts from the repository root. The [official questions](questions.md) stay alongside those scripts. The dashboard reads the checked-in results directly, so keep the report files and SQL queries with the app.

## Reproduce the results

Use Python 3.14. Run these setup commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

### Open the dashboard locally

The [aggregate extract](dashboard/aggregate.json) and study reports are included. Viewing them requires no ZIP or customer records. For a viewer-only environment install `dashboard/requirements.txt` in place of the root requirements. Use the explicit loopback address below to keep the local server private.

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8517
```

Open [Night Owl](http://127.0.0.1:8517). Reset shows night deliveries across all weeks. Choose All hours for the launch total. Select a city and week to see daily results. The city chart keeps all peers in view. The detail table has its own city selector. Clear a filter to test the empty state. Expand the definitions to inspect the six metrics.

Each of the 2,925 cells has at least 28 buyers. Repeat uses distinct buyers within each selected period. Summing daily buyer counts would count some users repeatedly. M2 retains scheduled costs even on empty nights. If a future archive has empty store-nights, the dashboard export stops for an explicit decision about attributing those costs to assignment groups.

<a id="rebuild-phase-2"></a>

### Rebuild the complete analysis

Keep the official v1.1 ZIP unchanged outside Git. Set `ZIPPTO_ARCHIVE` to its absolute path. The default on Windows is `%LOCALAPPDATA%\ZipptoNightOwl\private\zippto_night_owl_v1.1.zip`. Never commit raw or customer-level data or credentials.

```powershell
.\.venv\Scripts\python.exe build.py
```

This checks the source hash, runs the analysis, rebuilds the dashboard extract, verifies the results, and generates both core PDFs and the two bonus reports. The authored decision log and rehearsal notes are maintained separately. No publishing occurs during the build.

### Check the work

The full test suite uses the root requirements and runs without the ZIP. With only the dashboard requirements installed, run the [viewer tests](reports/13-hosting.md#local-reproduction) instead.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

For the source checks, use the same v1.1 archive as the build. The inspection prints diagnostics to the console.

```powershell
.\.venv\Scripts\python.exe inspect_phase1.py
.\.venv\Scripts\python.exe verify_denominator.py
.\.venv\Scripts\python.exe verify_answers.py
```

The optional [release audit](review_release.py) checks committed links, PDFs, reachable Git history and the dashboard extract. It also needs `pypdf==7.2.0`. See the [release audit setup](reports/14-privacy.md#repeat-from-a-clean-clone).

- [Evaluator review](reports/12-evaluator-review.md) documents key challenges. The [CSV reconstruction](verify_answers.py) recalculates all 12 displayed answer cells without using the cleaned SQL tables.
- [Independent SQL](sql/08_independent.sql) starts with raw tables. [Comparison code](analysis/validation.py) checks each query result, all city and band margins, all dashboard cells and every customer-week. [Validation results](reports/08-validation.md) include leave-one-customer-out uncertainty checks and alternative refund policies.
- [Phase 1](docs/inspection/source-review.md) documents the original choices and [diagnostics](docs/inspection/diagnostics-v1.1.txt). If v1 is next to v1.1, the inspection verifies that the seven original data files match byte for byte.
- The primary case reverses 22% of refunded GMV. The break-even volume increase divides scheduled store cost by contribution before store cost and subtracts one. That scenario holds mix, fees, capacity and fixed spend constant.

## Release status

The dashboard, repository, report, memo, answer table and all 12 SQL files are public. See the [release checks](reports/09-release-review.md), [independent validation](reports/08-validation.md), [Streamlit settings](reports/13-hosting.md) and [aggregate disclosure review](reports/14-privacy.md).

The [AI judgment log](reports/07-ai-judgment.md) explains how an early count missed 1,666 customers and why the corrected count left the experiment result unchanged. The [20-minute walkthrough](reports/07-walkthrough.md) covers the three dashboard tabs, refund funding, causality and forecast uncertainty.
