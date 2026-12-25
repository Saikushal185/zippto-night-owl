"""Two-sample inference with the assigned customer as the independent unit."""
from math import erfc, exp, log, sqrt
from pathlib import Path

Z = 1.959963984540054


def ptext(p):
    return "<0.0001" if p < .0001 else f"{p:.4f}"


def contrast(free, control):
    # Each pair contains the group estimate and estimated variance of that estimate.
    diff = free[0] - control[0]
    se = sqrt(free[1] + control[1])
    p = erfc(abs(diff) / (se * sqrt(2))) if se else float(diff == 0)
    return diff, diff - Z * se, diff + Z * se, p


def estimates(db, numerator, denominator="1", source="outcomes"):
    # Delta method for a ratio of totals. For a constant denominator this
    # reduces to sample variance of the user outcome divided by group size.
    data = db.execute(f"""
        with v as (
            select arm, ({numerator})::double y, ({denominator})::double x from {source}
        ), means as (
            select arm, avg(y)/avg(x) est, avg(x) xbar from v group by arm
        )
        select arm, est, var_samp(y-est*x)/(count(*)*xbar*xbar)
        from v join means using(arm) group by arm, est, xbar
    """).fetchall()
    arms = {arm:(m,v) for arm,m,v in data}
    return arms["free_delivery"], arms["control"]


def experiment(db, table, require):
    sql = Path(__file__).resolve().parents[1] / "sql"
    db.execute((sql / "04_experiment.sql").read_text(encoding="utf-8-sig"))
    def one(query):
        return db.execute(query).fetchone()

    n, distinct, nf, nc, invalid = one("""select count(*), count(distinct customer_id),
        countif(arm='free_delivery'), countif(arm='control'),
        countif(city is null or tenure<0 or assigned is null or assigned<>launch()) from roster""")
    require(n == distinct == nf+nc == one("select count(*) from customers")[0] and invalid == 0,
            "one valid assignment per customer on launch date")
    require(one("select count(*),count(distinct (customer_id,week_no)) from user_week") == (8*n,8*n),
            "one row per assigned user per week")
    require(one("select count(*),count(distinct customer_id) from outcomes") == (n,n), "outcome grain")
    require(one("""select count(*) from launch_fact f join roster r using(customer_id)
                   where f.placed<r.assigned""")[0] == 0, "no earlier outcomes")
    require(one("""select sum(orders),sum(gross),sum(variable_cm),sum(converted) from outcomes""") ==
            one("""select count(*),sum(gmv),sum(variable_cm),count(distinct customer_id)
                   from launch_fact where band='Night'"""), "delivered totals by user")
    none = one("select count(*) from outcomes where orders=0")[0]
    require(none == one("""select count(*) from roster anti join
                           (select * from post where band='Night') using(customer_id)""")[0],
            "zero-order users retained")
    require(one("""select count(*) from launch_fact where band='Night'
                   and ((experiment_group='free_delivery')<>(fee=0))""")[0] == 0,
            "observed night fees consistent with assignment")
    chi = (nf-nc)**2/n
    srm = erfc(sqrt(chi/2))
    balance = []
    for title, expr in [("Pre-launch orders","pre_orders"),("Pre-launch GMV ₹","pre_gmv"),
                        ("Tenure in days","tenure"),("Any prior delivery %","100*(pre_orders>0)::int"),
                        *[(city+" %", f"100*(city='{city}')::int") for city in
                          ("Bengaluru","Gurugram","Hyderabad","Mumbai")]]:
        (a,v),(b,w) = estimates(db,expr,source="baseline")
        smd = (a-b)/sqrt((v*nf+w*nc)/2)
        balance.append((title,f"{a:,.3f}",f"{b:,.3f}",f"{smd:+.4f}"))

    def row(label, pair, digits=4):
        a,b = pair
        effect,lo,hi,p = contrast(a,b)
        return [label, f"{a[0]:.{digits}f}", f"{b[0]:.{digits}f}", f"{effect:+.{digits}f}",
                f"[{lo:+.{digits}f}, {hi:+.{digits}f}]", ptext(p)]

    freq = estimates(db,"orders")
    margin = estimates(db,"variable_cm")
    conversion = estimates(db,"100*converted")
    metrics = [
        row("Conversion % (Δ pp)",conversion,3),
        row("Orders / assigned user",freq,6),
        row("AOV ₹ / order",estimates(db,"gross","orders"),2),
        row("CM before store ₹ / user",margin,3),
        row("CM before store ₹ / order",estimates(db,"variable_cm","orders"),2),
        row("Allocated CM ₹ / user",estimates(db,"allocated_cm"),3),
        row("Allocated CM ₹ / order",estimates(db,"allocated_cm","orders"),2),
    ]
    q12 = one((sql / "q12.sql").read_text(encoding="utf-8-sig"))
    require(abs(freq[0][0]-q12[2]) < 1e-9 and abs(freq[1][0]-q12[5]) < 1e-9,
        "M4 agrees with Q12")
    ratio = freq[0][0]/freq[1][0]
    se_log = sqrt(sum(v/(m*m) for m,v in freq))
    lower,upper = [100*(exp(log(ratio)+i*Z*se_log)-1) for i in (-1,1)]
    headers = ["Night outcome","Free","Control","Δ","95% CI for Δ","p"]
    weekly = []
    for week in range(1,9):
        src = f"user_week where week_no={week}"
        start = one("select min(week_start) from "+src)[0]
        pair = estimates(db,"orders",source=src)
        weekly.append(row(f"W{week} · {start:%d %b}", pair,5) + [ptext(min(1,8*contrast(*pair)[3]))])
    first,last,change = [estimates(db,col) for col in ("early","late","change_per_week")]
    require(all(abs((a[0]+b[0])*4-c[0])<1e-10 for a,b,c in zip(first,last,freq)), "weekly means")
    windows = [row("Weeks 1–4 per week",first,5),row("Weeks 5–8 per week",last,5),
               row("Late minus early",change,5)]
    sensitivity = [row("Conversion % (Δ pp)",estimates(db,"100*(later_orders>0)::int"),3),
                   row("Orders / assigned user",estimates(db,"later_orders"),6),
                   row("CM before store ₹ / user",estimates(db,"later_cm"),3)]
    return f"""# M4 · What the night fee waiver changed

**The waiver lifted night orders per assigned user by {100*(ratio-1):.2f}% but reduced contribution before store costs by ₹{-contrast(*margin)[0]:.2f} per assigned user.** The confidence intervals for conversion and average order value include zero. The evidence weighs against a blanket waiver on observed night economics.

Eight weeks from 28 September through 22 November 2026 IST. Every difference is free delivery minus control. The randomized unit is a customer. The [SQL](../sql/04_experiment.sql) retains every assigned customer, including {none:,} who placed no delivered night order.

## Effects across eight weeks

{table(headers,metrics)}

Relative order lift was **{100*(ratio-1):+.2f}%** (95% CI {lower:+.2f}% to {upper:+.2f}%, log ratio method). Absolute frequency is the primary Q12 comparison. Conversion is at least one night delivery and its difference is in percentage points. Frequency counts all delivered night orders per assigned customer.

AOV is original GMV divided by delivered orders. Both AOV and per-order margins reflect possible changes in who buys. For the waiver decision use total night contribution before common store costs divided by all assigned customers. The allocated rows distribute the same scheduled costs over observed demand, so a group generating more orders can absorb more overhead without increasing total fixed costs.

## Assignment and balance

There is no clear evidence of a sample ratio mismatch. The roster has {distinct:,} distinct users, {nf:,} free and {nc:,} control. The 50/50 split implies {n/2:,.0f} per arm. Pearson χ²(1) = {chi:.3f}, p = {srm:.4f}. Among delivered night orders, every fee in the waiver group was zero and every control fee was positive. Assignment defines treatment regardless of purchase.

{table(["Before launch","Free","Control","Standardized difference"],balance)}

Pre-launch measures cover 3 August through 27 September. Standardized differences divide the mean gap by the square root of the average arm variance. All absolute gaps are below 0.04 standard deviations. Small observed gaps cannot establish balance on unobserved characteristics. The roster has no service-area or exposure flag. These results estimate assignment effects assuming complete capture, not conversion conditional on seeing an offer.

## Does the lift fade?

Orders per assigned user per week, with the full original roster in every week. Weekly p-values also have a Bonferroni adjustment across the eight comparisons.

{table(["Week starting","Free","Control","Δ","95% CI","p","Adjusted p"],weekly)}

{table(["Orders per week",*headers[1:]],windows)}

The weekly effect shrank from {contrast(*first)[0]:.5f} to {contrast(*last)[0]:.5f} additional orders per assigned customer, a {100*(1-contrast(*last)[0]/contrast(*first)[0]):.1f}% decline. This is consistent with a novelty effect. The week 8 interval includes zero and small effects in either direction.

The last row compares each user’s later four-week average with their earlier average before comparing groups. That paired contrast accounts for repeat buyers. The waiver was still observed in the final week. These data cannot establish whether customers keep ordering once it ends.

## Assignment-day sensitivity

All assignments carry the date 28 September without an intraday time. No included delivery predates the assignment date. The main result includes launch day as required. The following check starts 29 September with the same denominator.

{table(headers,sensitivity)}

Dropping launch day leaves the direction and statistical interpretation unchanged for all three measures.

## Inference and limits

[Python inference](../analysis/experiment.py) uses two-sided large-sample tests and pointwise 95% normal intervals. For ratios, each user contributes their entire numerator Y and denominator X. In each arm estimate r = ΣY / ΣX and variance = sample variance of (Y − rX) / (n × mean(X)²). Sum arm variances for the difference. X is one for per-user measures and the order count for per-order measures. For allocated margins the intervals condition on realized store-night cost shares. Weekly estimates are correlated. The other outcomes and timing checks are exploratory and use unadjusted p-values.

Random assignment supports the waiver comparison under independent users, reliable capture and no material spillovers such as shared delivery congestion. It does not identify the effect of opening at night. Margins cover night orders only and use the [primary refund assumption](02-economics.md).
"""
