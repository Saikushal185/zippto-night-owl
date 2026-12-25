"""Package only the checked-in Streamlit viewer, using the standard library."""
import json
from pathlib import Path
import shutil
import sys


ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "dashboard/app.py", "dashboard/ask.py", "dashboard/metrics.py",
    "dashboard/style.css", "dashboard/aggregate.json",
    "reports/02-economics.md", "reports/03-answers.md", "reports/04-experiment.md",
    "reports/10-daytime.md", "reports/11-forecast.md", "reports/night-demand.svg",
    *[f"sql/q{i:02}.sql" for i in range(1, 13)],
]


def package(dest):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Choose a new or empty output directory.")
    dest.mkdir(parents=True, exist_ok=True)
    files = {p: (ROOT / p).read_text(encoding="utf-8-sig") for p in FILES}
    (dest / "viewer.json").write_text(json.dumps(files, ensure_ascii=False), encoding="utf8")
    shutil.copyfile(ROOT / "web/index.html", dest / "index.html")
    for name in ("Zippto-Night-Owl.pdf", "CFO-memo.pdf"):
        shutil.copyfile(ROOT / "output/pdf" / name, dest / name)


if __name__ == "__main__":
    package(Path(sys.argv[1]))
