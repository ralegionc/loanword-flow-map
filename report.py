"""Print every number quoted in the README from the saved outputs.

python report.py > out/summary.md
"""
import json

import numpy as np
import pandas as pd

from languages import lineage

ERAS = ["before 1100", "1100-1500", "after 1500"]
WATCH = [("Chinese", "Japanese"), ("English", "French"), ("Arabic", "Persian"), ("Greek", "Latin"),
         ("Arabic", "Spanish"), ("Persian", "Turkish"), ("Chinese", "Korean")]


def pct(x):
    return "{:.1f}%".format(100 * x)


def ratio(D):
    return "{:.1f}x".format(10 ** abs(D))


def direction_cell(di, a, b, era):
    lo_, hi_ = sorted([a, b])
    r = di[(di.a == lo_) & (di.b == hi_) & (di.era == era)]
    if not len(r):
        return "too few loans"
    r = r.iloc[0]
    sign = 1 if lo_ == a else -1
    D, lo, hi = sign * r.D, sign * r.D_lo, sign * r.D_hi
    lo, hi = min(lo, hi), max(lo, hi)
    sig = lo > 0 or hi < 0
    if D < 0:                                   # state it from the side that lends more
        a, D, lo, hi = b, -D, -hi, -lo
    return "{} {} [{:.1f}, {:.1f}]{}".format(a, ratio(D), 10 ** lo, 10 ** hi,
                                            "" if sig else " (not significant)")


def main():
    s = json.load(open("out/summary.json"))
    sx = json.load(open("out/summary_explicit.json"))
    print("## Data\n")
    for k, v in s.items():
        print("- {}: {}".format(k.replace("_", " "), v))
    print("- explicit-only dated: {:,}, receivers with shares {}".format(
        sx["dated"], sx["receivers_with_shares"]))

    tot = pd.read_csv("out/lineage_totals.csv", index_col=0)
    print("\nlargest receivers (all events, dated or not):",
          ", ".join("{} {:,}".format(i, r.received) for i, r in tot.head(8).iterrows()))

    for kind in ("inferred", "explicit"):
        v = pd.read_csv("tables/check_{}.csv".format(kind))
        print("\n## Hand check of {} {} events\n".format(len(v), kind))
        print(v.verdict.value_counts().to_string())
        u = v[v.verdict == "ultimate"]
        if len(u):
            print("ultimate donors: " + ", ".join(
                "{} {}".format(k, n) for k, n in u.donor.map(lineage).value_counts().items()))

    print("\n## Succession (mean share across receivers)\n")
    succ = pd.read_csv("out/succession.csv")
    succx = pd.read_csv("out/succession_explicit.csv")
    for era in ERAS:
        g = succ[succ.era == era].head(7)
        gx = succx[succx.era == era].head(3)
        print("{} ({} languages): ".format(era, g.receivers.iloc[0]) + "; ".join(
            "{} {} [{}, {}], top for {}".format(r.donor_lin, pct(r.mean_share), pct(r.lo),
                                                pct(r.hi), r.top_donor_of)
            for r in g.itertuples()))
        print("   explicit only: " + "; ".join(
            "{} {}".format(r.donor_lin, pct(r.mean_share)) for r in gx.itertuples()))

    print("\n## Top donor of each receiver\n")
    pe = pd.read_csv("out/pairs_era.csv")
    pe = pe[pe.recv_total >= 30]
    for era in ERAS:
        g = pe[pe.era == era].sort_values("w", ascending=False).groupby("recv_lin").head(1)
        g = g.sort_values("recv_total", ascending=False)
        print("{}: ".format(era) + "; ".join(
            "{} <- {} {} (n={:.0f})".format(r.recv_lin, r.donor_lin, pct(r.share), r.recv_total)
            for r in g.itertuples()))

    print("\n## Reversals\n")
    rev = pd.read_csv("out/reversals.csv")
    di = pd.read_csv("out/direction.csv")
    dx = pd.read_csv("out/direction_explicit.csv")
    print("| pair | earlier | later | explicit only, earlier | explicit only, later | p | p, Holm |")
    print("|---|---|---|---|---|---|---|")
    for r in rev.itertuples():
        a, b = r.pair.split(" / ")
        e_other = b if r.early_lender == a else a
        l_other = b if r.late_lender == a else a
        print("| {} | {}: {} | {}: {} | {} | {} | {:.1e} | {:.1e} |".format(
            r.pair, r.early_era, direction_cell(di, r.early_lender, e_other, r.early_era),
            r.late_era, direction_cell(di, r.late_lender, l_other, r.late_era),
            direction_cell(dx, r.early_lender, e_other, r.early_era),
            direction_cell(dx, r.late_lender, l_other, r.late_era), r.p_pair, r.p_holm))
        print("|   loans, A to B vs B to A | {} | {} | | | | |".format(r.early_loans, r.late_loans))
    rt = pd.read_csv("out/reversal_test.csv")
    print("\n{} pairs testable; {} reversals nominally, {} after Holm".format(
        len(rt), int(rt.nominal.sum()), int(rt.reversal.sum())))

    print("\n## Pairs that did not reverse\n")
    for a, b in WATCH:
        print("{} / {}: ".format(a, b) + "; ".join(
            "{} {}".format(era, direction_cell(di, a, b, era)) for era in ERAS))

    print("\n## Shares behind the headline pairs\n")
    for a, b in [("Dutch", "English"), ("English", "Dutch"), ("Chinese", "Japanese"),
                 ("Japanese", "Chinese"), ("French", "English"), ("English", "French"),
                 ("Czech", "Polish"), ("Polish", "Czech"), ("Low German", "Swedish"),
                 ("Low German", "Danish"), ("Low German", "Norwegian")]:
        g = pe[(pe.donor_lin == a) & (pe.recv_lin == b)].set_index("era").reindex(ERAS)
        print("{} -> {}: ".format(a, b) + "; ".join(
            "{} {} of {:.0f}".format(era, pct(x.share), x.recv_total) if not np.isnan(x.share)
            else "{} -".format(era) for era, x in g.iterrows()))

    print("\n## Sensitivity\n")
    sv = pd.read_csv("out/sensitivity.csv")
    order = list(dict.fromkeys(sv.variant))
    hits = sv[sv.reversal]
    for name in order:
        g = sv[sv.variant == name]
        print("- {}: {} testable; {}".format(name, g.testable.iloc[0], ", ".join(
            g[g.reversal].pair) or "none"))
    print("\nreversal in how many of the {} variants:".format(len(order)))
    print(hits.pair.value_counts().to_string())

    bio = pd.read_csv("out/biography.csv")
    e = bio[(bio.recv_lin == "English")]
    me = e[(e.century >= 1200) & (e.century < 1400)].groupby("donor_lin").w.sum()
    print("\nEnglish 1200-1399, French share: {}".format(pct(me.get("French", 0) / me.sum())))


if __name__ == "__main__":
    main()
