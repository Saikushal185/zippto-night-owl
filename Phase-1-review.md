# Zippto Night Owl | Phase 1 source review

**Official source verified.** The v1.1 archive adds README.md and [questions.md](questions.md). All seven original files match v1 byte for byte. Repeating the inspection produced the same diagnostic findings. There is no separate field dictionary or detailed experiment protocol.

**Review before Phase 2.** The official brief fixes the launch window and the intended 50/50 allocation. Count duplicate rows across the raw file before removing tests, and include 28 September in the primary experiment window. The treatment of refund expense in margin remains a proposal. No profitability or causal conclusion has been drawn.

## The 12 business questions

The archive and pasted brief agree in substance. The text below follows the archive verbatim. In Phase 2, each answer must appear with its producing query.

1. How many **delivered orders** are there after cleaning (all 16 weeks)?
2. What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.
3. What **share of orders** since launch are night orders (%)?
4. What is the **average order value** (GMV) of night orders and of day orders since launch?
5. What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?
6. What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?
7. Which **city** has the most negative contribution margin per night order?
8. What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?
9. What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?
10. How many **duplicate order rows** did you remove?
11. How many **raw rows** have timestamps stamped in UTC?
12. Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

## How to apply the definitions

All times below are IST. The full 16 weeks run from 3 August through 22 November 2026. Since launch runs from 28 September 2026 at 00:00 through 22 November, using the original placement timestamp. The 23 November refund tail still belongs to the corresponding original deliveries.

| Question | Rule for review |
|---|---|
| 1 | Count distinct cleaned delivered originals across all 16 weeks. Retain delivered originals with refunds. |
| 2 | Rank cities by descending original GMV less positive refund amounts. Keep discounts and delivery fees out of this measure. |
| 3 | Divide night deliveries by all deliveries since launch. Day includes every hour outside [00:00, 04:00). |
| 4 | Within each band, divide original GMV by delivered orders. Reserve refund-adjusted GMV for Q2. |
| 5 | Count deliveries with delivered_minutes ≤ promised_minutes and divide by deliveries in the same band. |
| 6–7 | Divide total contribution by delivered orders within each band and city. Include the full enabled-store calendar. For Q7 rank city night margin per order ascending and check the sign. Q7 omits the dates, but all observed night deliveries are since launch. |
| 8 | Divide unique customers with at least two night deliveries by customers with at least one. This is repeat among night buyers, distinct from conversion among all assigned users. |
| 9 | Divide the magnitude of linked refunds by original GMV in the same band. Attribute each refund to its original placement time. |
| 10 | Count excess rows per raw order_id before filtering tests. Report the 17-row overlap and alternative count together. A refund ID keeps its suffix for deduplication. |
| 11 | Count UTC-stamped raw rows before conversion or any exclusions, including tests, duplicates, cancellations and refunds. The raw count is 102,224. |
| 12 | For each group divide night deliveries since launch by all assigned users in the group. Relative lift is 100 × (free_delivery mean / control mean − 1). Also report the absolute change for M4. |

## Source inventory

The official v1.1 ZIP contains nine members and is 9,098,609 bytes. CRC checks passed. SHA-256 is `51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e`.

| Member | Rows | What one row represents | Key findings |
|---|---:|---|---|
| orders.csv | 340,249 | An order or refund record, including repeated exports and tests | 336,547 distinct order_id values. Refunds have separate IDs. |
| customers.csv | 42,000 | A customer with city and signup date | customer_id is unique. Signup dates run from 30 Jun 2025 to 3 Aug 2026. |
| experiment_assignment.csv | 42,000 | One group assignment per customer | customer_id is unique. All customer IDs match in both directions. assigned_at contains a date only. |
| stores.csv | 28 | Store, city and night flag | store_id is unique. Each city has four enabled and three disabled stores. |
| riders.csv | 240 | Rider and city | rider_id is unique. All order references match. |
| cost_rider_by_hour.csv | 24 | Rider cost per order for one hour | hour is unique, 0–23, with no gaps. |
| cost_sheet.json | 1 object | Margin and cost parameters plus allocation note | Four fields. No separate cancellation or refund policy. |

The [v1.1 diagnostics](diagnostics-v1.1.txt) list every column. No candidate key is null. In orders, 280,899 promo codes are blank and 18,921 delivery times are missing. All missing delivery times belong to refunds or cancellations. All delivered rows have positive recorded delivery times.

## Evidence and proposed cleaning rules

### Clocks and dates

| Source | Raw rows | Observed example | Proposed IST |
|---|---:|---|---|
| app | 238,025 | `2026-08-03 06:00:31` | 3 Aug 06:00:31 |
| legacy_pos | 102,224 | `2026-08-03T00:30:34Z` | 3 Aug 06:00:34 |

These examples are separate records. The app clock has no offset. On all 1,547 IDs present in both sources, the app clock is exactly 5 hours 30 minutes ahead of the UTC clock. Both formats parsed without failures.

**Proposed.** Preserve the original strings. Interpret app times as IST and convert UTC to Asia/Kolkata before matching or grouping. Quarantine unknown formats. Use creation time for dates, Monday weeks and the interval from 00:00 inclusive to 04:00 exclusive. Boundary tests belong in Phase 2.

Non-test deliveries span 3 Aug through 22 Nov 2026. The first night delivery is at 00:00:28 on 28 Sep and the last at 03:58:17 on 22 Nov. Refunds extend to 05:03:47 on 23 Nov. That extra date is refund activity only.

### Repeated IDs, test orders and cities

- **3,702 IDs appear twice.** Of these, 1,133 pairs match in every raw field and 2,569 differ in city spelling or source and timestamp representation. Of 1,794 pairs with city differences and 1,547 with source differences, 772 have both. No pair differs on normalized time, customer, store, rider, status, money, promo, promised or delivered minutes, or test flag.
- **917 rows are tests, representing 900 IDs.** The only 917 rows missing a customer or assignment are these same tests. Seventeen repeated IDs are also tests. For Q10, propose removing the 3,702 excess raw rows first, then 900 distinct test records. The reconciliation is 340,249 − 3,702 − 900 = 335,647 distinct non-test records. The earlier tests-first sequence gives 340,249 − 917 − 3,685 = 335,647. The brief does not specify precedence. Show both counts and never subtract the 17 overlapping rows twice. The 335,647 distinct non-test records comprise 316,981 delivered IDs, 8,661 cancelled IDs and 10,005 refund IDs. This is a source check, not a built order table.
- **13 order city labels map to four cities.** 102,359 raw labels differ from the store spelling. BLR and Bangalore map to Bengaluru, Gurgaon to Gurugram, Hyd to Hyderabad and Bombay to Mumbai. Other variants differ by case or spaces. Matched rider and customer cities agree with store city throughout.

**Proposed.** Keep the raw file and source row positions. Use store_id to get the canonical city, keeping the raw label. Collapse records only when the normalized fields agree for a given order_id. Keep both source references and flag any future conflicts. Retain cancellations in the audit only. Count delivered originals once for fulfilled volume, including those later partially refunded. Keep test, duplicate and alias flags separately so overlap is visible.

### Refunds and join risks

All 10,128 raw refund rows have negative GMV, zero discount and zero fee. Removing the terminal `-R` from each of the 10,005 distinct refund IDs finds exactly one non-test delivered original after duplicates are collapsed. Customer, store and rider agree in all cases. Every refund timestamp is six hours later. There are no unmatched IDs or multiple distinct refunds per original in this release.

**Proposed.** Match on the ID suffix after resolving duplicates. Validate identities and retain refund time for reconciliation. Apply the signed amount once to the original order’s date, band and group. Otherwise 3,845 refunds move to another date and 4,303 cross the night boundary. Keep any future unmatched refunds in an explicit exception total.

A raw refund join produces 10,236 pairs for 10,005 refund IDs, an excess of 231. Direct left joins by customer, rider, store and local hour preserve all 340,249 raw rows. Never join by city alone. Build the store-night allocation separately and use each fixed cost once. Preserve every assigned user in experiment summaries.

## Proposed margin treatment

The JSON explicitly defines net revenue as 22% of GMV less discounts inside the parentheses, plus delivery fees. Rider costs are ₹58 at hours 0–3, ₹42 at hours 4–5 and 22–23, and ₹34 at hours 6–21. Packaging costs ₹7 per order. No order lacks an hourly rate under the proposed clock.

**Provisional formula for a delivered order**

```text
Net revenue = 0.22 × (original GMV − original discount + signed refund GMV)
              + original delivery fee
Contribution = net revenue − hourly rider cost − 7 − allocated night cost
```

1. **Refund policy needs confirmation.** This formula assumes refunds reverse the goods margin on the recorded amount. No separate fee reversal appears. In 275 cases the refund exceeds GMV less discount. Keep those amounts visible and uncapped. Compare against a full rupee-for-rupee refund expense if Zippto funds it. Do not apply both treatments or subtract the discount twice.
2. **Use delivered originals for costs.** Charge rider and packaging once per delivered original, including those later refunded. Exclude cancellation amounts from the official delivered-order calculations. The brief does not establish whether cancellations actually cost Zippto money.
3. **Night costs follow the supplied note.** Charge ₹2,300 per enabled store per night since launch. Spread it equally over that store-night’s delivered originals. The observed window of 28 Sep–22 Nov covers 16 enabled stores × 56 nights = 896 store-nights, each with a delivery. The fixed-cost control total is ₹20,60,800. Build the full calendar independently of observed deliveries. Carry any empty store-night cost into its city and night total even when it cannot be assigned to an order. Pool by city-night as a sensitivity and show contribution before fixed costs. Reallocation changes where costs land while keeping the total fixed.
4. **Keep the two decisions separate.** Evaluate night operations with the full fixed charge. For the incremental waiver effect, compare contribution per assigned customer before common fixed costs. Avoid attributing volume-driven changes in allocated cost per order to the waiver. Show the fully allocated view separately.

## What conversion can mean

**The roster supports conversion among all assigned users.** All 42,000 customers were assigned on 28 Sep 2026, with 20,902 in control and 21,098 in free_delivery. There are 1,598 with no matching order records anywhere. Using 28 Sep–22 Nov inclusive, 4,420 have no delivery and 33,032 have no night delivery. Correction during Phase 2: the initial countif returned null for 1,666 users without a delivered row. Counting non-null order IDs and checking with an anti-join restored those users. These are coverage checks using distinct users. They do not depend on counting repeated rows as orders.

**Eligibility is unverified.** Every city has both enabled and disabled stores. The customer table has city and signup date but no service area, eligible store, session, exposure or offer impression. An observed order at an enabled store is a post-assignment outcome. Selecting those buyers would eliminate zero-order customers and bias the comparison.

**Proposed experiment rules**

- Start with the assigned roster. If the protocol names an eligible population, establish it from pre-assignment data. Otherwise label the result as the effect of assignment across the full roster, conditional on complete order capture. Exposed-user conversion cannot be measured here.
- Define night conversion as at least one non-test delivered night order per assigned user in the window. Use night deliveries per assigned user for Q12 frequency and total contribution per assigned user for the economic effect. Use original delivered GMV per delivered order for AOV. Label per-order comparisons as sensitive to buyer mix.
- The official brief says a random half, so the planned split is 50/50. Q12 starts at 00:00 IST on 28 Sep. The assignment file gives no intraday time. Include launch day in the main result and exclude it only in an M4 sensitivity. Of 560 night buyers that day, 25 had no other night purchase. Use all eight launch weeks and keep weekly denominators fixed.
- Check pre-assignment balance and group sizes against the documented split. Estimate absolute differences with 95% intervals and significance at the user level. Keep each user’s entire order history together when resampling. Flag exploratory weekly comparisons and limited precision.
- The last observed night still has zero-fee treatment deliveries. Weekly effects can describe persistence during the offer. A lasting habit after withdrawal needs an offer end date and follow-up. Assignment randomizes the waiver, so the launch itself remains observational.

## Decisions still requiring review

- Approve or revise the raw-first duplicate convention. The earlier count of 3,685 is conditional on removing tests first.
- Confirm the margin assumption. The cost sheet states 22% × (GMV − discount) + delivery fee, while Q2 and Q9 explicitly define refund measures. Q6 does not explicitly state how refunds affect contribution. Propose the signed-GMV formula above as the main case. Also reconcile the literal delivered-only cost-sheet calculation before refunds and show the full-expense sensitivity. Never combine these three cases.
- Confirm the interpretation of conversion as a night delivery among all assigned users. Eligibility among customers with access to a night store and actual offer exposure remain unknown. No additional information is needed to compute Q12 as specified.

See the [reproduction instructions](README.md#run-the-phase-1-inspection) for the pinned environment and inspection command.
