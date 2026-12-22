-- Independent v1.1 reconstruction. Use the raw tables only, no production views.
-- Group complete business keys after reading the timezone from the text itself.
create temp table v_events as
select distinct order_id, customer_id, store_id, rider_id, status,
    case when created_at like '%Z' then timezone('Asia/Kolkata',created_at::timestamptz)
         else created_at::timestamp end t,
    (gmv::decimal(16,2)*100)::bigint as gross_p,
    (discount::decimal(16,2)*100)::bigint as discount_p,
    (delivery_fee::decimal(16,2)*100)::bigint as fee_p,
    delivered_minutes::decimal(10,3) <= promised_minutes::decimal(10,3) as timely
from orders where is_test='False';

-- Join from the original ID, retaining refunds posted beyond the last order day.
-- Use customer city as a parallel cross-check against store-based normalization.
create temp table v_sales as
with base as (
    select o.order_id, o.customer_id, o.store_id, c.city, o.t::date as dt,
           case when o.t::time < time '04:00' then 'Night' else 'Day' end band,
           a.experiment_group arm, o.timely, o.gross_p, -coalesce(r.gross_p,0) refund_p,
           o.discount_p, o.fee_p, h.rider_cost_per_order::decimal(10,2) rider,
           count(*) over (partition by o.store_id, o.t::date, o.t::time < time '04:00') as volume
    from v_events o
    left join v_events r on r.order_id=o.order_id||'-R' and r.status='REFUNDED'
    join customers c on o.customer_id=c.customer_id
    join experiment_assignment a on c.customer_id=a.customer_id
    join cost_rider_by_hour h on h.hour::int=extract(hour from o.t)
    where o.status='DELIVERED' and o.t>=timestamp '2026-09-28 00:00:00'
      and o.t<timestamp '2026-11-23 00:00:00'
)
select *, (gross_p-refund_p-discount_p)*0.0022 + fee_p*0.01 - rider - 7 as variable_margin,
       if(band='Night',2300.0/volume,0.0) as store_share
from base;

-- Subtract fixed cost in bulk, independently of per-order allocation.
create temp table v_bridge as
with grouped as (
    select coalesce(city,'All') market, band, count(*) n,
           sum(gross_p)*0.01 gross, sum(refund_p)*0.01 refunded,
           sum(discount_p)*0.01 discounts, sum(fee_p)*0.01 fees,
           sum(rider) rider_cost, sum(timely::int) ontime
    from v_sales group by cube(city),band
), enabled as (
    select coalesce(city,'All') market, count(*) enabled_stores
    from stores where night_enabled='True' group by cube(city)
)
select market, band, n, gross, refunded, ontime,
       (gross-discounts)*0.22+fees-rider_cost-7*n-
           if(band='Night',56*2300*enabled_stores,0) as pre_refund,
       pre_refund-0.22*refunded as net
from grouped join enabled using(market);

create temp table v_people as
select a.customer_id, a.experiment_group arm, count(s.order_id) n,
       coalesce(sum(s.gross_p),0)*0.01 gross,
       coalesce(sum(s.variable_margin),0) contribution,
       coalesce(sum(s.variable_margin-s.store_share),0) allocated,
       coalesce(sum(s.refund_p),0)*0.01 refunded,
       count(s.order_id) filter(where s.dt<date '2026-10-26') early_n,
       count(s.order_id) filter(where s.dt>=date '2026-10-26') late_n
from experiment_assignment a left join v_sales s on a.customer_id=s.customer_id and s.band='Night'
group by a.customer_id,a.experiment_group;

-- Q01
select count(distinct order_id) from orders where is_test='False' and status='DELIVERED';
-- Q02
select rank() over(order by sum(gross_p-refund_p) desc),city,sum(gross_p-refund_p)*0.01
from v_sales group by city order by 1;
-- Q03
select sum((band='Night')::int),count(*),avg(if(band='Night',100,0)) from v_sales;
-- Q04
select band,sum(gross_p)*0.01,count(*),avg(gross_p)*0.01 from v_sales group by 1 order by 1 desc;
-- Q05
select band,sum(timely::int),count(*),avg(timely::int)*100 from v_sales group by 1 order by 1 desc;
-- Q06
select band,n,net,net/n,pre_refund/n,(pre_refund-refunded)/n
from v_bridge where market='All' order by 1 desc;
-- Q07
select market,n,net/n from v_bridge where market<>'All' and band='Night'
qualify rank() over(order by net/n)=1;
-- Q08
select sum((n>1)::int),count(*),avg((n>1)::int)*100 from v_people where n>0;
-- Q09
select band,sum(refund_p)*0.01,sum(gross_p)*0.01,100*sum(refund_p)/sum(gross_p)
from v_sales group by 1 order by 1 desc;
-- Q10
select sum(reps-1),sum(reps),count(*) from (select count(*) reps from orders group by order_id);
-- Q11
select sum((source_system='legacy_pos')::int),count(*) from orders;
-- Q12
with g as (
    select sum(n) filter(arm='free_delivery') f, sum((arm='free_delivery')::int) nf,
           sum(n) filter(arm='control') c, sum((arm='control')::int) nc from v_people
)
select f,nf,f/nf,c,nc,c/nc,100*(f*nc-c*nf)/(c*nf) from g;
