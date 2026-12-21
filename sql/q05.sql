select band, countif(on_time) as within_promise, count(*) as orders,
       100.0*countif(on_time)/count(*) as on_time_pct
from post group by band order by band desc;
