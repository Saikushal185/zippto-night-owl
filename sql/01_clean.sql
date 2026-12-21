-- Raw tables remain intact. Naive app clocks align with UTC+05:30 on cross-source pairs.
create macro ist(src, stamp) as (
    case when src='legacy_pos'
         then try_strptime(stamp, '%Y-%m-%dT%H:%M:%SZ') + interval '330 minutes'
         when src='app' then try_strptime(stamp, '%Y-%m-%d %H:%M:%S') end
);
create macro period_of(t) as (case when hour(t)<4 then 'Night' else 'Day' end);
create macro launch() as date '2026-09-28';
create macro cutoff() as date '2026-11-23';

create table normalized as
select o.* exclude(city, gmv, discount, delivery_fee, is_test, promised_minutes, delivered_minutes),
       o.city raw_city, s.city, s.night_enabled::boolean enabled,
       ist(source_system, created_at) placed, is_test::boolean test_flag,
       gmv::decimal(16,2) gmv, discount::decimal(16,2) discount,
       delivery_fee::decimal(16,2) fee, promised_minutes::double promised,
       delivered_minutes::double elapsed,
       row_number() over(partition by order_id order by source_system, created_at, o.city) rn
from orders o left join stores s using(store_id);

-- Only representation differences are acceptable. build.py fails on conflicts.
create view conflicts as
select order_id from normalized group by order_id
having count(distinct (customer_id, store_id, rider_id, city, placed, status,
                        gmv, discount, fee, promo_code, promised, elapsed, test_flag)) > 1;
create table events as select * from normalized where rn=1 and not test_flag;

create table refunds as
select r.order_id refund_id, d.order_id, r.placed refund_time, -r.gmv refunded,
       r.placed::date <> d.placed::date changed_date,
       period_of(r.placed) <> period_of(d.placed) changed_band,
       -r.gmv > d.gmv-d.discount over_net
from events r left join events d
  on ends_with(r.order_id,'-R') and d.order_id=regexp_replace(r.order_id,'-R$','')
 and d.status='DELIVERED' and r.customer_id=d.customer_id
 and r.store_id=d.store_id and r.rider_id=d.rider_id and r.placed>=d.placed
where r.status='REFUNDED';

create table deliveries as
select d.order_id, d.customer_id, d.store_id, d.city, d.enabled, d.placed,
       d.placed::date order_date, date_trunc('week', d.placed)::date week_start,
       hour(d.placed) hr, period_of(d.placed) band, d.elapsed<=d.promised on_time,
       d.gmv, d.discount, d.fee, coalesce(r.refunded,0) refunded,
       d.gmv-coalesce(r.refunded,0) net_gmv, a.experiment_group
from events d left join (select order_id, sum(refunded) refunded from refunds group by 1) r
  using(order_id)
left join experiment_assignment a using(customer_id)
where d.status='DELIVERED';

create view post as select * from deliveries where order_date>=launch() and order_date<cutoff();
