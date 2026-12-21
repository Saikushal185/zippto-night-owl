select band, sum(refunded) as refunded_inr, sum(gmv) as gross_inr,
       100.0*sum(refunded)/sum(gmv) as refund_pct
from post group by band order by band desc;
