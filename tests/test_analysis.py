"""Small, data-free checks for the edge cases behind the Phase 2 reports."""
import unittest

import duckdb

from build import run_sql
from analysis.experiment import contrast, estimates


class Checks(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect(":memory:")

    def tearDown(self):
        self.db.close()

    def test_ratio_clusters_and_zeroes(self):
        # Customer-level totals. In treatment, AOV is 60 / 3, not (10+40)/2.
        self.db.execute("""create table outcomes as select * from (values
            ('free_delivery',2,20),('free_delivery',1,40),('free_delivery',0,0),
            ('control',1,30),('control',0,0),('control',0,0)) t(arm,orders,gross)""")
        a,b = estimates(self.db,"orders")
        self.assertAlmostEqual(a[0],1)
        self.assertAlmostEqual(b[0],1/3)
        self.assertAlmostEqual(a[1],1/3)
        self.assertAlmostEqual(b[1],1/9)
        self.assertAlmostEqual(contrast(a,b)[0],2/3)
        a,b = estimates(self.db,"gross","orders")
        self.assertAlmostEqual(a[0],20)
        self.assertAlmostEqual(b[0],30)
        self.assertAlmostEqual(a[1],400/3)
        self.assertEqual(contrast(a,a)[3],1)

    def test_assignment_preserves_nonbuyers(self):
        self.db.execute("""
            create macro launch() as date '2026-09-28';
            create table customers as select * from (values
                ('a','Test City','2026-08-01'), ('b','Test City','2026-08-02'))
                t(customer_id,city,signup_date);
            create table experiment_assignment as select * from (values
                ('a','free_delivery','2026-09-28'), ('b','control','2026-09-28'))
                t(customer_id,experiment_group,assigned_at);
            create table fact as select 'a' customer_id, 'example' order_id,
                launch() order_date, launch() week_start, 'Night' band,
                100 gmv, 15 variable_cm, -5 cm;
            create view launch_fact as from fact;
        """)
        run_sql(self.db, "04_experiment.sql")
        self.assertEqual(self.db.execute("select count(*) from user_week").fetchone()[0],16)
        rows = self.db.execute("""select customer_id,orders,converted,later_orders,variable_cm
                                  from outcomes order by customer_id""").fetchall()
        self.assertEqual(rows,[("a",1,1,0,15),("b",0,0,0,0)])


if __name__ == "__main__":
    unittest.main()
