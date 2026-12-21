-- @Order identifiers
with u as (select order_id,
       count(*) n,
       count(distinct orders) versions,
       string_agg(distinct status,','
order by status) states,
       count(distinct is_test) flags
from orders
group by 1)
select n, versions, states, flags,
       count(*) ids
from u
group by all
order by 1,2,3;

-- @Statuses and signs
select status, is_test,
       count(*) n,
       count(distinct order_id) ids,
       countif(g<0) neg_gmv,
       countif(d<0) neg_disc,
       countif(fee<0) neg_fee,
       countif(d<>0) discounts,
       countif(fee<>0) fees,
       count(rider_id) riders,
       count(delivered_minutes) timings,
       min(g),
       max(g)
from o
group by all
order by 1,2;

-- @Timestamp diagnostics (app assumed IST)
select source_system, regexp_replace(created_at,'[0-9]','9','g') mask,
       count(*) n,
       min(created_at) example,
       min(local_ts),
       max(local_ts),
       count(*)-count(local_ts) failed
from o
group by all;

-- @Store city crosswalk
select o.city, s.city canonical,
       count(*) n,
       countif(c.city<>s.city) customer_diff,
       countif(r.city<>s.city) rider_diff
from o
left join stores s using(store_id)
left join customers c using(customer_id)
left join riders r using(rider_id)
group by all
order by 2,1;

-- @Foreign keys
select count(*) joined,
       countif(c.customer_id is null) missing_customer,
       countif(a.customer_id is null) missing_assignment,
       countif(s.store_id is null) missing_store,
       countif(o.rider_id is not null
  and r.rider_id is null) unknown_rider,
       countif(h.hour is null) missing_hour
from o
left join stores s using(store_id)
left join customers c using(customer_id)
left join riders r using(rider_id)
left join experiment_assignment a using(customer_id)
left join cost_rider_by_hour h on hour(o.local_ts)=h.hour::int;

-- @Customers and assignments
select experiment_group, assigned_at,
       count(*) n,
       count(c.customer_id) customers,
       min(signup_date),
       max(signup_date),
       countif(signup_date>assigned_at) signed_up_later
from customers c
full join experiment_assignment a using(customer_id)
group by all;

-- @Assignment coverage, unique users with raw events only
with users as (select customer_id,
       min(local_ts)::date first_record,
       max(local_ts)::date last_record,
       min(local_ts) filter(where is_test='False' and status='DELIVERED') any_delivery
from o
group by 1)
select experiment_group,
       count(*) assigned,
       countif(first_record is null) no_events,
       countif(any_delivery is null) no_real_delivery,
       countif(first_record<assigned_at::date) with_earlier_records,
       countif(first_record=assigned_at::date) first_same_day,
       countif(last_record<assigned_at::date) only_earlier
from experiment_assignment
left join users using(customer_id)
group by all;

-- @Night coverage (provisional clock, raw non-test deliveries)
select source_system, night_enabled,
       count(*) n,
       min(local_ts),
       max(local_ts),
       count(distinct local_ts::date) dates,
       count(distinct (store_id, local_ts::date)) store_dates
from o
join stores using(store_id)
where is_test='False' and status='DELIVERED' and hour(local_ts)<4
group by all;

-- @Program codes
select promo_code, status,
       count(*) n,
       countif(fee=0) no_fee,
       countif(d<>0) discounts
from o
group by all
order by 3 desc
limit 25;

-- @Stores
select city, night_enabled,
       count(*) n
from stores
group by all
order by 1,2;

-- @Hourly rates
select rider_cost_per_order,
       string_agg(hour,','
order by hour::int) hours_ist
from cost_rider_by_hour
group by all;

-- @Repeated key differences (number of IDs)
with pairs as (select *
from o
qualify count(*) over(partition by order_id)=2)
select count(*) id_count,
       countif(customer_id>1) customer_id,
       countif(store_id>1) store_id,
       countif(rider_id>1) rider_id,
       countif(city>1) city,
       countif(created_at>1) created_at,
       countif(source_system>1) source_system,
       countif(status>1) status,
       countif(gmv>1) gmv,
       countif(discount>1) discount,
       countif(delivery_fee>1) delivery_fee,
       countif(promo_code>1) promo_code,
       countif(promised_minutes>1) promised_minutes,
       countif(delivered_minutes>1) delivered_minutes,
       countif(is_test>1) is_test,
       countif(local_ts>1) local_ts
from (select order_id,
       count(distinct coalesce(customer_id::varchar,'?')) customer_id,
       count(distinct coalesce(store_id::varchar,'?')) store_id,
       count(distinct coalesce(rider_id::varchar,'?')) rider_id,
       count(distinct coalesce(city::varchar,'?')) city,
       count(distinct coalesce(created_at::varchar,'?')) created_at,
       count(distinct coalesce(source_system::varchar,'?')) source_system,
       count(distinct coalesce(status::varchar,'?')) status,
       count(distinct coalesce(gmv::varchar,'?')) gmv,
       count(distinct coalesce(discount::varchar,'?')) discount,
       count(distinct coalesce(delivery_fee::varchar,'?')) delivery_fee,
       count(distinct coalesce(promo_code::varchar,'?')) promo_code,
       count(distinct coalesce(promised_minutes::varchar,'?')) promised_minutes,
       count(distinct coalesce(delivered_minutes::varchar,'?')) delivered_minutes,
       count(distinct coalesce(is_test::varchar,'?')) is_test,
       count(distinct coalesce(local_ts::varchar,'?')) local_ts
from pairs
group by 1);

-- @Duplicate geometry
select status, is_test, source_system,
       count(*) n,
       count(distinct order_id) ids,
       count(distinct (order_id, customer_id, store_id, rider_id, city, created_at, source_system, status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test)) raw_versions
from o
group by all
order by 1,2,3;

-- @ID shapes
select status, regexp_replace(order_id,'[0-9]','9','g') mask,
       count(*) n
from o
group by all
order by 3 desc
limit 15;

-- @Customer and assignment gaps
select is_test,
       count(*) n,
       countif(c.customer_id is null) no_customer,
       countif(a.customer_id is null) no_group,
       countif(o.city<>s.city) city_diffs
from o
left join customers c using(customer_id)
left join experiment_assignment a using(customer_id)
join stores s using(store_id)
group by all;

-- @Refund timing
select status,
       min(local_ts),
       max(local_ts),
       countif(local_ts::date='2026-11-23') tail_rows,
       countif(hour(local_ts) in (4,5)) early_am,
       countif(d>g and g>0) disc_gt_gmv
from o
where is_test='False'
group by all;

-- @Night fee patterns (diagnostics, not effects)
select experiment_group, hour(local_ts)<4 night,
       count(*) raw_n,
       min(local_ts),
       max(local_ts),
       countif(fee=0) no_fee
from o
join experiment_assignment using(customer_id)
where status='DELIVERED' and is_test='False' and local_ts::date>=assigned_at::date
group by all;

-- @Raw delivery coverage per user including assignment day (date-based only)
with u as (select customer_id, experiment_group,
       count(order_id) filter(where local_ts::date>=assigned_at::date) post,
       count(order_id) filter(where local_ts::date>=assigned_at::date and hour(local_ts)<4) nights
from experiment_assignment
left join (from o
where status='DELIVERED' and is_test='False') using(customer_id)
group by 1,2)
select count(*) assigned,
       countif(post=0) none_post,
       countif(nights=0) none_night
from u;

-- @Refund candidate by suffix (distinct keys, never multiply records)
with x as (select distinct order_id, customer_id, store_id, rider_id, status, is_test, g, d, fee, local_ts
from o)
select t.status, t.is_test,
       count(*) n,
       countif(r.customer_id=t.customer_id
  and r.store_id=t.store_id
  and r.rider_id=t.rider_id) matched,
countif(-r.g=t.g) full_gmv,
       countif(-r.g=t.g-t.d) net,
       countif(-r.g>t.g-t.d) over_net,
countif(t.d>0) discounted,
       countif(t.fee>0) paid_fee,
       countif(r.local_ts=t.local_ts) same_ts,
       min(r.local_ts-t.local_ts) lag_min,
       max(r.local_ts-t.local_ts) lag_max,
       countif(r.local_ts::date<>t.local_ts::date) changed_day,
       countif((hour(r.local_ts)<4)<>(hour(t.local_ts)<4)) changed_band
from x r
left join x t on t.order_id=regexp_replace(r.order_id,'-R$','')
where r.status='REFUNDED'
group by all;

-- @Duplicate overlap
with u as (select order_id,
       count(*) n,
       count(distinct source_system) sources,
       count(distinct local_ts) clocks,
       count(distinct city) cities, any_value(is_test) flag
from o
group by 1)
select flag,
       countif(n=2) repeats,
       countif(sources=2) cross_source,
       countif(clocks>1) inconsistent,
       countif(cities=2) spelling,
       countif(cities=2 and sources=2) overlap_count
from u
group by all;

-- @Store night coverage and raw cutoffs
select status,
       min(local_ts),
       max(local_ts),
       count(distinct local_ts::date) dates,
       count(distinct (store_id, local_ts::date)) store_dates,
       countif(local_ts::date<'2026-09-28') early,
       countif(night_enabled='False') disabled
from o
join stores using(store_id)
where is_test='False' and hour(local_ts)<4
group by all;

-- @Refund cutoffs and post-assignment dates
select status,
       count(distinct local_ts::date) n_days,
       countif(local_ts::date<'2026-09-28') before_date,
       countif(local_ts::date='2026-09-28') same_date,
       countif(local_ts::date>'2026-09-28') later
from o
where is_test='False'
group by 1;

-- @Risk from matching refunds on raw rows
select count(*) joined_pairs,
       count(distinct r.order_id) refunds
from o r
join o t on t.order_id=regexp_replace(r.order_id,'-R$','')
where r.status='REFUNDED';

-- @Assignment-day timing sensitivity (unique users)
with u as (select customer_id,
       countif(local_ts::date=assigned_at::date and hour(local_ts)<4) first_night,
       countif(local_ts::date>assigned_at::date and hour(local_ts)<4) other_nights
from experiment_assignment
left join (from o
where status='DELIVERED' and is_test='False') using(customer_id)
group by 1)
select countif(first_night>0) day_one_buyers,
       countif(first_night>0 and other_nights=0) first_night_only
from u;

-- @Assignment coverage by group and customer city (roster only)
select city, experiment_group,
       count(*) n
from customers
join experiment_assignment using(customer_id)
group by all
order by 1,2;

-- @Money precision and timing sanity
select countif(try_cast(gmv as double)<>g::double or try_cast(discount as double)<>d::double or try_cast(delivery_fee as double)<>fee::double) beyond_paise,
       countif(promised_minutes::double<=0) nonpos_promised,
       countif(delivered_minutes::double<=0) nonpos_delivered,
       countif(status='DELIVERED' and delivered_minutes is null) delivered_missing
from o;

-- @Independent cross-source offsets
with p as (select order_id,
       max(created_at::timestamp) filter(where source_system='app') a,
       max(try_strptime(created_at,'%Y-%m-%dT%H:%M:%SZ')) filter(where source_system='legacy_pos') b
from orders
group by 1)
select a-b as delta,
       count(*) n
from p
where a is not null and b is not null
group by 1;

-- @Store night potential fee anomaly, prelaunch and late coverage
select min(local_ts) filter(where fee=0) first_waiver,
       max(local_ts) filter(where fee=0) last_waiver,
       countif(fee=0 and local_ts::date<assigned_at::date) pre_zero
from o
join experiment_assignment using(customer_id)
where status='DELIVERED' and is_test='False';

-- @Raw total city variation and store flag match
select count(distinct o.city) raw_labels,
       countif(o.city<>s.city) label_diff,
       count(distinct s.city) store_cities
from o
join stores s using(store_id);

-- @Multiplicity of refund IDs by original order ID
with f as (select regexp_replace(order_id,'-R$','') root_id,
       count(distinct order_id) n
from o
where status='REFUNDED'
group by 1)
select max(n) max_refunds,
       countif(n>1) multiple
from f;
