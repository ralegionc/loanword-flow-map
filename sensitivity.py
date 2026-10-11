"""Does the list of reversals survive other reasonable choices?

Every threshold and boundary in flows.py and languages.py was picked by hand. This
reruns the full reversal test (Holm-corrected, as in flows.py) under each alternative,
one change at a time, and records which pairs reverse.

Writes out/sensitivity.csv, one row per variant and testable pair.
"""
import argparse
import os

import pandas as pd

import flows
import languages as L

VARIANTS = [
    ("baseline", {}),
    ("eras split at 1050 and 1500", dict(bounds=(1050, 1500))),
    ("eras split at 1150 and 1500", dict(bounds=(1150, 1500))),
    ("eras split at 1100 and 1450", dict(bounds=(1100, 1450))),
    ("eras split at 1100 and 1550", dict(bounds=(1100, 1550))),
    ("four eras, split at 1100, 1500 and 1800", dict(bounds=(1100, 1500, 1800))),
    ("a receiver needs 20 loans in an era", dict(min_loans=20)),
    ("a receiver needs 50 loans in an era", dict(min_loans=50)),
    ("a pair needs 10 loans in an era", dict(min_pair=10)),
    ("a pair needs 40 loans in an era", dict(min_pair=40)),
    ("modern-stage rule off (SHORT = 0)", dict(short=0)),
    ("modern-stage rule wider (SHORT = 300)", dict(short=300)),
    ("each loan at its window's midpoint, not spread", dict(midpoint=True)),
    ("loans below an inheritance line stay at the deepest stage",
     dict(path="data/events_deepest.parquet")),
    ("orthographic borrowings kept", dict(keep_orthographic=True)),
    ("explicit borrowing templates only", dict(explicit=True)),
]


def run(opts, boot):
    short = L.SHORT
    L.SHORT = opts.get("short", short)
    try:
        ev, _ = flows.filtered(opts.get("explicit", False), opts.get("keep_orthographic", False),
                               opts.get("path", "data/events.parquet"))
        d = flows.date(ev, opts.get("midpoint", False))
    finally:
        L.SHORT = short
    d = d[d.lo.notna()].reset_index(drop=True)
    res = flows.analyse(d, flows.eras(opts.get("bounds", flows.BOUNDS)),
                        min_loans=opts.get("min_loans", flows.MIN_LOANS), boot=boot)
    di = flows.direction_table(res, opts.get("min_pair", flows.MIN_PAIR))
    return flows.reversal_test(di)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=200)
    args = ap.parse_args()
    os.makedirs("out", exist_ok=True)
    rows = []
    for name, opts in VARIANTS:
        rt = run(opts, args.boot)
        rt.insert(0, "variant", name)
        rt["testable"] = len(rt)
        rows.append(rt)
        hits = rt[rt.reversal]
        print("{:<60} {:>3} testable, {} reversal(s): {}".format(
            name, len(rt), len(hits), ", ".join(hits.pair) or "none"))
    pd.concat(rows, ignore_index=True).to_csv("out/sensitivity.csv", index=False)


if __name__ == "__main__":
    main()
