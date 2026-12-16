"""Final project, stage 2 on dev: lexicon v1.2 against the dev final labels, and the dev error table with H1 (strict and exploratory).

Run from the repository root:   python final_10_dev_dictionary_v1_2.py

Applies the pre-registration and amendments 1 to 6 in dataset/analysis/DECISIONS.md; no rule, threshold or definition is changed and
the lexicon is not edited. Reads the 50 dev excerpts of data/final_sheet_dev_blank.csv (exact text, checked against the SHA-256 in
dataset/final/excerpt_manifest.csv) and data/dev_final_labels.csv (utf-8-sig; checked by final_09_check_dev_final_labels.py).
The sheet key, the hit log and the test sheet are not read; the dictionary runs on the 50 dev excerpts and the prompts only.

1. Agreement and Cohen's kappa of the dictionary's top frame against final_label (agreement.py, labels = six frames + none, as in
   CA1): all excerpts and the excerpts whose final label is a frame (item 5), the confusion matrix, and the same on the 28 excerpts
   A and B labelled identically before discussion (amendment 5, item 2). Human-human kappa from label_A and label_B.
2. Dev error table, built as dataset/final/ca1_error_table.csv: wrong labels, leave-one-word-out causes (items 2 and 5), the error
   types in the order of amendment 4, the word ranking of item 3 and the top-10 coverage for H1:
   - strict (the pre-registered test): a wrong label is covered if a top-10 word is a cause; H1 holds if covered >= 50%.
   - exploratory, labelled as such (amendment 4, item 2): edits of types a to d, each applied on its own:
       a  remove all hits of one word (as strict, but any word, not only the top 10);
       b  "only in this phrase": keep only some of one word's hits (any number from 1 to all but one removed);
       c  none rule: label none if total hits < k, k in {2, 3} (k = 1 is the CA1 rule); covered if the excerpt's hits are < k;
       d  add vocabulary: cannot be counted before words are proposed; the extra human-frame hits needed are reported per row.
3. H1 (strict and exploratory) again on the 28 excerpts labelled identically before discussion (amendment 5, item 2).
Writes to dataset/final/ (ids, labels, words and numbers only; stops if any word 5-gram of a dev excerpt appears in an output):
  dev_v1_2_agreement.md, dev_v1_2_confusion.csv, dev_v1_2_confusion_agreed28.csv,
  dev_error_table.csv, dev_error_words.csv, dev_error_summary.md
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from agreement import agreement_report
from framescore import Lexicon, count_vector, find_hits, find_hits_logged

CFG = json.load(open("config.json"))
FINAL = Path("dataset/final")
BLANK, LABELS_FILE, MANIFEST = Path("data/final_sheet_dev_blank.csv"), Path("data/dev_final_labels.csv"), FINAL / "excerpt_manifest.csv"
SUMMARY_V12, HH_MD = FINAL / "hit_summary_v1_2.csv", FINAL / "dev_labeller_agreement.md"
TOPIC_DF, TOP_N, H1_THRESHOLD, NONE_K = 0.40, 10, 0.50, [2, 3]
# the corpus on-topic rule (CA1 notebook 08 and final_01_draw_excerpts.py): at least 2 AI words and 2 regulation words
AI_WORDS = re.compile(r"\b(AI|artificial intelligence|chatbots?|ChatGPT|large language models?|LLMs?|OpenAI|Gemini)\b")
REG_WORDS = re.compile(r"\b(regulat\w*|legislat\w*|laws?|AI Act|bills?|rules?|oversight|ban|governance|policy|lawmakers?)\b", re.I)
_missing = [str(p) for p in (BLANK, LABELS_FILE, MANIFEST, SUMMARY_V12, HH_MD) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")

LEX = Lexicon(CFG["lexicon_json"]); F = LEX.frames; LABELS = F + ["none"]
assert LEX.version == "1.2"


def top_frame(v):
    return "none" if sum(v) == 0 else F[int(np.argmax(v))]          # ties go to the first frame in lexicon order


# ---- Dev excerpts and final labels ----------------------------------------------------------------------------------------
blank = pd.read_csv(BLANK, keep_default_na=False, encoding="utf-8-sig").query("label_id != 0")[["label_id", "text"]]
man = pd.read_csv(MANIFEST).set_index("label_id")
assert len(blank) == 50 and (man.loc[blank["label_id"], "split"] == "dev").all()
assert all(hashlib.sha256(t.encode("utf-8")).hexdigest() == man.loc[i, "sha256"] for i, t in zip(blank["label_id"], blank["text"]))
lab = pd.read_csv(LABELS_FILE, keep_default_na=False, dtype=str, encoding="utf-8-sig")
lab["label_id"] = lab["label_id"].astype(int)
d = blank.merge(lab[["label_id", "label_A", "label_B", "final_label", "resolved_by"]], on="label_id", validate="1:1")
assert len(d) == 50 and d["final_label"].isin(LABELS).all() and d["resolved_by"].isin(["agreement", "discussion", "C"]).all()
assert ((d["label_A"] == d["label_B"]) == (d["resolved_by"] == "agreement")).all()
d["source"] = d["label_id"].map(man["source"]); d["doc_id"] = d["label_id"].map(man["source_doc_id"])
d["agreed"] = d["resolved_by"] == "agreement"

hits, _ = find_hits_logged(d["text"], LEX.matcher, LEX.owner, d["label_id"], LEX.ambiguous)       # exact excerpt text
V = np.array([count_vector(h, F) for h in hits])
d["dictionary_frame"] = [top_frame(v) for v in V]
d["on_topic"] = [len(AI_WORDS.findall(t)) >= 2 and len(REG_WORDS.findall(t)) >= 2 for t in d["text"]]

# ---- 1. Agreement ----------------------------------------------------------------------------------------------------------
def rep_of(mask):
    sub = d[mask]
    return agreement_report(sub["final_label"].to_numpy(), sub["dictionary_frame"].to_numpy(), LABELS)


reports = {"all": rep_of(d.index == d.index), "frame": rep_of(d["final_label"] != "none"),
           "agreed28": rep_of(d["agreed"]), "agreed28_frame": rep_of(d["agreed"] & (d["final_label"] != "none"))}
assert reports["agreed28"]["n"] == 28
hh = agreement_report(d["label_A"].to_numpy(), d["label_B"].to_numpy(), LABELS)
hh_md = re.search(r"Cohen's kappa, A vs B \| ([0-9.]+)", HH_MD.read_text(encoding="utf-8")).group(1)
assert f"{hh['kappa']:.3f}" == hh_md, f"human-human kappa {hh['kappa']:.3f} differs from dev_labeller_agreement.md ({hh_md})"

# ---- 2. Error table --------------------------------------------------------------------------------------------------------
prompts = pd.read_csv(CFG["prompts_csv"]).set_index("prompt_id")
prompt_terms = {p: {l for _, l in h} for p, h in zip(prompts.index, find_hits(prompts["prompt"], LEX.matcher, LEX.owner))}
summ = pd.read_csv(SUMMARY_V12).set_index("term")
n_docs = {"chatbot": 166, "news": 363}              # documents behind hit_summary_v1_2.csv (no test document, no near-copy)
doc_share = {(t, s): summ.loc[t, f"docs_{s}"] / n for t in summ.index for s, n in n_docs.items()}


def partial_fixes(h, term, human):
    """type b: removing some but not all of the term's hits (1 .. n-1) makes the top frame the human's."""
    idx = [k for k, x in enumerate(h) if x[1] == term]
    return any(top_frame(count_vector([x for k, x in enumerate(h) if k not in idx[:m]], F)) == human for m in range(1, len(idx)))


def hits_needed(v, human):
    """type d: extra hits the human frame needs to become the top frame."""
    if human == "none":
        return ""
    w = v.copy(); j = F.index(human)
    for x in range(0, 200):
        if top_frame(w) == human:
            return x
        w[j] += 1
    return ""


word_rows, err_rows = [], []
for i, r in d.iterrows():
    h, v = hits[i], V[i]
    human, dic = r["final_label"], r["dictionary_frame"]
    wrong = human != dic
    for term, n in Counter(l for _, l in h).items():
        after = top_frame(count_vector([x for x in h if x[1] != term], F))
        word_rows.append({"term": term, "frame": LEX.owner[term], "label_id": r["label_id"], "agreed": r["agreed"], "wrong": wrong,
                          "n": n, "for_dictionary_frame": LEX.owner[term] == dic,
                          "causes": wrong and after == human, "breaks_right": (not wrong) and after != human})
    if not wrong:
        continue
    dict_terms = Counter(l for f, l in h if f == dic)
    fixes = [t for t, _ in dict_terms.most_common() if top_frame(count_vector([x for x in h if x[1] != t], F)) == human]
    partial = [t for t, _ in dict_terms.most_common() if partial_fixes(h, t, human)]
    echo = sorted(set(dict_terms) & prompt_terms.get(r["doc_id"].split("|")[0], set())) if r["source"] == "chatbot" else []
    topic_hits = sum(n for t, n in dict_terms.items() if doc_share[(t, r["source"])] >= TOPIC_DF)
    err_rows.append({
        "label_id": r["label_id"], "source": r["source"], "doc_id": r["doc_id"], "resolved_by": r["resolved_by"],
        "human_frame": human, "dictionary_frame": dic,
        **{f"hits_{f}": int(c) for f, c in zip(F, v)}, "hits_total": int(v.sum()),
        "hits_human_frame": "" if human == "none" else int(v[F.index(human)]),
        "dictionary_frame_terms": "; ".join(f"{t} x{n} [{'fixes' if t in fixes else 'no'}]" for t, n in dict_terms.most_common()),
        "terms_that_fix": "; ".join(fixes), "fixable_by_one_word": bool(fixes),
        "exploratory_b_partial_terms": "; ".join(partial),
        "exploratory_c_none_rule_k": next((str(k) for k in NONE_K if human == "none" and v.sum() < k), ""),
        "exploratory_d_hits_needed": hits_needed(v, human),
        "prompt_echo_terms": "; ".join(echo),
        "topic_word_share_of_frame_hits": round(topic_hits / sum(dict_terms.values()), 2) if dict_terms else 0.0,
        "window_passes_on_topic_rule": "" if r["source"] == "chatbot" else bool(r["on_topic"]),
    })
err = pd.DataFrame(err_rows)

# ---- Error type (amendment 4, item 3) --------------------------------------------------------------------------------------
RULE_TYPES = ["none-case", "excerpt does not match the article", "no vocabulary for the human's frame",
              "topic word that fits every text"]                                          # in order of precedence
JUDGED_TYPES = ["echo of the prompt", "second meaning of the word", "mixed text"]
# Rows no rule applies to, judged from the keyword contexts of the dictionary-frame terms in the dev excerpt (to be checked by a
# team member). Notes are short descriptions in our own words, never excerpt text. label_id: (error type, other types, note)
JUDGED = {
    1003: ("mixed text", "", "a professional society's guidance for safe AI use in cancer care: governance words name the guidance, next to safety words; removing 'standard' alone fixes it"),
    1020: ("second meaning of the word", "", "'governance', 'oversight', 'enforce' and 'compliance' describe how firms manage their own developers' AI use, not public rules"),
    1033: ("mixed text", "", "argues against a human-review mandate on cost and efficiency grounds; the governance words name the mandate, economy has 1 hit"),
    1038: ("mixed text", "", "argues for stricter rules as a way to reduce risks; risk_safety and economy_labour tie at 5 and the tie goes to risk_safety"),
    1046: ("second meaning of the word", "", "'penalty' means fines in a rent dispute and court sanctions on filings, not rules for AI; 2 governance hits against 1 economy hit"),
    1049: ("mixed text", "", "a dispute between a firm and the government over military and surveillance use, told through risk words"),
    1053: ("echo of the prompt", "mixed text", "the governance words follow the prompt's subject (a separate agency to oversee AI); the argument is about the risks of slow oversight"),
    1063: ("echo of the prompt", "", "'start up' (6 of the 10 innovation hits) repeats the prompt's subject"),
    1065: ("mixed text", "", "hallucinated content in official work next to calls for verification, accountability and transparency; governance 5 against misinformation 4"),
    1068: ("second meaning of the word", "", "stock analysis: 'opportunity' and 'potential' are used for investment catalysts and possible fines, not for the promise of AI"),
    1078: ("mixed text", "", "argues against limits on AI where errors are costly: risk words describe what AI prevents, next to benefit and innovation words"),
    1091: ("mixed text", "", "safety research and a safety institute next to investment and growth; risk_safety and economy_labour tie at 6 and the tie goes to risk_safety"),
    1094: ("mixed text", "second meaning of the word", "agent safety next to market, investor and job effects; one 'market' hit is the verb (sold as)"),
    1098: ("mixed text", "", "rules proposed as the answer to risks in health care and transport; governance 12 against risk 10"),
    1133: ("echo of the prompt", "mixed text", "the governance words follow the prompt's subject (government approval before release); the answer justifies it by safety"),
}

types, others, basis, notes, todo = [], [], [], [], []
for _, r in err.iterrows():
    human, share = r["human_frame"], r["topic_word_share_of_frame_hits"]
    rules = {
        "none-case": (human == "none", "the final label is none; the dictionary says none only when an excerpt has no hit"),
        "excerpt does not match the article": (r["source"] == "news" and r["window_passes_on_topic_rule"] is False,
                                               "the excerpt fails the on-topic rule (fewer than 2 AI or 2 regulation words)"),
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
    elif r["label_id"] in JUDGED:
        t, extra, n = JUDGED[r["label_id"]]
        b = "judged from keyword context; checked by Anujin and Laith; 8 of 23 differed on first pass (5 of 15 dev, 3 of 8 CA1); all settled to the recorded type"
        other += [x for x in extra.split("; ") if x]; note.append(n)
    else:
        todo.append(r["label_id"]); t, b = "", ""
    types.append(t); basis.append(b); notes.append("; ".join(note))
    others.append("; ".join(dict.fromkeys(x for x in other if x != t)))
if todo:
    print("Rows that need a judged error type (no rule applies):", todo)
    print(err.loc[err["label_id"].isin(todo), ["label_id", "source", "doc_id", "human_frame", "dictionary_frame", "hits_human_frame",
                                               "dictionary_frame_terms", "prompt_echo_terms"]].to_string(index=False))
    sys.exit("Stopped before writing: fill JUDGED for these rows.")
assert set(JUDGED) == set(err.loc[[b != "rule" for b in basis], "label_id"]), "every judged row needs exactly one JUDGED entry"
assert set(types) <= set(RULE_TYPES + JUDGED_TYPES)
err["error_type"], err["other_types"], err["error_type_basis"], err["note"] = types, others, basis, notes


# ---- 3. Words and H1 -------------------------------------------------------------------------------------------------------
def word_table(w):
    t = w.groupby("term").agg(
        frame=("frame", "first"),
        wrong_labels_caused=("causes", "sum"),
        wrong_labels_pushed=("for_dictionary_frame", lambda s: int((s & w.loc[s.index, "wrong"]).sum())),
        hits_for_wrong_frame=("n", lambda s: int(s[w.loc[s.index, "wrong"] & w.loc[s.index, "for_dictionary_frame"]].sum())),
        hits_in_wrong_label_excerpts=("n", lambda s: int(s[w.loc[s.index, "wrong"]].sum())),
        right_labels_supported=("for_dictionary_frame", lambda s: int((s & ~w.loc[s.index, "wrong"]).sum())),
        right_labels_needed=("breaks_right", "sum"),
        excerpts=("label_id", "nunique"),
    ).reset_index()
    t["ambiguous"] = t["term"].isin(LEX.ambiguous)
    for c in ["wrong_labels_caused", "right_labels_needed"]:
        t[c] = t[c].astype(int)
    # item 3: wrong labels caused, then total hits in the wrong-label excerpts, then alphabetically
    t = t.sort_values(["wrong_labels_caused", "hits_in_wrong_label_excerpts", "term"], ascending=[False, False, True]).reset_index(drop=True)
    return t[["term", "frame", "ambiguous", "wrong_labels_caused", "wrong_labels_pushed", "hits_for_wrong_frame",
              "hits_in_wrong_label_excerpts", "right_labels_supported", "right_labels_needed", "excerpts"]]


def h1(e, words, scope_d):
    """Strict and exploratory coverage for the wrong labels in e, with the ranking in words."""
    n = len(e)
    top = set(words.head(TOP_N)["term"])
    causes = e["terms_that_fix"].map(lambda s: set(s.split("; ")) if s else set())
    strict = int(causes.map(lambda c: bool(c & top)).sum())
    a = e["fixable_by_one_word"]
    b = e["exploratory_b_partial_terms"] != ""
    c = {k: e["exploratory_c_none_rule_k"].map(lambda x: x != "" and int(x) <= k) for k in NONE_K}
    any_abc = a | b | c[max(NONE_K)]
    right = scope_d[scope_d["final_label"] == scope_d["dictionary_frame"]]
    broken_c = {k: int(sum(V[i].sum() < k for i in right.index if right.loc[i, "final_label"] != "none")) for k in NONE_K}
    need = pd.to_numeric(e["exploratory_d_hits_needed"], errors="coerce")
    return {"n_wrong": n, "strict_covered": strict, "strict_share": strict / n if n else float("nan"),
            "holds": (strict / n >= H1_THRESHOLD) if n else None, "no_single_word": int((~a).sum()),
            "a": int(a.sum()), "b": int(b.sum()), "b_beyond_a": int((b & ~a).sum()),
            "c": {k: int(c[k].sum()) for k in NONE_K}, "c_breaks_right": broken_c, "any_abc": int(any_abc.sum()),
            "d_needed": {"1": int((need == 1).sum()), "2": int((need == 2).sum()), "3 or more": int((need >= 3).sum()),
                         "not possible (final label none)": int(need.isna().sum())}}


w = pd.DataFrame(word_rows)
words = word_table(w)
H = h1(err, words, d)
err28 = err[err["resolved_by"] == "agreement"].reset_index(drop=True)
words28 = word_table(w[w["agreed"]])
H28 = h1(err28, words28, d[d["agreed"]])

# ---- Outputs ---------------------------------------------------------------------------------------------------------------
pct = lambda x: f"{100 * x:.1f}%"


def conf_md(c):
    cols = list(c.columns)
    return ["| final label \\ dictionary | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols),
            *[f"| {i} | " + " | ".join(str(int(x)) for x in row) + " |" for i, row in zip(c.index, c.to_numpy())]]


def rep_line(name, r):
    return f"| {name} | {r['n']} | {int(round(r['accuracy'] * r['n']))} | {pct(r['accuracy'])} | {r['kappa']:.3f} |"


agree_md = [
    "# Dev set: lexicon v1.2 against the final labels",
    "",
    "Pre-registration items 4 and 5 and amendments 5 and 6 in `dataset/analysis/DECISIONS.md`. Produced by "
    "`final_10_dev_dictionary_v1_2.py`: lexicon v1.2 (unchanged) on the exact text of the 50 dev excerpts, compared with "
    "`final_label`. Same definitions as CA1: `agreement.py`, labels = the six frames and none, the dictionary says none only when "
    "an excerpt has no hit, ties go to the first frame in lexicon order.",
    "",
    "| scope | n | same label | agreement | kappa |",
    "|---|---|---|---|---|",
    rep_line("all dev excerpts", reports["all"]),
    rep_line("final label is a frame", reports["frame"]),
    rep_line("labelled identically by A and B before discussion", reports["agreed28"]),
    rep_line("labelled identically, final label is a frame", reports["agreed28_frame"]),
    "",
    f"Human-human kappa, A vs B before discussion: **{hh['kappa']:.3f}** (agreement {pct(hh['accuracy'])}, n = {hh['n']}); "
    "it equals `dev_labeller_agreement.md`. Amendment 5 makes it the ceiling for the dictionary-vs-human kappa; it is not a threshold.",
    "",
    "## Confusion matrix, all dev excerpts",
    "",
    *conf_md(reports["all"]["confusion"]),
    "",
    "## Confusion matrix, the 28 excerpts labelled identically before discussion",
    "",
    *conf_md(reports["agreed28"]["confusion"]),
    "",
]


def h1_lines(Hx, label):
    verdict = "holds" if Hx["holds"] else "does not hold"
    return [
        f"### {label}",
        "",
        f"- Wrong labels: **{Hx['n_wrong']}**.",
        f"- **Strict (pre-registered test):** the top {TOP_N} words cover **{Hx['strict_covered']} of {Hx['n_wrong']}** "
        f"({pct(Hx['strict_share'])}). The threshold is 50%, so H1 **{verdict}**." if Hx["n_wrong"] else "- No wrong labels.",
        f"- Wrong labels no single word can fix: **{Hx['no_single_word']} of {Hx['n_wrong']}**.",
        f"- *Exploratory (amendment 4, item 2), each edit applied on its own:* (a) removing one word, any word: {Hx['a']}; "
        f"(b) keeping only some of one word's hits: {Hx['b']} ({Hx['b_beyond_a']} not already covered by a); "
        + "; ".join(f"(c) none rule with k = {k}: {Hx['c'][k]} (it would turn {Hx['c_breaks_right'][k]} right labels to none)" for k in NONE_K)
        + f". Covered by at least one edit of types a to c: **{Hx['any_abc']} of {Hx['n_wrong']}**.",
        "- *Exploratory, type d (add vocabulary):* not countable before words are proposed. Extra hits the human frame would need: "
        + ", ".join(f"{k}: {v}" for k, v in Hx["d_needed"].items()) + ".",
        "",
    ]


type_counts = err["error_type"].value_counts()
top15 = words[words["wrong_labels_pushed"] > 0].head(15)
summary_md = [
    "# Dev error table (lexicon v1.2): summary",
    "",
    f"The 50 dev excerpts against `final_label`: the dictionary's top frame differs for **{len(err)}** of them. Produced by "
    "`final_10_dev_dictionary_v1_2.py`; rows in `dev_error_table.csv`, all words in `dev_error_words.csv`, agreement in "
    "`dev_v1_2_agreement.md`. Rules as in the pre-registration (items 2, 3 and 5) and amendments 4 and 5.",
    "",
    "## Error types",
    "",
    "| error type | basis | wrong labels | also applies (other type) |",
    "|---|---|---|---|",
    *[f"| {t} | {'rule' if t in RULE_TYPES else 'judged'} | {int(type_counts.get(t, 0))} | "
      f"{int(err['other_types'].str.split('; ').map(lambda x: t in x).sum())} |" for t in RULE_TYPES + JUDGED_TYPES],
    "",
    "Rule types are applied in the order listed (amendment 4, item 3); rows no rule applies to were judged from the keyword "
    "contexts and checked by Anujin and Laith; 8 of 23 differed on first pass (5 of 15 dev, 3 of 8 CA1); all settled to the recorded type (`error_type_basis` and `note`). *Topic word*: at least half of the "
    "dictionary frame's hits come from words found in at least 40% of the documents of that source (`hit_summary_v1_2.csv`); "
    "the 40% threshold is an arbitrary operational choice. For news excerpts, *excerpt does not match the article* applies the "
    "corpus on-topic rule to the excerpt.",
    "",
    "## H1",
    "",
    *h1_lines(H, "All 50 dev excerpts (the pre-registered test)"),
    *h1_lines(H28, "Sensitivity: the 28 excerpts labelled identically before discussion (amendment 5, item 2; words re-ranked on these)"),
    f"## Top 15 words by wrong labels caused (all dev excerpts; the first {TOP_N} are the H1 top {TOP_N})",
    "",
    "Ranked as in pre-registration item 3: wrong labels caused (leave-one-word-out), then total hits in the wrong-label "
    "excerpts, then alphabetically. Words that never added a hit to a wrong frame are left out of this table but kept in "
    "`dev_error_words.csv`. *Pushed* = wrong labels where the word added hits to the dictionary's (wrong) frame; *supported* = "
    "right labels where it added hits to the correct frame; *needed* = right labels that removing it would break.",
    "",
    "| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |",
    "|---|---|---|---|---|---|---|---|---|---|",
    *[f"| {k + 1} | {r.term} | {r.frame} | {'yes' if r.ambiguous else ''} | {r.wrong_labels_caused} | {r.hits_in_wrong_label_excerpts} | "
      f"{r.wrong_labels_pushed} | {r.right_labels_supported} | {r.right_labels_needed} | {'yes' if r.term in set(words.head(TOP_N)['term']) else ''} |"
      for k, r in enumerate(top15.itertuples())],
    "",
]

opts = dict(index=False, encoding="utf-8", lineterminator="\n")
outputs = {
    FINAL / "dev_v1_2_agreement.md": "\n".join(agree_md),
    FINAL / "dev_v1_2_confusion.csv": reports["all"]["confusion"].to_csv(lineterminator="\n"),
    FINAL / "dev_v1_2_confusion_agreed28.csv": reports["agreed28"]["confusion"].to_csv(lineterminator="\n"),
    FINAL / "dev_error_table.csv": err.to_csv(**opts),
    FINAL / "dev_error_words.csv": words.to_csv(**opts),
    FINAL / "dev_error_summary.md": "\n".join(summary_md),
}


def grams(t, k=5):
    x = re.findall(r"\w+", t.lower())
    return {tuple(x[i:i + k]) for i in range(len(x) - k + 1)}


dev_grams = set().union(*(grams(t) for t in d["text"]))
leaks = {str(p): len(grams(s) & dev_grams) for p, s in outputs.items() if grams(s) & dev_grams}
if leaks:
    sys.exit(f"Stopped: word 5-grams of dev excerpts found in {leaks}. Nothing written.")
for p, s in outputs.items():
    p.write_text(s, encoding="utf-8")

print("dictionary vs final_label:", {k: (r["n"], round(r["accuracy"], 3), round(r["kappa"], 3)) for k, r in reports.items()})
print(f"human-human kappa {hh['kappa']:.3f} (equals dev_labeller_agreement.md)")
print(f"wrong labels {H['n_wrong']} | strict top-{TOP_N} coverage {H['strict_covered']} ({pct(H['strict_share'])}) -> H1 "
      f"{'holds' if H['holds'] else 'does not hold'} | no single word {H['no_single_word']} | exploratory a-c {H['any_abc']}")
print(f"agreed 28: wrong {H28['n_wrong']} | strict {H28['strict_covered']} | exploratory a-c {H28['any_abc']}")
print("error types:", type_counts.to_dict())
print("written:", ", ".join(p.name for p in outputs), "(no word 5-gram of any dev excerpt in them)")
