"""Exercise the cohort and assignment denominators without using customer data."""
import unittest

import duckdb

from build import run_sql
from analysis.daytime import comparison


class DaytimeChecks(unittest.TestCase):
    def test_before_after_and_zeroes(self):
        with duckdb.connect() as db:
            db.execute("""
                create macro launch() as date '2026-09-28';
                create macro cutoff() as date '2026-11-23';
                create table roster as select * from (values
                  ('a','free_delivery','X'),('b','control','X'),
                  ('c','free_delivery','Y'),('d','control','Y')
                ) t(customer_id,arm,city);
                create table fact as select * from (values
                  ('one','a',launch()-56,'Day',10),
                  ('two','a',launch(),'Night',-5),
                  ('three','b',launch()+1,'Day',20),
                  ('four','b',launch()+2,'Night',5),
                  ('five','c',cutoff()-1,'Day',30),
                  ('excluded','d',cutoff(),'Night',5)
                ) t(order_id,customer_id,order_date,band,variable_cm)
            """)
            run_sql(db,"10_daytime.sql")
            self.assertEqual(db.execute("""select pre_day,post_day,post_night,later_all,all_cm
                from day_panel order by customer_id""").fetchall(),
                [(1,0,1,0,-5),(0,1,1,2,25),(0,1,0,1,30),(0,0,0,0,0)])
            self.assertEqual(comparison(db,"post_day",True)[:3],(.5,.5,0))
            self.assertEqual(comparison(db,"all_orders")[:3],(1,1,0))
            self.assertEqual(db.execute("select sum(users) from active_cohorts").fetchone()[0],3)
