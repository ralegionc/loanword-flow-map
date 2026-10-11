"""Who lent to whom, era by era, and which pairs swapped direction.

Four things stand between the raw event counts and an answer.

1.  English Wiktionary documents English best, so raw counts measure editors as much
    as history: it records twenty times more dated loans into Romanian than into Russian.
    Every comparison below is made on shares instead. s(A->B, era) is the fraction of
    B's loans in that era that came from A. A share is still exposed to uneven
    coverage of donors inside one receiver's entries, but not to how thoroughly the
    receiver itself was documented.

2.  A loan is dated only by the stage of the receiving language (Middle English,
    1150-1500), cut to the years the donor stage existed (languages.window). That is
    an interval, not a year. Each event is spread uniformly over its interval and
    split between eras in proportion to the overlap, which is what archaeologists
    call aoristic analysis. The eras are broad on purpose: before 1100, 1100-1500,
    after 1500 are the boundaries most stage periodisations share, and nothing finer
    is identified for most languages.

3.  Direction. For a pair A, B and an era,

        D = log10( s(A->B) / s(B->A) )

    is positive when A matters more to B's borrowing than B does to A's. Shares here
    use a half-count pseudocount so that a zero is finite. Its standard error comes
    from a Poisson(1) multiplier bootstrap over events; each event is a different
    dictionary entry, so there is nothing to cluster on.

4.  Many pairs are tested, so a reversal has to survive a correction for that. A pair
    reverses if D is positive in one era and negative in a later one. Both halves have
    to hold, so the pair's p-value is the larger of the two era p-values (an
    intersection-union test), times the number of era pairs it could have been tested
    on. Holm's procedure then runs across every pair with a direction in at least two
    eras. The older rule, a 95% interval excluding zero in each era with no
    correction, is kept in the output as `nominal` for comparison.

Writes out/pairs_all, pairs_era, succession, direction, reversals, biography (csv) and
out/summary.json. `--explicit` keeps only loans an editor marked with a borrowing
template, as a check on the inferred ones. sensitivity.py reruns the reversal test
under other choices through analyse() and reversal_test().
"""
import argparse
import itertools
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

import languages as L

BOUNDS = (1100, 1500)   # era boundaries
MIN_LOANS = 30          # a receiver needs this many (weighted) loans in an era to have shares
MIN_PAIR = 20           # and a pair this many loans between them, either way, to have a direction
ALPHA = 0.05            # family-wise, after Holm
CASED_NOUNS = {"German", "Low German"} | {k for k, v in L.ANCESTORS.items() if "German" in v}
BIOGRAPHIES = ["English", "German", "Turkish", "Japanese", "Spanish", "Russian", "Persian",
               "Hungarian", "Dutch", "Armenian"]


def eras(bounds=BOUNDS):
    """[(start, end, name), ...] for era boundaries such as (1100, 1500)."""
    edges = [-3000] + list(bounds) + [L.END]
    names = (["before {}".format(bounds[0])] +
             ["{}-{}".format(a, b) for a, b in zip(bounds[:-1], bounds[1:])] +
             ["after {}".format(bounds[-1])])
    return [(a, b, n) for a, b, n in zip(edges[:-1], edges[1:], names)]


ERAS = eras()


def filtered(explicit_only=False, keep_orthographic=False, path="data/events.parquet"):
    """The events this analysis uses, and how many each filter removed."""
    ev = pd.read_parquet(path)
    n0 = len(ev)
    ev = ev[~ev.recv.map(L.excluded) & ~ev.donor.map(L.excluded)]
    n_lang = len(ev)
    # proper nouns: surnames and place names track migration and maps, not vocabulary.
    # Detectable only in cased scripts, and not in languages that capitalise every noun.
    cap = ev.entry_term.str[:1].str.isupper().fillna(False) & ~ev.recv_lin.isin(CASED_NOUNS)
    ev = ev[~cap]
    n_prop = len(ev)
    # an orthographic borrowing copies a written form, not a word. Here that is mostly
    # Japanese place, company and era names written in Chinese characters, and
    # Sumerograms in Akkadian, which no capital letter gives away.
    if not keep_orthographic:
        ev = ev[ev.reltype != "orthographic_borrowing_from"]
    n_orth = len(ev)
    if explicit_only:
        ev = ev[ev.kind == "explicit"]
    ev = ev.reset_index(drop=True)
    counts = dict(events=n0, after_language_filter=n_lang, after_proper_noun_filter=n_prop,
                  after_orthographic_filter=n_orth, analysed=len(ev),
                  inferred_share=float((ev.kind == "inferred").mean()))
    return ev, counts


def date(ev, midpoint=False):
    """Add each event's window [lo, hi). midpoint=True collapses it to its middle year."""
    w = [L.window(r, d) for r, d in zip(ev.recv, ev.donor)]
    ev = ev.copy()
    ev["lo"] = [x[0] if x else np.nan for x in w]
    ev["hi"] = [x[1] if x else np.nan for x in w]
    if midpoint:
        mid = (ev.lo + ev.hi) / 2
        ev["lo"], ev["hi"] = mid - 0.5, mid + 0.5
    return ev


def load(explicit_only=False):
    ev, counts = filtered(explicit_only)
    ev = date(ev)
    counts["dated"] = int(ev.lo.notna().sum())
    return ev, counts


def overlap_weights(lo, hi, bins):
    """Aoristic split of each [lo, hi) over the bins [(a, b), ...]."""
    W = np.zeros((len(lo), len(bins)))
    span = hi - lo
    for j, (a, b) in enumerate(bins):
        W[:, j] = np.clip(np.minimum(hi, b) - np.maximum(lo, a), 0, None) / span
    return W


class Flows:
    """Weighted loan counts on a dense (receiver, donor, era) grid."""

    def __init__(self, d, W):
        self.lins = pd.Index(sorted(set(d.recv_lin) | set(d.donor_lin)))
        self.r = self.lins.get_indexer(d.recv_lin)
        self.g = self.lins.get_indexer(d.donor_lin)
        self.W = W
        self.n = len(self.lins)
        self.flat = self.r * self.n + self.g

    def counts(self, weights):
        C = np.zeros((self.n * self.n, self.W.shape[1]))
        for j in range(self.W.shape[1]):
            C[:, j] = np.bincount(self.flat, weights=weights * self.W[:, j],
                                  minlength=self.n * self.n)
        C = C.reshape(self.n, self.n, -1)                 # [receiver, donor, era]
        return C, C.sum(axis=1)                           # totals [receiver, era]


def succession(C, N, ok):
    """Mean share each donor holds across the receivers in `ok`, per era. [era, donor]"""
    out = np.zeros((C.shape[2], C.shape[0]))
    for j in range(C.shape[2]):
        rows = np.flatnonzero(ok[:, j])
        sh = C[rows, :, j] / np.maximum(N[rows, j], 1e-12)[:, None]
        sh[np.arange(len(rows)), rows] = np.nan        # a language does not lend to itself
        out[j] = np.nanmean(sh, axis=0)
    return out


def direction(C, N, A, B):
    """D for pairs (A[k], B[k]) in each era; > 0 means A matters more to B than B to A."""
    S = (C + 0.5) / (N[:, None, :] + 1.0)               # pseudocounted share [recv, donor, era]
    return np.log10(S[B, A, :] / S[A, B, :])


def analyse(d, era_list=ERAS, min_loans=MIN_LOANS, boot=300, seed=0, full=False):
    """Counts, shares, D and its bootstrap for the dated events d.

    full=True also bootstraps every receiver-donor share and the succession, which only
    main() needs.
    """
    W = overlap_weights(d.lo.values, d.hi.values, [(a, b) for a, b, _ in era_list])
    F = Flows(d, W)
    C, N = F.counts(np.ones(len(d)))
    ok = N >= min_loans
    # every unordered pair of languages that both have shares in at least one era
    cand = np.flatnonzero(ok.any(axis=1))
    A, B = np.array([(a, b) for i, a in enumerate(cand) for b in cand[i + 1:]
                     if (C[a, b].sum() + C[b, a].sum()) > 0]).T
    D = direction(C, N, A, B)
    res = dict(W=W, F=F, C=C, N=N, ok=ok, A=A, B=B, D=D, eras=era_list)

    rng = np.random.default_rng(seed)
    Db = np.empty((boot,) + D.shape)
    if full:
        SU = succession(C, N, ok)
        nz = np.flatnonzero(C.sum(axis=2).ravel() > 0)   # receiver-donor cells with loans
        Sb = np.empty((boot, len(nz), len(era_list)))
        SUb = np.empty((boot,) + SU.shape)
    for b in range(boot):
        Cb, Nb = F.counts(rng.poisson(1.0, len(d)).astype(float))
        Db[b] = direction(Cb, Nb, A, B)
        if full:
            Sb[b] = (Cb / np.maximum(Nb[:, None, :], 1e-12)).reshape(-1, len(era_list))[nz]
            SUb[b] = succession(Cb, Nb, ok)
    res["Db"] = Db
    if full:
        res.update(SU=SU, nz=nz, Sb=Sb, SUb=SUb)
    return res


def direction_table(res, min_pair=MIN_PAIR):
    """One row per pair and era where both languages have shares and trade min_pair loans."""
    F, C, N, ok, A, B, D, Db = (res[k] for k in ("F", "C", "N", "ok", "A", "B", "D", "Db"))
    D_lo, D_hi = np.percentile(Db, [2.5, 97.5], axis=0)
    se = Db.std(axis=0, ddof=1)
    rows = []
    for k in range(len(A)):
        a, b = A[k], B[k]
        for j, (_, _, name) in enumerate(res["eras"]):
            if not (ok[a, j] and ok[b, j]) or C[b, a, j] + C[a, b, j] < min_pair:
                continue
            if se[k, j] > 0:
                p = 2 * norm.sf(abs(D[k, j]) / se[k, j])
            else:
                p = 0.0 if D[k, j] != 0 else 1.0
            rows.append(dict(a=F.lins[a], b=F.lins[b], era=name, era_i=j,
                             loans_a_to_b=C[b, a, j], loans_b_to_a=C[a, b, j],
                             share_a_in_b=C[b, a, j] / N[b, j], share_b_in_a=C[a, b, j] / N[a, j],
                             D=D[k, j], D_lo=D_lo[k, j], D_hi=D_hi[k, j], se=se[k, j], p=p))
    return pd.DataFrame(rows)


def holm(p):
    """Holm-adjusted p-values, in the original order."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.minimum(1, np.maximum.accumulate(p[order] * (len(p) - np.arange(len(p)))))
    out = np.empty_like(adj)
    out[order] = adj
    return out


def reversal_test(di, alpha=ALPHA):
    """Every pair with a direction in two or more eras, tested for a change of sign.

    Returns one row per testable pair, sorted by adjusted p, with `reversal` (survives
    Holm at alpha) and `nominal` (the uncorrected rule: 95% intervals that exclude zero
    with opposite signs, the earlier positive one first or the other way round).
    """
    rows = []
    for (a, b), g in di.groupby(["a", "b"]):
        if len(g) < 2:
            continue
        g = g.sort_values("era_i")
        combos = list(itertools.combinations(range(len(g)), 2))
        best = None
        for i, j in combos:
            e1, e2 = g.iloc[i], g.iloc[j]
            if np.sign(e1.D) == np.sign(e2.D):
                continue
            p_iut = max(e1.p, e2.p)
            if best is None or p_iut < best[0]:
                best = (p_iut, e1, e2)
        sig = (g.D_lo > 0) | (g.D_hi < 0)
        s = np.sign(g.D[sig].values)
        nominal = bool(len(s) >= 2 and (s[1:] != s[:-1]).any())
        if best is None:
            rows.append(dict(pair="{} / {}".format(a, b), p_pair=1.0, nominal=nominal))
            continue
        p, e1, e2 = best
        rows.append(dict(pair="{} / {}".format(a, b), p_pair=min(1.0, p * len(combos)),
                         nominal=nominal,
                         early_era=e1.era, early_lender=a if e1.D > 0 else b,
                         early_ratio=10 ** abs(e1.D),
                         early_loans="{:.0f} vs {:.0f}".format(e1.loans_a_to_b, e1.loans_b_to_a),
                         late_era=e2.era, late_lender=a if e2.D > 0 else b,
                         late_ratio=10 ** abs(e2.D),
                         late_loans="{:.0f} vs {:.0f}".format(e2.loans_a_to_b, e2.loans_b_to_a)))
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p_pair.values)
    out["reversal"] = out.p_holm < alpha
    return out.sort_values("p_holm").reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--explicit", action="store_true", help="explicit borrowing templates only")
    ap.add_argument("--boot", type=int, default=300)
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    tag = args.tag or ("_explicit" if args.explicit else "")
    os.makedirs("out", exist_ok=True)

    ev, counts = load(args.explicit)
    print(", ".join("{} {:,}".format(k.replace("_", " "), v) for k, v in counts.items()
                    if k != "inferred_share"))

    (ev.groupby(["donor_lin", "recv_lin"]).size().rename("n").reset_index()
       .sort_values("n", ascending=False)
       .to_csv("out/pairs_all{}.csv".format(tag), index=False))
    (ev.groupby("recv_lin").size().rename("received").to_frame()
       .join(ev.groupby("donor_lin").size().rename("lent"), how="outer").fillna(0)
       .astype(int).sort_values("received", ascending=False)
       .to_csv("out/lineage_totals{}.csv".format(tag)))

    d = ev[ev.lo.notna()].reset_index(drop=True)
    res = analyse(d, ERAS, boot=args.boot, full=True)
    F, C, N, ok, W = (res[k] for k in ("F", "C", "N", "ok", "W"))
    names = [e[2] for e in ERAS]

    # pairs_era: every receiver-donor cell with loans, its share and interval
    nz = res["nz"]
    ri, gi = np.unravel_index(nz, (F.n, F.n))
    S = (C / np.maximum(N[:, None, :], 1e-12)).reshape(-1, len(ERAS))[nz]
    lo, hi = np.percentile(res["Sb"], [2.5, 97.5], axis=0)
    pe = pd.DataFrame([dict(recv_lin=F.lins[ri[k]], donor_lin=F.lins[gi[k]], era=names[j],
                            w=C[ri[k], gi[k], j], recv_total=N[ri[k], j],
                            share=S[k, j], lo=lo[k, j], hi=hi[k, j])
                       for k in range(len(nz)) for j in range(len(ERAS))
                       if C[ri[k], gi[k], j] > 0])
    pe.sort_values(["era", "recv_lin", "w"], ascending=[True, True, False]).to_csv(
        "out/pairs_era{}.csv".format(tag), index=False)

    # succession: how much of a typical language's borrowing did each donor supply?
    # Every receiver with enough loans counts once, however well documented.
    SU = res["SU"]
    su_lo, su_hi = np.nanpercentile(res["SUb"], [2.5, 97.5], axis=0)
    top = np.full((F.n, len(ERAS)), -1)
    for j in range(len(ERAS)):
        top[ok[:, j], j] = C[ok[:, j], :, j].argmax(axis=1)
    succ = pd.DataFrame([dict(era=names[j], donor_lin=F.lins[g], mean_share=SU[j, g],
                              lo=su_lo[j, g], hi=su_hi[j, g], receivers=int(ok[:, j].sum()),
                              top_donor_of=int((top[:, j] == g).sum()))
                         for j in range(len(ERAS)) for g in range(F.n) if SU[j, g] > 0])
    succ.sort_values(["era", "mean_share"], ascending=[True, False]).to_csv(
        "out/succession{}.csv".format(tag), index=False)

    # direction per pair and era, and the reversal test
    di = direction_table(res)
    di.to_csv("out/direction{}.csv".format(tag), index=False)
    rt = reversal_test(di)
    rt.to_csv("out/reversal_test{}.csv".format(tag), index=False)
    rt[rt.reversal | rt.nominal].to_csv("out/reversals{}.csv".format(tag), index=False)

    # biography: where a few languages got their loans, century by century
    cents = list(range(500, 2000, 100))
    Wc = overlap_weights(d.lo.values, d.hi.values, [(c, c + 100) for c in cents])
    bio = []
    for lin in BIOGRAPHIES:
        m = (d.recv_lin == lin).values
        tot = Wc[m].sum(axis=0)
        for donor, grp in d[m].groupby("donor_lin"):
            wsum = Wc[grp.index.values].sum(axis=0)
            bio += [dict(recv_lin=lin, donor_lin=donor, century=c, w=x, total=t, share=x / t)
                    for c, x, t in zip(cents, wsum, tot) if t > 0 and x > 0]
    pd.DataFrame(bio).to_csv("out/biography{}.csv".format(tag), index=False)

    counts.update(lineages=int(F.n), receivers_with_shares=dict(zip(names, ok.sum(axis=0).tolist())),
                  dated_by_era=dict(zip(names, W.sum(axis=0).round(0).tolist())),
                  pairs_tested=int(len(res["A"])), pairs_with_direction_in_two_eras=int(len(rt)),
                  reversals_nominal=int(rt.nominal.sum()), reversals_holm=int(rt.reversal.sum()))
    with open("out/summary{}.json".format(tag), "w") as f:
        json.dump(counts, f, indent=1)
    print("dated loans by era: " + ", ".join("{} {:,.0f}".format(n, x)
                                             for n, x in zip(names, W.sum(axis=0))))
    print("receivers with >= {} loans: {}".format(MIN_LOANS, counts["receivers_with_shares"]))
    print("{} pairs testable; reversals: {} nominal, {} after Holm -> out/reversals{}.csv".format(
        len(rt), int(rt.nominal.sum()), int(rt.reversal.sum()), tag))
    print(rt[rt.reversal | rt.nominal][["pair", "early_era", "early_lender", "late_era",
                                         "late_lender", "p_pair", "p_holm", "nominal",
                                         "reversal"]].to_string(index=False))


if __name__ == "__main__":
    main()
