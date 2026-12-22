-- Demand proxy: successfully delivered originals, by local placement date.
-- Use the supplied operating calendar so zero-volume store-nights contribute zero.
create table demand_week as
with by_store as (
    select s.order_date, s.store_id, s.city, count(f.order_id) delivered,
           count(f.order_id) filter (where f.experiment_group='control') paid,
           coalesce(sum(f.variable_cm) filter (where f.experiment_group='control'),0) paid_cm,
           coalesce(sum(f.variable_cm),0) variable_cm, s.fixed_cost
    from store_nights s left join fact f on f.store_id=s.store_id
        and f.order_date=s.order_date and f.band='Night'
    group by s.order_date, s.store_id, s.city, s.fixed_cost
)
select date_trunc('week',order_date)::date monday, coalesce(city,'Network') market,
       count(distinct order_date) days_open, count(*) slots, sum(delivered) volume,
       sum(paid) paid, sum(variable_cm) variable_cm, sum(paid_cm) paid_cm,
       sum(fixed_cost) fixed_cost
from by_store group by monday,cube(city);
