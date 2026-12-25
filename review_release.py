"""Read-only review of reachable Git history and the proposed release. Run at repo root."""
import io
import json
import math
import posixpath
import re
import subprocess
from datetime import date, timedelta
from itertools import product
from pathlib import Path

from pypdf import PdfReader

PRIVATE = re.compile(
    r"(^|/)(raw|private|data|\.venv|\.env|credentials|secrets)([./]|$)"
    r"|\.(zip|gz|tar|csv|xlsx?|parquet|arrow|jsonl|tsv|db|sqlite\w*|duckdb\w*|key|pem|log)$"
    r"|(^|/)cost_sheet\.json$", re.I)
SENSITIVE = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{18,}|github_pat_\w{40,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{24,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:api_key|password|secret_key)\s*=\s*['\"][^'\"]{6,}"
    r"|(?i:[a-z]:[\\/]users[\\/]|/(?:users|home)/)[\w.-]+"
    r"|[\w.+-]+@(?!users\.noreply\.github\.com\b)[\w.-]+\.[A-Za-z]{2,}"
    r"|\bC\d{5,}\b|(?<![A-Za-z])(?:O|T)\d{7}(?:-R)?\b")
BASE = "https://github.com/Saikushal185/zippto-night-owl/blob/main/"


def git(*args):
    return subprocess.check_output(["git", *args])


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pdf_text(data, path, current):
    doc = PdfReader(io.BytesIO(data))
    text = [str(doc.metadata)]
    links = []
    for i, page in enumerate(doc.pages, 1):
        text.append(page.extract_text())
        if current:
            check(f"{i} OF {len(doc.pages)}" in text[-1], "Check page number in " + path)
        for ref in page.get("/Annots", []):
            links.append(ref.get_object()["/A"]["/URI"])
    if current:
        count = 1 if path.endswith("CFO-memo.pdf") else 6
        check(len(doc.pages) == count, "Check pages in " + path)
        check(links and all(u.startswith(BASE) and u[len(BASE):] in current for u in links),
              "Check PDF destinations in " + path)
        if count == 6:
            check(len(doc.outline) == 6 and all(BASE+f"sql/q{i:02}.sql" in links for i in range(1,13)),
                  "Check report outline or question links")
        print(path, count, "pages,", len(links), "internal destinations")
    return "\n".join(text + links)


def history():
    commits = git("rev-list", "--all").splitlines()
    check(not SENSITIVE.search(git("log","--all","--format=%ae %ce %B").decode()), "Review commit metadata")
    objects, tracked = {}, {}
    head = git("rev-parse", "HEAD").strip()
    for rev in commits:
        for record in git("ls-tree","-r","-z",rev).split(b"\0"):
            if not record:
                continue
            header, name = record.split(b"\t",1)
            path = name.decode()
            check(not PRIVATE.search(path) and not SENSITIVE.search(path), "Review filename at " + rev[:8].decode())
            sha = header.split()[-1]
            objects[sha] = path
            if rev == head:
                tracked[path] = sha
    with subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for sha, path in objects.items():
            proc.stdin.write(sha+b"\n")
            proc.stdin.flush()
            size = int(proc.stdout.readline().split()[-1])
            data = proc.stdout.read(size)
            proc.stdout.read(1)
            text = (pdf_text(data,path,tracked if tracked.get(path)==sha else None)
                    if path.endswith(".pdf") else data.decode("utf-8-sig"))
            # Diagnostics group by masked ID shapes. Exempt only that known pattern in the audit output.
            if path in {"diagnostics-v1.1.txt", "docs/inspection/diagnostics-v1.1.txt"}:
                text = re.sub(r"(?m)^(DELIVERED|CANCELLED|REFUNDED) \| [OT]9999999(-R)? \| \d+$", "", text)
            check(not SENSITIVE.search(text), "Review content in " + path + " at " + sha[:8].decode())
        proc.stdin.close()
    check(proc.returncode == 0, "Git batch read failed")
    print(len(commits), "commits,", len(objects), "distinct file versions scanned")


def document_links():
    """Check the committed Markdown, including fragments that a file-only check misses."""
    paths = set(git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines())
    docs = {p: git("show", "HEAD:" + p).decode("utf-8-sig") for p in paths if p.endswith(".md")}
    count = 0
    for source, text in docs.items():
        for url in re.findall(r"\]\(([^)]+)\)", text):
            if "://" in url:
                continue
            name, _, fragment = url.partition("#")
            path = posixpath.normpath(posixpath.join(posixpath.dirname(source), name)) if name else source
            check(path in paths or any(p.startswith(path + "/") for p in paths),
                  f"Missing target in {source}: {url}")
            if fragment and path in docs:
                headings = re.findall(r"^#+\s+(.+)$", docs[path], re.M)
                ids = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
                ids.update(re.findall(r'<a id="([^"]+)"', docs[path]))
                check(fragment in ids, f"Missing section in {source}: {url}")
            count += 1
    print(count, "relative Markdown links checked")


def extract():
    data = json.loads(Path("dashboard/aggregate.json").read_bytes())
    columns = ("city_key band_key period_key arm_key orders gmv contribution on_time "
               "buyers repeat_buyers fixed_cost").split()
    check(set(data)=={"columns","rows"} and data["columns"]==columns, "Unexpected extract fields")
    dates = [date(2026,9,28)+timedelta(days=i) for i in range(56)]
    periods = ["All"] + [f"D{d}" for d in dates] + [f"W{d}" for d in dates[::7]]
    expected = set(product(["All","Bengaluru","Gurugram","Hyderabad","Mumbai"],
                           ["All","Day","Night"], periods, ["All","control","free_delivery"]))
    rows = data["rows"]
    for row in rows:
        check(len(row)==len(columns) and tuple(row[:4]) in expected, "Unknown or duplicate key")
        expected.remove(tuple(row[:4]))
        check(all(type(x) in (int,float) and math.isfinite(x) for x in row[4:]), "Invalid numeric fields")
        check(0 <= row[9] <= row[8] <= row[4] and row[8]>=10 and 0<=row[7]<=row[4], "Review counts")
    check(not expected,"Missing keys")
    print(len(rows), "cells, smallest buyer count", min(r[8] for r in rows))
    for grain in ["D","W","All"]:
        subset = [r for r in rows if r[2].startswith(grain)]
        print(grain, "1 repeat buyer", sum(r[9]==1 for r in subset),
              "1-4 repeat buyers", sum(0<r[9]<5 for r in subset),
              "1-4 late orders", sum(0<r[4]-r[7]<5 for r in subset))


if __name__ == "__main__":
    history()
    document_links()
    extract()
