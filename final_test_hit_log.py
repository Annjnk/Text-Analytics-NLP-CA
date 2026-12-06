"""Regression test for framescore.find_hits_logged: the hit log must give exactly the same hits and counts as find_hits.

Run from the repository root:   python final_test_hit_log.py      (or: pytest final_test_hit_log.py)
Uses only the example texts below (written for this test), so it needs nothing from data/ and scores no corpus document.
"""
import json

from framescore import Lexicon, count_vector, find_hits, find_hits_logged, norm

CFG = json.load(open("config.json"))
LEX = Lexicon(CFG["lexicon_json"])

EXAMPLES = {
    # multi-word terms, hyphens, a bare "union" that must not match, jurisdiction names that are not frame terms
    "multiword": ("The EU and Congress said Trump backs the AI Act, with facial recognition limits and trade union rights. "
                  "Transparency matters. A start-up faced high-stakes scrutiny from the European Union."),
    # ambiguous-list terms next to non-ambiguous ones
    "ambiguous": "National security and child safety are at stake, the market for chips grew, and the job market shifted.",
    # inflected forms that must be matched by lemma
    "lemmas": "Regulators fined three companies for violating privacy laws, and workers lost their jobs to automation.",
    # capitals only
    "upper": "DEEPFAKES AND MISINFORMATION SPREAD BEFORE THE ELECTION, AND REGULATORS DEMANDED OVERSIGHT.",
    # a repeated term, so one term gives several hits
    "repeat": "Privacy, privacy and again privacy: the debate about surveillance never ends.",
    # nothing to match, and an empty text
    "no_hits": "The weather was pleasant and the train arrived on time.",
    "empty": "",
}
IDS, TEXTS = list(EXAMPLES), list(EXAMPLES.values())


def run():
    return find_hits(TEXTS, LEX.matcher, LEX.owner), *find_hits_logged(TEXTS, LEX.matcher, LEX.owner, IDS, LEX.ambiguous)


def test_hits_identical_to_find_hits():
    plain, logged, _ = run()
    assert logged == plain


def test_counts_from_log_equal_normal_counts():
    plain, _, log = run()
    for doc_id, hits in zip(IDS, plain):
        rows = [r for r in log if r["doc_id"] == doc_id]
        from_log = count_vector([(r["frame"], r["term"]) for r in rows], LEX.frames)
        assert from_log == count_vector(hits, LEX.frames), doc_id
        assert len(rows) == len(hits), doc_id


def test_log_fields():
    _, _, log = run()
    for r in log:
        text = EXAMPLES[r["doc_id"]]
        assert set(r) == {"doc_id", "frame", "term", "surface", "token_start", "token_end", "ambiguous"}
        assert r["frame"] == LEX.owner[r["term"]]
        assert r["ambiguous"] == (r["term"] in LEX.ambiguous)
        assert 0 <= r["token_start"] < r["token_end"]
        assert r["surface"] and r["surface"] in text                       # taken from the original text, not the normalised one
        assert norm(r["surface"]) == norm(r["surface"]).strip()             # no stray spaces around the match


def test_pinned_examples():
    _, _, log = run()
    by = lambda d: [(r["term"], r["surface"]) for r in log if r["doc_id"] == d]
    multi = dict(by("multiword"))
    assert {"facial recognition", "trade union", "transparency", "start up", "high stake"} <= set(multi)
    assert multi["start up"] == "start-up" and multi["high stake"] == "high-stakes"   # surface keeps the hyphen
    assert "union" not in multi and "european union" not in multi
    assert [s for t, s in by("repeat") if t == "privacy"] == ["Privacy", "privacy", "privacy"]
    assert by("no_hits") == [] and by("empty") == []
    amb = {r["term"]: r["ambiguous"] for r in log if r["doc_id"] == "ambiguous"}
    assert amb.get("security") is True and amb.get("market") is True


def test_default_ids_and_length_check():
    _, log = find_hits_logged(TEXTS[:2], LEX.matcher, LEX.owner)
    assert {r["doc_id"] for r in log} <= {0, 1}
    try:
        find_hits_logged(TEXTS, LEX.matcher, LEX.owner, IDS[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError("a doc_ids list of the wrong length must raise ValueError")


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_") and callable(f)]
    for f in tests:
        f()
        print("PASS", f.__name__)
    print(f"{len(tests)} tests passed")
