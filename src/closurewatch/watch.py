"""Rank the colleges open today from the newest full figures."""

import csv

from .features import NAMES
from .model import load, score
from .panel import DELAY, rows_for
from .scorecard import last_seen


def rank(panel, year=None, state=None, top=25):
    """Colleges in the newest file, not marked closed, highest chance first."""
    newest = max(panel)
    full = [y for y in panel if any(c["UGDS"] for c in panel[y].values())]
    if not full:
        raise ValueError("no enrolment figures in these files")
    year = max(full) if year is None else year
    if year not in panel:
        raise ValueError(f"no file for {year}; these run from {min(panel)} to {newest}")
    stay = {k: max(v, year + DELAY) if v == newest else v for k, v in last_seen(panel).items()}
    rows = [r for r in rows_for(panel, stay, year)
            if not panel[newest].get(r["id"], {}).get("closed_flag")]  # fmt: skip
    model = load()
    out = []
    for r in rows:
        if state and r["state"] != state.upper():
            continue
        p, pushes = score(model, r["x"])
        up = sorted(zip(pushes, NAMES, strict=True), reverse=True)[:3]
        out.append({"college": r["name"], "state": r["state"], "undergraduates": int(r["size"]), "chance": p,
                    "drivers": [n for v, n in up if v > 0]})  # fmt: skip
    if not out:
        raise ValueError(f"no colleges found for state {state!r}; use a code like OH")
    out.sort(key=lambda r: (-r["chance"], r["college"]))
    return year, out[:top]


def write(rows, handle):
    w = csv.writer(handle)
    w.writerow(["rank", "college", "state", "undergraduates", "chance", "main drivers"])
    for i, r in enumerate(rows, 1):
        w.writerow([i, r["college"], r["state"], r["undergraduates"], f"{r['chance']:.3f}", "; ".join(r["drivers"])])
