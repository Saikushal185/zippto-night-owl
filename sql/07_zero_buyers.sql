-- The old diagnostic returned NULL for a customer with no deliveries in any week.
-- Audit the error independently with an anti-join and a delivery-to-roster join.
with per_user as (
    select a.customer_id,
           countif(d.order_date >= launch()) old_any,
           countif(d.order_date >= launch() and d.band='Night') old_night,
           count(d.order_id) filter(where d.order_date >= launch()) corrected_any,
           count(d.order_id) filter(where d.order_date >= launch() and d.band='Night') corrected_night
    from experiment_assignment a left join deliveries d using(customer_id)
    group by a.customer_id
)
select count(*) assigned,
       countif(old_night is null) omitted,
       countif(old_any=0) old_no_delivery,
       countif(corrected_any=0) no_delivery,
       countif(old_night=0) old_no_night,
       countif(corrected_night=0) no_night,
       countif(corrected_night>0) night_buyers,
       (select count(*) from experiment_assignment anti join
           (select * from post where band='Night') using(customer_id)) independent_no_night
from per_user;
