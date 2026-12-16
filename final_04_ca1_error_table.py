"""Final project: error table for the 48 scored CA1 validation excerpts (lexicon v1.2; the dictionary is not changed).

Run from the repository root:   python final_04_ca1_error_table.py

1. Check: score the exact text of each scored excerpt in data/validation_sheet_blank.csv with find_hits_logged (lexicon v1.2,
   its ambiguous list) and stop if any top frame differs from the dictionary label in the CA1 key. data/hit_log_v1_2.csv is not
   used: it holds hits in whole documents, while the CA1 labels are for excerpts.
2. For every excerpt whose dictionary top frame differs from the human frame (including human 'none'): hit counts per frame,
   the terms that gave the dictionary's frame its hits, and whether removing all hits of each term (leave-one-word-out) makes the
   top frame equal to the human frame. Top frame = most hits, ties to the first frame in lexicon order (CA1 notebook 08); no hit
   at all = 'none', which counts as a fix only when the human said none (pre-registration items 2 and 5).
3. Per word: wrong labels it causes, right labels it supports (has hits in the correct frame) and right labels it is needed for
   (removing it would break the correct label).
4. Error type, one per wrong label, with other types that also apply (amendment 4 in dataset/analysis/DECISIONS.md).
   Four types are assigned by rule; when several rules apply, the first in this order is the error type and the others go to
   other_types:
     none-case                          the human said none (the dictionary says none only when there is no hit at all)
     excerpt does not match the article the news window fails the on-topic rule (dataset/analysis/validation_news_windows.csv)
     no vocabulary for the human's frame
                                        the human frame has zero hits in the excerpt and the human label is not none
     topic word that fits every text    at least half of the dictionary frame's hits come from words found in at least 40% of
                                        the documents of that source (dataset/final/hit_summary_v1_2.csv); the 40% threshold
                                        is an arbitrary operational choice
   A row no rule applies to is judged from the keyword contexts (see JUDGED below; to be checked by a team member):
     echo of the prompt                 the dictionary's frame hits restate the chatbot prompt's own words or subject
                                        (as an other type it is a rule: a dictionary-frame term also matches in the prompt)
     second meaning of the word         the deciding words are used in a sense outside their frame
     mixed text                         the words are used in their frame's sense, but the excerpt covers both frames
Writes (ids, frame names and lexicon terms only, no article text):
  dataset/final/ca1_error_table.csv    one row per wrong label
  dataset/final/ca1_error_words.csv    one row per term found in the 48 excerpts
  dataset/final/ca1_error_summary.md   error types and the top 15 words by wrong labels caused
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from framescore import Lexicon, count_vector, find_hits, find_hits_logged

CFG = json.load(open("config.json"))
DATA, CA1, FINAL = Path("data"), Path(CFG["analysis_dir"]), Path("dataset/final")
SHEET, LABELLED, KEY = DATA / "validation_sheet_blank.csv", DATA / "validation_sheet_labelled.csv", DATA / "validation_sheet_key.csv"
SUMMARY_V12 = FINAL / "hit_summary_v1_2.csv"
OUT_TABLE, OUT_WORDS, OUT_MD = FINAL / "ca1_error_table.csv", FINAL / "ca1_error_words.csv", FINAL / "ca1_error_summary.md"
TOPIC_DF = 0.40                       # "topic word": found in at least 40% of the documents of the excerpt's source
_missing = [str(p) for p in (SHEET, LABELLED, KEY, SUMMARY_V12) if not p.exists()]
if _missing:
    sys.exit("Stopped before changing anything: " + ", ".join(_missing) + " not found.")

LEX = Lexicon(CFG["lexicon_json"]); F = LEX.frames
assert LEX.version == "1.2"


def top_frame(v):
    return "none" if sum(v) == 0 else F[int(np.argmax(v))]          # argmax: ties go to the first frame in lexicon order


# ---- 1. Excerpts and the check against the CA1 key -------------------------------------------------------------------------
sheet = pd.read_csv(SHEET, keep_default_na=False).query("label_id != 0")[["label_id", "text"]]
lab = pd.read_csv(LABELLED, keep_default_na=False).query("label_id != 0")[["label_id", "human_frame"]]
key = pd.read_csv(KEY, keep_default_na=False)
d = sheet.merge(lab, on="label_id").merge(key, on="label_id")
d["human_frame"] = d["human_frame"].str.strip()
d = d[d["human_frame"] != "skip"].reset_index(drop=True)
assert len(d) == 48
hits, log = find_hits_logged(d["text"], LEX.matcher, LEX.owner, d["label_id"], LEX.ambiguous)   # exact sheet text
V = np.array([count_vector(h, F) for h in hits])
d["dictionary_frame"] = [top_frame(v) for v in V]
bad = d["dictionary_frame"] != d["lexicon_top_frame"]
if bad.any():
    print(d.loc[bad, ["label_id", "lexicon_top_frame", "dictionary_frame"]].to_string(index=False))
    sys.exit(f"Stopped: {int(bad.sum())} excerpt(s) get a different top frame than the CA1 key. Nothing written.")
print(f"check: the top frame of all {len(d)} scored excerpts (exact text, lexicon v1.2) equals the dictionary label in the CA1 key")

# ---- 2. Leave-one-word-out -----------------------------------------------------------------------------------------------
prompts = pd.read_csv(CFG["prompts_csv"]).set_index("prompt_id")
prompt_terms = {p: {l for _, l in h} for p, h in zip(prompts.index, find_hits(prompts["prompt"], LEX.matcher, LEX.owner))}
windows = pd.read_csv(CA1 / "validation_news_windows.csv").set_index("doc_id")["passes_rule"]
summ = pd.read_csv(SUMMARY_V12).set_index("term")
n_docs = {"chatbot": 166, "news": 363}              # documents behind hit_summary_v1_2.csv (no test document, no near-copy)
doc_share = {(t, s): summ.loc[t, f"docs_{s}"] / n for t in summ.index for s, n in n_docs.items()}

word_rows, err_rows = [], []
for i, r in d.iterrows():
    h, v = hits[i], V[i]
    human, dic = r["human_frame"], r["dictionary_frame"]
    wrong = human != dic
    for term, n in Counter(l for _, l in h).items():
        after = top_frame(count_vector([x for x in h if x[1] != term], F))
        word_rows.append({"term": term, "frame": LEX.owner[term], "label_id": r["label_id"], "wrong": wrong, "n": n,
                          "for_dictionary_frame": LEX.owner[term] == dic,
                          "causes": wrong and after == human, "breaks_right": (not wrong) and after != human})
    if not wrong:
        continue
    dict_terms = Counter(l for f, l in h if f == dic)
    fixes = [t for t, _ in dict_terms.most_common() if top_frame(count_vector([x for x in h if x[1] != t], F)) == human]
    echo = sorted(set(dict_terms) & prompt_terms.get(r["ref"].split("|")[0], set())) if r["source"] == "chatbot" else []
    topic_hits = sum(n for t, n in dict_terms.items() if doc_share[(t, r["source"])] >= TOPIC_DF)
    err_rows.append({
        "label_id": r["label_id"], "source": r["source"], "doc_id": r["ref"], "human_frame": human, "dictionary_frame": dic,
        **{f"hits_{f}": int(c) for f, c in zip(F, v)}, "hits_total": int(v.sum()),
        "hits_human_frame": "" if human == "none" else int(v[F.index(human)]),
        "dictionary_frame_terms": "; ".join(f"{t} x{n} [{'fixes' if t in fixes else 'no'}]" for t, n in dict_terms.most_common()),
        "terms_that_fix": "; ".join(fixes), "fixable_by_one_word": bool(fixes),
        "prompt_echo_terms": "; ".join(echo),
        "topic_word_share_of_frame_hits": round(topic_hits / sum(dict_terms.values()), 2) if dict_terms else 0.0,
        "window_passes_on_topic_rule": "" if r["source"] == "chatbot" else bool(windows[r["ref"]]),
    })
err = pd.DataFrame(err_rows)

# ---- 3. Error type -------------------------------------------------------------------------------------------------------
RULE_TYPES = ["none-case", "excerpt does not match the article", "no vocabulary for the human's frame",
              "topic word that fits every text"]                                          # in order of precedence
JUDGED_TYPES = ["echo of the prompt", "second meaning of the word", "mixed text"]
# Rows no rule applies to, judged from the keyword contexts of the dictionary-frame terms (and, where the human frame had only
# one or two hits, the whole excerpt). Notes are short descriptions in our own words, never excerpt text.
# label_id: (error type, other types, note)
JUDGED = {
    9:  ("second meaning of the word", "", "'labour' is the name of a governing party; 'automation' and 'productivity' name kinds of software, not jobs"),
    17: ("mixed text", "", "governance summit with a risk-evaluation thread; the dictionary's governance reading is plausible"),
    25: ("mixed text", "", "state AI laws next to child protection; 3 of the 4 'transparency' hits are the name of a law"),
    27: ("mixed text", "", "business survey: innovation words used for commercial value next to revenue and investment"),
    28: ("second meaning of the word", "mixed text", "'compliance' and 'regulatory' describe product-regulation work that the software supports, not rules for AI"),
    41: ("echo of the prompt", "mixed text", "market and competition words follow the prompt about market dominance; the human read the answer as about rules against it"),
    43: ("mixed text", "", "human-review right (rights) next to human oversight (governance); governance 5 hits against rights 4"),
    50: ("mixed text", "", "bank AI adoption, economic effects and jobs, ending on unions and regulators"),
}
# a judged other type on a rule row: label_id: (other type, note)
JUDGED_OTHER = {37: ("second meaning of the word", "judged: 'transparency' here is part of the name of an anti-corruption organisation")}

types, others, basis, notes = [], [], [], []
for _, r in err.iterrows():
    human, share = r["human_frame"], r["topic_word_share_of_frame_hits"]
    rules = {
        "none-case": (human == "none", "the human said none; the dictionary says none only when an excerpt has no hit"),
        "excerpt does not match the article": (r["source"] == "news" and r["window_passes_on_topic_rule"] is False,
                                               "the window fails the on-topic rule (fewer than 2 AI or 2 regulation words)"),
        "no vocabulary for the human's frame": (human != "none" and r["hits_human_frame"] == 0,
                                                f"the human frame {human} has no hit in the excerpt"),
        "topic word that fits every text": (share >= 0.5, f"{share:.0%} of the {r['dictionary_frame']} hits come from words "
                                                          f"found in at least 40% of the {r['source']} documents"),
    }
    applies = [t for t in RULE_TYPES if rules[t][0]]
    note = [rules[t][1] for t in applies]
    other = applies[1:] + (["echo of the prompt"] if r["prompt_echo_terms"] else [])
    if applies:
        t, b = applies[0], "rule"
        if r["label_id"] in JUDGED_OTHER:
            other.append(JUDGED_OTHER[r["label_id"]][0]); note.append(JUDGED_OTHER[r["label_id"]][1])
    else:
        t, extra, n = JUDGED[r["label_id"]]
        b = "judged from keyword context; checked by Anujin and Laith; 8 of 23 differed on first pass (5 of 15 dev, 3 of 8 CA1); all settled to the recorded type"
        other += [x for x in extra.split("; ") if x]; note.append(n)
    types.append(t); basis.append(b); notes.append("; ".join(note))
    others.append("; ".join(dict.fromkeys(x for x in other if x != t)))
assert set(JUDGED) == set(err.loc[[b != "rule" for b in basis], "label_id"]), "every judged row needs exactly one JUDGED entry"
assert set(types) <= set(RULE_TYPES + JUDGED_TYPES)
err["error_type"], err["other_types"], err["error_type_basis"], err["note"] = types, others, basis, notes

# ---- 4. Words --------------------------------------------------------------------------------------------------------------
w = pd.DataFrame(word_rows)
words = w.groupby("term").agg(
    frame=("frame", "first"),
    wrong_labels_caused=("causes", "sum"),
    wrong_labels_pushed=("for_dictionary_frame", lambda s: int((s & w.loc[s.index, "wrong"]).sum())),
    hits_for_wrong_frame=("n", lambda s: int(s[w.loc[s.index, "wrong"] & w.loc[s.index, "for_dictionary_frame"]].sum())),
    hits_in_wrong_label_excerpts=("n", lambda s: int(s[w.loc[s.index, "wrong"]].sum())),
    right_labels_supported=("for_dictionary_frame", lambda s: int((s & ~w.loc[s.index, "wrong"]).sum())),
    right_labels_needed=("breaks_right", "sum"),
    excerpts=("label_id", "nunique"),
).reset_index()
words["ambiguous"] = words["term"].isin(LEX.ambiguous)
words = words[["term", "frame", "ambiguous", "wrong_labels_caused", "wrong_labels_pushed", "hits_for_wrong_frame",
               "hits_in_wrong_label_excerpts", "right_labels_supported", "right_labels_needed", "excerpts"]]
for c in ["wrong_labels_caused", "right_labels_needed"]:
    words[c] = words[c].astype(int)
# ranking as in pre-registration item 3: wrong labels caused, then total hits in the wrong-label excerpts, then alphabetically
words = words.sort_values(["wrong_labels_caused", "hits_in_wrong_label_excerpts", "term"], ascending=[False, False, True]).reset_index(drop=True)

# ---- Write -----------------------------------------------------------------------------------------------------------------
FINAL.mkdir(parents=True, exist_ok=True)
opts = dict(index=False, encoding="utf-8", lineterminator="\n")
err.to_csv(OUT_TABLE, **opts)
words.to_csv(OUT_WORDS, **opts)

n_wrong = len(err)
top15 = words[words["wrong_labels_pushed"] > 0].head(15)
type_counts = err["error_type"].value_counts()
covered = err["terms_that_fix"].map(lambda s: bool(set(s.split("; ")) & set(words.head(10)["term"])) if s else False).sum()
md = [
    "# CA1 error table: summary",
    "",
    f"Lexicon v1.2, the {len(d)} scored excerpts of the CA1 validation sheet ({(d['source'] == 'chatbot').sum()} chatbot, "
    f"{(d['source'] == 'news').sum()} news). The dictionary's top frame differs from the human frame for **{n_wrong}** of them. "
    "Produced by `final_04_ca1_error_table.py`; rows in `ca1_error_table.csv`, all words in `ca1_error_words.csv`. "
    "This is CA1 data, not the final-project dev set: the leave-one-word-out result below is a warning, not a test of H1 "
    "(amendment 4 in `dataset/analysis/DECISIONS.md`). No CA1 label is changed.",
    "",
    "## Error types",
    "",
    "| error type | basis | wrong labels | also applies (other type) |",
    "|---|---|---|---|",
    *[f"| {t} | {'rule' if t in RULE_TYPES else 'judged'} | {int(type_counts.get(t, 0))} | "
      f"{int(err['other_types'].str.split('; ').map(lambda x: t in x).sum())} |" for t in RULE_TYPES + JUDGED_TYPES],
    "",
    "The four rule types are applied in the order listed; the first that applies is the error type and any other that applies "
    "is listed under `other_types`. *No vocabulary for the human's frame*: the human frame has zero hits in the excerpt and the "
    "human label is not none. *Topic word that fits every text*: at least half of the dictionary frame's hits come from words "
    "found in at least 40% of the documents of that source (`hit_summary_v1_2.csv`); the 40% threshold is an arbitrary "
    "operational choice. Rows no rule applies to were judged from the keyword contexts and checked by Anujin and Laith; 8 of 23 differed on first pass (5 of 15 dev, 3 of 8 CA1); all settled to the recorded type "
    "(`error_type_basis` and `note` in the table). As an other type, *echo of the prompt* is a rule: a term of the dictionary's "
    "frame also matches in the chatbot prompt.",
    "",
    "## Leave-one-word-out",
    "",
    f"- Wrong labels that one word's removal would fix: **{int(err['fixable_by_one_word'].sum())} of {n_wrong}** "
    f"(ids {', '.join(str(i) for i in err.loc[err['fixable_by_one_word'], 'label_id'])}).",
    f"- Wrong labels no single word can fix: **{int((~err['fixable_by_one_word']).sum())} of {n_wrong}**, of which "
    f"{int(((err['error_type'] == 'none-case') & ~err['fixable_by_one_word']).sum())} are none-cases.",
    f"- The top 10 words by wrong labels caused fix (cover) **{int(covered)} of {n_wrong}** wrong labels "
    f"({covered / n_wrong:.0%}). The pre-registered H1 threshold is 50% of the dev wrong labels; this CA1 figure is a warning only.",
    "",
    "## Top 15 words by wrong labels caused",
    "",
    "Ranked as in pre-registration item 3: wrong labels caused (leave-one-word-out), then total hits in the wrong-label "
    f"excerpts, then alphabetically. Only {int((words['wrong_labels_caused'] > 0).sum())} words cause a wrong label, so the rows "
    "below them are ordered by the tie-break alone. Words that never added a hit to a wrong frame (for example 'risk', whose hits "
    "in wrong-label excerpts all went to the human's frame) are left out of this table but kept in `ca1_error_words.csv`. "
    "*Pushed* = wrong labels where the word added hits to the dictionary's (wrong) frame; *supported* = right labels where it "
    "added hits to the correct frame; *needed* = right labels that removing it would break.",
    "",
    "| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed |",
    "|---|---|---|---|---|---|---|---|---|",
    *[f"| {k + 1} | {r.term} | {r.frame} | {'yes' if r.ambiguous else ''} | {r.wrong_labels_caused} | {r.hits_in_wrong_label_excerpts} | "
      f"{r.wrong_labels_pushed} | {r.right_labels_supported} | {r.right_labels_needed} |" for k, r in enumerate(top15.itertuples())],
    "",
]
OUT_MD.write_text("\n".join(md), encoding="utf-8")

print(f"wrong labels: {n_wrong} of {len(d)} | fixable by removing one word: {int(err['fixable_by_one_word'].sum())} | top-10 coverage: {int(covered)}")
print("error types:", type_counts.to_dict())
print("written:", OUT_TABLE, OUT_WORDS, OUT_MD)
