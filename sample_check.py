"""Draw a random sample of events for checking by hand.

python sample_check.py --kind inferred --n 60 --seed 1
python sample_check.py --kind explicit --n 40 --seed 2

The draw is from the events flows.py actually uses (after the proper-noun and
orthographic filters). It takes the entries with the smallest hash of (seed, language,
headword) rather than a random sample of rows, so a rebuild that adds or drops a few
hundred events elsewhere leaves the sample, and the verdicts, where they were. Writes
tables/check_<kind>.csv with an empty verdict column; verdicts already in that file are
kept for rows that are drawn again. Verdicts are one of:

    right      the donor is the language the receiver took the word from
    ultimate   the donor is a source of that language's word, an intermediary skipped
    coinage    formed in the receiver from the donor's elements, not borrowed
    unsure     the etymology does not settle it
    wrong      none of the above
"""
import argparse
import hashlib
import os

import pandas as pd

import flows

COLS = ["entry_lang", "entry_term", "recv", "recv_term", "donor", "donor_term", "reltype"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["inferred", "explicit"], required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    ev, _ = flows.filtered()
    ev = ev[ev.kind == args.kind]
    key = [hashlib.md5("{}|{}|{}".format(args.seed, a, b).encode("utf-8")).hexdigest()
           for a, b in zip(ev.entry_lang, ev.entry_term)]
    s = ev.assign(key=key).sort_values("key").head(args.n)[COLS]
    path = "tables/check_{}.csv".format(args.kind)
    if os.path.exists(path):
        old = pd.read_csv(path)[COLS[:2] + ["verdict", "note"]]
        s = s.merge(old, on=COLS[:2], how="left")
    else:
        s["verdict"], s["note"] = "", ""
    os.makedirs("tables", exist_ok=True)
    s.to_csv(path, index=False)
    todo = s.verdict.isna() | (s.verdict == "")
    print("{} -> {} rows, {} still to judge".format(path, len(s), int(todo.sum())))


if __name__ == "__main__":
    main()
