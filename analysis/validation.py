"""Phase 4 cross-checks. Read only aggregate results out of the in-memory session."""
from collections import defaultdict
from itertools import groupby, product
from math import fsum, isclose, sqrt
from pathlib import Path
import json
import re

from analysis.experiment import estimates, contrast

ROOT = Path(__file__).resolve().parents[1]


def verify_results(actual, reference, label):
    if len(actual) != len(reference):
        raise ValueError(f"{label} row count differs")
    for i, (row, check) in enumerate(zip(actual, reference)):
        for j, (a, b) in enumerate(zip(row, check, strict=True)):
            if a == b:
                continue
            if (a is None or b is None or isinstance(a, str) or isinstance(b, str)
                    or not isclose(a, b, rel_tol=0, abs_tol=0.00001)):
                raise ValueError(f"{label} mismatch at row {i+1}, column {j+1}")


def verify_answers(db):
    sql = ROOT / "sql"
    init, *queries = re.split(r"^-- Q\d{2}\n",
        (sql/"08_independent.sql").read_text(encoding="utf-8-sig"), flags=re.M)
    if len(queries) != 12:
        raise ValueError("Expected twelve independent queries")
    db.execute(init)
    if db.execute("select count(*)<>count(distinct order_id) from v_events").fetchone()[0]:
        raise ValueError("Reference business-key collapse left conflicting events")
    if db.execute("""select count(*) from (
        select customer_id from experiment_assignment
        group by customer_id having min(assigned_at::date)<>date '2026-09-28'
        or count(*)<>1 or count(assigned_at)<>1)""").fetchone()[0]:
        raise ValueError("Revisit assignment time and eligibility before release")
    for i, alt in enumerate(queries, 1):
        main = (sql/f"q{i:02}.sql").read_text(encoding="utf-8-sig")
        verify_results(db.execute(main).fetchall(),db.execute(alt).fetchall(), f"Q{i}")
    verify_results(db.execute("""select city,band,orders,contribution,per_order,before_refunds,full_expense
        from economics order by city,band""").fetchall(),
        db.execute("""select market,band,n,net,net/n,pre_refund/n,(pre_refund-refunded)/n
        from v_bridge order by market,band""").fetchall(), "M2 alternatives")
    print("Matched all columns in Q1-Q12 and all city/band margin scenarios.")


def verify_dashboard(db):
    # Visit one customer at a time. The first and second visits to a cell mark
    # one buyer and one repeater respectively, even across multiple weeks.
    cells = defaultdict(lambda: [0,0,0.0,0,0,0,0.0])
    rows = db.execute("""select customer_id,city,band,arm,
            'D'||dt::varchar,'W'||(dt-(isodow(dt)-1)::int)::varchar,
            gross_p, variable_margin-store_share, timely, store_share
        from v_sales order by customer_id,order_id""").fetchall()
    for _, orders in groupby(rows, key=lambda row:row[0]):
        seen = defaultdict(int)
        for _,city,band,arm,day,week,gmv,cm,timely,fixed in orders:
            for key in product((city,"All"),(band,"All"),(day,week,"All"),(arm,"All")):
                c = cells[key]
                c[0] += 1
                c[1] += gmv
                c[2] += cm
                c[3] += timely
                c[4] += seen[key] == 0
                c[5] += seen[key] == 1
                c[6] += fixed
                seen[key] += 1
    extract = json.loads((ROOT/"dashboard/aggregate.json").read_text(encoding="utf-8"))
    if extract["columns"] != ["city_key","band_key","period_key","arm_key","orders","gmv",
                              "contribution","on_time","buyers","repeat_buyers","fixed_cost"]:
        raise ValueError("Review changed dashboard schema")
    size = len(cells)
    for row in extract["rows"]:
        expected = cells.pop(tuple(row[:4]), None)
        if expected is None:
            raise ValueError("Unknown or duplicate dashboard key")
        expected[1] /= 100
        verify_results([row[4:]], [expected], "dashboard " + str(row[:4]))
    if cells:
        raise ValueError("Dashboard missing filter combinations")
    print(f"Verified all {size:,} dashboard rows independently.")
    return size


def jackknife(totals):
    # Delete one assigned user with all their orders. Ratios are recomputed
    # after each deletion. This independently checks the delta-method interval.
    n = len(totals)
    sy = fsum(y for y, _ in totals)
    sx = fsum(x for _, x in totals)
    leave_one_out = [(sy-y)/(sx-x) for y,x in totals]
    center = fsum(leave_one_out)/n
    variance = (n-1)/n * fsum((v-center)**2 for v in leave_one_out)
    return sy/sx, variance


def verify_experiment(db):
    # First compare the full customer-week panel, including all the zeros.
    differences = db.execute("""
        with history as (
            select customer_id, arm, ((dt-date '2026-09-28')//7)+1 week_no,
                   count(*) n, sum(gross_p) gross_p, sum(variable_margin) contribution
            from v_sales where band='Night' group by all
        ), checks as (
            select p.customer_id,p.arm,w.week_no,coalesce(h.n,0) n,
                   coalesce(h.gross_p,0)*0.01 gross, coalesce(h.contribution,0) contribution
            from v_people p cross join range(1,9) w(week_no)
            left join history h using(customer_id,arm,week_no)
        )
        select count(*) from checks c full join user_week u using(customer_id,arm,week_no)
        where c.n is distinct from u.orders or c.gross is distinct from u.gross
           or c.contribution is distinct from u.variable_cm
    """).fetchone()[0]
    if differences:
        raise ValueError("Independent customer-week panel differs")
    comparisons = []
    for label,y,x,ref_y,ref_x in [
        ("Conversion (pp)", "100*converted","1","100*(n>0)::int","1"),
        ("Night orders / user","orders","1","n","1"),
        ("AOV (INR)","gross","orders","gross","n"),
        ("Before store (INR / user)","variable_cm","1","contribution","1"),
        ("Before store (INR / order)","variable_cm","orders","contribution","n"),
        ("Allocated (INR / user)","allocated_cm","1","allocated","1"),
        ("Allocated (INR / order)","allocated_cm","orders","allocated","n"),
        ("Late minus early / week","change_per_week","1","(late_n-early_n)/4","1"),
    ]:
        primary = estimates(db,y,x)
        sample = [jackknife(db.execute(f"""select ({ref_y})::double,({ref_x})::double
                     from v_people where arm=?""",[arm]).fetchall())
                  for arm in ("free_delivery","control")]
        for (mean,var),(other,v) in zip(primary,sample):
            if abs(mean-other)>1e-8 or abs(sqrt(var/v)-1)>0.001:
                raise ValueError("Review estimate and SE for "+label)
        effect,lo,hi,p = contrast(*primary)
        delta = sample[0][0]-sample[1][0]
        half = 1.95996398454*sqrt(sample[0][1]+sample[1][1])
        if (lo<=0<=hi) != (delta-half<=0<=delta+half):
            raise ValueError("Inconsistent interval across methods")
        comparisons.append((label, f"{effect:+.5f}", f"[{lo:+.5f}, {hi:+.5f}]",
                            f"[{delta-half:+.5f}, {delta+half:+.5f}]"))
    # Does the economic decision change under other plausible refund policies?
    scenarios = []
    for name,extra in [("No reversal","0"),("Signed GMV","-0.22"),("Full expense","-1")]:
        arms = [jackknife(db.execute(f"""select (contribution+(0.22+({extra}))*refunded)::double,1
                from v_people where arm=?""", [arm]).fetchall()) for arm in ("free_delivery","control")]
        effect,lo,hi,_ = contrast(*arms)
        scenarios.append((name, f"{effect:+.2f}", f"[{lo:+.2f}, {hi:+.2f}]"))
    print("Verified all customer-weeks and eight user-level uncertainty estimates.")
    return comparisons, scenarios


def validate(db, table, save):
    verify_answers(db)
    size = verify_dashboard(db)
    compared, scenarios = verify_experiment(db)
    save("08-validation.md",f"""# Independent validation · Zippto Night Owl v1.1

All 12 answer queries agree with a second calculation from the source tables. This checks the implementation under the stated definitions. The organizers' scoring key was unavailable.

## What was checked

| Coverage | Independent method | Result |
|---|---|---|
| Q1, Q10, Q11 | Count distinct delivered originals and excess ID multiplicities. Compare UTC suffixes with the legacy source. | Match |
| Q2–5, Q9 | Read UTC offsets with Asia/Kolkata conversion. Use customer city, integer paise and original IDs joined to the refund suffix. | Match |
| Q6–7 | Subtract 56 nights of enabled store costs at city level. Check both bands and all refund scenarios before rounding. | Match |
| Q8, Q12 | Recount buyers on the complete assignment roster. Recalculate lift directly from group counts. | Match |
| Dashboard | Count each buyer's first and second order in every applicable filter combination. Recompute all seven underlying measures, including store costs. | {size:,} of {size:,} rows match |
| Experiment | Reconstruct each of the 336,000 assigned customer-weeks and compare order counts, GMV and contribution before store costs. | Match |

[Alternative SQL](../sql/08_independent.sql) and [comparison code](../analysis/validation.py) run during the build. Counts and category labels must agree. Numeric comparisons allow an absolute difference of 0.00001 for floating-point arithmetic and the six-decimal dashboard export.

## User-level uncertainty

Differences are free delivery minus control. The alternative interval deletes one assigned customer at a time within each arm and recalculates the complete ratio. The comparison uses the same normal critical value. All standard errors agreed within 0.1% and every interval gave the same conclusion about zero.

{table(["Measure","Effect","M4 95% interval","Jackknife 95% interval"],compared)}

Each retained or deleted customer carries their full order history. Allocated effects condition on observed store-cost shares. They describe accounting allocations and cannot measure incremental fixed costs. The before-store result per assigned user is the relevant waiver comparison if store schedules stay fixed.

## Does refund funding change the waiver decision?

{table(["Policy","Night contribution effect in INR per assigned user before store costs","95% interval"],scenarios)}

The estimated effect remains negative under all three assumptions. The primary method treats negative GMV as a merchandise reversal. Finance still needs to establish actual funding. A customer may place no orders and must still enter the experiment denominator.

## What remains uncertain

- Assignment is date-only. The [timing sensitivity](04-experiment.md) excludes day one. Balance checks cannot rule out unobserved differences or spillovers between customers.
- The weekly decline is consistent with novelty. Continued incentives and missing post-offer observations preclude a lasting habit claim.
- The waiver was randomized. The launch was observational. Allocated losses do not equal avoidable cash savings. Daytime substitution is outside this validation.
- [AI review](07-ai-judgment.md) records the automated correction. Public access and signed-out hosted checks are separate release steps.
""")
