"""Independent v1.1 review. Stream CSV records without the production SQL or cleaned tables."""
import csv
import io
import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone, date
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from inspect_phase1 import DIGEST, DEFAULT_DIR

ROOT = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
START, END = date(2026, 9, 28), date(2026, 11, 23)


def records(z, file):
    with z.open(file + ".csv") as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"))


def money(v):
    return ("−" if v < 0 else "") + f"₹{abs(v):,.2f}"


def verify(z):
    cost = json.loads(z.read("cost_sheet.json"), parse_float=D)
    rider = {int(r["hour"]): D(r["rider_cost_per_order"]) for r in records(z, "cost_rider_by_hour")}
    stores = {r["store_id"]: r for r in records(z, "stores")}
    fixed = Counter()
    for s in stores.values():
        if s["night_enabled"] == "True":
            fixed[s["city"]] += cost["night_store_cost_per_store_per_night_inr"] * (END-START).days
    roster = {r["customer_id"]: r["experiment_group"] for r in records(z, "experiment_assignment")}
    assigned = Counter(roster.values())
    ids, delivered = set(), set()
    raw = utc = 0
    refunds, post = {}, {}
    for row in records(z, "orders"):
        raw += 1
        utc += row["created_at"].endswith("Z")
        key = row["order_id"]
        if key in ids:
            continue
        ids.add(key)
        if row["is_test"] != "False":
            continue
        if row["status"] == "REFUNDED":
            refunds[key.removesuffix("-R")] = -D(row["gmv"])
        if row["status"] != "DELIVERED":
            continue
        delivered.add(key)
        t = datetime.fromisoformat(row["created_at"])
        if t.tzinfo:
            t = t.astimezone(IST)
        if START <= t.date() < END:
            post[key] = (row["customer_id"], stores[row["store_id"]]["city"], t.hour,
                         D(row["gmv"]), D(row["discount"]), D(row["delivery_fee"]),
                         D(row["delivered_minutes"]) <= D(row["promised_minutes"]))
    if not refunds.keys() <= delivered:
        raise ValueError("Refund without a delivery")

    cities, buyers, groups = Counter(), Counter(), Counter()
    night, sales = defaultdict(Counter), defaultdict(Counter)
    for key, (user, city, hour, gmv, discount, fee, on_time) in post.items():
        refund = refunds.get(key, D(0))
        cities[city] += gmv - refund
        band = "Night" if hour < 4 else "Day"
        cm = (gmv - discount - refund) * cost["gross_margin_on_goods"] + fee - rider[hour] - cost["packaging_cost_per_order"]
        sales[band].update(n=1, gmv=gmv, refund=refund, cm=cm, on_time=on_time)
        if band == "Night":
            night[city].update(n=1, cm=cm)
            groups[roster[user]] += 1
            buyers[user] += 1

    n = sales["Night"]["n"]
    worst, margin = min(((c, (x["cm"]-fixed[c])/x["n"]) for c, x in night.items()), key=lambda x: x[1])
    free, control = (D(groups[g])/assigned[g] for g in ("free_delivery", "control"))
    results = {
        1: [f"{len(delivered):,} deliveries"],
        2: [f"{i}. {c} ₹{v:,.2f}" for i, (c,v) in enumerate(cities.most_common(), 1)],
        3: [f"{100*n/len(post):.2f}%"],
        4: [], 5: [], 6: [],
        7: [f"{worst} {money(margin)} per night order"],
        8: [f"{100*sum(k>=2 for k in buyers.values())/len(buyers):.2f}%"],
        9: [], 10: [f"{raw-len(ids):,} rows"], 11: [f"{utc:,} rows"],
        12: [f"Free {free:.6f}", f"Control {control:.6f}", f"Lift {100*(free/control-1):+.2f}%"],
    }
    for band in ("Night", "Day"):
        x = sales[band]
        units = x["n"]
        net = x["cm"] - (sum(fixed.values()) if band == "Night" else 0)
        results[4].append(f"{band} {money(x['gmv']/units)}")
        results[5].append(f"{band} {100*x['on_time']/units:.2f}%")
        results[6].append(f"{band} {money(net/units)}")
        results[9].append(f"{band} {100*x['refund']/x['gmv']:.2f}%")
        scenarios = [(net + (cost["gross_margin_on_goods"]-rate)*x["refund"])/units
                     for rate in (0, cost["gross_margin_on_goods"], 1)]
        print(band, "CM/order for 0%, 22%, 100% refund cost", *(money(v) for v in scenarios))

    rows = [line.split(" | ")[2] for line in (ROOT/"reports/03-answers.md").read_text(
        encoding="utf-8").splitlines() if line.startswith("| [Q")]
    if len(rows) != 12:
        raise ValueError("Expected 12 table rows")
    for i, cell in enumerate(rows, 1):
        if cell != ("<br>" if i == 2 else " · ").join(results[i]):
            raise ValueError(f"Q{i} differs from the CSV reconstruction")
        print(f"Q{i} agrees", *results[i])
    print("Night buyers", len(buyers), "nonbuyers", len(roster)-len(buyers))
    print("Avoidable share needed to cover lost contribution at current mix",
          f"{100*sales['Night']['cm']/sum(fixed.values()):.2f}%")


if __name__ == "__main__":
    path = Path(os.getenv("ZIPPTO_ARCHIVE", DEFAULT_DIR / "zippto_night_owl_v1.1.zip"))
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected the original v1.1 archive")
    with ZipFile(path) as z:
        verify(z)
