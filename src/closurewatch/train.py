"""Tune on early years, test on later ones, then fit the model that ships."""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import metrics
from .features import NAMES
from .model import DATA, fit, score
from .panel import FIRST_YEAR, rows_for, training_years
from .scorecard import last_seen, read_year, years_in

ALPHAS = [1, 10, 100]
TUNE = [2009, 2010, 2011]
TEST = [2014, 2017, 2020]  # their three-year outcomes do not overlap
BUDGETS = [0.05, 0.1, 0.2]
LARGER = 250  # undergraduates


def read_panel(path, first=0, workers=3):
    years = {y: n for y, n in years_in(path).items() if y >= first}
    with ProcessPoolExecutor(workers) as pool:
        return dict(zip(years, pool.map(read_year, [path] * len(years), years.values()), strict=True))


def fit_rows(rows, alpha):
    return fit([r["x"] for r in rows], [r["gone"] for r in rows], alpha)


def chances(model, rows):
    return [score(model, r["x"])[0] for r in rows]


def simple_guesses(rows):
    """Rankings anyone could make from the same files."""
    size = [-r["size"] for r in rows]
    drop = [-(r["x"][NAMES.index("enrolment change, 3 years")] or 0) for r in rows]

    def place(v):
        ranked = sorted(range(len(v)), key=lambda i: v[i])
        out = [0] * len(v)
        for n, i in enumerate(ranked):
            out[i] = n
        return out

    return {
        "smallest": size, "fastest shrinking": drop,
        "small and shrinking": [a + b for a, b in zip(place(size), place(drop), strict=True)],
    }  # fmt: skip


def measures(scores, labels):
    return {
        "auc": metrics.auc(scores, labels), "average_precision": metrics.average_precision(scores, labels),
        "found": {str(b): metrics.found(scores, labels, b)[0] for b in BUDGETS},
    }  # fmt: skip


def pooled(tests, way):
    """Average the ranking scores over the test years and add up the closures found."""
    per = [measures(t["scores"][way], t["gone"]) for t in tests]
    return {
        "auc": sum(p["auc"] for p in per) / len(per),
        "average_precision": sum(p["average_precision"] for p in per) / len(per),
        "found": {str(b): sum(p["found"][str(b)] for p in per) for b in BUDGETS},
        "by_year": [p["found"]["0.1"] for p in per],
    }


def backtest(rows, alpha):
    tests = []
    for year in TEST:
        train = [r for y in training_years(year) for r in rows[y]]
        p = chances(fit_rows(train, alpha), rows[year])
        tests.append({
            "year": year, "rows": rows[year], "gone": [r["gone"] for r in rows[year]],
            "base": sum(r["gone"] for r in train) / len(train), "trained_to": max(training_years(year)),
            "scores": {"model": p, **simple_guesses(rows[year])},
        })  # fmt: skip
    return tests


def larger_only(tests):
    out = []
    for t in tests:
        keep = [i for i, r in enumerate(t["rows"]) if r["size"] >= LARGER]
        out.append({"gone": [t["gone"][i] for i in keep],
                    "scores": {k: [s[i] for i in keep] for k, s in t["scores"].items()}})  # fmt: skip
    return out


def report(tests, alpha, tuning):
    ways = list(tests[0]["scores"])
    p = [v for t in tests for v in t["scores"]["model"]]
    y = [v for t in tests for v in t["gone"]]
    base = [t["base"] for t in tests for _ in t["gone"]]
    big = larger_only(tests)
    rival = "small and shrinking"
    pools = [(t["gone"], t["scores"]["model"], t["scores"][rival]) for t in tests]
    return {
        "alpha": alpha, "tuning_average_precision": tuning,
        "tests": [{"year": t["year"], "colleges": len(t["gone"]), "gone": sum(t["gone"]),
                   "trained_to": t["trained_to"]} for t in tests],
        "table": {w: pooled(tests, w) for w in ways},
        "larger": {"at_least": LARGER, "colleges": sum(len(t["gone"]) for t in big),
                   "gone": sum(sum(t["gone"]) for t in big), "table": {w: pooled(big, w) for w in ways}},
        "gap_95": {"against": rival, "auc": metrics.interval(metrics.auc, pools),
                   "average_precision": metrics.interval(metrics.average_precision, pools)},
        "brier": {"model": metrics.brier(p, y), "same chance for all": metrics.brier(base, y)},
        "calibration": metrics.calibration(p, y),
    }  # fmt: skip


def flagged_check(panel, last, alpha, rows):
    """Colleges the newest file already marks as closed: how did older figures rank them?"""
    newest = max(panel)
    year = newest - 2
    model = fit_rows([r for y in training_years(year) for r in rows[y]], alpha)
    now = rows_for(panel, last, year)
    p = chances(model, now)
    flag = [int(panel[newest].get(r["id"], {}).get("closed_flag", False)) for r in now]
    hit, size = metrics.found(p, flag, 0.1)
    return {"figures_from": year, "marked_closed": sum(flag), "in_top_10": hit, "list": size}


def run(path, out=DATA):
    panel = read_panel(path)
    last = last_seen(panel)
    final = max(panel) - 5  # the newest year whose three-year outcome is complete
    rows = {y: rows_for(panel, last, y) for y in range(FIRST_YEAR, final + 1)}
    tuning = {}
    for alpha in ALPHAS:
        got = []
        for year in TUNE:
            model = fit_rows([r for y in training_years(year) for r in rows[y]], alpha)
            got.append(metrics.average_precision(chances(model, rows[year]), [r["gone"] for r in rows[year]]))
        tuning[alpha] = sum(got) / len(got)
    alpha = max(tuning, key=tuning.get)
    result = report(backtest(rows, alpha), alpha, tuning)
    result["marked_closed"] = flagged_check(panel, last, alpha, rows)
    everything = [r for y in rows for r in rows[y]]
    model = fit_rows(everything, alpha) | {"names": NAMES}
    result["final_model"] = {"first_year": FIRST_YEAR, "last_year": final, "rows": len(everything),
                             "colleges_gone": len({r["id"] for r in everything if r["gone"]})}  # fmt: skip
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.json").write_text(json.dumps(model, indent=1) + "\n")
    (out / "results.json").write_text(json.dumps(result, indent=1) + "\n")
    return result
