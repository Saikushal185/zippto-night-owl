# Independent validation · Zippto Night Owl v1.1

All 12 answer queries agree with a second calculation from the source tables. This checks the implementation under the stated definitions. The organizers' scoring key was unavailable.

## What was checked

| Coverage | Independent method | Result |
|---|---|---|
| Q1, Q10, Q11 | Count distinct delivered originals and excess ID multiplicities. Compare UTC suffixes with the legacy source. | Match |
| Q2–5, Q9 | Read UTC offsets with Asia/Kolkata conversion. Use customer city, integer paise and original IDs joined to the refund suffix. | Match |
| Q6–7 | Subtract 56 nights of enabled store costs at city level. Check both bands and all refund scenarios before rounding. | Match |
| Q8, Q12 | Recount buyers on the complete assignment roster. Recalculate lift directly from group counts. | Match |
| Dashboard | Count each buyer's first and second order in every applicable filter combination. Recompute all seven underlying measures, including store costs. | 2,925 of 2,925 rows match |
| Experiment | Reconstruct each of the 336,000 assigned customer-weeks and compare order counts, GMV and contribution before store costs. | Match |

[Alternative SQL](../sql/08_independent.sql) and [comparison code](../analysis/validation.py) run during the build. Counts and category labels must agree. Numeric comparisons allow an absolute difference of 0.00001 for floating-point arithmetic and the six-decimal dashboard export.

## User-level uncertainty

Differences are free delivery minus control. The alternative interval deletes one assigned customer at a time within each arm and recalculates the complete ratio. The comparison uses the same normal critical value. All standard errors agreed within 0.1% and every interval gave the same conclusion about zero.

| Measure | Effect | M4 95% interval | Jackknife 95% interval |
| --- | --- | --- | --- |
| Conversion (pp) | +0.35310 | [-0.43072, +1.13692] | [-0.43072, +1.13692] |
| Night orders / user | +0.09658 | [+0.06696, +0.12619] | [+0.06696, +0.12619] |
| AOV (INR) | +0.99322 | [-4.20646, +6.19290] | [-4.20769, +6.19412] |
| Before store (INR / user) | -12.73411 | [-14.34684, -11.12138] | [-14.34684, -11.12138] |
| Before store (INR / order) | -24.70142 | [-25.86221, -23.54063] | [-25.86248, -23.54036] |
| Allocated (INR / user) | -19.42778 | [-20.80724, -18.04832] | [-20.80724, -18.04832] |
| Allocated (INR / order) | -24.57327 | [-26.15485, -22.99169] | [-26.15525, -22.99129] |
| Late minus early / week | -0.01192 | [-0.01593, -0.00792] | [-0.01593, -0.00792] |

Each retained or deleted customer carries their full order history. Allocated effects condition on observed store-cost shares. They describe accounting allocations and cannot measure incremental fixed costs. The before-store result per assigned user is the relevant waiver comparison if store schedules stay fixed.

## Does refund funding change the waiver decision?

| Policy | Night contribution effect in INR per assigned user before store costs | 95% interval |
| --- | --- | --- |
| No reversal | -12.48 | [-14.16, -10.80] |
| Signed GMV | -12.73 | [-14.35, -11.12] |
| Full expense | -13.64 | [-15.38, -11.90] |

The estimated effect remains negative under all three assumptions. The primary method treats negative GMV as a merchandise reversal. Finance still needs to establish actual funding. A customer may place no orders and must still enter the experiment denominator.

## What remains uncertain

- Assignment is date-only. The [timing sensitivity](04-experiment.md) excludes day one. Balance checks cannot rule out unobserved differences or spillovers between customers.
- The weekly decline is consistent with novelty. Continued incentives and missing post-offer observations preclude a lasting habit claim.
- The waiver was randomized. The launch was observational. Allocated losses do not equal avoidable cash savings. Daytime substitution is outside this validation.
- [AI review](07-ai-judgment.md) records the automated correction. Public access and signed-out hosted checks are separate release steps.
