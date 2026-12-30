"""Command line entry point."""

import argparse
import sys
import time
import zipfile

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="closurewatch", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("demo", help="show the recorded test results and write a page, offline")
    p.add_argument("--out", default="demo/index.html")
    for name, text in (("rank", "rank colleges that are open now, as CSV"),
                       ("train", "tune, test and fit (needs the train extra)")):  # fmt: skip
        p = sub.add_parser(name, help=text)
        p.add_argument("--data", required=True, help="the College Scorecard 'All Data Files' zip")
        if name == "rank":
            p.add_argument("--state", help="two-letter code")
            p.add_argument("--top", type=int, default=25)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            from . import demo

            start = time.time()
            print(demo.run(args.out))
            print(f"wrote {args.out} in {time.time() - start:.1f}s")
        elif args.command == "rank":
            from . import watch
            from .scorecard import years_in
            from .train import read_panel

            if args.top < 1:
                raise ValueError("--top must be 1 or more")
            panel = read_panel(args.data, first=max(years_in(args.data)) - 12)
            year, rows = watch.rank(panel, state=args.state, top=args.top)
            print(f"figures from {year}-{(year + 1) % 100:02d}; a high chance is a reason to look, not a verdict", file=sys.stderr)
            watch.write(rows, sys.stdout)
        else:
            from .train import run

            run(args.data)
    except zipfile.BadZipFile:
        print("closurewatch: that file is not a zip archive", file=sys.stderr)
        return 2
    except (ValueError, OSError) as e:
        print(f"closurewatch: {e}", file=sys.stderr)
        return 2
    return 0
