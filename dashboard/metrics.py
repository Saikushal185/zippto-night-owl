"""Shared display and ratio definitions for the dashboard and chat."""
from datetime import date, timedelta

METRICS = ("Orders", "GMV", "AOV", "Margin / order", "Repeat rate", "On time")


def rupees(n, digits=2):
    return f"{'−' if n<0 else ''}₹{abs(n):,.{digits}f}"


def ratios(r):
    n = r["orders"]
    return (n, r["gmv"], r["gmv"]/n, r["contribution"]/n,
            100*r["repeat_buyers"]/r["buyers"], 100*r["on_time"]/n)


def fmt(i,v):
    if i == 0:
        return f"{v:,}"
    if i in (4,5):
        return f"{v:.2f}%"
    return rupees(v,0 if i==1 else 2)


def stamp(period):
    return date.fromisoformat(period[1:])


def week_label(w):
    if w == "All":
        return "All eight weeks"
    d = stamp(w)
    return f"{d:%d %b} – {d+timedelta(days=6):%d %b}"
