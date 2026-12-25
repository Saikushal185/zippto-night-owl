"""Rebuild aggregate reports in a single in-memory DuckDB session."""
import contextlib
import io
import os
import sys
from pathlib import Path

import duckdb
from inspect_phase1 import DEFAULT_DIR, ROOT, inspect_archive

REPORTS = ROOT / "reports"


def run_sql(db, name):
    db.execute((ROOT / "sql" / name).read_text(encoding="utf-8-sig"))


def scalar(db, sql):
    return db.execute(sql).fetchone()[0]


def require(ok, label):
    if not ok:
        raise ValueError("Validation failed: " + label)


def table(headers, rows):
    def row(cells):
        return "| " + " | ".join(map(str, cells)) + " |"
    return "\n".join([row(headers), row(["---"] * len(headers)), *map(row, rows)])


def save(name, content):
    (REPORTS / name).write_text(content.strip() + "\n", encoding="utf-8", newline="\n")
    print("Verified and wrote", name)


def audit(db):
    run_sql(db, "01_clean.sql")
    def count(source):
        return scalar(db, "select count(*) from " + source)

    for src in ["stores group by store_id having count(*)<>1",
                "experiment_assignment group by customer_id having count(*)<>1",
                "customers group by customer_id having count(*)<>1"]:
        require(not db.execute("select 1 from " + src).fetchall(), src)
    for invalid in [
        "normalized where placed is null or city is null or order_id is null or test_flag is null",
        "conflicts", "refunds where order_id is null or refunded<=0",
        "events where status='REFUNDED' and (fee<>0 or discount<>0 or gmv>=0)",
        "deliveries where on_time is null or experiment_group is null or gmv<=0",
        "deliveries where band='Night' and (not enabled or order_date<launch())",
        "deliveries where order_date<date '2026-08-03' or order_date>=cutoff()",
    ]:
        require(count(invalid) == 0, invalid)
    require(scalar(db, """select bool_and(period_of(ist('legacy_pos', stamp))=expected
                 and ist('legacy_pos',stamp)::date=dt::date)
        from (values ('2026-09-27T18:29:59Z','Day','2026-09-27'),
                     ('2026-09-27T18:30:00Z','Night','2026-09-28'),
                     ('2026-09-27T22:29:59Z','Night','2026-09-28'),
                     ('2026-09-27T22:30:00Z','Day','2026-09-28')) t(stamp,expected,dt)"""),
            "IST midnight and 04:00 boundaries")
    n = count("orders")
    dup = count("normalized where rn>1")
    tests = count("normalized where test_flag")
    overlap = count("normalized where test_flag and rn>1")
    unique = n - dup
    active = count("events")
    cancelled = count("events where status='CANCELLED'")
    signed = count("refunds")
    delivered = count("deliveries")
    require(n == count("normalized") and unique == scalar(db, "select count(distinct order_id) from orders"),
            "raw to distinct reconciliation")
    require(unique-tests+overlap == active == delivered+signed+cancelled, "event reconciliation")
    require(delivered == scalar(db, "select count(distinct order_id) from deliveries"), "order grain")
    require(scalar(db, """select (select sum(net_gmv) from deliveries) =
                           (select sum(gmv) from events where status<>'CANCELLED')
                      and (select sum(refunded) from deliveries) = (select sum(refunded) from refunds)"""),
            "signed refund and net GMV reconciliation")
    utc = count("orders where ends_with(created_at,'Z')")
    aliases = count("normalized where raw_city<>city")
    moved = count("refunds where changed_band")
    excess = count("refunds where over_net")
    steps = [
        ("UTC timestamp ends in Z", utc, "Add 05:30 before deriving local dates and bands", n, n),
        ("City differs from store city", aliases, "Map by store ID and keep the raw label", n, n),
        ("Extra row for the same order_id", dup, "Verify agreement after normalization and retain one", n, unique),
        ("is_test is true on retained ID", tests-overlap, "Exclude from production", unique, active),
        ("Status CANCELLED", cancelled, "Retain only in the event audit", active, active-cancelled),
        ("Status REFUNDED with negative GMV", signed, "Attach to original delivery by stripping -R", active-cancelled, delivered),
        ("Refund crosses time band", moved, "Use original placement time", delivered, delivered),
        ("Refund exceeds GMV less discount", excess, "Keep uncapped and test funding assumptions", delivered, delivered),
    ]
    save("01-audit.md", f"""# M1 · From raw records to deliveries

**{delivered:,} unique deliveries** across 16 weeks. The [cleaning SQL](../sql/01_clean.sql) retains the source tables in memory. Before and after counts track records, while affected counts can overlap.

{table(["Detection rule", "Affected", "Action", "Before", "After"], [(a,f"{b:,}",c,f"{d:,}",f"{e:,}") for a,b,c,d,e in steps])}

Of {tests:,} raw test rows, {overlap:,} were already removed as duplicate copies. Filtering tests first would leave {dup-overlap:,} duplicates. The final delivery count is identical. City and timestamp edits can apply to the same row.

App timestamps use IST. Cross-source pairs support this interpretation in the [source review](../docs/inspection/source-review.md). UTC stamps use Z. Unparseable clocks, conflicting IDs and unmatched refunds halt the build. The latest refund tail stays linked even if its posting date falls outside the order window.

{count("refunds where changed_date"):,} refunds crossed a date boundary. No refunds were unmatched. Net GMV reconciled to the signed sum of non-cancelled production events. Every delivered ID had a promised and actual time, and an assignment. See [validation checks](../build.py).
""")


def economics(db, archive):
    import json
    import zipfile
    with zipfile.ZipFile(archive) as z:
        cfg = json.loads(z.read("cost_sheet.json"))
    db.execute("""create table costs as select ?::decimal(6,4) goods_rate,
                  ?::decimal(10,2) packaging, ?::decimal(10,2) fixed_cost""",
               [cfg["gross_margin_on_goods"], cfg["packaging_cost_per_order"],
                cfg["night_store_cost_per_store_per_night_inr"]])
    run_sql(db, "02_margin.sql")
    checks = {
        "24 unique rates": "select count(*)=24 and count(distinct hour::int)=24 from cost_rider_by_hour",
        "fact grain": """select count(*)=count(distinct order_id) and count(*)=(select count(*) from deliveries)
                         and count(cm)=count(*) and count(rider)=count(*) from fact""",
        "calendar coverage": """select count(*)=(cutoff()-launch())*(select count(*) from stores where night_enabled::boolean)
                                  and sum(n)=(select count(*) from post where band='Night') from store_nights""",
        "calendar charges": """select abs(sum(allocated)-(select sum(fixed_cost) from store_nights))<0.005
                                and sum(units)=(select count(*) from post) from ledger""",
        "allocation per active store": """select count(*)=0 from (
            select f.store_id, f.order_date from launch_fact f join store_nights s using(store_id, order_date)
            where f.band='Night' group by 1,2 having abs(sum(allocated)-max(s.fixed_cost))>=0.005)""",
        "daily margin bridge": """select count(*)=0 from (
            select order_date, city, band from ledger group by all
            having abs(sum(cm)-((sum(gmv)-sum(refunded)-sum(discount))*(select goods_rate from costs)
                   +sum(fee)-sum(rider)-sum(packaging)-sum(allocated)))>=0.005)""",
        "day cost": "select sum(allocated)=0 from ledger where band='Day'",
    }
    for label, query in checks.items():
        require(scalar(db, query), label)
    # Inject an empty store-night inside a rolled-back transaction to exercise the ledger.
    db.execute("begin")
    before = db.execute("select sum(units), sum(cm) from ledger").fetchone()
    db.execute("insert into store_nights select 'fixture','Fixture',launch(),0,fixed_cost from costs")
    after = db.execute("select sum(units), sum(cm) from ledger").fetchone()
    db.execute("rollback")
    require(before[0] == after[0] and abs(before[1]-after[1]-cfg["night_store_cost_per_store_per_night_inr"])<0.005,
            "empty store-night charge")
    rows = db.execute("select * from economics order by city, band desc").fetchall()
    def money(value):
        return f"{value:,.2f}" if value is not None else "—"
    summary = table(["City", "Band", "Orders", "Total CM ₹", "CM/order ₹", "Before fixed/order ₹"],
                    [(r[0],r[1],f"{r[2]:,}",money(r[12]),money(r[13]),money(float(r[11])/r[2])) for r in rows])
    labels = ["Original GMV", "Refunds (subtract)", "Discounts (subtract)", "Delivery fees (add)",
              "Net revenue", "Rider", "Packaging", "Store", "CM before store", "Contribution"]
    night, day = rows[:2]
    require(night[:2] == ("All","Night") and day[:2] == ("All","Day"), "band summary")
    bridge = table(["Component", "Night ₹", "Day ₹"], [(label,money(night[i]),money(day[i]))
                   for i,label in enumerate(labels,3)])
    scenarios = table(["City", "Before refunds", "Signed GMV", "Full refund expense", "Uniform network allocation"],
        [(r[0],money(r[14]),money(r[13]),money(r[15]),money(float(r[11])/r[2]-night[10]/night[2]))
         for r in rows if r[1]=="Night"])
    slots, empty = db.execute("select count(*), countif(n=0) from store_nights").fetchone()
    save("02-economics.md", f"""# M2 · What a night delivery contributes

From 28 September through 22 November 2026 IST, **night operations lost ₹{money(-night[12])}**, or ₹{money(-night[13])} per delivery. Day contributed ₹{money(day[13])} per delivery. These are accounting outcomes under the supplied cost schedule. They do not estimate what would have happened without launch.

{summary}

## Contribution bridge

{bridge}

The [SQL](../sql/02_margin.sql) applies 22% to original GMV less refunds and discounts, then adds collected delivery fees. It charges ₹7 for packaging and one rider rate at placement, ₹58 for hours 0–3, ₹42 for 4–5 and 22–23, and ₹34 for 6–21. Counts include delivered originals with refunds. Day carries no night-store charge. No unspecified overhead is included.

Every enabled store incurs ₹2,300 each night. Divide equally among that store-night’s deliveries and retain empty nights as standalone costs. There were {slots:,} scheduled store-nights and {empty} empty ones. The build verifies the empty-night rule with a temporary fixture. Ratios use unrounded totals.

## Sensitivity in ₹ per night delivery

{scenarios}

The first three columns vary refund funding with the same fixed costs. The primary **signed GMV** case treats each negative GMV adjustment like a reversal of merchandise margin. The cost sheet does not explicitly settle refund funding. Before refunds applies the formula to delivered originals alone. Full expense charges Zippto the whole refund instead of 22%. No case charges a refund twice.

All four cities lose money under all three refund cases. The network earns ₹{money(float(night[11])/night[2])} per delivery before the store charge, short of the ₹{money(night[10]/night[2])} needed to cover it. The primary allocation puts Hyderabad last. Pooling cost across the network puts Gurugram last instead.

The final column keeps signed GMV and pools all fixed costs across network night orders. This changes city attribution while preserving total cost. Pooling within a city-night would leave city totals unchanged. The before-fixed column above shows the result if the store charge were entirely unavoidable.
""")


def answers(db):
    import re
    questions = re.findall(r"^\d+\. (.+)$", (ROOT/"questions.md").read_text(encoding="utf-8"), re.M)
    require(len(questions) == 12, "official question count")
    queries = [(ROOT/"sql"/f"q{i:02}.sql").read_text(encoding="utf-8-sig").strip() for i in range(1,13)]
    results = [db.execute(query).fetchall() for query in queries]
    q1, cities, q3, aov, sla, margins, worst, repeats, refunds, duplicates, utc, experiment = results
    night, total, pct = q3[0]
    f, nf, mf, c, nc, mc, lift = experiment[0]
    require(f+c == night and nf+nc == scalar(db,"select count(*) from experiment_assignment"), "Q12 roster")
    for condition in ["true", "band='Night'"]:
        missing = scalar(db, f"""select count(*) from experiment_assignment
                            anti join (select * from post where {condition}) using(customer_id)""")
        buyers = scalar(db, f"select count(distinct customer_id) from post where {condition}")
        require(missing+buyers == nf+nc, "all buyers and nonbuyers accounted for")
    require(sum(r[2] for r in cities) == scalar(db,"select sum(gmv)-sum(refunded) from post"), "Q2 cities")
    require(repeats[0][1] == scalar(db,"select count(distinct customer_id) from post where band='Night'"), "Q8 buyers")
    require(duplicates[0][0] == scalar(db,"select count(*) from normalized where rn>1"), "Q10 reconciliation")
    require(utc[0][0] == scalar(db,"select count(*) from orders where source_system='legacy_pos'"), "Q11 source")
    require(total == sum(r[1] for r in margins) and worst[0][2]<0, "Q6–7 consistency")
    def rupees(x):
        return f"{'−' if x<0 else ''}₹{abs(x):,.2f}"
    def bands(rows, fmt):
        return " · ".join(f"{row[0]} {fmt(row)}" for row in rows)
    outputs = [
        (f"{q1[0][0]:,} deliveries", "Count delivered originals once, including later refunds."),
        ("<br>".join(f"{rank}. {city} {rupees(amount)}" for rank,city,amount in cities),
         "Original GMV less linked refunds. Discounts and fees excluded."),
        (f"{pct:.2f}%", f"{night:,} night deliveries / {total:,} deliveries."),
        (bands(aov,lambda r: rupees(r[3])), bands(aov,lambda r: f"{rupees(r[1])} / {r[2]:,} orders")),
        (bands(sla,lambda r: f"{r[3]:.2f}%"), bands(sla,lambda r: f"{r[1]:,} within promise / {r[2]:,}")),
        (bands(margins,lambda r: rupees(r[3])), bands(margins,lambda r: f"{rupees(r[2])} / {r[1]:,} deliveries") +
         "<br>Without reversing refunds, " + bands(margins,lambda r: rupees(r[4]))),
        (f"{worst[0][0]} {rupees(worst[0][2])} per night order",
         f"{worst[0][1]:,} night deliveries. Equal allocation within each store-night."),
        (f"{repeats[0][2]:.2f}%", f"{repeats[0][0]:,} repeat buyers / {repeats[0][1]:,} night buyers."),
        (bands(refunds,lambda r: f"{r[3]:.2f}%"), bands(refunds,lambda r: f"{rupees(r[1])} / {rupees(r[2])}")),
        (f"{duplicates[0][0]:,} rows", f"{duplicates[0][1]:,} raw rows less {duplicates[0][2]:,} IDs. Includes test duplicates."),
        (f"{utc[0][0]:,} rows", f"UTC Z suffix across {utc[0][1]:,} raw rows before exclusions."),
        (f"Free {mf:.6f} · Control {mc:.6f} · Lift {lift:+.2f}%",
         f"Orders per assigned user. Free {f:,} / {nf:,}, control {c:,} / {nc:,}. Includes zeroes."),
    ]
    windows = ["16 weeks"] + ["Launch"]*8 + ["Raw", "Raw", "Launch"]
    rows = [(f"[Q{i}](#q{i})",windows[i-1],answer,note,f"[SQL](../sql/q{i:02}.sql)")
            for i,(answer,note) in enumerate(outputs,1)]
    details = "\n\n".join(f"### Q{i}\n\n{question}\n\n```sql\n{query}\n```"
                          for i,(question,query) in enumerate(zip(questions,queries),1))
    save("03-answers.md", f"""# Zippto Night Owl · The 12 business answers

**Launch** covers 28 September through 22 November 2026. **16 weeks** covers 3 August through 22 November. **Raw** covers the whole original orders file, including refund activity on 23 November. All order windows use IST placement time. Night runs from 00:00 inclusive to 04:00 exclusive.

{table(["Question", "Window", "Answer", "Basis", "Query"],rows)}

## Reading the answers

Q4 uses original GMV. Q5 includes deliveries exactly at their promised time. Q8 measures repeat among buyers, not a causal effect. Q9 assigns refunds to original orders. Deduplicating after excluding tests would reduce Q10 by the 17 overlapping rows. Q12 uses unrounded group means and reports relative lift over control.

Q6 and Q7 use 22% × (GMV − refunds − discounts) + fees, then deduct rider, packaging and scheduled store costs. Before refunds, Q6 would be {bands(margins,lambda r: rupees(r[4]))}. Charging the full refund as expense gives {bands(margins,lambda r: rupees(r[5]))}. See [margin sensitivities](02-economics.md) and [cleaning audit](01-audit.md).

## Exact questions and runnable queries

[Rebuild](../README.md#rebuild-phase-2) to execute all 12 against the same [cleaning](../sql/01_clean.sql) and [margin](../sql/02_margin.sql) tables. Each SQL block below is the file executed for the corresponding table row.

{details}
""")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    archive = Path(os.environ.get("ZIPPTO_ARCHIVE", DEFAULT_DIR / "zippto_night_owl_v1.1.zip"))
    REPORTS.mkdir(exist_ok=True)
    with duckdb.connect(":memory:") as db:
        db.execute("set timezone='UTC'")
        db.execute("set threads=2")
        with contextlib.redirect_stdout(io.StringIO()):
            inspect_archive(db, archive)
        audit(db)
        from verify_denominator import verify
        verify(db)
        economics(db, archive)
        answers(db)
        from analysis.experiment import experiment
        save("04-experiment.md", experiment(db, table, require))
        from analysis.export_dashboard import export
        export(db, require)
        from analysis.memo import make_memo
        make_memo(db)
        from analysis.validation import validate
        validate(db, table, save)
        from analysis.daytime import daytime
        daytime(db, table, save, require)
        from analysis.forecast import forecast
        outlook = forecast(db, table, save, require)
        from analysis.report import report
        report(db, outlook)


if __name__ == "__main__":
    main()
