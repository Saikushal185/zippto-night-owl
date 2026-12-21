select count(*)-count(distinct order_id) as duplicates,
       count(*) as raw_rows, count(distinct order_id) as unique_ids
from orders;
