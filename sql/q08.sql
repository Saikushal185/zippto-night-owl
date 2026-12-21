with buyers as (
    select customer_id, count(*) as nights
    from post where band='Night' group by customer_id
)
select countif(nights>=2) as repeat_buyers, count(*) as buyers,
       100.0*countif(nights>=2)/count(*) as repeat_pct
from buyers;
