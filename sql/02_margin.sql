-- Fixed costs are driven by the calendar. Count every enabled store even with no demand.
create table store_nights as
with dates as (
    select dt::date order_date from generate_series(launch(), cutoff()-1, interval 1 day) t(dt)
), volumes as (
    select store_id, order_date, count(*) n from post where band='Night' group by all
)
select s.store_id, s.city, d.order_date, coalesce(v.n,0) n, c.fixed_cost
from stores s cross join dates d cross join costs c
left join volumes v on s.store_id=v.store_id and d.order_date=v.order_date
where s.night_enabled::boolean;

-- Refunds are positive amounts here. Deduct once inside the 22% base.
create table fact as
with priced as (
    select d.*, c.goods_rate, c.packaging,
           h.rider_cost_per_order::decimal(10,2) rider,
           (d.net_gmv-d.discount)*c.goods_rate+d.fee revenue,
           case when d.band='Night' then sn.fixed_cost/nullif(sn.n,0) else 0 end allocated
    from deliveries d cross join costs c
    left join cost_rider_by_hour h on d.hr=h.hour::int
    left join store_nights sn using(store_id,order_date)
)
select *, revenue-rider-packaging variable_cm,
       revenue-rider-packaging-allocated cm
from priced;

create view launch_fact as select * from fact where order_date>=launch() and order_date<cutoff();

-- A zero-volume store-night still charges its city and band, with no phantom delivery.
create view ledger as
select city, band, order_date, 1 units, gmv, refunded, discount, fee, revenue,
       rider, packaging, allocated, variable_cm, cm,
       cm+goods_rate*refunded before_refund_cm,
       cm-(1-goods_rate)*refunded full_expense_cm
from launch_fact
union all
select city, 'Night', order_date, 0, 0, 0, 0, 0, 0, 0, 0, fixed_cost, 0,
       -fixed_cost, -fixed_cost, -fixed_cost
from store_nights where n=0;

create view economics as
select coalesce(city,'All') city, band, sum(units) orders,
       sum(gmv) gmv, sum(refunded) refunds, sum(discount) discounts, sum(fee) fees,
       sum(revenue) revenue, sum(rider) rider, sum(packaging) packaging,
       sum(allocated) fixed_cost, sum(variable_cm) variable_cm, sum(cm) contribution,
       sum(cm)/nullif(sum(units),0) per_order,
       sum(before_refund_cm)/nullif(sum(units),0) before_refunds,
       sum(full_expense_cm)/nullif(sum(units),0) full_expense
from ledger group by grouping sets ((city,band),(band));
