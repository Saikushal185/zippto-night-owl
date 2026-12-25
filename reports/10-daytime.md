# Do night buyers order more during the day?

**There is no clear daytime advantage.** Over the eight launch weeks night buyers placed 3.439 daytime orders each versus 3.437 among everyone else. The estimated gap was +0.0018 orders per person, with a 95% interval from -0.0694 to +0.0731.

**The waiver brought additional orders but lower contribution.** Across day and night together, the randomized waiver added 0.129 orders per assigned user and reduced contribution before store costs by ₹7.75 per user. Daytime spillover does not overturn the recommendation to end the blanket waiver.

## Compare behavior first

The same customers are observed from 3 August through 27 September and from 28 September through 22 November 2026. Day spans 04:00 to midnight IST. Night buyers have at least one delivered night order after launch. Everyone assigned remains in the comparison, even with zero orders. Cohort membership is determined by later purchases.

| After-launch group | Assigned users | Day buyers | Day orders | Day buyer share |
| --- | --- | --- | --- | --- |
| Night buyer | 8,968 | 7,740 | 30,842 | 86.31% |
| No night order | 33,032 | 28,612 | 113,541 | 86.62% |

| Day orders per user | Night buyer | No night order | Gap | 95% CI for gap | p |
| --- | --- | --- | --- | --- | --- |
| Before launch | 3.4539 | 3.3991 | +0.0548 | [-0.0162, +0.1258] | 0.1302 |
| After launch | 3.4391 | 3.4373 | +0.0018 | [-0.0694, +0.0731] | 0.9602 |
| After minus before | -0.0148 | 0.0382 | -0.0530 | [-0.1141, +0.0081] | 0.0889 |

Users who eventually bought at night already had a small daytime lead before launch. The change row first subtracts each customer’s earlier count from their later count. Neither the after-launch gap nor the difference in changes establishes that access to night delivery displaced a daytime purchase. All cities launched together.

### Why the comparison group matters

Restricting both groups to customers who bought at least once after launch leaves 8,968 night buyers at 3.439 day orders and 28,612 day-only buyers at 3.968. That restriction removes 4,420 inactive users solely from the comparison group. Every day-only buyer must have a day order, while a night buyer can have zero. This explains why that comparison looks different.

| City | Night users | Other users | Night users’ day mean | Others’ day mean | Gap |
| --- | --- | --- | --- | --- | --- |
| Bengaluru | 3,089 | 11,285 | 3.408 | 3.381 | +0.027 |
| Gurugram | 1,583 | 5,944 | 3.308 | 3.455 | -0.147 |
| Hyderabad | 1,560 | 5,898 | 3.367 | 3.447 | -0.079 |
| Mumbai | 2,736 | 9,905 | 3.591 | 3.486 | +0.106 |

City values describe local customer mixes. Treat small local differences as exploratory.

## What did randomized fee assignment change?

The treatment is the offer of free night delivery. The comparison uses free minus control across the original roster. Each customer contributes a single total, preserving repeated orders. The day and night counts sum to all deliveries. Contribution deducts discounts, linked refunds, rider costs and packaging consistently with [M2](02-economics.md). Common fixed store costs do not change when the same shifts run in both scenarios.

| Per assigned user | Free (21,098) | Control (20,902) | Effect | 95% CI | p |
| --- | --- | --- | --- | --- | --- |
| Day orders | 3.4539 | 3.4213 | +0.0326 | [-0.0260, +0.0912] | 0.2752 |
| Night orders | 0.7467 | 0.6501 | +0.0966 | [+0.0670, +0.1262] | <0.0001 |
| All orders | 4.2006 | 4.0714 | +0.1292 | [+0.0635, +0.1949] | 0.0001 |
| Day contribution ₹ | 328.66 | 323.68 | +4.98 | [-0.99, +10.95] | 0.1019 |
| Night contribution ₹ | 25.71 | 38.44 | -12.73 | [-14.35, -11.12] | <0.0001 |
| All contribution ₹ | 354.37 | 362.12 | -7.75 | [-13.93, -1.57] | 0.0140 |

The daytime effect on orders spans a small decrease and an increase. The positive interval for combined orders weighs against complete one-for-one switching under the waiver. It cannot establish the effect of the night launch itself. The estimated daytime contribution gain of ₹4.98 is uncertain and smaller than the night loss of ₹12.73. The combined effect is estimated directly on each user’s sum, so its uncertainty includes the relationship between day and night spending.

### Timing checks

| Per assigned user | Free (21,098) | Control (20,902) | Effect | 95% CI | p |
| --- | --- | --- | --- | --- | --- |
| Day change vs prior 8 weeks | 0.0464 | 0.0072 | +0.0392 | [-0.0109, +0.0893] | 0.1252 |
| Day orders from 29 Sep | 3.3942 | 3.3622 | +0.0319 | [-0.0259, +0.0898] | 0.2788 |
| All orders from 29 Sep | 4.1259 | 3.9997 | +0.1262 | [+0.0615, +0.1910] | 0.0001 |
| All contribution ₹ from 29 Sep | 348.03 | 355.83 | -7.80 | [-13.90, -1.70] | 0.0122 |

The change measure uses both full periods. The remaining checks drop launch day because the assignment data gives no intraday time. All retain the same denominators.

## Interpretation and checks

Intervals use two-sided normal approximations with separate customer-level sample variances in each group. These exploratory comparisons are unadjusted for multiple tests. The randomized interpretation assumes complete outcome capture and no interference such as shared rider congestion. Longer-term behavior after withdrawal remains unobserved.

[SQL panel](../sql/10_daytime.sql) · [Estimation and reconciliation](../analysis/daytime.py) · [Night-only experiment](04-experiment.md) · [Independent source reconstruction](../sql/08_independent.sql)

The build checks one row per assigned user, pre/post volume, contribution, each user’s day totals against independently reconstructed deliveries, and night totals against M4.
