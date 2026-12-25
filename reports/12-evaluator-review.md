# Evaluator review of the v1.1 submission

Baseline commit [54067b7](https://github.com/Saikushal185/zippto-night-owl/commit/54067b7). This is an assistant review using separate calculations. The organizers' key and a human judge's assessment are unavailable.

## Can the decision survive a different calculation?

Run `python verify_answers.py` after the [build](../README.md#rebuild-phase-2). The [CSV check](../verify_answers.py) uses the same archive digest and input location. It bypasses DuckDB tables and query files. It takes the first event per ID, converts offset-aware timestamps to IST, reconciles refunds by suffix, and deducts store cost in bulk by city. Using the first occurrence relies on [the build](../build.py) checking for conflicting duplicates. Every displayed answer cell, including the city order and units, matched. The [second SQL calculation](08-validation.md) checks unrounded fields.

**What would reverse the decision?** If all night demand vanished with closure and nothing moved to daytime, closing the network would forfeit ₹1,345,906.95 before store costs. More than 65.31% of ₹2,060,800 in scheduled costs would have to disappear to improve contribution. This is a network threshold at the observed mix. A specific shift needs its own avoidable cost and lost contribution estimate. The ₹714,893.05 accounting loss alone cannot justify closure.

## Challenges by scoring area

| Area | Strongest challenge | Review finding and action |
|---|---|---|
| Data quality | Would removing tests first change the result? | The duplicate count changes by 17. Final delivered volume stays at 316,981. [Audit](01-audit.md) |
| Economics | The cost sheet specifies the goods rate but leaves refund funding open. | At zero, 22% and 100% refund expense, night margin is −₹21.52, −₹24.36 and −₹34.44. Day stays positive. Keep the primary convention and surface the literal cost-sheet case beside Q6. [Scenarios](02-economics.md) |
| Twelve answers | Do Q8 and Q12 silently use the same population? | Q8 uses 8,968 night buyers. Q12 uses all 42,000 assignments. Raw Q10 and Q11 precede exclusions. [Answers](03-answers.md) |
| Experiment | Could more night orders simply move demand out of the day? | Across both bands, orders increased by 0.129 per user but contribution fell ₹7.75 per user. The 95% interval for the loss is ₹1.57–₹13.93. Shared capacity and incomplete exposure information limit the inference. [Combined estimates](10-daytime.md) |
| Dashboard | Can the group filter stand in for the experiment? | Buyers select into purchases. Keep purchase totals distinct from the randomized estimates. A hosted, signed-out check remains outstanding. [Dashboard](../dashboard/app.py) |
| CFO memo | Would a paid pilot pay for itself? | Bengaluru has the smallest observed loss. Paid-only viability remains a test. Add an explicit avoidable-cost threshold and a direct route to the bonus evidence. [Memo](../output/pdf/CFO-memo.pdf) |
| AI judgment | Who found the counting error and how was it checked? | The coding assistant found and corrected the error, then checked the result with an anti-join and a separate CSV calculation. The [log](07-ai-judgment.md) explains how to reproduce the result. |

## Bonus challenges

- [Daytime ordering](10-daytime.md) retains zero-order users. The cohort gap of 0.0018 is descriptive. The randomized comparison answers a different question about fees.
- [Forecast](11-forecast.md) uses eight operating weeks. The only complete four-week backtest missed by 40 orders. Overlapping targets and model selection limit the evidence about generalization. Changing fees invalidates the baseline policy assumption.
- [Ask the Data](../dashboard/ask.py) uses bounded English phrases and aggregate lookups. Test unsupported cities, follow-ups, and whether study-wide answers clearly override dashboard filters. Make these bonus results easy to find without guessing a prompt.
