"""Line up what was known at a forecast date with what happened next.

The Scorecard published in late 2026 has full figures for 2024-25, so figures
arrive about two years late. A forecast from year Y's figures is therefore made
in the autumn of Y + 2, for colleges still open then, about the next three files.
"""

from .features import features

DELAY = 2
AHEAD = 3
FIRST_YEAR = 2003  # three earlier years are needed for the changes


def rows_for(panel, last, year):
    out = []
    for key, c in sorted(panel[year].items()):
        if not c["in_scope"] or not c["UGDS"] or last[key] < year + DELAY:
            continue
        out.append({
            "id": key, "name": c["name"], "state": c["state"], "year": year, "size": c["UGDS"],
            "x": features(panel, key, year), "gone": int(last[key] < year + DELAY + AHEAD),
        })  # fmt: skip
    return out


def training_years(year):
    """Years whose three-year outcome was already in the files published by the forecast date."""
    return range(FIRST_YEAR, year + DELAY - 1 - (DELAY + AHEAD) + 1)
