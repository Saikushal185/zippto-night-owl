# M2 · What a night delivery contributes

From 28 September through 22 November 2026 IST, **night operations lost ₹714,893.05**, or ₹24.36 per delivery. Day contributed ₹94.88 per delivery. These are accounting outcomes under the supplied cost schedule. They do not estimate what would have happened without launch.

| City | Band | Orders | Total CM ₹ | CM/order ₹ | Before fixed/order ₹ |
| --- | --- | --- | --- | --- | --- |
| All | Night | 29,343 | -714,893.05 | -24.36 | 45.87 |
| All | Day | 144,383 | 13,699,481.55 | 94.88 | 94.88 |
| Bengaluru | Night | 10,070 | -47,252.86 | -4.69 | 46.47 |
| Bengaluru | Day | 48,679 | 4,608,597.97 | 94.67 | 94.67 |
| Gurugram | Night | 5,239 | -280,221.90 | -53.49 | 44.85 |
| Gurugram | Day | 25,770 | 2,457,099.34 | 95.35 | 95.35 |
| Hyderabad | Night | 5,061 | -276,700.42 | -54.67 | 47.12 |
| Hyderabad | Day | 25,581 | 2,427,876.44 | 94.91 | 94.91 |
| Mumbai | Night | 8,973 | -110,717.87 | -12.34 | 45.08 |
| Mumbai | Day | 44,353 | 4,205,907.81 | 94.83 | 94.83 |

## Contribution bridge

| Component | Night ₹ | Day ₹ |
| --- | --- | --- |
| Original GMV | 13,940,154.26 | 83,063,651.18 |
| Refunds (subtract) | 378,998.28 | 1,503,782.75 |
| Discounts (subtract) | 318,078.94 | 1,693,106.82 |
| Delivery fees (add) | 339,725.00 | 2,165,745.00 |
| Net revenue | 3,253,201.95 | 19,736,432.55 |
| Rider | 1,701,894.00 | 5,026,270.00 |
| Packaging | 205,401.00 | 1,010,681.00 |
| Store | 2,060,800.00 | 0.00 |
| CM before store | 1,345,906.95 | 13,699,481.55 |
| Contribution | -714,893.05 | 13,699,481.55 |

The [SQL](../sql/02_margin.sql) applies 22% to original GMV less refunds and discounts, then adds collected delivery fees. It charges ₹7 for packaging and one rider rate at placement, ₹58 for hours 0–3, ₹42 for 4–5 and 22–23, and ₹34 for 6–21. Counts include delivered originals with refunds. Day carries no night-store charge. No unspecified overhead is included.

Every enabled store incurs ₹2,300 each night. Divide equally among that store-night’s deliveries and retain empty nights as standalone costs. There were 896 scheduled store-nights and 0 empty ones. The build verifies the empty-night rule with a temporary fixture. Ratios use unrounded totals.

## Sensitivity in ₹ per night delivery

| City | Before refunds | Signed GMV | Full refund expense | Uniform network allocation |
| --- | --- | --- | --- | --- |
| All | -21.52 | -24.36 | -34.44 | -24.36 |
| Bengaluru | -1.77 | -4.69 | -15.06 | -23.76 |
| Gurugram | -50.65 | -53.49 | -63.53 | -25.38 |
| Hyderabad | -52.14 | -54.67 | -63.64 | -23.11 |
| Mumbai | -9.41 | -12.34 | -22.73 | -25.15 |

The first three columns vary refund funding with the same fixed costs. The primary **signed GMV** case treats each negative GMV adjustment like a reversal of merchandise margin. The cost sheet does not explicitly settle refund funding. Before refunds applies the formula to delivered originals alone. Full expense charges Zippto the whole refund instead of 22%. No case charges a refund twice.

All four cities lose money under all three refund cases. The network earns ₹45.87 per delivery before the store charge, short of the ₹70.23 needed to cover it. The primary allocation puts Hyderabad last. Pooling cost across the network puts Gurugram last instead.

The final column keeps signed GMV and pools all fixed costs across network night orders. This changes city attribution while preserving total cost. Pooling within a city-night would leave city totals unchanged. The before-fixed column above shows the result if the store charge were entirely unavoidable.
