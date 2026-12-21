-- Assignment is the population. The outcome join must preserve nonbuyers.
create table roster as
select a.customer_id, a.experiment_group arm, a.assigned_at::date assigned,
       c.city, launch()-c.signup_date::date tenure
from experiment_assignment a left join customers c using(customer_id);

create table baseline as
select r.customer_id, r.arm, r.city, r.tenure, count(f.order_id) pre_orders,
       coalesce(sum(f.gmv),0) pre_gmv
from roster r left join fact f on r.customer_id=f.customer_id and f.order_date<launch()
group by all;

create table user_week as
with calendar as (
    select i::int week_no, launch()+7*(i::int-1) week_start from range(1,9) t(i)
), night as (
    select * from launch_fact where band='Night'
)
select r.customer_id, r.arm, w.week_no, w.week_start, count(n.order_id) orders,
       coalesce(sum(n.gmv),0) gross,
       coalesce(sum(n.variable_cm),0) variable_cm,
       coalesce(sum(n.cm),0) allocated_cm,
       count(n.order_id) filter(where n.order_date>r.assigned) later_orders,
       coalesce(sum(n.variable_cm) filter(where n.order_date>r.assigned),0) later_cm
from roster r cross join calendar w
left join night n on n.customer_id=r.customer_id and n.week_start=w.week_start
                 and n.order_date>=r.assigned
group by all;

create table outcomes as
select customer_id, arm, sum(orders) orders, (sum(orders)>0)::int converted,
       sum(gross) gross, sum(variable_cm) variable_cm, sum(allocated_cm) allocated_cm,
       sum(later_orders) later_orders, sum(later_cm) later_cm,
       sum(if(week_no<=4,orders,0))/4 early, sum(if(week_no>4,orders,0))/4 late,
       late-early change_per_week
from user_week group by customer_id,arm;
