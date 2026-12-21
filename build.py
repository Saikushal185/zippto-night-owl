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

App timestamps use IST. Cross-source pairs support this interpretation in the [source review](../Phase-1-review.md). UTC stamps use Z. Unparseable clocks, conflicting IDs and unmatched refunds halt the build. The latest refund tail stays linked even if its posting date falls outside the order window.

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
        economics(db, archive)


if __name__ == "__main__":
    main()
