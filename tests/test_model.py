import csv
import io
import json
import math
import os
import random
import re
import zipfile

import pytest
from helpers import row, write_zip

from closurewatch import demo, metrics, watch
from closurewatch.cli import main
from closurewatch.features import NAMES
from closurewatch.model import DATA, fit, load, score
from closurewatch.train import read_panel, run


def made_up_zip(path, last=2025, flagged=()):
    """120 invented colleges. Shrinking ones leave the files, steady ones stay."""
    files = {}
    for year in range(2000, last + 1):
        rows = []
        for i in range(120):
            leaves = 2006 + i if i < 20 else None
            if leaves and year > leaves:
                continue
            shrink = 0.8 ** max(0, year - (leaves - 9)) if leaves else 1
            full = year < last
            rows.append(row(f"{i:06d}", f"College {i}", STABBR=("OH", "PA")[i % 2],
                            UGDS=(3000 + 20 * i) * shrink if full else None,
                            CURROPER="0" if i in flagged and year == last else "1"))  # fmt: skip
        files[year] = rows
    return write_zip(path, files)


def test_training_finds_a_planted_signal_end_to_end(tmp_path):
    out = tmp_path / "out"
    result = run(made_up_zip(tmp_path / "a.zip"), out)
    assert result["table"]["model"]["auc"] > 0.95
    assert [t["year"] for t in result["tests"]] == [2014, 2017, 2020]
    assert load(out / "model.json")["names"] == NAMES


def test_metrics_on_known_answers():
    y = [1, 0, 1, 0]
    assert metrics.auc([4, 3, 2, 1], y) == 0.75 and metrics.auc([1] * 4, y) == 0.5
    assert metrics.average_precision([4, 3, 2, 1], y) == pytest.approx((1 + 2 / 3) / 2)
    assert metrics.average_precision([1] * 4, y) == 0.5
    assert metrics.found([4, 3, 2, 1], y, 0.5) == (1, 2)
    assert metrics.interval(metrics.auc, [(y, [4, 3, 2, 1], [4, 3, 2, 1])], rounds=40) == [0, 0]


def test_fit_recovers_a_signal_and_ignores_a_column_nobody_reported():
    rng = random.Random(3)
    rows = [[rng.gauss(0, 1), None] for _ in range(3000)]
    labels = [int(rng.random() < 1 / (1 + math.exp(2 - 2 * r[0]))) for r in rows]
    m = fit(rows, labels, alpha=1)
    assert m["weight"][0] == pytest.approx(2, abs=0.3) and m["weight"][1] == 0


def test_reasons_add_up_to_the_score():
    m = load()
    p, pushes = score(m, [None] * len(NAMES))
    assert math.log(p / (1 - p)) == pytest.approx(m["bias"] + sum(pushes))
    with pytest.raises(ValueError):
        score(m, [0.0])


def test_recorded_results_are_consistent_and_admit_the_simple_rule_is_as_good():
    r = json.loads((DATA / "results.json").read_text())
    t = r["table"]
    for way in t.values():
        assert sum(way["by_year"]) == way["found"]["0.1"]
    assert t["model"]["auc"] > max(v["auc"] for k, v in t.items() if k != "model")
    assert t["small and shrinking"]["found"]["0.1"] >= t["model"]["found"]["0.1"]
    assert "just as good" in (DATA / "page.html").read_text()


def test_rank_skips_colleges_already_marked_closed(tmp_path, capsys):
    path = made_up_zip(tmp_path / "a.zip", flagged={30})
    assert main(["rank", "--data", path, "--top", "200"]) == 0
    out = capsys.readouterr()
    rows = list(csv.DictReader(io.StringIO(out.out)))
    names = {r["college"] for r in rows}
    assert "College 30" not in names and "College 31" in names and "College 3" not in names
    chances = [float(r["chance"]) for r in rows]
    assert chances == sorted(chances, reverse=True)
    assert "2024-25" in out.err


def test_rank_by_state(tmp_path):
    year, rows = watch.rank(read_panel(made_up_zip(tmp_path / "a.zip")), state="pa", top=5)
    assert year == 2024 and len(rows) == 5 and {r["state"] for r in rows} == {"PA"}


@pytest.mark.parametrize("args, message", [(["--state", "ZZ"], "no colleges found"), (["--top", "0"], "1 or more")])
def test_bad_arguments_are_explained(args, message, tmp_path, capsys):
    path = write_zip(tmp_path / "a.zip", {2024: [row("1")], 2025: [row("1")]})
    assert main(["rank", "--data", path, *args]) == 2
    assert message in capsys.readouterr().err


def test_wrong_files_are_explained(tmp_path, capsys):
    other = tmp_path / "other.zip"
    with zipfile.ZipFile(other, "w") as z:
        z.writestr("notes.txt", "hello")
    for path, message in ((str(other), "All Data Files"), (__file__, "not a zip"), ("missing.zip", "missing.zip")):
        assert main(["rank", "--data", path]) == 2
        assert message in capsys.readouterr().err


def test_demo_is_self_contained_and_labelled(tmp_path):
    out = tmp_path / "p.html"
    text = demo.run(out)
    page = out.read_text()
    assert not re.search(r"""(src|href)=|https?://|@import|url\(""", page)
    assert "Recorded results" in text and "made-up" in text and "The college above is made up" in page
    strained, steady = (next(e for e in demo.examples() if e["name"] == n) for n in ("strained", "steady"))
    assert strained["chance"] > 5 * steady["chance"]


def test_no_college_records_are_shipped():
    assert sorted(p.name for p in DATA.iterdir()) == ["model.json", "page.html", "results.json"]


@pytest.mark.skipif("SCORECARD_ZIP" not in os.environ, reason="set SCORECARD_ZIP to the 'All Data Files' zip to repeat the real test")
def test_published_results_repeat_on_the_real_files(tmp_path):
    got = run(os.environ["SCORECARD_ZIP"], tmp_path)
    want = json.loads((DATA / "results.json").read_text())
    assert got["table"]["model"]["found"] == want["table"]["model"]["found"]
    assert got["table"]["model"]["auc"] == pytest.approx(want["table"]["model"]["auc"], abs=0.002)
