# M4 · What the night fee waiver changed

**The waiver lifted night orders per assigned user by 14.85% but reduced contribution before store costs by ₹12.73 per assigned user.** The confidence intervals for conversion and average order value include zero. The evidence weighs against a blanket waiver on observed night economics.

Eight weeks from 28 September through 22 November 2026 IST. Every difference is free delivery minus control. The randomized unit is a customer. The [SQL](../sql/04_experiment.sql) retains every assigned customer, including 33,032 who placed no delivered night order.

## Effects across eight weeks

| Night outcome | Free | Control | Δ | 95% CI for Δ | p |
| --- | --- | --- | --- | --- | --- |
| Conversion % (Δ pp) | 21.528 | 21.175 | +0.353 | [-0.431, +1.137] | 0.3773 |
| Orders / assigned user | 0.746706 | 0.650129 | +0.096577 | [+0.066961, +0.126192] | <0.0001 |
| AOV ₹ / order | 475.54 | 474.54 | +0.99 | [-4.21, +6.19] | 0.7081 |
| CM before store ₹ / user | 25.708 | 38.442 | -12.734 | [-14.347, -11.121] | <0.0001 |
| CM before store ₹ / order | 34.43 | 59.13 | -24.70 | [-25.86, -23.54] | <0.0001 |
| Allocated CM ₹ / user | -26.690 | -7.262 | -19.428 | [-20.807, -18.048] | <0.0001 |
| Allocated CM ₹ / order | -35.74 | -11.17 | -24.57 | [-26.15, -22.99] | <0.0001 |

Relative order lift was **+14.85%** (95% CI +10.09% to +19.83%, log ratio method). Absolute frequency is the primary Q12 comparison. Conversion is at least one night delivery and its difference is in percentage points. Frequency counts all delivered night orders per assigned customer.

AOV is original GMV divided by delivered orders. Both AOV and per-order margins reflect possible changes in who buys. For the waiver decision use total night contribution before common store costs divided by all assigned customers. The allocated rows distribute the same scheduled costs over observed demand, so a group generating more orders can absorb more overhead without increasing total fixed costs.

## Assignment and balance

There is no clear evidence of a sample ratio mismatch. The roster has 42,000 distinct users, 21,098 free and 20,902 control. The 50/50 split implies 21,000 per arm. Pearson χ²(1) = 0.915, p = 0.3389. Among delivered night orders, every fee in the waiver group was zero and every control fee was positive. Assignment defines treatment regardless of purchase.

| Before launch | Free | Control | Standardized difference |
| --- | --- | --- | --- |
| Pre-launch orders | 3.408 | 3.414 | -0.0021 |
| Pre-launch GMV ₹ | 1,961.779 | 1,972.911 | -0.0061 |
| Tenure in days | 253.617 | 256.569 | -0.0255 |
| Any prior delivery % | 86.819 | 85.767 | +0.0306 |
| Bengaluru % | 34.387 | 34.059 | +0.0069 |
| Gurugram % | 17.675 | 18.171 | -0.0129 |
| Hyderabad % | 17.665 | 17.850 | -0.0048 |
| Mumbai % | 30.273 | 29.921 | +0.0077 |

Pre-launch measures cover 3 August through 27 September. Standardized differences divide the mean gap by the square root of the average arm variance. All absolute gaps are below 0.04 standard deviations. Small observed gaps cannot establish balance on unobserved characteristics. The roster has no service-area or exposure flag. These results estimate assignment effects assuming complete capture, not conversion conditional on seeing an offer.

## Does the lift fade?

Orders per assigned user per week, with the full original roster in every week. Weekly p-values also have a Bonferroni adjustment across the eight comparisons.

| Week starting | Free | Control | Δ | 95% CI | p | Adjusted p |
| --- | --- | --- | --- | --- | --- | --- |
| W1 · 28 Sep | 0.10840 | 0.07937 | +0.02903 | [+0.02224, +0.03582] | <0.0001 | <0.0001 |
| W2 · 05 Oct | 0.10034 | 0.07889 | +0.02145 | [+0.01491, +0.02799] | <0.0001 | <0.0001 |
| W3 · 12 Oct | 0.09536 | 0.08511 | +0.01025 | [+0.00365, +0.01685] | 0.0023 | 0.0187 |
| W4 · 19 Oct | 0.09044 | 0.07904 | +0.01140 | [+0.00511, +0.01769] | 0.0004 | 0.0030 |
| W5 · 26 Oct | 0.08830 | 0.08014 | +0.00817 | [+0.00185, +0.01448] | 0.0112 | 0.0898 |
| W6 · 02 Nov | 0.09167 | 0.08148 | +0.01019 | [+0.00381, +0.01657] | 0.0017 | 0.0140 |
| W7 · 09 Nov | 0.08797 | 0.08186 | +0.00611 | [-0.00031, +0.01253] | 0.0619 | 0.4956 |
| W8 · 16 Nov | 0.08423 | 0.08425 | -0.00002 | [-0.00632, +0.00627] | 0.9940 | 1.0000 |

| Orders per week | Free | Control | Δ | 95% CI for Δ | p |
| --- | --- | --- | --- | --- | --- |
| Weeks 1–4 per week | 0.09863 | 0.08060 | +0.01803 | [+0.01373, +0.02234] | <0.0001 |
| Weeks 5–8 per week | 0.08804 | 0.08193 | +0.00611 | [+0.00200, +0.01022] | 0.0036 |
| Late minus early | -0.01059 | 0.00133 | -0.01192 | [-0.01593, -0.00792] | <0.0001 |

The weekly effect shrank from 0.01803 to 0.00611 additional orders per assigned customer, a 66.1% decline. This is consistent with a novelty effect. The week 8 interval includes zero and small effects in either direction.

The last row compares each user’s later four-week average with their earlier average before comparing groups. That paired contrast accounts for repeat buyers. The waiver was still observed in the final week. These data cannot establish whether customers keep ordering once it ends.

## Assignment-day sensitivity

All assignments carry the date 28 September without an intraday time. No included delivery predates the assignment date. The main result includes launch day as required. The following check starts 29 September with the same denominator.

| Night outcome | Free | Control | Δ | 95% CI for Δ | p |
| --- | --- | --- | --- | --- | --- |
| Conversion % (Δ pp) | 21.452 | 21.132 | +0.320 | [-0.463, +1.103] | 0.4227 |
| Orders / assigned user | 0.731728 | 0.637451 | +0.094277 | [+0.065159, +0.123395] | <0.0001 |
| CM before store ₹ / user | 25.156 | 37.701 | -12.545 | [-14.134, -10.955] | <0.0001 |

Dropping launch day leaves the direction and statistical interpretation unchanged for all three measures.

## Inference and limits

[Python inference](../analysis/experiment.py) uses two-sided large-sample tests and pointwise 95% normal intervals. For ratios, each user contributes their entire numerator Y and denominator X. In each arm estimate r = ΣY / ΣX and variance = sample variance of (Y − rX) / (n × mean(X)²). Sum arm variances for the difference. X is one for per-user measures and the order count for per-order measures. For allocated margins the intervals condition on realized store-night cost shares. Weekly estimates are correlated. The other outcomes and timing checks are exploratory and use unadjusted p-values.

Random assignment supports the waiver comparison under independent users, reliable capture and no material spillovers such as shared delivery congestion. It does not identify the effect of opening at night. Margins cover night orders only and use the [primary refund assumption](02-economics.md).
