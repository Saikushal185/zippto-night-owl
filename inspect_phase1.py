"""Inspect the official Zippto v1.1 archive without extracting raw files into Git."""

import hashlib
import tempfile
import json
import os
import sys
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
DEFAULT_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ZipptoNightOwl" / "private"
DIGEST = "51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e"
KEYS = {
    "orders": "order_id",
    "customers": "customer_id",
    "experiment_assignment": "customer_id",
    "stores": "store_id",
    "riders": "rider_id",
    "cost_rider_by_hour": "hour",
}


def report(db, title, sql):
    result = db.execute(sql)
    print("\n" + title)
    print(" | ".join(col[0] for col in result.description))
    for row in result.fetchall():
        print(" | ".join(map(str, row)))


def inspect_archive(db, archive):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != DIGEST:
        raise ValueError("Unexpected v1.1 archive digest. Check the dataset version.")
    print("DuckDB", duckdb.__version__, "\nArchive SHA256", digest)
    data_files = {name + ".csv" for name in KEYS} | {"cost_sheet.json"}
    with zipfile.ZipFile(archive) as current:
        if set(current.namelist()) != data_files | {"README.md", "questions.md"}:
            raise ValueError("Unexpected archive members")
        old = archive.with_name("zippto_night_owl_v1.zip")
        if old.exists():
            with zipfile.ZipFile(old) as previous:
                if set(previous.namelist()) != data_files or any(
                    previous.read(name) != current.read(name) for name in data_files
                ):
                    raise ValueError("Data files differ between v1 and v1.1")
                print("All seven data files match v1 byte for byte.")
        for name in current.namelist():
            data = current.read(name)
            print("\n", name, len(data))
            if name.endswith(".md"):
                if name == "questions.md":
                    expected = (ROOT / name).read_text(encoding="utf-8").splitlines()
                    if data.decode("utf-8").splitlines() != expected:
                        raise ValueError("Question text differs from the archive")
                continue
            if name == "cost_sheet.json":
                print(json.loads(data))
                continue
            table = Path(name).stem
            key = KEYS[table]
            with tempfile.TemporaryDirectory(prefix="zippto-") as tmp:
                path = Path(tmp) / name
                path.write_bytes(data)
                db.execute(
                    f"create table {table} as from read_csv(?, header=true, all_varchar=true)",
                    [str(path)],
                )
            columns = [col[0] for col in db.execute(f"describe {table}").fetchall()]
            print(", ".join(columns))
            report(db, "Key check", f"""
                select count(*) n, count(distinct {key}) keys,
                       count(*) - count({key}) missing_key
                from {table}
            """)
            counts = ", ".join(f"count(*) - count({col})" for col in columns)
            missing = db.execute(f"select {counts} from {table}").fetchone()
            print("Null fields", {col: n for col, n in zip(columns, missing) if n})


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    archive = Path(os.environ.get("ZIPPTO_ARCHIVE", DEFAULT_DIR / "zippto_night_owl_v1.1.zip"))
    if not archive.is_file():
        raise FileNotFoundError("Set ZIPPTO_ARCHIVE to the official v1.1 ZIP outside the checkout.")
    with duckdb.connect(":memory:") as db:
        db.execute("set timezone='UTC'")
        inspect_archive(db, archive)
        # Provisional IST interpretation for source diagnostics only.
        db.execute("""
            create view o as select *,
                case when source_system='app'
                     then try_strptime(created_at,'%Y-%m-%d %H:%M:%S')
                     when source_system='legacy_pos'
                     then try_strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + interval '330 minutes'
                end as local_ts,
                cast(gmv as decimal(18,2)) g,
                cast(discount as decimal(18,2)) d,
                cast(delivery_fee as decimal(18,2)) fee
            from orders
        """)
        for block in (ROOT / "sql" / "00_checks.sql").read_text(encoding="utf-8-sig").split("-- @"):
            if block.strip():
                title, sql = block.strip().split("\n", 1)
                report(db, title, sql)


if __name__ == "__main__":
    main()
