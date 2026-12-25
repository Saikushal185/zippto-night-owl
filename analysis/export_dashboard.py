"""Build the local aggregate extract. The Streamlit process never reads customer rows."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = ROOT / "dashboard" / "aggregate.json"
FIELDS = ("city_key", "band_key", "period_key", "arm_key", "orders", "gmv",
          "contribution", "on_time", "buyers", "repeat_buyers", "fixed_cost")


def export(db, require):
    require(db.execute("""select count(*)=0 from (
        select customer_id from launch_fact group by customer_id
        having count(distinct (city,experiment_group))>1)""").fetchone()[0],
        "cross-city buyers require distinct counts across city selections")
    require(db.execute("select count(*)=0 from store_nights where n=0").fetchone()[0],
            "resolve attribution for empty store-nights before exporting arm slices")
    query = (ROOT/"sql/05_dashboard.sql").read_text(encoding="utf-8-sig")
    result = db.execute(query)
    require(tuple(c[0] for c in result.description)==FIELDS, "aggregate fields only")
    records = result.fetchall()
    lookup = {r[:4]:r[4:] for r in records}
    require(len(lookup)==len(records)==5*3*65*3, "complete distinct dashboard keys")
    require(min(r[8] for r in records)>=10, "small buyer cell requires disclosure review")
    # Independent reference, using window counts rather than the export grouping.
    for key in [
        ("All","All","All","All"), ("All","Night","All","All"),
        ("All","Day","All","control"), ("Bengaluru","Night","All","free_delivery"),
        ("Mumbai","All","W2026-09-28","All"), ("Hyderabad","Night","W2026-11-16","control"),
        ("Gurugram","Day","D2026-10-12","free_delivery"),
    ]:
        city, band, period, arm = key
        ref = db.execute("""
            with selected as (
                select *, count(*) over(partition by customer_id) k from launch_fact
                where (?='All' or city=?) and (?='All' or band=?)
                  and (?='All' or experiment_group=?)
                  and (?='All' or 'W'||week_start::varchar=? or 'D'||order_date::varchar=?)
            )
            select count(*),sum(gmv),sum(cm),countif(on_time),count(distinct customer_id),
                   count(distinct customer_id) filter(where k>1),sum(allocated) from selected
        """,[city,city,band,band,arm,arm,period,period,period]).fetchone()
        require(all(abs(float(a)-float(b))<0.00001 for a,b in zip(lookup[key],ref)),
                f"dashboard SQL reconciliation {key}")
    require(abs(sum(r[10] for r in records if r[0]=='All' and r[1]=='All'
                    and r[2].startswith('W') and r[3]=='All') -
                float(db.execute("select sum(fixed_cost) from store_nights").fetchone()[0]))<.005,
            "weekly fixed-cost reconciliation")
    EXTRACT.parent.mkdir(exist_ok=True)
    with EXTRACT.open("w",encoding="utf-8",newline="\n") as out:
        out.write('{"columns":'+json.dumps(FIELDS)+',"rows":[\n')
        out.write(",\n".join(json.dumps(row,default=float,separators=(",",":")) for row in records))
        out.write("\n]}\n")
    print(f"Verified {len(records)} dashboard aggregates, minimum {min(r[8] for r in records)} buyers.")
