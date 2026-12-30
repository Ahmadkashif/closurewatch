"""Show the recorded test results and score made-up colleges, offline."""

import json
from pathlib import Path

from .features import NAMES, features
from .model import DATA, load, score

# Not real colleges. Every figure is invented, to show how a score moves.
STEADY = {
    "UGDS": 1800.0, "GRADS": 300.0, "TUITFTE": 14000.0, "INEXPFTE": 9500.0, "AVGFACSAL": 6900.0, "PFTFAC": 0.7,
    "RET_FT4": 0.76, "C150_4": 0.58, "ADM_RATE": 0.7, "ENDOWEND": 60e6, "TUITIONFEE_IN": 32000.0, "PPTUG_EF": 0.08,
}  # fmt: skip
STRAINED = STEADY | {
    "UGDS": 520.0, "GRADS": 60.0, "TUITFTE": 9000.0, "INEXPFTE": 7000.0, "AVGFACSAL": 5400.0, "PFTFAC": 0.45,
    "RET_FT4": 0.58, "C150_4": 0.38, "ENDOWEND": 3e6,
}  # fmt: skip


def made_up(now, three_year_change, year=2020):
    """Six years of steady growth or decline ending at today's figure. The page assumes the same."""
    yearly = (1 + three_year_change) ** (1 / 3)
    panel = {year - k: {"x": now | {"UGDS": now["UGDS"] / yearly**k}} for k in range(7)}
    return features(panel, "x", year)


def examples():
    model, out = load(), []
    for name, now, change in (("steady", STEADY, 0.0), ("strained", STRAINED, -0.25)):
        x = made_up(now, change)
        p, pushes = score(model, x)
        out.append({"name": name, "x": x, "chance": p,
                    "pushes": sorted(zip(NAMES, pushes, strict=True), key=lambda t: -t[1])})  # fmt: skip
    return out


def run(out="demo/index.html"):
    r = json.loads((DATA / "results.json").read_text())
    data = {"r": r, "model": load(), "examples": examples()}
    page = (DATA / "page.html").read_text().replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    return summary(r, data["examples"])


def summary(r, made):
    n, gone = sum(t["colleges"] for t in r["tests"]), sum(t["gone"] for t in r["tests"])
    lines = [
        "Recorded results of the held-out tests (not recomputed here).",
        f"Three test years, {n:,} college records, {gone} closed or merged within the next three files.", "",
        f"{'ranking':<22}{'found in top 10%':>18}{'AUC':>8}{'avg precision':>15}",
    ]  # fmt: skip
    for way, t in r["table"].items():
        name = "closurewatch" if way == "model" else way
        lines.append(f"{name:<22}{t['found']['0.1']:>11} of {gone}{t['auc']:>8.3f}{t['average_precision']:>15.3f}")
    lines += ["", *(f"Scored now: a made-up {e['name']} college gets {e['chance']:.1%}." for e in made)]
    return "\n".join(lines)
