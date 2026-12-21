select countif(ends_with(created_at,'Z')) as utc_rows, count(*) as raw_rows
from orders;
