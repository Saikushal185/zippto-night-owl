# Night Owl · 20-minute walkthrough

Use the files and dashboard as cues. Give the decision first, then show the evidence and the limits. Rehearse once with the links open and once without notes.

## Run of show

| Time | Show | Point to explain |
|---|---|---|
| 00:00–01:30 | [CFO memo](../output/pdf/CFO-memo.pdf) | Pause expansion. Keep a paid Bengaluru pilot. End the blanket waiver. Cutting shifts saves money only when avoidable costs exceed lost contribution. |
| 01:30–04:00 | [M1 audit](01-audit.md) and [cleaning SQL](../sql/01_clean.sql) | Reconcile 340,249 rows to 316,981 deliveries. Explain the 17 overlapping test duplicates. Show why a later refund cannot set the order’s time band. |
| 04:00–07:30 | [M2 bridge](02-economics.md) | Walk through one order, then the network totals. Explain the signed refund assumption, 896 scheduled store-nights and the empty-night fixture. Show why all four cities lose money even before refund reversals. |
| 07:30–09:00 | [M3 answers](03-answers.md) | Open Q8 and Q12. Contrast buyers with all assigned customers. Use the query links to show the denominators. |
| 09:00–13:30 | [M4 experiment](04-experiment.md) | Show assignment balance, then frequency, conversion and margin. Give the interval for the margin effect. Compare the first and last four weeks. Explain one threat to inference. |
| 13:30–15:15 | [Dashboard](../README.md#review-the-dashboard) | Follow the demonstration below. Explain why changing the group filter cannot establish a treatment effect by itself. |
| 15:15–16:00 | Ask the Data | Move from a filtered purchase comparison to Q12. Point out where the scope changes. |
| 16:00–17:00 | Daytime & forecast or [report page 6](../output/pdf/Zippto-Night-Owl.pdf#page=6) | Compare the combined contribution interval with the night-only estimate. Give the forecast and one reason it may fail. |
| 17:00–18:30 | [AI judgment log](07-ai-judgment.md) | Reproduce the missing nonbuyers and describe the fix. State exactly who performed each check. |
| 18:30–20:00 | Questions and close | Name what would change the decision. A paid pilot must cover avoidable costs. A targeted waiver needs positive incremental contribution across both bands and follow-up after withdrawal. |

## Dashboard demonstration

1. Start with Reset. Check 29,343 night deliveries, a loss of ₹24.36 per delivery and 85.72% repeat. Switch to All hours, then Day, to show why the overall average masks night losses.
2. Return to Night. Choose Hyderabad, 16–22 November and Control. Check 287 deliveries. Open **City and date breakdown**, then **Metric definitions**. The repeat calculation is 36 divided by 251 buyers, or 14.34%. The city chart retains all four peers.
3. Open **Report, CFO memo and SQL** and select Q12. Show the full roster behind the two group means. Clear the city filter and use Reset to recover the full night view. If the app is unavailable, use report pages 2–4.
4. Open **Ask the Data** for the 45-second demonstration below. Switch to **Daytime & forecast**. The heading identifies the full-study scope. The weekly table shows uncertainty widening even though the point forecast stays flat.

## Three rehearsal questions

Answer aloud before opening each check. Aim for 30–45 seconds per answer.

### 1. Cleaning

An order arrives at 22:15 UTC on Sunday. Its refund is recorded six hours later. Which local date, week and band should bear the refund? What goes wrong if you join before deduplicating?

<details><summary>Check the reasoning</summary>

22:15 UTC becomes Monday 03:45 IST. The order belongs to Monday’s new week and the night band. The refund arrives at 09:45 IST, but it adjusts the original night order. Remove duplicate records before matching the suffix. A raw join produced 10,236 pairs from only 10,005 refund IDs. [Evidence](../docs/inspection/source-review.md)

</details>

### 2. Margin bridge

How can each order contribute ₹45.87 and still lose ₹24.36? Would closing every night shift necessarily improve profit?

<details><summary>Check the reasoning</summary>

Start with 22% of original GMV less refunds and discounts inside the parentheses. Add collected fees and subtract rider and packaging costs. That leaves ₹45.87 per night order before ₹70.23 in allocated store charges. The difference is −₹24.36. For the whole network, ₹1,345,906.95 before store costs divided by the ₹2,060,800 store bill gives a 65.31% threshold. If 50% of the bill disappeared and all night orders vanished, closing would give up ₹315,506.95 more than it saved. Store costs continue on empty scheduled nights. A cut helps only to the extent that cash costs can actually be avoided, after considering displaced orders. [Evidence](02-economics.md)

</details>

### 3. Experiment

How can the waiver increase orders by 14.85% without demonstrating a lasting habit or an improvement in economics? What could make the estimate wrong?

<details><summary>Check the reasoning</summary>

The relative lift is for orders per assigned user. Conversion rose 0.353 percentage points but its interval includes zero. Before common store charges, the waiver reduced night contribution by ₹12.73 per assigned user, with a 95% interval from −₹14.35 to −₹11.12. The additional orders per 1,000 assigned users per week fell from 18.03 to 6.11 between halves. The difference was −11.92 with a 95% interval from −15.93 to −7.92. That contrast uses each customer’s complete history. The offer remained active, so persistence is unknown. Selecting only redeemers would break randomization. Shared rider congestion can affect controls and violate the no-spillover assumption. Test the launch-day sensitivity and keep repeated orders within users. [Evidence](04-experiment.md)

</details>

## Denominator rehearsal

The first AI query reported 31,366 people without a night purchase. Given 42,000 assignments and 8,968 buyers, how could you challenge this result without running code? Which answer would change if you accidentally excluded the nonbuyers?

<details><summary>Check the reasoning</summary>

The only two groups must sum to the full roster. **42,000 − 8,968 = 33,032.** The earlier total fell short by 1,666 because a conditional count returned null for customers without deliveries. The correction counts matched order IDs and checks the missing users with an anti-join. Dropping nonbuyers would distort Q12, which includes everyone assigned. Q8 deliberately uses buyers only. The original Q12 result was already correct. [Evidence](07-ai-judgment.md)

</details>

## Bonus evidence if asked

- **Do night buyers order more in the day?** Their eight-week means were 3.439 versus 3.437 daytime orders for everyone else. Removing 4,420 inactive users changes the comparison. Randomization gives a cleaner fee-policy result. The combined effect across both bands was +0.129 orders but −₹7.75 contribution per assigned user before common store costs. [Daytime comparison](10-daytime.md)
- **Why a flat forecast?** Carrying the latest weekly total forward had the lowest mean absolute error among five candidates. The forecast starts after the final order date. The point estimate is 14,152 deliveries in four weeks, with only one full four-week path to backtest. Revisit the estimate if fees, coverage or capacity change. [Forecast and scenarios](11-forecast.md)

### Demonstrate Ask the Data in 45 seconds

Reset the filters and open **Ask the Data**. Ask “Which city loses the most per order?” Follow with “What about week 8 for control?” and “And Hyderabad?” Point to the 287 deliveries and −₹49.11 per order. Then ask “Q12” and open the SQL. The filter label switches to full study because the randomized comparison includes everyone assigned, including nonbuyers. Try “Orders in Delhi” to show how the chat handles an unsupported city. The chat matches supported phrases locally and reads aggregate results. Clear the chat after the demo.

## If the judge challenges the recommendation

| Challenge | Explain without notes | Evidence |
|---|---|---|
| Why retain Bengaluru if its margin is negative? | It lost ₹4.69 per night delivery, the smallest loss under the scheduled store allocation. Paid-only profitability is a hypothesis. Set a stop rule on combined incremental contribution after avoidable costs. | [City scenarios](02-economics.md) |
| Why include refunds when the formula omits them? | Refunded GMV is a negative record. The primary case reverses the goods margin on that amount once. No reversal gives −₹21.52 at night. Charging the entire refund gives −₹34.44. All three cases lose money. | [Q6 and SQL](03-answers.md#q6) |
| Could extra day orders rescue the offer? | The two-band estimate is −₹7.75 per assigned user before store charges. The 95% interval runs from −₹13.93 to −₹1.57. This exploratory outcome uses each customer's combined total. | [Daytime effects](10-daytime.md) |
| Why forecast a fee mix you recommend changing? | The forecast is a baseline if policy continues. The paid scenario gives about 13,764 deliveries. It assumes former free users respond like controls and has no validated interval. | [Forecast assumptions](11-forecast.md) |

## Before presenting

- Start the app using the [README](../README.md) and leave it at Reset. Open the memo, M1–M4, and the judgment log in order.
- Run `python verify_denominator.py`. Explain the difference between counting rows after a left join and counting non-null matched IDs.
- Keep the ZIP, terminals containing customer records, and credentials off screen. Use the aggregate reports for the demonstration.
