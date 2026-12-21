-- One period is the whole launch, a named week or a single local day.
-- Build distinct customer counts WITHIN each period and band before dropping IDs.
-- Every customer belongs to one city and arm, checked by the exporter.
with buyer as (
    select customer_id, city, experiment_group,
           coalesce(band,'All') band_key,
           case when grouping(order_date)=0 then 'D'||order_date::varchar
                when grouping(week_start)=0 then 'W'||week_start::varchar
                else 'All' end period_key,
           count(*) n, sum(gmv) sales, sum(cm) margin, countif(on_time) timely,
           sum(allocated) fixed_cost
    from launch_fact
    group by customer_id, city, experiment_group, cube(band),
             grouping sets ((),(week_start),(order_date))
)
select coalesce(city,'All') city_key, band_key, period_key,
       coalesce(experiment_group,'All') arm_key, sum(n) orders,
       sum(sales) gmv, round(sum(margin),6) contribution, sum(timely) on_time,
       count(*) buyers, countif(n>=2) repeat_buyers, round(sum(fixed_cost),6) fixed_cost
from buyer
group by band_key, period_key, cube(city,experiment_group)
order by 1,2,3,4;
