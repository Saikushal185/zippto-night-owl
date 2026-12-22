# Zippto Night Owl · The 12 business answers

**Launch** covers 28 September through 22 November 2026. **16 weeks** covers 3 August through 22 November. **Raw** covers the whole original orders file, including refund activity on 23 November. All order windows use IST placement time. Night runs from 00:00 inclusive to 04:00 exclusive.

| Question | Window | Answer | Basis | Query |
| --- | --- | --- | --- | --- |
| [Q1](#q1) | 16 weeks | 316,981 deliveries | Count delivered originals once, including later refunds. | [SQL](../sql/q01.sql) |
| [Q2](#q2) | Launch | 1. Bengaluru ₹32,123,771.74<br>2. Mumbai ₹29,164,027.49<br>3. Gurugram ₹17,017,372.66<br>4. Hyderabad ₹16,815,852.52 | Original GMV less linked refunds. Discounts and fees excluded. | [SQL](../sql/q02.sql) |
| [Q3](#q3) | Launch | 16.89% | 29,343 night deliveries / 173,726 deliveries. | [SQL](../sql/q03.sql) |
| [Q4](#q4) | Launch | Night ₹475.08 · Day ₹575.30 | Night ₹13,940,154.26 / 29,343 orders · Day ₹83,063,651.18 / 144,383 orders | [SQL](../sql/q04.sql) |
| [Q5](#q5) | Launch | Night 80.31% · Day 66.58% | Night 23,566 within promise / 29,343 · Day 96,136 within promise / 144,383 | [SQL](../sql/q05.sql) |
| [Q6](#q6) | Launch | Night −₹24.36 · Day ₹94.88 | Night −₹714,893.05 / 29,343 deliveries · Day ₹13,699,481.55 / 144,383 deliveries<br>Without reversing refunds, Night −₹21.52 · Day ₹97.17 | [SQL](../sql/q06.sql) |
| [Q7](#q7) | Launch | Hyderabad −₹54.67 per night order | 5,061 night deliveries. Equal allocation within each store-night. | [SQL](../sql/q07.sql) |
| [Q8](#q8) | Launch | 85.72% | 7,687 repeat buyers / 8,968 night buyers. | [SQL](../sql/q08.sql) |
| [Q9](#q9) | Launch | Night 2.72% · Day 1.81% | Night ₹378,998.28 / ₹13,940,154.26 · Day ₹1,503,782.75 / ₹83,063,651.18 | [SQL](../sql/q09.sql) |
| [Q10](#q10) | Raw | 3,702 rows | 340,249 raw rows less 336,547 IDs. Includes test duplicates. | [SQL](../sql/q10.sql) |
| [Q11](#q11) | Raw | 102,224 rows | UTC Z suffix across 340,249 raw rows before exclusions. | [SQL](../sql/q11.sql) |
| [Q12](#q12) | Launch | Free 0.746706 · Control 0.650129 · Lift +14.85% | Orders per assigned user. Free 15,754 / 21,098, control 13,589 / 20,902. Includes zeroes. | [SQL](../sql/q12.sql) |

## Reading the answers

Q4 uses original GMV. Q5 includes deliveries exactly at their promised time. Q8 measures repeat among buyers, not a causal effect. Q9 assigns refunds to original orders. Deduplicating after excluding tests would reduce Q10 by the 17 overlapping rows. Q12 uses unrounded group means and reports relative lift over control.

Q6 and Q7 use 22% × (GMV − refunds − discounts) + fees, then deduct rider, packaging and scheduled store costs. Before refunds, Q6 would be Night −₹21.52 · Day ₹97.17. Charging the full refund as expense gives Night −₹34.44 · Day ₹86.76. See [margin sensitivities](02-economics.md) and [cleaning audit](01-audit.md).

## Exact questions and runnable queries

[Rebuild](../README.md#rebuild-phase-2) to execute all 12 against the same [cleaning](../sql/01_clean.sql) and [margin](../sql/02_margin.sql) tables. Each SQL block below is the file executed for the corresponding table row.

### Q1

How many **delivered orders** are there after cleaning (all 16 weeks)?

```sql
select count(*) as delivered_orders from deliveries;
```

### Q2

What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.

```sql
select dense_rank() over(order by sum(net_gmv) desc) as city_rank,
       city, sum(net_gmv) as net_gmv_inr
from post group by city order by city_rank, city;
```

### Q3

What **share of orders** since launch are night orders (%)?

```sql
select countif(band='Night') as nights, count(*) as deliveries,
       100.0*countif(band='Night')/count(*) as night_pct
from post;
```

### Q4

What is the **average order value** (GMV) of night orders and of day orders since launch?

```sql
select band, sum(gmv) as gross_inr, count(*) as orders,
       sum(gmv)/count(*) as aov_inr
from post group by band order by band desc;
```

### Q5

What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?

```sql
select band, countif(on_time) as within_promise, count(*) as orders,
       100.0*countif(on_time)/count(*) as on_time_pct
from post group by band order by band desc;
```

### Q6

What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?

```sql
select band, orders, contribution, per_order as cm_inr,
       before_refunds as pre_refund_inr, full_expense as full_expense_inr
from economics where city='All' order by band desc;
```

### Q7

Which **city** has the most negative contribution margin per night order?

```sql
select city, orders, per_order as cm_inr
from economics where band='Night' and city<>'All'
order by per_order, city limit 1;
```

### Q8

What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?

```sql
with buyers as (
    select customer_id, count(*) as nights
    from post where band='Night' group by customer_id
)
select countif(nights>=2) as repeat_buyers, count(*) as buyers,
       100.0*countif(nights>=2)/count(*) as repeat_pct
from buyers;
```

### Q9

What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?

```sql
select band, sum(refunded) as refunded_inr, sum(gmv) as gross_inr,
       100.0*sum(refunded)/sum(gmv) as refund_pct
from post group by band order by band desc;
```

### Q10

How many **duplicate order rows** did you remove?

```sql
select count(*)-count(distinct order_id) as duplicates,
       count(*) as raw_rows, count(distinct order_id) as unique_ids
from orders;
```

### Q11

How many **raw rows** have timestamps stamped in UTC?

```sql
select countif(ends_with(created_at,'Z')) as utc_rows, count(*) as raw_rows
from orders;
```

### Q12

Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

```sql
with users as (
    select a.experiment_group, a.customer_id, count(p.order_id) as nights
    from experiment_assignment a
    left join post p on p.customer_id=a.customer_id and p.band='Night'
    group by a.experiment_group, a.customer_id
), arms as (
    select experiment_group, count(*) as assigned, sum(nights) as orders,
           avg(nights) as per_user
    from users group by experiment_group
)
select f.orders, f.assigned, f.per_user, c.orders, c.assigned, c.per_user,
       100.0*(f.per_user/nullif(c.per_user,0)-1) as lift_pct
from arms f cross join arms c
where f.experiment_group='free_delivery' and c.experiment_group='control';
```
