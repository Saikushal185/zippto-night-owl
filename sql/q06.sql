select band, orders, contribution, per_order as cm_inr,
       before_refunds as pre_refund_inr, full_expense as full_expense_inr
from economics where city='All' order by band desc;
