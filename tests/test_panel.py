import pytest
from helpers import panel, row, write_zip

from closurewatch.features import NAMES, features
from closurewatch.panel import rows_for, training_years
from closurewatch.scorecard import colleges, last_seen, number, read_year, years_in


def test_missing_words_become_none():
    assert [number(v) for v in ("NULL", "PrivacySuppressed", "", None, "0.5")] == [None] * 4 + [0.5]


def test_campuses_with_one_federal_number_are_joined():
    big, small = row("1", UGDS=900.0, RET_FT4=0.8), row("1", "Alpha Online", UGDS=100.0, RET_FT4=0.2)
    c = colleges([small, big])["1"]
    assert c["UGDS"] == 1000 and c["RET_FT4"] == 0.8 and c["name"] == "Alpha College"


@pytest.mark.parametrize("change, kept", [({}, True), ({"CONTROL": "1"}, False), ({"CONTROL": "3"}, False),
                                          ({"HIGHDEG": "2"}, False), ({"PREDDEG": "4"}, False)])  # fmt: skip
def test_only_private_nonprofit_four_year_colleges_are_scored(change, kept):
    assert colleges([row("1", **change)])["1"]["in_scope"] is kept


def test_a_lost_branch_a_new_number_and_a_takeover_are_not_exits():
    files = {
        2000: [row("1"), row("1", "Alpha Downtown"), row("2", "Beta College"), row("3", "Gamma College")],
        2001: [row("1"), row("9", "Beta College"), row("5", "Delta University")],
        2002: [row("1"), row("9", "Beta College"), row("5", "Delta University")],
    }
    last = last_seen(panel(files))
    assert last["1"] == 2002  # one campus went, the college did not
    assert last["2"] == 2002  # same name under a new number
    assert last["3"] == 2000  # gone


def test_same_name_in_another_state_is_another_college():
    files = {2000: [row("1", "Trinity College")], 2001: [row("2", "Trinity College", STABBR="FL")]}
    assert last_seen(panel(files))["1"] == 2000


def test_outcome_window_starts_after_the_two_year_delay():
    def gone_after(final):
        files = {y: [row("1")] * (y <= final) + [row("2", "Beta College")] for y in range(2000, 2012)}
        p = panel(files)
        return {r["id"]: r["gone"] for r in rows_for(p, last_seen(p), 2005)}

    assert "1" not in gone_after(2006)  # already closed when the forecast is made
    assert gone_after(2007) == {"1": 1, "2": 0}
    assert gone_after(2009) == {"1": 1, "2": 0}
    assert gone_after(2010) == {"1": 0, "2": 0}  # closes, but later than three files ahead


def test_training_outcomes_were_public_at_the_forecast_date():
    # Figures from 2014 are used in autumn 2016, when the newest file is 2015.
    assert max(training_years(2014)) + 5 == 2015


def test_features_never_read_later_files():
    files = {y: [row("1", UGDS=2000.0 - 100 * (y - 2000))] for y in range(2000, 2009)}
    p = panel(files)
    before = features(p, "1", 2005)
    assert len(before) == len(NAMES)
    p[2006]["1"] |= {"UGDS": 1.0, "RET_FT4": 0.0}
    assert features(p, "1", 2005) == before
    named = dict(zip(NAMES, before, strict=True))
    assert named["enrolment change, 3 years"] < 0 and named["enrolment against its peak"] < named["enrolment change, 3 years"]


def test_a_college_that_reports_almost_nothing_still_gets_numbers():
    empty = {k: None for k in ("TUITFTE", "INEXPFTE", "AVGFACSAL", "RET_FT4", "ENDOWEND", "GRADS", "C150_4")}
    x = features(panel({2005: [row("1", **empty)]}), "1", 2005)
    assert dict(zip(NAMES, x, strict=True))["figures missing"] == 6


def test_reading_a_zip(tmp_path):
    path = write_zip(tmp_path / "a.zip", {2004: [row("1", RET_FT4=None)], 2005: [row("1")]})
    years = years_in(path)
    assert list(years) == [2004, 2005]
    c = read_year(path, years[2004])["1"]
    assert c["RET_FT4"] is None and c["UGDS"] == 1000
