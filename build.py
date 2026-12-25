"""Assemble a portable dashboard using only this repository's generated data."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build():
    ui = ROOT / "dashboard"
    doc = (ui / "layout.html").read_text(encoding="utf-8")
    text = (ROOT / "results/data.json").read_text(encoding="utf-8")
    json.loads(text)
    for key, source in [("core", "charts.js"), ("app", "view.js")]:
        doc = doc.replace("@@" + key + "@@", (ui / source).read_text(encoding="utf-8"))
    doc = doc.replace("@@data@@", text.replace("<", r"\u003c"))
    (ROOT / "Dashboard.html").write_text(doc, encoding="utf-8")


if __name__ == "__main__":
    build()
