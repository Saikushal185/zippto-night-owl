# M7 · AI judgment log

AI assisted with inspection, SQL, statistical analysis, the dashboard and review materials. The participant supplied the official v1.1 brief after inspection found that the original ZIP lacked the questions. The checks below were run by the coding assistant. Personal verification by the participant remains unrecorded.

## One real error and how to reproduce it

The initial AI-generated Phase 1 check said **31,366** customers had no delivered night order since launch. The [Q8 buyer count](03-answers.md#q8) exposed a contradiction. Adding 8,968 night buyers gives 40,334, short of the [42,000 assignments](04-experiment.md) by 1,666.

The roster used a left join, but a customer with no delivered row in any week received a null timestamp. In the pinned DuckDB build, `countif` on the resulting all-null condition returned null. A later equality test for zero skipped that customer. The same issue affected the count of customers with no deliveries in either band.

| Coverage check | Initial AI result | After correction |
|---|---:|---:|
| No delivered order since launch | 2,754 | 4,420 |
| No delivered night order since launch | 31,366 | 33,032 |
| Night buyers plus night nonbuyers | 40,334 | 42,000 |

[Correction commit](https://github.com/Saikushal185/zippto-night-owl/commit/7c1e7e99030b5f2334e0183ceaab964b428b4c9c) replaced the conditional count with a filtered count of non-null order IDs. A separate anti-join counted roster members absent from the night deliveries and returned 33,032. [Q12](../sql/q12.sql) already counted matched IDs for each assigned user, so the frequency result did not change.

From the configured environment, run `python verify_denominator.py` to display only these aggregate counts. The [check query](../sql/07_zero_buyers.sql) reproduces both methods side by side. The build fails if corrected nonbuyers and buyers do not cover the roster. A [synthetic test](../test_analysis.py) also checks that a customer with no purchases contributes eight user-weeks.

## Other calls that required judgment

| AI suggestion | Evidence checked | Decision and remaining uncertainty |
|---|---|---|
| Treat app time as IST and convert UTC first. | [Source diagnostics](../diagnostics-v1.1.txt) show the same 05:30 difference in all 1,547 cross-source pairs. Boundary tests cover 00:00 and 04:00. | Use IST placement time. The app field has no timezone suffix. |
| Filter test rows before removing duplicates. | [Audit](01-audit.md) shows 17 overlaps and the same final population under either sequence. | Remove 3,702 duplicate rows first for Q10. Explain why a tests-first count is lower. |
| Link negative rows to original deliveries. | [Cleaning SQL](../sql/01_clean.sql) matches the ID suffix and checks customer, store, rider and timing. All 10,005 refund IDs matched. | Preserve the original time band. A total of 4,303 refunds crossed the band boundary. |
| Reverse 22% of refund GMV. | [M2 scenarios](02-economics.md) also test no reversal and a full expense. | Keep the assumption explicit. All cities lose money in all three cases. Finance still needs to confirm who bears the refund. |
| Exclude launch day because assignment time is missing. | The supplied [questions](../questions.md) explicitly include midnight on 28 September. [Timing sensitivity](04-experiment.md) checks the later window. | Include launch day in the main answer. Intraday order remains unknown. |
| Test Growth’s claim that repeat purchases imply habit. | [Weekly comparison](04-experiment.md) finds a smaller late effect and no post-withdrawal window. | The 85.72% repeat rate is descriptive. A persistent habit remains unproven. |
| Compute filtered repeat at the selected grain. | [Aggregate SQL](../sql/05_dashboard.sql) counts orders per buyer before rolling up. [Independent SQL checks](../export_dashboard.py) recompute distinct buyers and repeats. | Do not sum weekly distinct counts. Keep raw events outside the app. |

## Participant review

The assistant found and corrected the denominator error during reconciliation. No claim is made that the participant personally found it. For the walkthrough, distinguish reviewing a correction from discovering it. Record only checks actually performed and any decisions that changed as a result.
