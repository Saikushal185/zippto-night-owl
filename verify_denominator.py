"""Reproduce the M7 denominator correction locally without printing customer records."""
import contextlib
import io
import os
from pathlib import Path

import duckdb

from build import require, run_sql
from inspect_phase1 import DEFAULT_DIR, ROOT, inspect_archive


def verify(db):
    cursor = db.execute((ROOT/"sql/07_zero_buyers.sql").read_text(encoding="utf-8-sig"))
    result = dict(zip([c[0] for c in cursor.description],cursor.fetchone()))
    require(result["old_no_delivery"]+result["omitted"] == result["no_delivery"],
            "zero orders in either band")
    require(result["old_no_night"]+result["omitted"] == result["no_night"]
            == result["independent_no_night"], "two ways to find nonbuyers")
    require(result["no_night"]+result["night_buyers"] == result["assigned"],
            "full roster reconciliation")
    return result


if __name__ == "__main__":
    archive = Path(os.environ.get("ZIPPTO_ARCHIVE", DEFAULT_DIR / "zippto_night_owl_v1.1.zip"))
    with duckdb.connect(":memory:") as db:
        with contextlib.redirect_stdout(io.StringIO()):
            inspect_archive(db,archive)
        run_sql(db,"01_clean.sql")
        for name,value in verify(db).items():
            print(f"{name:<25} {value:>8,}")
