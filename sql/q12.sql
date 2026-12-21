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
