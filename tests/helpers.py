"""Everything here is invented: small zips in the real College Scorecard column layout."""

import csv
import io
import zipfile

from closurewatch.scorecard import NUMBERS, TEXT, colleges


def row(key, name="Alpha College", **over):
    return dict.fromkeys(TEXT, "") | {
        "UNITID": key, "OPEID6": key, "INSTNM": name, "STABBR": "OH", "CONTROL": "2", "PREDDEG": "3",
        "HIGHDEG": "4", "CURROPER": "1", "UGDS": 1000.0, "GRADS": 100.0, "TUITFTE": 12000.0,
        "INEXPFTE": 8000.0, "AVGFACSAL": 6000.0, "PFTFAC": 0.6, "RET_FT4": 0.7, "C150_4": 0.5,
        "ADM_RATE": 0.6, "ENDOWEND": 2e7, "PCTPELL": 0.4, "PCTFLOAN": 0.5, "TUITIONFEE_IN": 30000.0,
        "PPTUG_EF": 0.1,
    } | over  # fmt: skip


def panel(files):
    return {year: colleges(rows) for year, rows in files.items()}


def write_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for year, rows in files.items():
            text = io.StringIO()
            w = csv.DictWriter(text, TEXT + NUMBERS)
            w.writeheader()
            w.writerows({k: "NULL" if v is None else v for k, v in r.items()} for r in rows)
            z.writestr(f"MERGED{year}_{(year + 1) % 100:02d}_PP.csv", "\ufeff" + text.getvalue())
            z.writestr(f"__MACOSX/._MERGED{year}_{(year + 1) % 100:02d}_PP.csv", "junk")
    return str(path)
