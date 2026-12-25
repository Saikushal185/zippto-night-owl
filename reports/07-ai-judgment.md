# M7 · How I used AI and checked the results

I used AI to help write the SQL, analyse the fee waiver and build the Streamlit dashboard. When the first ZIP turned out to be missing the business questions, I supplied the [official brief](../questions.md) and asked the assistant to check the definitions against the data. I also asked it to verify all 12 answers from the original files.

The mistake that mattered most was easy to miss. A query kept all 42,000 customers in the experiment, but the summary left 1,666 of them out.

## Where the AI got it wrong

The first AI-generated check reported **31,366 people with no delivered night order**. Here’s the simplest way to check that figure.

| Since launch | Customers |
|---|---:|
| Assigned to either experiment group | 42,000 |
| Placed at least one delivered night order | 8,968 |
| Placed no delivered night orders (42,000 − 8,968) | **33,032** |
| Missing from the first count (33,032 − 31,366) | **1,666** |

Those 1,666 customers had no delivered orders in the entire dataset. The left join kept their customer IDs on the roster, but there was no order date to test. In DuckDB, the original `COUNTIF` returned `NULL` for them. The next step looked for a count of zero, so it skipped them.

The coding assistant found and [fixed the error](https://github.com/Saikushal185/zippto-night-owl/commit/7c1e7e99030b5f2334e0183ceaab964b428b4c9c). The fix was to count matching order IDs. A customer without a match now gets a zero.

I wanted a check that could catch the same mistake even if the SQL looked fine. At my request, the assistant ran the [corrected count and an anti-join](../sql/07_zero_buyers.sql), which finds everyone on the roster missing from the night orders. It also [recalculated the answer from the CSVs](../verify_answers.py) without using the SQL tables. All three methods gave **33,032**. The count of customers with no deliveries at any hour since launch also rose from 2,754 to 4,420.

## Why the distinction matters

For [Q8](03-answers.md#q8), I want to know who came back. Of the 8,968 night buyers, 7,687 ordered at night at least twice. That gives **85.72% repeat**.

For [Q12](03-answers.md#q12), I want to know what happened when Zippto offered free delivery. If a customer was assigned free delivery and never ordered, their zero still counts. The offer itself could change who becomes a buyer. Comparing buyers alone would miss that part of the effect.

The [Q12 query](../sql/q12.sql) already included everyone assigned. Free delivery meant 15,754 orders across 21,098 users, versus 13,589 across 20,902 in control. **The 14.85% lift stayed the same.** The mistake was in the earlier count of nonbuyers.

## Other decisions I had to make

| Question | Evidence behind my decision |
|---|---|
| Which clock sets the night window? | All 1,547 [cross-source pairs](../docs/inspection/diagnostics-v1.1.txt) showed a 5½-hour difference. I used the time the order was placed, converted UTC to IST first and counted midnight as night and 04:00 as day. |
| Why remove duplicates first? | [17 duplicate rows were also tests](01-audit.md). Removing tests first would give 3,685 duplicates instead of 3,702. Both sequences leave 316,981 deliveries. |
| How should refunds affect margin? | [4,303 refunds crossed hour bands](01-audit.md), so I assigned them to the original deliveries. I treated a refund as reversing 22% of refunded GMV. Under [three refund assumptions](02-economics.md), the night loss ranged from ₹21.52 to ₹34.44 per order. Every city lost money in all three cases. |
| Should launch day count? | The brief includes 28 September from midnight. I kept that day in the main result and used the [later start](04-experiment.md) as a sensitivity check because assignment times were missing. |
| Can I add up weekly buyer counts? | A customer who buys once in each of two weeks is a repeat buyer across both weeks, even though neither week shows a repeat. The [dashboard SQL](../sql/05_dashboard.sql) counts purchases per customer over the selected period. |

## What I’d tell the CFO

I’d stop the blanket waiver. The offer increased night orders, but even after including daytime purchases, [contribution fell by ₹7.75 per assigned user](10-daytime.md) before common store costs. The [weekly difference in orders per assigned user](04-experiment.md) shrank by 66.1% between the first and last four weeks. The offer was still running when the data ended, so I can’t tell whether the habit would last once customers had to pay again.

I’d test paid delivery in Bengaluru first. It had the [smallest loss at ₹4.69 per night order](02-economics.md). Before closing every night shift, I’d ask operations how much of the store bill would actually go away. If all night orders disappeared and daytime demand stayed flat, Zippto would need to save more than [65.31% of scheduled store costs](12-evaluator-review.md) for a full shutdown to improve contribution.

## Reproduce the checks

With the [project environment and source archive](../README.md#reproduce-the-results) configured, run these commands from the repository root.

```powershell
python verify_denominator.py
python verify_answers.py
```

The first command compares the original and corrected counts. The second rebuilds all 12 answers from the CSVs. The [regression test](../tests/test_analysis.py) also checks that a customer who never orders contributes all eight weeks to the experiment.
