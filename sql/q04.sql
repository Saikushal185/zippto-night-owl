select band, sum(gmv) as gross_inr, count(*) as orders,
       sum(gmv)/count(*) as aov_inr
from post group by band order by band desc;
