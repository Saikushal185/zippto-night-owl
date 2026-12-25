# M1 · From raw records to deliveries

**316,981 unique deliveries** across 16 weeks. The [cleaning SQL](../sql/01_clean.sql) retains the source tables in memory. Before and after counts track records, while affected counts can overlap.

| Detection rule | Affected | Action | Before | After |
| --- | --- | --- | --- | --- |
| UTC timestamp ends in Z | 102,224 | Add 05:30 before deriving local dates and bands | 340,249 | 340,249 |
| City differs from store city | 102,359 | Map by store ID and keep the raw label | 340,249 | 340,249 |
| Extra row for the same order_id | 3,702 | Verify agreement after normalization and retain one | 340,249 | 336,547 |
| is_test is true on retained ID | 900 | Exclude from production | 336,547 | 335,647 |
| Status CANCELLED | 8,661 | Retain only in the event audit | 335,647 | 326,986 |
| Status REFUNDED with negative GMV | 10,005 | Attach to original delivery by stripping -R | 326,986 | 316,981 |
| Refund crosses time band | 4,303 | Use original placement time | 316,981 | 316,981 |
| Refund exceeds GMV less discount | 275 | Keep uncapped and test funding assumptions | 316,981 | 316,981 |

Of 917 raw test rows, 17 were already removed as duplicate copies. Filtering tests first would leave 3,685 duplicates. The final delivery count is identical. City and timestamp edits can apply to the same row.

App timestamps use IST. Cross-source pairs support this interpretation in the [source review](../docs/inspection/source-review.md). UTC stamps use Z. Unparseable clocks, conflicting IDs and unmatched refunds halt the build. The latest refund tail stays linked even if its posting date falls outside the order window.

3,845 refunds crossed a date boundary. No refunds were unmatched. Net GMV reconciled to the signed sum of non-cancelled production events. Every delivered ID had a promised and actual time, and an assignment. See [validation checks](../build.py).
