"""Read the yearly College Scorecard files and work out who left, and when."""

import csv
import io
import re
import zipfile

NUMBERS = [
    "UGDS", "GRADS", "TUITFTE", "INEXPFTE", "AVGFACSAL", "PFTFAC", "RET_FT4", "C150_4",
    "ADM_RATE", "ENDOWEND", "PCTPELL", "PCTFLOAN", "TUITIONFEE_IN", "PPTUG_EF",
]  # fmt: skip
TEXT = ["UNITID", "OPEID6", "INSTNM", "STABBR", "CONTROL", "PREDDEG", "HIGHDEG", "CURROPER"]
FIRST = 2000


def number(text):
    """Scorecard writes several words for "missing"; all of them become None."""
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def read_file(handle):
    """Rows of one yearly file, keeping only the columns this tool uses."""
    rows = csv.reader(io.TextIOWrapper(handle, "utf-8-sig", errors="replace"))
    head = {name: i for i, name in enumerate(next(rows))}
    need = {"OPEID6", "INSTNM", "CONTROL", "UGDS"} - set(head)
    if need:
        raise ValueError(f"not a College Scorecard institution file: missing {', '.join(sorted(need))}")
    text = [(n, head[n]) for n in TEXT if n in head]
    nums = [(n, head[n]) for n in NUMBERS if n in head]
    out = []
    for r in rows:
        row = dict.fromkeys(TEXT + NUMBERS)
        row |= {n: r[i] for n, i in text}
        row |= {n: number(r[i]) for n, i in nums}
        out.append(row)
    return out


def years_in(path):
    """{first calendar year: member name} for the yearly files in the full download."""
    with zipfile.ZipFile(path) as z:
        found = {int(m[1]): n for n in z.namelist() if (m := re.fullmatch(r"(?:.*/)?MERGED(\d{4})_\d\d_PP\.csv", n))
                 and "__MACOSX" not in n}  # fmt: skip
    if not found:
        raise ValueError("no yearly MERGED files in that zip; use the 'All Data Files' download")
    return {y: found[y] for y in sorted(found) if y >= FIRST}


def read_year(path, member):
    with zipfile.ZipFile(path) as z, z.open(member) as f:
        return colleges(read_file(f))


def in_scope(row):
    """Private, non-profit, grants a bachelor's or higher, and teaches undergraduates."""
    return row["CONTROL"] == "2" and row["HIGHDEG"] in ("3", "4") and row["PREDDEG"] in ("1", "2", "3")


def name_key(row):
    return re.sub(r"\W+", "", row["INSTNM"].lower()) + (row["STABBR"] or "")


def colleges(rows):
    """One record per federal college number. Campuses are joined: counts add up,
    and every other figure comes from the campus with the most undergraduates."""
    groups = {}
    for r in rows:
        groups.setdefault(r["OPEID6"], []).append(r)
    out = {}
    for key, group in groups.items():
        main = max(group, key=lambda r: (in_scope(r), r["UGDS"] or 0))
        joined = {n: main[n] for n in NUMBERS}
        for n in ("UGDS", "GRADS", "ENDOWEND"):
            known = [r[n] for r in group if r[n] is not None]
            joined[n] = sum(known) if known else None
        out[key] = joined | {
            "id": key, "name": main["INSTNM"], "state": main["STABBR"], "in_scope": in_scope(main),
            "names": sorted({name_key(r) for r in group}),
            "closed_flag": all(r["CURROPER"] == "0" for r in group),
        }  # fmt: skip
    return out


def last_seen(panel):
    """{college: last yearly file that still has it}, following a college that
    keeps its name under a new number, which is a takeover and not an exit."""
    by_id, by_name = {}, {}
    for year in sorted(panel):
        for key, c in panel[year].items():
            by_id[key] = year
            for n in c["names"]:
                by_name[n] = year
    final = {}
    for year in sorted(panel):
        for key, c in panel[year].items():
            if by_id[key] == year:
                final[key] = max([year, *(by_name[n] for n in c["names"])])
    return final
