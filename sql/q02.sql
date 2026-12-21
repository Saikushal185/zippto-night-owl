select dense_rank() over(order by sum(net_gmv) desc) as city_rank,
       city, sum(net_gmv) as net_gmv_inr
from post group by city order by city_rank, city;
