-- Full eight weeks before and after launch. The cohort label is defined AFTER launch.
-- A left join retains users with no daytime deliveries (including never-buyers).
create table day_panel as
select r.customer_id, r.arm, r.city,
       count(f.order_id) filter (where f.order_date<launch() and f.band='Day') pre_day,
       count(f.order_id) filter (where f.order_date>=launch() and f.band='Day') post_day,
       count(f.order_id) filter (where f.order_date>=launch() and f.band='Night') post_night,
       count(f.order_id) filter (where f.order_date>launch() and f.band='Day') later_day,
       count(f.order_id) filter (where f.order_date>launch()) later_all,
       coalesce(sum(f.variable_cm) filter (where f.order_date>=launch() and f.band='Day'),0) day_cm,
       coalesce(sum(f.variable_cm) filter (where f.order_date>=launch() and f.band='Night'),0) night_cm,
       coalesce(sum(f.variable_cm) filter (where f.order_date>launch()),0) later_cm,
       post_day-pre_day day_change,
       post_day+post_night all_orders,
       day_cm+night_cm all_cm,
       if(post_night>0,'Night buyer','No night order') cohort
from roster r left join fact f
  on f.customer_id=r.customer_id and f.order_date>=launch()-56 and f.order_date<cutoff()
group by r.customer_id,r.arm,r.city;

create view day_cohorts as
select coalesce(city,'All') market, cohort, count(*) users,
       countif(post_day>0) day_buyers, sum(post_day) deliveries,
       avg(pre_day) pre_mean, avg(post_day) post_mean, avg(day_change) mean_change
from day_panel group by cohort,cube(city);

-- A different question: what happened to people who bought in either band?
-- This conditions on buying, so do not use this restriction for randomized effects.
create view active_cohorts as
select cohort, count(*) users, avg(post_day) mean_orders
from day_panel where all_orders>0 group by cohort;
