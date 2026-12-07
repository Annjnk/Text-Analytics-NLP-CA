"""Final project: list every word that could be changed for v2.0 under fix types (a) to (d) of amendment 4. No recommendation.

Run from the repository root:   python final_11_v2_candidates.py

Sources (only these): dataset/final/dev_error_words.csv, the rows of dataset/final/dev_error_table.csv typed "topic word that fits
every text" or "no vocabulary for the human's frame", and the keyword-in-context table data/final_kwic_v1_2.csv. For type (d),
words are taken from the dev excerpts of those rows; their other occurrences are looked up in the dev excerpts and in the CA1
validation excerpts (the CA1 contexts of amendment 4), with source document ids.
The lexicon file is not edited: every change is simulated in memory on the 50 dev excerpts, and its effect is the change in
agreement and kappa against final_label (agreement.py, labels = six frames + none, as in CA1). The sheet key, the test sheet and
the hit log are not read; the dictionary runs on the 50 dev excerpts only.

Fix types as simulated (amendment 4, item 1):
  (a) remove the word: all its hits are dropped.
  (b) "only in this phrase": the effect depends on the phrase, so a range is given. Best case: in each wrong-label excerpt the
      phrase drops as many of the word's hits as fix the label, and no hit is dropped elsewhere. Worst case: every hit is
      dropped where that breaks a right label, and no wrong label is fixed.
  (c) none rule: none if total hits < k, k in {2, 3}. Not word-level; reported once.
  (d) add a word to the human frame of the row it comes from: one hit per token with that lemma that is not already inside a
      lexicon hit (the matcher keeps the longest match). Candidates: lemmas of nouns, verbs and adjectives in those rows' dev
      excerpts, alphabetic, 3 or more letters, not spaCy stop words, not already a lexicon term. Single words only.
Writes data/v2_candidates.md (git-ignored: it holds corpus text). Prints counts and word lists only.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from agreement import agreement_report
from framescore import Lexicon, count_vector, find_hits_logged, lem, nlp, norm

CFG = json.load(open("config.json"))
FINAL = Path("dataset/final")
BLANK, LABELS_FILE, MANIFEST = Path("data/final_sheet_dev_blank.csv"), Path("data/dev_final_labels.csv"), FINAL / "excerpt_manifest.csv"
WORDS, ERRORS, KWIC = FINAL / "dev_error_words.csv", FINAL / "dev_error_table.csv", Path("data/final_kwic_v1_2.csv")
CA1_SHEET, CA1_KEY, CA1_LAB = Path("data/validation_sheet_blank.csv"), Path("data/validation_sheet_key.csv"), Path("data/validation_sheet_labelled.csv")
OUT = Path("data/v2_candidates.md")
D_TYPES = ["topic word that fits every text", "no vocabulary for the human's frame"]
FEW, N_CONTEXTS, SEED, NONE_K = 10, 5, 42, [2, 3]
_missing = [str(p) for p in (BLANK, LABELS_FILE, MANIFEST, WORDS, ERRORS, KWIC, CA1_SHEET, CA1_KEY, CA1_LAB) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")

LEX = Lexicon(CFG["lexicon_json"]); F = LEX.frames; LABELS = F + ["none"]
assert LEX.version == "1.2"


def top_frame(v):
    return "none" if sum(v) == 0 else F[int(np.argmax(v))]          # ties go to the first frame in lexicon order


# ---- Dev excerpts, final labels, v1.2 hits --------------------------------------------------------------------------------
dev = pd.read_csv(BLANK, keep_default_na=False, encoding="utf-8-sig").query("label_id != 0")[["label_id", "text"]].reset_index(drop=True)
lab = pd.read_csv(LABELS_FILE, keep_default_na=False, dtype=str, encoding="utf-8-sig").assign(label_id=lambda x: x["label_id"].astype(int))
dev = dev.merge(lab[["label_id", "final_label"]], on="label_id", validate="1:1")
man = pd.read_csv(MANIFEST).set_index("label_id")
assert len(dev) == 50 and (man.loc[dev["label_id"], "split"] == "dev").all() and dev["final_label"].isin(LABELS).all()
dev["doc_id"] = dev["label_id"].map(man["source_doc_id"])
hits, log = find_hits_logged(dev["text"], LEX.matcher, LEX.owner, dev["label_id"], LEX.ambiguous)
docs = list(nlp.pipe([norm(t) for t in dev["text"]], batch_size=64))
covered = [{j for x in log if x["doc_id"] == i for j in range(x["token_start"], x["token_end"])} for i in dev["label_id"]]
V0 = np.array([count_vector(h, F) for h in hits])
truth = dev["final_label"].to_numpy()
base_pred = np.array([top_frame(v) for v in V0])
base = agreement_report(truth, base_pred, LABELS)
assert int((base_pred == truth).sum()) == 27 and f"{base['kappa']:.3f}" == "0.406", "v1.2 on dev differs from dev_v1_2_agreement.md"
ids = dev["label_id"].to_numpy()


def effect(V):
    """Agreement after a change: (same-label count, kappa, fixed ids, broken ids)."""
    pred = np.array([top_frame(v) for v in V])
    r = agreement_report(truth, pred, LABELS)
    fixed = [int(i) for i, p, b, t in zip(ids, pred, base_pred, truth) if p == t and b != t]
    broken = [int(i) for i, p, b, t in zip(ids, pred, base_pred, truth) if p != t and b == t]
    return int((pred == truth).sum()), r["kappa"], fixed, broken


def fmt_effect(e):
    n, k, fx, br = e
    return (f"{n}/50 ({n - 27:+d}), kappa {k:.3f} ({k - base['kappa']:+.3f}); fixes {', '.join(map(str, fx)) or 'none'}; "
            f"breaks {', '.join(map(str, br)) or 'none'}")


# ---- Lexicon words: (a) and (b) -------------------------------------------------------------------------------------------
words = pd.read_csv(WORDS, keep_default_na=False)
kwic = pd.read_csv(KWIC, keep_default_na=False)
kwic_n = kwic["term"].value_counts()
terms = sorted(set(words["term"]) | set(kwic["term"]))
rank = {t: k for k, t in enumerate(words["term"])}                    # pre-registration item 3 order (dev_error_words.csv)
terms.sort(key=lambda t: (t not in rank, rank.get(t, 0), t))           # words without dev hits after, alphabetically

lex_rows = []
for t in terms:
    Va = np.array([count_vector([x for x in h if x[1] != t], F) for h in hits])
    in_dev = [int(i) for i, h in zip(ids, hits) if any(x[1] == t for x in h)]
    causes = [int(i) for i, v, b, tr in zip(ids, Va, base_pred, truth) if b != tr and top_frame(v) == tr]
    # (b) best case: wrong labels where dropping some (1..n) of the word's hits fixes the label
    best = []
    for i, h, b, tr in zip(ids, hits, base_pred, truth):
        idx = [k for k, x in enumerate(h) if x[1] == t]
        if b != tr and idx and any(top_frame(count_vector([x for k, x in enumerate(h) if k not in idx[:m]], F)) == tr
                                   for m in range(1, len(idx) + 1)):
            best.append(int(i))
    ea = effect(Va)
    lex_rows.append({"term": t, "frame": LEX.owner[t], "ambiguous": t in LEX.ambiguous, "causes": causes, "in_dev": in_dev,
                     "kwic": int(kwic_n.get(t, 0)), "in_kwic": t in kwic_n.index, "a": ea, "b_best": best, "b_worst": ea[3]})

# ---- (c) none rule ---------------------------------------------------------------------------------------------------------
c_rows = {}
for k in NONE_K:
    Vc = np.array([v if v.sum() >= k else np.zeros_like(v) for v in V0])
    c_rows[k] = effect(Vc)

# ---- (d) words not in the lexicon ----------------------------------------------------------------------------------------
err = pd.read_csv(ERRORS, keep_default_na=False)
drows = err[err["error_type"].isin(D_TYPES)][["label_id", "human_frame", "error_type", "exploratory_d_hits_needed"]]
ca1 = pd.read_csv(CA1_SHEET, keep_default_na=False).query("label_id != 0")[["label_id", "text"]]
ca1 = ca1.merge(pd.read_csv(CA1_KEY, keep_default_na=False)[["label_id", "ref"]], on="label_id") \
         .merge(pd.read_csv(CA1_LAB, keep_default_na=False)[["label_id", "human_frame"]], on="label_id")
ca1_lemmas = [{t.lemma_.lower() for t in doc} for doc in nlp.pipe([norm(x) for x in ca1["text"]], batch_size=64)]
pos = {i: k for k, i in enumerate(ids)}


def lemma_counts(w):
    """hits a new single-word term w would get in each dev excerpt (tokens inside a v1.2 hit are taken by the longer match)."""
    return np.array([sum(1 for tk in doc if tk.lemma_.lower() == w and tk.i not in cov) for doc, cov in zip(docs, covered)])


d_rows = []
for r in drows.itertuples():
    doc, cov = docs[pos[r.label_id]], covered[pos[r.label_id]]
    cands = sorted({tk.lemma_.lower() for tk in doc if tk.i not in cov and tk.pos_ in ("NOUN", "VERB", "ADJ") and tk.is_alpha
                    and not tk.is_stop and len(tk.text) >= 3 and tk.lemma_.lower() not in LEX.owner})
    j = F.index(r.human_frame)
    for w in cands:
        cnt = lemma_counts(w)
        Vd = V0.copy(); Vd[:, j] += cnt
        e = effect(Vd)
        d_rows.append({"row": r.label_id, "frame": r.human_frame, "word": w, "pattern_lemma_ok": lem(w) == w,
                       "count_here": int(cnt[pos[r.label_id]]), "fixes_row": r.label_id in e[2], "effect": e,
                       "dev_docs": [f"{int(i)} ({dev.loc[pos[i], 'doc_id']})" for i, c in zip(ids, cnt) if c > 0],
                       "ca1_docs": [f"#{a} ({b}; human {h})" for a, b, h, L in zip(ca1["label_id"], ca1["ref"], ca1["human_frame"], ca1_lemmas) if w in L]})

# ---- Write -----------------------------------------------------------------------------------------------------------------
few = [x for x in lex_rows if x["in_kwic"] and x["kwic"] < FEW]
outside = [x for x in lex_rows if not x["in_kwic"]]
md = [
    "# v2.0 candidate words (working list; not a recommendation)",
    "",
    "Git-ignored: it holds corpus text. Built by `final_11_v2_candidates.py` from `dataset/final/dev_error_words.csv`, the rows of "
    "`dataset/final/dev_error_table.csv` typed \"topic word\" or \"no vocabulary for the human's frame\", and "
    "`data/final_kwic_v1_2.csv`. Lexicon v1.2 is not edited: each change is simulated on the 50 dev excerpts only and compared "
    f"with `final_label`. Baseline v1.2 on dev: **27/50 (54.0%), kappa {base['kappa']:.3f}**. Each effect is for that change alone.",
    "",
    "Fix types as simulated (amendment 4, item 1): (a) remove the word (all hits dropped). (b) \"only in this phrase\": the "
    "effect depends on the phrase, so a range is given; best case = the phrase drops just the hits that fix the wrong labels "
    "listed and nothing else; worst case = the same as (a) for the right labels it would break, fixing nothing. (c) none rule, "
    "reported once. (d) add a word to the human frame of the row it comes from; one hit per token with that lemma that is not "
    "already inside a v1.2 hit.",
    "",
    f"Keyword-in-context rule (DECISIONS.md, keyword-in-context entry): a word with fewer than {FEW} contexts in that table is kept "
    "unchanged unless the dev errors give separate evidence against it. Words under that rule: "
    + (", ".join(f"**{x['term']}** ({x['kwic']})" for x in few) or "none") + f". {len(outside)} words with dev hits are outside "
    "the table's scope (it covers the regulation_governance terms and the 28 ambiguous terms only), so they have no contexts "
    "there; they are marked \"not in the table\".",
    "",
    "## Fix type (c): none rule",
    "",
    "| k | effect on dev |",
    "|---|---|",
    *[f"| {k} | {fmt_effect(c_rows[k])} |" for k in NONE_K],
    "",
    f"## Fix types (a) and (b): lexicon words ({len(lex_rows)})",
    "",
    "Order: pre-registration item 3 (wrong labels caused, then hits in the wrong-label excerpts, then alphabetically) for words "
    "with dev hits; then words with no dev hit, alphabetically.",
    "",
    "| # | word | frame | ambiguous | dev wrong labels caused | KWIC contexts | (a) remove: same-label change | (b) best case | (b) worst case |",
    "|---|---|---|---|---|---|---|---|---|",
    *[f"| {k + 1} | {x['term']} | {x['frame']} | {'yes' if x['ambiguous'] else ''} | {len(x['causes'])}"
      f"{' (' + ', '.join(map(str, x['causes'])) + ')' if x['causes'] else ''} | "
      f"{x['kwic'] if x['in_kwic'] else 'not in the table'}{' **(<10)**' if x in few else ''} | {x['a'][0] - 27:+d} | "
      f"+{len(x['b_best'])} | -{len(x['b_worst'])} |" for k, x in enumerate(lex_rows)],
    "",
]
for k, x in enumerate(lex_rows):
    ctx = kwic[kwic["term"] == x["term"]]
    ctx = ctx.sample(min(N_CONTEXTS, len(ctx)), random_state=SEED).sort_values(["source_type", "doc_id"]) if len(ctx) else ctx
    md += [
        f"### {k + 1}. {x['term']}",
        "",
        f"- Frame {x['frame']}; ambiguous: {'yes' if x['ambiguous'] else 'no'}.",
        f"- Dev wrong labels caused: {len(x['causes'])}" + (f" ({', '.join(map(str, x['causes']))})" if x["causes"] else "")
        + f". In dev excerpts: {', '.join(map(str, x['in_dev'])) or 'none'}.",
        f"- KWIC contexts: {x['kwic'] if x['in_kwic'] else 'not in the table'}" + (" — under the fewer-than-10 rule" if x in few else "") + ".",
        f"- (a) remove: {fmt_effect(x['a'])}.",
        f"- (b) only in a phrase: best case fixes {', '.join(map(str, x['b_best'])) or 'none'} and breaks none; worst case breaks "
        f"{', '.join(map(str, x['b_worst'])) or 'none'} and fixes none.",
    ]
    if len(ctx):
        md += [f"- Contexts ({len(ctx)} of {x['kwic']}, chosen at random, seed {SEED}):", "",
               *[f"  - {c.source_type} {c.doc_id}: {c.context}" for c in ctx.itertuples()]]
    md.append("")

md += [
    "## Fix type (d): words not in the lexicon",
    "",
    "From the dev excerpts of the rows typed \"topic word\" or \"no vocabulary for the human's frame\"; each word is added, alone, "
    "to that row's human frame. Candidates: lemmas of nouns, verbs and adjectives, alphabetic, 3 or more letters, not spaCy stop "
    "words, not already a lexicon term, not inside a v1.2 hit. Sources: dev excerpt id (source document id); CA1 validation "
    "excerpt # (source document id; CA1 human label). Within each row, words are listed by their count in that excerpt, then "
    "alphabetically.",
    "",
]
dd = pd.DataFrame(d_rows)
for r in drows.itertuples():
    g = dd[dd["row"] == r.label_id].sort_values(["count_here", "word"], ascending=[False, True])
    md += [
        f"### Row {r.label_id}: human frame {r.human_frame} ({r.error_type}); extra hits needed: {r.exploratory_d_hits_needed}",
        "",
        f"{len(g)} candidate words, {int(g['fixes_row'].sum())} of which would fix this row on their own.",
        "",
        "| word | count here | fixes this row | effect on dev | dev sources | CA1 sources |",
        "|---|---|---|---|---|---|",
        *[f"| {x.word}{'' if x.pattern_lemma_ok else ' (pattern lemma differs)'} | {x.count_here} | {'yes' if x.fixes_row else ''} | "
          f"{fmt_effect(x.effect)} | {'; '.join(x.dev_docs)} | {'; '.join(x.ca1_docs) or ''} |" for x in g.itertuples()],
        "",
    ]
OUT.write_text("\n".join(md), encoding="utf-8")

# ---- Console: counts and word lists only ----------------------------------------------------------------------------------
print(f"v1.2 on dev: 27/50, kappa {base['kappa']:.3f} (equals dev_v1_2_agreement.md)")
print(f"(a)/(b) lexicon words: {len(lex_rows)} ({sum(1 for x in lex_rows if x['in_dev'])} with dev hits, "
      f"{sum(1 for x in lex_rows if x['in_kwic'])} in the KWIC table, {len(outside)} with dev hits but outside the KWIC table)")
print("  under the fewer-than-10 rule:", [f"{x['term']} ({x['kwic']})" for x in few])
print("  causing at least one dev wrong label:", [f"{x['term']} ({len(x['causes'])})" for x in lex_rows if x["causes"]])
print("  removal changes the dev same-label count:", [f"{x['term']} ({x['a'][0] - 27:+d})" for x in lex_rows if x["a"][0] != 27])
print("  removal breaks at least one right label:", [f"{x['term']} (-{len(x['a'][3])})" for x in lex_rows if x["a"][3]])
print("(c) none rule:", {k: f"{v[0]}/50, fixes {v[2]}, breaks {v[3]}" for k, v in c_rows.items()})
print(f"(d) rows: {drows['label_id'].tolist()} | word-row pairs: {len(dd)} | distinct words: {dd['word'].nunique()}")
for r in drows.itertuples():
    g = dd[dd["row"] == r.label_id]
    print(f"  row {r.label_id} ({r.human_frame}): {len(g)} candidates | fix this row alone: {sorted(g.loc[g['fixes_row'], 'word'])}")
chg = dd[dd["effect"].map(lambda e: e[0] != 27 or bool(e[3]))]
print(f"  (d) words that change the dev same-label count or break a right label: {len(chg)}")
print("  ", sorted(f"{x.word}->{x.frame[:5]} ({x.effect[0] - 27:+d}, breaks {len(x.effect[3])})" for x in chg.itertuples()))
print(f"  (d) words also in CA1 contexts: {int((dd['ca1_docs'].map(len) > 0).sum())} | pattern lemma differs: {int((~dd['pattern_lemma_ok']).sum())}")
print(f"written: {OUT} (git-ignored)")
