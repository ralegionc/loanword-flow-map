"""Turn Wiktionary etymology rows into borrowing events: which stage of which language
took a word from which other language.

The obvious reading, one event per "borrowed from" template, misses most of the Middle
Ages. English Wiktionary rarely writes "Middle English borrowed this from Old French".
It writes, on the English page,

    From Middle English beef, from Anglo-Norman beof, Old French buef, from Latin bōs

which is an inheritance (English <- Middle English) followed by a plain "derived from".
The loan is the first hop that leaves the English line, and it happened in the Middle
English period. So each entry is walked in the order Wiktionary wrote it:

  - a hop to an earlier stage of the same lineage moves the walk back in time;
  - a "borrowed from" template (any of the five kinds) into another lineage is an
    explicit event;
  - a "derived from" into another lineage is an inferred event, unless that lineage is
    an ancestor (Latin for Spanish), where inherited and learned cannot be told apart;
  - "inherited from" another lineage, any proto-language, or an affix / compound /
    clipping / calque row first means the word was not borrowed at this end, and the
    walk stops without an event.

Only the first event of each entry is kept: later hops in the same chain describe the
donor's history, and Wiktionary writes those far less carefully. A loan found below an
inheritance line is attached to the latest stage that coexisted with the donor (see
attach()), because that is usually a merger listed after the inherited line. Events found by
walking from a later stage (the English page) and recorded on the earlier stage's own
page (a Middle English entry) are deduplicated on (stage, word, donor lineage).

Writes data/events.parquet (data/events_deepest.parquet with --attach deepest).
"""
import argparse
import os

import duckdb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

import languages as L

BOR = ("borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from",
       "orthographic_borrowing_from", "unadapted_borrowing_from")
HOP = BOR + ("inherited_from", "derived_from")
STOP = ("has_affix", "has_prefix", "has_prefix_with_root", "has_suffix", "has_suffix_with_root",
        "has_confix", "compound_of", "blend_of", "clipping_of", "back-formation_from",
        "abbreviation_of", "initialism_of", "is_onomatopoeic", "named_after", "calque_of",
        "semantic_loan_of", "phono-semantic_matching_of")


def load_hops():
    t = pq.read_table("data/etymology.parquet",
                      columns=["term_id", "lang", "term", "reltype", "related_lang", "related_term"])
    t = t.append_column("rid", [np.arange(t.num_rows)])
    con = duckdb.connect()
    con.register("t", t)
    q = """
        with s as (select term_id, min(rid) stop_rid from t
                   where reltype in {stop} group by term_id)
        select t.term_id, t.rid, trim(t.lang) lang, t.term, t.reltype,
               trim(t.related_lang) related_lang, t.related_term   -- a few names carry spaces
        from t left join s using (term_id)
        where t.reltype in {hop} and (s.stop_rid is null or t.rid < s.stop_rid)
        order by t.term_id, t.rid
    """.format(stop=STOP, hop=HOP)
    return con.sql(q).df(), t.num_rows


def attach(chain, donor):
    """Which stage of an inheritance chain took the loan?

    chain is [(stage, term), ...] from the entry back in time. A loan listed after
    an inheritance line ("Middle English fenell, from Old English fenol, and Old French
    fenoil") is usually a merger or a later influence, not a loan into the oldest
    stage, so it goes to the latest stage that overlaps the donor in time. A
    present-day entry is not a candidate: its inheritance from Middle English already
    says the word was there before. A learned donor stays at the deepest stage: Old
    English candel really was taken from Latin by Old English. The cost is that an
    Old Norse loan into late Old English, written on a Middle English page, is dated
    to Middle English.
    """
    if len(chain) == 1 or L.learned(donor):
        return chain[-1]
    d = L.interval(donor)
    if d is None:
        return chain[-1]
    entry = L.interval(chain[0][0])
    start = 1 if entry is None or entry[1] >= L.END else 0
    for stage, term in chain[start:]:
        s = L.interval(stage)
        if s is not None and min(s[1], d[1]) > max(s[0], d[0]):
            return stage, term
    return chain[-1]


def walk(lang, term, hops, deepest=False):
    """hops: list of (reltype, related_lang, related_term) in written order.

    deepest=True gives every loan to the stage where the walk found it, instead of
    attach(); sensitivity.py uses it to show what attach() changes.
    """
    chain = [(lang, term)]
    cur_lin = L.lineage(lang)
    for reltype, rlang, rterm in hops:
        if rlang is None or rlang in L.CONSTRUCTED:
            continue
        if L.is_proto(rlang):
            return None
        rlin = L.lineage(rlang)
        if rlin == cur_lin:
            # an earlier stage of the same language: carry on from there
            cur = chain[-1][0]
            a, b = L.interval(rlang), L.interval(cur)
            if rlang != cur and (a is None or b is None or a[0] <= b[0]):
                chain.append((rlang, rterm))
            else:
                chain[-1] = (cur, rterm)
            continue
        if reltype == "inherited_from":
            return None
        if reltype in BOR:
            kind = "explicit"
        elif rlin in L.ancestors(cur_lin):
            return None
        else:
            kind = "inferred"
        recv, recv_term = chain[-1] if deepest else attach(chain, rlang)
        return dict(recv=recv, recv_term=recv_term, donor=rlang, donor_term=rterm,
                    kind=kind, reltype=reltype, depth=len(chain) - 1,
                    found_at=chain[-1][0])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attach", choices=["latest", "deepest"], default="latest",
                    help="where a loan found below an inheritance line goes (see attach())")
    args = ap.parse_args()
    deepest = args.attach == "deepest"
    out = "data/events_deepest.parquet" if deepest else "data/events.parquet"

    hops, n_rows = load_hops()
    for col in ("lang", "related_lang"):
        names = hops[col].dropna().unique()
        hops[col] = hops[col].map(dict(zip(names, map(L.normalize, names))))
    print("{:,} etymology rows, {:,} hop rows before the first affix/compound row".format(
        n_rows, len(hops)))

    events = []
    n_entries = 0
    ids = hops.term_id.values
    cuts = np.flatnonzero(ids[1:] != ids[:-1]) + 1
    starts = np.r_[0, cuts]
    ends = np.r_[cuts, len(hops)]
    lang = hops.lang.values
    term = hops.term.values
    rel = hops.reltype.values
    rlang = hops.related_lang.values
    rterm = hops.related_term.values
    for a, b in zip(starts, ends):
        if L.excluded(lang[a]):
            continue
        n_entries += 1
        ev = walk(lang[a], term[a], list(zip(rel[a:b], rlang[a:b], rterm[a:b])), deepest)
        if ev is not None:
            ev["entry_lang"], ev["entry_term"] = lang[a], term[a]
            events.append(ev)

    ev = pd.DataFrame(events)
    ev["recv_lin"] = ev.recv.map(L.lineage)
    ev["donor_lin"] = ev.donor.map(L.lineage)
    n_raw = len(ev)
    # prefer the event recorded on the receiving stage's own page
    ev = (ev.sort_values("depth", kind="stable")
            .drop_duplicates(["recv", "recv_term", "donor_lin"], keep="first")
            .reset_index(drop=True))
    os.makedirs("data", exist_ok=True)
    ev.to_parquet(out, index=False)

    print("{:,} entries walked, {:,} events, {:,} after removing the same loan seen from two pages".format(
        n_entries, n_raw, len(ev)))
    print(ev.kind.value_counts().to_string())
    print("events reached by walking back through an earlier stage: {:,}".format(int((ev.depth > 0).sum())))


if __name__ == "__main__":
    main()
