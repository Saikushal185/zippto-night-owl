# Four-week night delivery forecast

**The forecast is 14,152 delivered night orders across the four cities**, or 3,538 per week if the final fee mix and operating footprint continue. The model-based 95% prediction interval for the total is **12,585–15,719**. Even the upper end is below the 22,169 deliveries needed to cover scheduled store costs at the recent contribution per order.

This is a forecast as of **22 November 2026**, the last complete order day in the supplied file. The target dates have since passed. No actuals for those four weeks are in the archive. Deliveries measure fulfilled demand and exclude cancellations, lost sales and refund postings. Night runs from midnight to just before 04:00 IST.

![Eight observed weeks and four forecast weeks with uncertainty](night-demand.svg)

| Week in 2026 | Night deliveries | 95% prediction interval |
| --- | --- | --- |
| 23 Nov – 29 Nov | 3,538 | 3,251–3,825 |
| 30 Nov – 06 Dec | 3,538 | 3,133–3,943 |
| 07 Dec – 13 Dec | 3,538 | 3,042–4,034 |
| 14 Dec – 20 Dec | 3,538 | 2,965–4,111 |
| **Four weeks** | **14,152** | **12,585–15,719** |

## City plans

| City | Per week | Four weeks | Four-week 95% interval | City MAE |
| --- | --- | --- | --- | --- |
| Bengaluru | 1,223 | 4,892 | 4,183–5,601 | 23.6 |
| Gurugram | 619 | 2,476 | 2,100–2,852 | 22.2 |
| Hyderabad | 585 | 2,340 | 1,948–2,732 | 20.6 |
| Mumbai | 1,111 | 4,444 | 3,776–5,112 | 37.4 |

Each city keeps its own last-week level. City point forecasts sum to the network. Their interval endpoints cannot be added because cities may share demand shocks. Network uncertainty uses the aggregate series. City error uses the same rolling cutoffs as the network.

## If the waiver ends

The forecast above assumes continued assignment mix. The [daytime analysis](10-daytime.md) supports ending the blanket waiver. To stress-test that decision, the last four weeks of the paid control group recorded **6,850** night deliveries among 20,902 assigned users. Scaling its rate to 42,000 users gives **13,764** orders over four weeks at **₹59.36** before store costs per order.

| Four-week scenario | Orders | Before store / order | Store costs | Indicative contribution |
|---|---:|---:|---:|---:|
| Mix continues | 14,152 | ₹46.48 | ₹1,030,400 | −₹372,612 |
| All pay the fee | 13,764 | ₹59.36 | ₹1,030,400 | −₹213,364 |

Break-even divides the 28-night store bill by recent contribution per order and rounds up. It assumes no increase in fixed costs with volume. Both scenarios keep the current 16-store footprint. They use the last four weeks’ realized contribution per order, with no extra capacity cost. The paid case assumes customers formerly receiving the waiver respond like controls, with no carryover or congestion effects. It is not a separately validated forecast. The main prediction interval does not apply to the policy change. Calculations use unrounded values.

## Model selection and backtest

Only eight full operating weeks exist. Earlier nights were closed and cannot supply demand history. At the end of weeks 4, 5, 6 and 7, fit only on weeks then available. Forecast each available lead up to four weeks without updating inside that forecast. Select the lowest mean absolute error (MAE) across all 10 forecast cases. Each case gets equal weight, so shorter horizons contribute more cases.

| Model | MAE | RMSE | WAPE | Mean signed error |
| --- | --- | --- | --- | --- |
| Last week | 45.4 | 57.6 | 1.27% | +3.0 |
| Two-week mean | 67.3 | 81.4 | 1.89% | +46.1 |
| Four-week mean | 122.8 | 141.4 | 3.44% | +122.8 |
| Expanding mean | 165.8 | 171.2 | 4.65% | +165.8 |
| Linear trend | 217.9 | 243.3 | 6.11% | -217.9 |

RMSE is root mean squared error. WAPE divides total absolute error by total actual volume across cases. Signed error is forecast minus observed. The trend fits a straight line over available weeks, with negative forecasts clipped to zero. The means stay flat through each horizon.

The last-week rule won. Early launch demand was unusually high, so longer averages tended to overpredict later weeks. With so little history there is no strong basis for holiday or annual seasonality estimates. The four-week lead is especially uncertain.

| Weeks ahead | Cases | MAE in deliveries | Inside nominal 95% interval |
| --- | --- | --- | --- |
| 1 | 4 | 55.0 | 4/4 |
| 2 | 3 | 68.3 | 3/3 |
| 3 | 2 | 3.5 | 2/2 |
| 4 | 1 | 22.0 | 1/1 |

Only one complete four-week path was testable. Using weeks 1–4 only, the forecast was 14,240 orders against 14,280 observed, an error of -40. The same later weeks appear at several leads. This is a model-selection backtest with overlapping targets, not an independent performance guarantee.

## Prediction interval assumptions

Use a drift-free random walk. Assume independent, normally distributed weekly changes centered at zero with constant variance. Estimate the scale by the root mean square of the seven changes. For lead h, the 95% half-width is the Student t critical value with seven degrees of freedom times the scale times √h. Round bounds outward and truncate at zero.

For a four-week sum, the next change affects four weeks, the second affects three, and so on. The variance multiplier is 4² + 3² + 2² + 1² = 30. Backtest intervals use only changes available at each cutoff. Launch decay can violate the zero-drift assumption. With seven changes the interval is provisional and excludes model-selection and policy uncertainty. Using only the last four weeks to estimate volatility gives 12,897–15,407 orders for the same total forecast, with just three observed changes. Refit as new weeks arrive.

## Observed deliveries

| Week starting | Bengaluru | Gurugram | Hyderabad | Mumbai | Network |
| --- | --- | --- | --- | --- | --- |
| 28 Sep | 1,387 | 642 | 697 | 1,220 | 3,946 |
| 05 Oct | 1,302 | 687 | 649 | 1,128 | 3,766 |
| 12 Oct | 1,316 | 686 | 656 | 1,133 | 3,791 |
| 19 Oct | 1,221 | 657 | 608 | 1,074 | 3,560 |
| 26 Oct | 1,230 | 632 | 614 | 1,062 | 3,538 |
| 02 Nov | 1,217 | 654 | 629 | 1,137 | 3,637 |
| 09 Nov | 1,174 | 662 | 623 | 1,108 | 3,567 |
| 16 Nov | 1,223 | 619 | 585 | 1,111 | 3,538 |

<details><summary>All rolling forecasts for the selected model</summary>

| Last training date | Horizon | Actual | Forecast | Error |
| --- | --- | --- | --- | --- |
| 25 Oct | 1 | 3,538 | 3,560 | +22 |
| 25 Oct | 2 | 3,637 | 3,560 | -77 |
| 25 Oct | 3 | 3,567 | 3,560 | -7 |
| 25 Oct | 4 | 3,538 | 3,560 | +22 |
| 01 Nov | 1 | 3,637 | 3,538 | -99 |
| 01 Nov | 2 | 3,567 | 3,538 | -29 |
| 01 Nov | 3 | 3,538 | 3,538 | +0 |
| 08 Nov | 1 | 3,567 | 3,637 | +70 |
| 08 Nov | 2 | 3,538 | 3,637 | +99 |
| 15 Nov | 1 | 3,538 | 3,567 | +29 |

</details>

[Calendar and volume SQL](../sql/11_demand.sql) · [Forecast and interval calculations](../analysis/forecast.py) · [Backtest checks](../tests/test_forecast.py) · [Unit economics](02-economics.md)
