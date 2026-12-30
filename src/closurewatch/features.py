"""Turn a college's public record up to one year into numbers."""

import math

NAMES = [
    "undergraduates", "enrolment change, 1 year", "enrolment change, 3 years", "enrolment against its peak",
    "first-year students who return", "return rate change, 3 years", "tuition income per student",
    "tuition income change, 3 years", "teaching spend per student", "teaching spend against tuition income",
    "faculty pay", "faculty pay change, 3 years", "full-time faculty", "endowment per student",
    "no endowment reported", "graduation rate", "admission rate", "published tuition",
    "part-time students", "figures missing",
]  # fmt: skip
RAW = ["UGDS", "RET_FT4", "TUITFTE", "INEXPFTE", "AVGFACSAL", "PFTFAC", "ENDOWEND", "C150_4", "TUITIONFEE_IN"]


def log(v, least=1.0):
    return None if v is None else math.log(max(v, least))


def minus(a, b, limit=2.0):
    return None if a is None or b is None else max(-limit, min(limit, a - b))


def features(panel, key, year):
    """Numbers for one college from the files up to `year`. Later files are never read."""
    now = panel[year][key]
    past = {k: panel.get(year - k, {}).get(key) for k in (1, 3)}

    def change(name, k):
        old = past[k]
        return minus(log(now[name]), log(old[name])) if old else None

    sizes = [panel[y][key]["UGDS"] for y in range(year - 10, year + 1) if key in panel.get(y, {})]
    sizes = [s for s in sizes if s]
    students = (now["UGDS"] or 0) + (now["GRADS"] or 0)
    endowment = now["ENDOWEND"] or 0
    old = past[3]
    values = [
        log(now["UGDS"]), change("UGDS", 1), change("UGDS", 3),
        minus(log(now["UGDS"]), log(max(sizes))) if sizes and now["UGDS"] else None,
        now["RET_FT4"], minus(now["RET_FT4"], old["RET_FT4"]) if old else None,
        log(now["TUITFTE"], 100), change("TUITFTE", 3), log(now["INEXPFTE"], 100),
        minus(log(now["INEXPFTE"], 100), log(now["TUITFTE"], 100)),
        log(now["AVGFACSAL"], 100), change("AVGFACSAL", 3), now["PFTFAC"],
        math.log1p(max(0, endowment) / students) if students else None, float(not now["ENDOWEND"]),
        now["C150_4"], now["ADM_RATE"], log(now["TUITIONFEE_IN"], 100), now["PPTUG_EF"],
        float(sum(now[n] is None for n in RAW)),
    ]  # fmt: skip
    return values
