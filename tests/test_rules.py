"""The rules the README describes, as executable examples.

None of these need the downloaded data: every language name used here is in the tables
in languages.py, and the walks run on hand-written hop lists shaped like Wiktionary's.
"""
import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

import build_events as B
import flows
import languages as L


@pytest.mark.parametrize("name, lineage", [
    ("Middle English", "English"), ("Old English", "English"), ("Anglo-Norman", "French"),
    ("Late Latin", "Latin"), ("New Latin", "Latin"), ("Ancient Greek", "Greek"),
    ("Byzantine Greek", "Greek"), ("Late Old Korean", "Korean"),
    ("Early Modern Korean", "Korean"), ("Egyptian Arabic", "Arabic"),
    ("Classical Nahuatl", "Nahuatl"), ("Ottoman Turkish", "Turkish"),
    ("Middle Chinese", "Chinese"), ("Hokkien", "Chinese"), ("Old Swedish", "Swedish"),
    ("Old Saxon", "Low German"), ("Ancient Macedonian", "Ancient Macedonian"),
    ("Ambonese Malay", "Malay"), ("Gandhari", "Prakrit"),
])
def test_lineage(name, lineage):
    assert L.lineage(name) == lineage


@pytest.mark.parametrize("lang", ["Rohingya", "Oriya", "Vaghri", "Spanish", "Icelandic"])
def test_inheritance_from_a_listed_ancestor_is_not_a_loan(lang):
    donor = {"Spanish": "Latin", "Icelandic": "Old Norse"}.get(lang, "Sanskrit")
    assert B.walk(lang, "x", [("derived_from", donor, "y")]) is None


@pytest.mark.parametrize("raw, name", [
    (" Bengali ", "Bengali"), ("okz", "Old Khmer"), ("sai-car-pro", "Proto-sai-car-pro"),
    ("French", "French")])
def test_normalize(raw, name):
    assert L.normalize(raw) == name


def test_a_language_family_is_not_a_donor():
    assert L.excluded("trk") and L.is_proto(L.normalize("sai-car-pro"))


def test_prefix_is_only_stripped_down_to_a_real_language():
    assert L.lineage("New Zealand English") != "Zealand English"


@pytest.mark.parametrize("recv, donor, expected", [
    ("Middle English", "Old French", (1150, 1400)),     # historical stage: the overlap
    ("Middle English", "Middle French", (1400, 1500)),  # even when it is short
    ("English", "Old French", (1150, 1400)),            # no overlap: back to Middle English
    ("Swedish", "Middle Low German", (1225, 1600)),     # short overlap: back to Old Swedish
    ("Spanish", "Andalusian Arabic", (900, 1610)),
    ("English", "Ottoman Turkish", (1500, 1928)),       # long overlap: kept
    ("English", "Arabic", (1500, 2023)),
    ("Japanese", "Middle Chinese", (800, 1200)),
    ("Spanish", "Latin", (1500, 2023)),                 # learned: bounded below only
])
def test_window(recv, donor, expected):
    assert L.window(recv, donor) == expected


def test_a_receiver_without_stage_dates_cannot_be_dated():
    assert L.window("Tagalog", "Spanish") is None


def test_no_window_is_ever_empty_whatever_short_is(monkeypatch):
    monkeypatch.setattr(L, "SHORT", 0)
    for recv in L.STAGES:
        for donor in ("Old French", "Middle Low German", "Latin", "English", "Ottoman Turkish"):
            w = L.window(recv, donor)
            assert w is None or w[0] < w[1], (recv, donor, w)


def test_beef_is_a_middle_english_loan():
    hops = [("inherited_from", "Middle English", "beef"),
            ("derived_from", "Anglo-Norman", "beof"),
            ("derived_from", "Old French", "buef"),
            ("derived_from", "Latin", "bōs")]
    ev = B.walk("English", "beef", hops)
    assert (ev["recv"], ev["donor"], ev["kind"]) == ("Middle English", "Anglo-Norman", "inferred")


def test_a_borrowing_template_is_explicit_and_only_the_first_hop_counts():
    hops = [("borrowed_from", "Dutch", "koffie"), ("derived_from", "Italian", "caffè")]
    ev = B.walk("English", "coffee", hops)
    assert (ev["recv"], ev["donor"], ev["kind"]) == ("English", "Dutch", "explicit")


def test_inheritance_from_an_ancestor_is_not_a_loan():
    hops = [("inherited_from", "Old Spanish", "noche"), ("inherited_from", "Latin", "noctem")]
    assert B.walk("Spanish", "noche", hops) is None


def test_derived_from_an_ancestor_is_ambiguous_and_skipped():
    assert B.walk("Spanish", "fábrica", [("derived_from", "Latin", "fabrica")]) is None


def test_a_learned_borrowing_from_an_ancestor_counts():
    ev = B.walk("Spanish", "fábrica", [("learned_borrowing_from", "Latin", "fabrica")])
    assert (ev["donor"], ev["kind"]) == ("Latin", "explicit")


def test_a_borrowing_inside_one_lineage_is_not_contact():
    assert B.walk("Greek", "x", [("learned_borrowing_from", "Ancient Greek", "y")]) is None


def test_reaching_a_proto_language_means_the_word_is_native():
    hops = [("inherited_from", "Middle English", "hous"), ("inherited_from", "Old English", "hūs"),
            ("inherited_from", "Proto-West Germanic", "*hūs")]
    assert B.walk("English", "house", hops) is None


def test_derived_from_a_non_ancestor_is_an_inferred_loan():
    ev = B.walk("English", "algebra", [("derived_from", "Medieval Latin", "algebra")])
    assert (ev["recv"], ev["kind"]) == ("English", "inferred")


def test_a_learned_donor_stays_at_the_deepest_stage():
    hops = [("inherited_from", "Middle English", "castel"),
            ("inherited_from", "Old English", "castel"),
            ("derived_from", "Late Latin", "castellum")]
    assert B.walk("English", "castle", hops)["recv"] == "Old English"


def test_a_merger_goes_to_the_latest_stage_that_coexisted_with_the_donor():
    hops = [("inherited_from", "Old English", "fenol"), ("derived_from", "Old French", "fenoil")]
    assert B.walk("Middle English", "fenell", hops)["recv"] == "Middle English"
    assert B.walk("Middle English", "fenell", hops, deepest=True)["recv"] == "Old English"


def test_a_modern_entry_is_never_the_receiver_below_an_inheritance_line():
    hops = [("inherited_from", "Middle English", "rewe"),
            ("inherited_from", "Old English", "hrēow"),
            ("derived_from", "Anglo-Norman", "ruwe")]
    assert B.walk("English", "rew", hops)["recv"] == "Middle English"


def test_overlap_weights_split_in_proportion():
    W = flows.overlap_weights(np.array([1000.0]), np.array([1200.0]),
                              [(a, b) for a, b, _ in flows.ERAS])
    assert np.allclose(W, [[0.5, 0.5, 0.0]])


def test_eras_from_boundaries():
    assert [n for _, _, n in flows.eras((1100, 1500, 1800))] == [
        "before 1100", "1100-1500", "1500-1800", "after 1800"]


def test_direction_is_positive_when_a_matters_more_to_b():
    # receiver 0 takes 50 of its 100 loans from 1; receiver 1 takes 1 of its 100 from 0
    C = np.zeros((2, 2, 1))
    C[0, 1, 0], C[1, 0, 0] = 50, 1
    N = np.array([[100.0], [100.0]])
    assert flows.direction(C, N, np.array([1]), np.array([0]))[0, 0] > 1


def test_holm():
    assert np.allclose(flows.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


def toy(rows):
    return pd.DataFrame([dict(a="A", b="B", era=e, era_i=i, loans_a_to_b=50, loans_b_to_a=50,
                              share_a_in_b=0.1, share_b_in_a=0.1, D=D, D_lo=D - 2 * se,
                              D_hi=D + 2 * se, se=se, p=2 * norm.sf(abs(D) / se))
                         for i, (e, D, se) in enumerate(rows)])


def test_a_clear_flip_is_a_reversal():
    rt = flows.reversal_test(toy([("early", 1.0, 0.1), ("late", -1.0, 0.1)]))
    assert rt.reversal.iloc[0]
    assert (rt.early_lender.iloc[0], rt.late_lender.iloc[0]) == ("A", "B")


def test_a_flip_with_one_weak_half_is_not_a_reversal():
    rt = flows.reversal_test(toy([("early", 1.0, 0.1), ("late", -0.15, 0.1)]))
    assert not rt.reversal.iloc[0]


def test_the_same_sign_twice_is_not_a_reversal():
    rt = flows.reversal_test(toy([("early", 1.0, 0.1), ("late", 0.5, 0.1)]))
    assert rt.p_pair.iloc[0] == 1.0 and not rt.reversal.iloc[0]
