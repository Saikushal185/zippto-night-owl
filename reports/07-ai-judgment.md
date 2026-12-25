# M7 · AI judgment log

AI assisted with inspection, SQL, statistical analysis, the dashboard and review materials. The participant supplied the official v1.1 brief after inspection found that the original ZIP lacked the questions. The checks below were run by the coding assistant. The participant has not yet independently verified the correction.

## One real error and how to reproduce it

The initial AI-generated Phase 1 check said **31,366** customers had no delivered night order since launch. The [Q8 buyer count](03-answers.md#q8) exposed a contradiction. Adding 8,968 night buyers gives 40,334, short of the [42,000 assignments](04-experiment.md) by 1,666.

The roster used a left join, but a customer with no delivered row in any week received a null timestamp. In the pinned DuckDB build, `countif` on the resulting all-null condition returned null. A later equality test for zero skipped that customer. The same issue affected the count of customers with no deliveries in either band.

| Coverage check | Initial AI result | After correction |
|---|---:|---:|
| No delivered order since launch | 2,754 | 4,420 |
| No delivered night order since launch | 31,366 | 33,032 |
| Night buyers plus night nonbuyers | 40,334 | 42,000 |

[Correction commit](https://github.com/Saikushal185/zippto-night-owl/commit/7c1e7e99030b5f2334e0183ceaab964b428b4c9c) replaced the conditional count with a filtered count of non-null order IDs. A separate anti-join counted roster members absent from the night deliveries and returned 33,032. [Q12](../sql/q12.sql) already counted matched IDs for each assigned user, so the frequency result did not change.

From the configured environment, run `python verify_denominator.py` to display only these aggregate counts. The [check query](../sql/07_zero_buyers.sql) reproduces both methods side by side. The build fails if corrected nonbuyers and buyers do not cover the roster. A [synthetic test](../tests/test_analysis.py) also checks that a customer with no purchases contributes eight user-weeks.

## Other calls that required judgment

| AI suggestion | Evidence checked | Decision and remaining uncertainty |
|---|---|---|
| Treat app time as IST and convert UTC first. | [Source diagnostics](../docs/inspection/diagnostics-v1.1.txt) show the same 05:30 difference in all 1,547 cross-source pairs. Boundary tests cover 00:00 and 04:00. | Use IST placement time. The app field has no timezone suffix. |
| Filter test rows before removing duplicates. | [Audit](01-audit.md) shows 17 overlaps and the same final population under either sequence. | Remove 3,702 duplicate rows first for Q10. Explain why a tests-first count is lower. |
| Link negative rows to original deliveries. | [Cleaning SQL](../sql/01_clean.sql) matches the ID suffix and checks customer, store, rider and timing. All 10,005 refund IDs matched. | Preserve the original time band. A total of 4,303 refunds crossed the band boundary. |
| Reverse 22% of refund GMV. | [M2 scenarios](02-economics.md) also test no reversal and a full expense. | Keep the assumption explicit. All cities lose money in all three cases. Finance still needs to confirm who bears the refund. |
| Exclude launch day because assignment time is missing. | The supplied [questions](../questions.md) explicitly include midnight on 28 September. [Timing sensitivity](04-experiment.md) checks the later window. | Include launch day in the main answer. The exact time of assignment remains unknown. |
| Test Growth’s claim that repeat purchases imply habit. | [Weekly comparison](04-experiment.md) finds a smaller late effect and no post-withdrawal window. | The 85.72% repeat rate is descriptive. A persistent habit remains unproven. |
| Compute filtered repeat at the selected grain. | [Aggregate SQL](../sql/05_dashboard.sql) counts orders per buyer before rolling up. [Independent SQL checks](../analysis/export_dashboard.py) recompute distinct buyers and repeats. | Do not sum weekly distinct counts. Keep raw events outside the app. |

## How to explain the correction in the walkthrough

Start with the roster. Each assigned user either placed a night order or did not. Subtracting 8,968 buyers from 42,000 assignments gives **33,032 nonbuyers**. The earlier count of 31,366 fails that check by 1,666. These were people without a delivered order in any week. The join kept them, but the conditional count left their result null. Counting matched order IDs gives zero for each of them.

The distinction matters. Q8 asks about repeat purchases **among buyers**. Q12 asks how many night orders **each assigned user** placed on average. Excluding people who never ordered would make the experiment look more active and condition the comparison on a post-assignment outcome.

## What the final review changed

The assistant challenged its earlier assumption that passing Streamlit tests established that the app would start in a fresh environment. The console launcher failed to import the dashboard package. A clean launch with the viewer dependencies reproduced the error. The [entrypoint fix and regression test](13-hosting.md) now cover that case.

The [separate CSV check](../verify_answers.py) computed all 12 displayed answers from the source records. It also showed why the original loss figure alone cannot justify closing shifts. Under unchanged daytime demand, a network closure would have to avoid more than 65.31% of scheduled store costs. The [revised memo](../output/pdf/CFO-memo.pdf) includes this condition.

## Verification record

The coding assistant identified and corrected the error, reran the faulty and corrected methods, and confirmed the result independently by anti-join. The [Phase 4 review](08-validation.md) also checked all 336,000 customer-week records against a separate reconstruction. The independent CSV reconstruction also gives 33,032 nonbuyers. No personal verification by the participant has been recorded. The [walkthrough](07-walkthrough.md#denominator-rehearsal) includes a short numerical check for rehearsal.
