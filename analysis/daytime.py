"""Bonus 1. Separate voluntary night buying from randomized fee assignment."""
from pathlib import Path
from math import isclose

from analysis.experiment import contrast, estimates, ptext

ROOT = Path(__file__).resolve().parents[1]


def comparison(db, field, by_cohort=False):
    if by_cohort:
        pair = db.execute(f"""
            select avg({field}), var_samp({field})/count(*)
            from day_panel group by cohort order by cohort='Night buyer' desc
        """).fetchall()
    else:
        pair = estimates(db, field, source="day_panel")
    return pair[0][0], pair[1][0], *contrast(*pair)


def display(label, stats, digits=4):
    a,b,e,lo,hi,p = stats
    return (label,f"{a:.{digits}f}",f"{b:.{digits}f}",f"{e:+.{digits}f}",
            f"[{lo:+.{digits}f}, {hi:+.{digits}f}]",ptext(p))


def validate_panel(db, require):
    require(db.execute("""select count(*) = count(distinct customer_id)
          and count(*) = (select count(*) from experiment_assignment)
          and sum(post_day) = (select count(*) from launch_fact where band='Day')
          and sum(all_orders) = (select count(*) from launch_fact)
          and sum(all_cm) = (select sum(variable_cm) from launch_fact)
          and sum(pre_day) = (select count(*) from fact where order_date<launch() and band='Day')
          from day_panel""").fetchone()[0], "daytime roster, volumes and money")
    # Independent source reconstruction from the Phase 4 review.
    require(db.execute("""
        with rebuilt as (
            select customer_id, count(*) n, sum(variable_margin) cash
            from v_sales where band='Day' group by 1
        )
        select count(*) from day_panel p
        full join outcomes o using(customer_id)
        full join rebuilt d using(customer_id)
        where p.arm is distinct from o.arm or p.customer_id is null or o.customer_id is null
           or p.post_day<>coalesce(d.n,0) or p.day_cm<>coalesce(d.cash,0)
           or p.post_night<>o.orders or p.night_cm<>o.variable_cm
    """).fetchone()[0]==0, "per-user daytime reconstruction and night agreement")


def daytime(db, table, save, require):
    db.execute((ROOT/"sql/10_daytime.sql").read_text(encoding="utf-8-sig"))
    validate_panel(db, require)
    co = db.execute("from day_cohorts order by market,cohort").fetchall()
    buyers,others = co[:2]
    active = db.execute("from active_cohorts order by cohort").fetchall()
    before,after,change = [comparison(db,v,True) for v in ("pre_day","post_day","day_change")]
    cols = ("post_day","post_night","all_orders","day_cm","night_cm","all_cm",
            "day_change","later_day","later_all","later_cm")
    metrics = {field:comparison(db,field) for field in cols}
    for i in range(3):
        for suffix in ("orders","cm"):
            names = ("post_day","post_night") if suffix=="orders" else ("day_cm","night_cm")
            require(isclose(sum(metrics[k][i] for k in names),metrics["all_"+suffix][i],abs_tol=1e-8),
                    "combined effect equals daytime plus night")
    require(after[3]<0<after[4] and metrics["post_day"][3]<0<metrics["post_day"][4]
            and metrics["all_orders"][3]>0 and metrics["all_cm"][4]<0,
            "daytime interpretation requires review")
    groups = table(["After-launch group","Assigned users","Day buyers","Day orders","Day buyer share"],
        [(r[1],f"{r[2]:,}",f"{r[3]:,}",f"{r[4]:,}",f"{r[3]/r[2]:.2%}") for r in co[:2]])
    header = ["Day orders per user","Night buyer","No night order","Gap","95% CI for gap","p"]
    paired = table(header,[display("Before launch",before),display("After launch",after),
                           display("After minus before",change)])
    city_rows=[]
    for a,b in zip(co[2::2],co[3::2],strict=True):
        require(a[0]==b[0] and a[1]=="Night buyer", "city cohort ordering")
        city_rows.append([a[0],f"{a[2]:,}",f"{b[2]:,}",f"{a[6]:.3f}",f"{b[6]:.3f}",f"{a[6]-b[6]:+.3f}"])
    cities=table(["City","Night users","Other users","Night users’ day mean","Others’ day mean","Gap"],city_rows)
    labels = ["Day orders","Night orders","All orders","Day contribution ₹","Night contribution ₹","All contribution ₹",
              "Day change vs prior 8 weeks","Day orders from 29 Sep","All orders from 29 Sep","All contribution ₹ from 29 Sep"]
    rows=[display(label,metrics[field],2 if "₹" in label else 4) for label,field in zip(labels,cols,strict=True)]
    split=db.execute("select countif(arm='free_delivery'),countif(arm='control') from day_panel").fetchone()
    arm_header=["Per assigned user",f"Free ({split[0]:,})",f"Control ({split[1]:,})","Effect","95% CI","p"]
    day,night,total = (metrics[k][2] for k in ("day_cm","night_cm","all_cm"))
    inactive=others[2]-active[1][1]
    save("10-daytime.md",f"""# Do night buyers order more during the day?

**There is no clear daytime advantage.** Over the eight launch weeks night buyers placed {after[0]:.3f} daytime orders each versus {after[1]:.3f} among everyone else. The estimated gap was {after[2]:+.4f} orders per person, with a 95% interval from {after[3]:+.4f} to {after[4]:+.4f}.

**The waiver brought additional orders but lower contribution.** Across day and night together, the randomized waiver added {metrics['all_orders'][2]:.3f} orders per assigned user and reduced contribution before store costs by ₹{-total:.2f} per user. Daytime spillover does not overturn the recommendation to end the blanket waiver.

## Compare behavior first

The same customers are observed from 3 August through 27 September and from 28 September through 22 November 2026. Day spans 04:00 to midnight IST. Night buyers have at least one delivered night order after launch. Everyone assigned remains in the comparison, even with zero orders. Cohort membership is determined by later purchases.

{groups}

{paired}

Users who eventually bought at night already had a small daytime lead before launch. The change row first subtracts each customer’s earlier count from their later count. Neither the after-launch gap nor the difference in changes establishes that access to night delivery displaced a daytime purchase. All cities launched together.

### Why the comparison group matters

Restricting both groups to customers who bought at least once after launch leaves {active[0][1]:,} night buyers at {active[0][2]:.3f} day orders and {active[1][1]:,} day-only buyers at {active[1][2]:.3f}. That restriction removes {inactive:,} inactive users solely from the comparison group. Every day-only buyer must have a day order, while a night buyer can have zero. This explains why that comparison looks different.

{cities}

City values describe local customer mixes. Treat small local differences as exploratory.

## What did randomized fee assignment change?

The treatment is the offer of free night delivery. The comparison uses free minus control across the original roster. Each customer contributes a single total, preserving repeated orders. The day and night counts sum to all deliveries. Contribution deducts discounts, linked refunds, rider costs and packaging consistently with [M2](02-economics.md). Common fixed store costs do not change when the same shifts run in both scenarios.

{table(arm_header,rows[:6])}

The daytime effect on orders spans a small decrease and an increase. The positive interval for combined orders weighs against complete one-for-one switching under the waiver. It cannot establish the effect of the night launch itself. The estimated daytime contribution gain of ₹{day:.2f} is uncertain and smaller than the night loss of ₹{-night:.2f}. The combined effect is estimated directly on each user’s sum, so its uncertainty includes the relationship between day and night spending.

### Timing checks

{table(arm_header,rows[6:])}

The change measure uses both full periods. The remaining checks drop launch day because the assignment data gives no intraday time. All retain the same denominators.

## Interpretation and checks

Intervals use two-sided normal approximations with separate customer-level sample variances in each group. These exploratory comparisons are unadjusted for multiple tests. The randomized interpretation assumes complete outcome capture and no interference such as shared rider congestion. Longer-term behavior after withdrawal remains unobserved.

[SQL panel](../sql/10_daytime.sql) · [Estimation and reconciliation](../analysis/daytime.py) · [Night-only experiment](04-experiment.md) · [Independent source reconstruction](../sql/08_independent.sql)

The build checks one row per assigned user, pre/post volume, contribution, each user’s day totals against independently reconstructed deliveries, and night totals against M4.
""")
