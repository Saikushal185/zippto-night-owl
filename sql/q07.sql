select city, orders, per_order as cm_inr
from economics where band='Night' and city<>'All'
order by per_order, city limit 1;
