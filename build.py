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


if __name__ == "__main__":
    main()
