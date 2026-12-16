"""Final project: test error table for lexicon v1.2 and v2.0, built as dev_error_table.csv (final_10) and ca1_error_table.csv
(final_04). Descriptive only: H1 is judged on dev.

Run from the repository root:   python final_19_test_error_table.py

Inputs: dataset/final/test_scores_by_excerpt.csv (the labels of the second F16 run, amendment 9; not re-scored) and
data/test_final_labels.csv (F17; exact excerpt text, checked against the SHA-256 in excerpt_manifest.csv). The words behind each
label come from the frozen v1.2 and v2.0 matchers on that text, and the script stops if those hits do not give the labels in
test_scores_by_excerpt.csv. The sheet key is not read, and v2.1 is not run.

1. Every excerpt whose dictionary label is wrong, for v1.2 and v2.0: final label, dictionary label, how the label moved from v1.2
   to v2.0 (unchanged, became right, became wrong, wrong both), hits per frame, the dictionary-frame words, and the
   leave-one-word-out causes (items 2 and 5), with the exploratory edits a to d of amendment 4, item 2, as in final_10.
2. Error type: the four rule types of amendment 4, item 3, in their order (none-case, excerpt does not match the article, no
   vocabulary for the human's frame, topic word that fits every text). Rows no rule catches take their judged type from
   dataset/final/test_judged_types.csv (label_id, judged_type; one type per excerpt, used for every version in which no rule
   catches it). The types are those of the CA1 and dev tables (final_04, final_10): echo of the prompt, second meaning of the
   word, mixed text. The script stops if that file does not list exactly the excerpts no rule catches in v1.2 or v2.0, if a type
   is empty or outside that set, or if an id is listed twice. The topic-word rule uses the document shares in hit_summary_v1_2.csv, as on dev. "legal" (v2.0 only) is not in that file: its
   share is counted with the v2.0 matcher in the same documents, chosen as final_03 chooses them, and the script first checks
   that this document set reproduces every document count in hit_summary_v1_2.csv. No test document or near-copy is read there.
3. The H1 numbers of item 3 and amendment 4, item 2 (top 10 words, strict and exploratory), on all 100 test excerpts and on the
   excerpts A and B labelled identically before discussion (amendment 5, item 2), labelled descriptive and test.
Writes dataset/final/test_error_table.csv and test_error_summary.md (ids, labels, words and numbers; stops if any word 5-gram of a
test excerpt appears in them) and data/test_examples.csv (git-ignored, with excerpt text: the excerpts whose label changed from
v1.2 to v2.0). Stops without writing if any output already exists.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from framescore import Lexicon, count_vector, find_hits, top_frame as tf

CFG = json.load(open("config.json"))
FINAL = Path("dataset/final")
LABELS_FILE, BY_EXCERPT, MANIFEST = Path("data/test_final_labels.csv"), FINAL / "test_scores_by_excerpt.csv", FINAL / "excerpt_manifest.csv"
SUMMARY_V12, JUDGED_FILE = FINAL / "hit_summary_v1_2.csv", FINAL / "test_judged_types.csv"
OUT_TABLE, OUT_MD, OUT_EXAMPLES = FINAL / "test_error_table.csv", FINAL / "test_error_summary.md", Path("data/test_examples.csv")
TOPIC_DF, TOP_N, H1_THRESHOLD, NONE_K = 0.40, 10, 0.50, [2, 3]
# the corpus on-topic rule (CA1 notebook 08, final_01, final_10): at least 2 AI words and 2 regulation words
AI_WORDS = re.compile(r"\b(AI|artificial intelligence|chatbots?|ChatGPT|large language models?|LLMs?|OpenAI|Gemini)\b")
REG_WORDS = re.compile(r"\b(regulat\w*|legislat\w*|laws?|AI Act|bills?|rules?|oversight|ban|governance|policy|lawmakers?)\b", re.I)
RULE_TYPES = ["none-case", "excerpt does not match the article", "no vocabulary for the human's frame",
              "topic word that fits every text"]
JUDGED_TYPES = ["echo of the prompt", "second meaning of the word", "mixed text"]       # as in final_04 and final_10
JUDGED_BASIS = "judged; no rule applies"
_missing = [str(p) for p in (LABELS_FILE, BY_EXCERPT, MANIFEST, SUMMARY_V12, JUDGED_FILE, Path(CFG["answers_jsonl"]),
                             Path(CFG["news_corpus_csv"])) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found. Nothing written.")
for p in (OUT_TABLE, OUT_MD, OUT_EXAMPLES):
    if p.exists():
        sys.exit(f"Stopped: {p} already exists. Nothing written.")

LEX = {"v1.2": Lexicon(CFG["lexicon_json"]), "v2.0": Lexicon("dataset/frames/frame_keywords_v2_0.json")}
F = LEX["v1.2"].frames
assert LEX["v2.0"].frames == F and LEX["v2.0"].none_min_hits == 1

# ---- Excerpts, final labels, dictionary labels ------------------------------------------------------------------------------
man = pd.read_csv(MANIFEST, keep_default_na=False).set_index("label_id")
lab = pd.read_csv(LABELS_FILE, keep_default_na=False, dtype=str, encoding="utf-8-sig")
lab["label_id"] = lab["label_id"].astype(int)
assert len(lab) == 100 and set(lab["label_id"]) == set(man.index[man["split"] == "test"])
assert all(hashlib.sha256(t.encode("utf-8")).hexdigest() == man.loc[i, "sha256"] for i, t in zip(lab["label_id"], lab["text"]))
byx = pd.read_csv(BY_EXCERPT, keep_default_na=False, dtype=str)
byx["label_id"] = byx["label_id"].astype(int)
d = lab.merge(byx[["label_id", "final_label", "v1.2", "v2.0"]], on="label_id", suffixes=("", "_byx"), validate="1:1")
assert len(d) == 100 and (d["final_label"] == d["final_label_byx"]).all()
assert (d["final_label"] != "skip").all()
d["source"] = d["label_id"].map(man["source"]); d["doc_id"] = d["label_id"].map(man["source_doc_id"])
d["agreed"] = d["resolved_by"] == "agreement"
d["on_topic"] = [len(AI_WORDS.findall(t)) >= 2 and len(REG_WORDS.findall(t)) >= 2 for t in d["text"]]

HITS, V = {}, {}
for ver, lex in LEX.items():
    HITS[ver] = find_hits(d["text"].tolist(), lex.matcher, lex.owner)
    V[ver] = np.array([count_vector(h, F) for h in HITS[ver]])
    again = [tf(v, F, 1) for v in V[ver]]
    if again != d[ver].tolist():
        sys.exit(f"Stopped: the {ver} hits do not give the labels in {BY_EXCERPT}. Nothing written.")

prompts = pd.read_csv(CFG["prompts_csv"]).set_index("prompt_id")
summ = pd.read_csv(SUMMARY_V12).set_index("term")
n_docs = {"chatbot": 166, "news": 363}              # documents behind hit_summary_v1_2.csv (no test document, no near-copy)


def top_frame(v):
    return tf(v, F, 1)                                 # none only when there is no hit; ties to the first frame in lexicon order


def partial_fixes(h, term, human):
    idx = [k for k, x in enumerate(h) if x[1] == term]
    return any(top_frame(count_vector([x for k, x in enumerate(h) if k not in idx[:m]], F)) == human for m in range(1, len(idx)))


def hits_needed(v, human):
    if human == "none":
        return ""
    w = v.copy(); j = F.index(human)
    for x in range(0, 200):
        if top_frame(w) == human:
            return x
        w[j] += 1
    return ""


def move(r, ver):
    if r["v1.2"] == r["v2.0"]:
        return "unchanged"
    if ver == "v1.2":
        return "became right" if r["v2.0"] == r["final_label"] else "wrong both"
    return "became wrong" if r["v1.2"] == r["final_label"] else "wrong both"


def build(ver, legal_share):
    lex, hits, V_ = LEX[ver], HITS[ver], V[ver]
    prompt_terms = {p: {l for _, l in h} for p, h in zip(prompts.index, find_hits(prompts["prompt"], lex.matcher, lex.owner))}

    def share(t, s):
        if t in summ.index:
            return summ.loc[t, f"docs_{s}"] / n_docs[s]
        if t == "legal":
            return legal_share[s] if isinstance(legal_share, dict) else legal_share
        raise KeyError(f"no document share for {t}")

    word_rows, err_rows = [], []
    for i, r in d.iterrows():
        h, v = hits[i], V_[i]
        human, dic = r["final_label"], r[ver]
        wrong = human != dic
        for term, n in Counter(l for _, l in h).items():
            after = top_frame(count_vector([x for x in h if x[1] != term], F))
            word_rows.append({"term": term, "frame": lex.owner[term], "label_id": r["label_id"], "agreed": r["agreed"], "wrong": wrong,
                              "n": n, "for_dictionary_frame": lex.owner[term] == dic,
                              "causes": wrong and after == human, "breaks_right": (not wrong) and after != human})
        if not wrong:
            continue
        dict_terms = Counter(l for f, l in h if f == dic)
        fixes = [t for t, _ in dict_terms.most_common() if top_frame(count_vector([x for x in h if x[1] != t], F)) == human]
        partial = [t for t, _ in dict_terms.most_common() if partial_fixes(h, t, human)]
        echo = sorted(set(dict_terms) & prompt_terms.get(r["doc_id"].split("|")[0], set())) if r["source"] == "chatbot" else []
        topic_hits = sum(n for t, n in dict_terms.items() if share(t, r["source"]) >= TOPIC_DF)
        err_rows.append({
            "version": ver, "label_id": r["label_id"], "source": r["source"], "doc_id": r["doc_id"], "resolved_by": r["resolved_by"],
            "human_frame": human, "dictionary_frame": dic, "label_move_v1_2_to_v2_0": move(r, ver),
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
    types, others, basis, notes = [], [], [], []
    for _, r in err.iterrows():
        human, s_ = r["human_frame"], r["topic_word_share_of_frame_hits"]
        rules = {
            "none-case": (human == "none", "the final label is none; the dictionary says none only when an excerpt has no hit"),
            "excerpt does not match the article": (r["source"] == "news" and r["window_passes_on_topic_rule"] is False,
                                                   "the excerpt fails the on-topic rule (fewer than 2 AI or 2 regulation words)"),
            "no vocabulary for the human's frame": (human != "none" and r["hits_human_frame"] == 0,
                                                    f"the human frame {human} has no hit in the excerpt"),
            "topic word that fits every text": (s_ >= 0.5, f"{s_:.0%} of the {r['dictionary_frame']} hits come from words "
                                                           f"found in at least 40% of the {r['source']} documents"),
        }
        applies = [t for t in RULE_TYPES if rules[t][0]]
        other = applies[1:] + (["echo of the prompt"] if r["prompt_echo_terms"] else [])
        t, b = (applies[0], "rule") if applies else ("judge", "no rule applies")
        types.append(t); basis.append(b); notes.append("; ".join(rules[x][1] for x in applies))
        others.append("; ".join(dict.fromkeys(x for x in other if x != t)))
    err["error_type"], err["other_types"], err["error_type_basis"], err["note"] = types, others, basis, notes
    return err, pd.DataFrame(word_rows)


# ---- Does any rule result depend on the document share of "legal" (not in hit_summary_v1_2.csv)? ---------------------------
lo, hi = build("v2.0", 0.0)[0], build("v2.0", 1.0)[0]
depends = sorted(lo.loc[(lo["error_type"] != hi["error_type"]) | (lo["other_types"] != hi["other_types"]), "label_id"])
uses_legal = sorted(lo.loc[lo["dictionary_frame_terms"].str.contains(r"(?:^|; )legal x"), "label_id"])
print(f"v2.0 wrong labels with 'legal' among the dictionary-frame words: {len(uses_legal)} {uses_legal}")
print(f"error type depends on the document share of 'legal': {depends}")


def legal_doc_share():
    """Document share of 'legal' (v2.0 matcher) in the documents behind hit_summary_v1_2.csv, chosen as final_03 chooses them.
    The document set is checked first: the v1.2 matcher on it must give every docs_chatbot and docs_news in that file."""
    ans = pd.read_json(CFG["answers_jsonl"], lines=True)
    ans = ans[ans["chatbot"].isin(["llama3.1:8b", "qwen3.5:9b"])].reset_index(drop=True)
    news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
    docs = pd.concat([
        pd.DataFrame({"doc_id": ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"], "source": "chatbot", "text": ans["answer"]}),
        pd.DataFrame({"doc_id": news["doc_id"], "source": "news", "text": news["text"]})], ignore_index=True)
    assert len(docs) == 636 and docs["doc_id"].is_unique
    split_of = dict(zip(man["source_doc_id"], man["split"]))
    test = {x for x, s in split_of.items() if s == "test"}
    ca1 = Path(CFG["analysis_dir"])
    clusters = pd.read_csv(ca1 / "near_duplicate_clusters.csv")
    cluster_of = {x.strip(): c for c, xs in zip(clusters["cluster"], clusters["docs"]) for x in xs.split(",")}
    test_clusters = {cluster_of[x] for x in test if x in cluster_of}
    pairs = pd.read_csv(ca1 / "near_duplicates_remaining.csv")
    paired = set(pairs.loc[pairs["doc_a"].isin(test), "doc_b"]) | set(pairs.loc[pairs["doc_b"].isin(test), "doc_a"])
    near = {x for x in docs["doc_id"] if x not in split_of and (cluster_of.get(x) in test_clusters or x in paired)}
    keep = docs[~docs["doc_id"].isin(test | near)].reset_index(drop=True)
    sizes = keep["source"].value_counts().to_dict()
    assert sizes == n_docs, f"document set {sizes} is not {n_docs}"
    out = {}
    for ver in ("v1.2", "v2.0"):
        hits = find_hits(keep["text"].tolist(), LEX[ver].matcher, LEX[ver].owner)
        rows = pd.DataFrame([(src, t) for src, h in zip(keep["source"], hits) for t in {l for _, l in h}], columns=["source", "term"])
        out[ver] = rows.groupby(["term", "source"]).size().unstack(fill_value=0)
    mine = out["v1.2"].reindex(summ.index, fill_value=0)
    assert (mine["chatbot"] == summ["docs_chatbot"]).all() and (mine["news"] == summ["docs_news"]).all(), \
        "the document set does not reproduce hit_summary_v1_2.csv"
    lg = out["v2.0"].loc["legal"] if "legal" in out["v2.0"].index else pd.Series({"chatbot": 0, "news": 0})
    return {s: int(lg.get(s, 0)) for s in n_docs}


LEGAL_DOCS = legal_doc_share()
LEGAL_SHARE = {s: LEGAL_DOCS[s] / n_docs[s] for s in n_docs}
print(f"'legal' (v2.0) documents: chatbot {LEGAL_DOCS['chatbot']}/{n_docs['chatbot']}, news {LEGAL_DOCS['news']}/{n_docs['news']} "
      "(document set reproduces hit_summary_v1_2.csv)")

ERR, WORDS = {}, {}
for ver in LEX:
    ERR[ver], WORDS[ver] = build(ver, LEGAL_SHARE)

# ---- Judged types for the rows no rule catches (dataset/final/test_judged_types.csv) ----------------------------------------
jt = pd.read_csv(JUDGED_FILE, keep_default_na=False, dtype=str, encoding="utf-8-sig")
if list(jt.columns) != ["label_id", "judged_type"]:
    sys.exit(f"Stopped: {JUDGED_FILE} must have the columns label_id, judged_type. Nothing written.")
jt["label_id"], jt["judged_type"] = jt["label_id"].astype(int), jt["judged_type"].str.strip()
no_rule = set().union(*(set(ERR[v].loc[ERR[v]["error_type"] == "judge", "label_id"]) for v in LEX))
problems = {"listed twice": sorted(set(jt.loc[jt["label_id"].duplicated(), "label_id"])),
            "not caught by no rule in v1.2 or v2.0": sorted(set(jt["label_id"]) - no_rule),
            "caught by no rule but not listed": sorted(no_rule - set(jt["label_id"])),
            "no type": sorted(jt.loc[jt["judged_type"] == "", "label_id"]),
            "type not in " + ", ".join(JUDGED_TYPES): sorted(jt.loc[(jt["judged_type"] != "") & ~jt["judged_type"].isin(JUDGED_TYPES), "label_id"])}
problems = {k: v for k, v in problems.items() if v}
if problems:
    sys.exit(f"Stopped: {JUDGED_FILE}: " + "; ".join(f"{k}: {v}" for k, v in problems.items()) + ". Nothing written.")
JUDGED = dict(zip(jt["label_id"], jt["judged_type"]))
for ver in LEX:
    e = ERR[ver]
    j = e["error_type"] == "judge"
    e.loc[j, "error_type"] = e.loc[j, "label_id"].map(JUDGED)
    e.loc[j, "error_type_basis"] = JUDGED_BASIS
    e.loc[j, "other_types"] = [("; ".join(x for x in o.split("; ") if x and x != t)) for o, t in zip(e.loc[j, "other_types"], e.loc[j, "error_type"])]
    assert set(e["error_type"]) <= set(RULE_TYPES + JUDGED_TYPES)


# ---- Words and H1 (as final_10) --------------------------------------------------------------------------------------------
def word_table(w, lex):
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
    t["ambiguous"] = t["term"].isin(lex.ambiguous)
    for c in ["wrong_labels_caused", "right_labels_needed"]:
        t[c] = t[c].astype(int)
    return t.sort_values(["wrong_labels_caused", "hits_in_wrong_label_excerpts", "term"], ascending=[False, False, True]).reset_index(drop=True)


def h1(e, words, scope, Vv, ver):
    n = len(e)
    top = set(words.head(TOP_N)["term"])
    causes = e["terms_that_fix"].map(lambda s: set(s.split("; ")) if s else set())
    strict = int(causes.map(lambda c: bool(c & top)).sum())
    a = e["fixable_by_one_word"]
    b = e["exploratory_b_partial_terms"] != ""
    c = {k: e["exploratory_c_none_rule_k"].map(lambda x: x != "" and int(x) <= k) for k in NONE_K}
    any_abc = a | b | c[max(NONE_K)]
    right = scope[scope["final_label"] == scope[ver]]
    broken_c = {k: int(sum(Vv[i].sum() < k for i in right.index if right.loc[i, "final_label"] != "none")) for k in NONE_K}
    need = pd.to_numeric(e["exploratory_d_hits_needed"], errors="coerce")
    return {"n_wrong": n, "strict_covered": strict, "strict_share": strict / n if n else float("nan"),
            "holds": (strict / n >= H1_THRESHOLD) if n else None, "no_single_word": int((~a).sum()),
            "a": int(a.sum()), "b": int(b.sum()), "b_beyond_a": int((b & ~a).sum()),
            "c": {k: int(c[k].sum()) for k in NONE_K}, "c_breaks_right": broken_c, "any_abc": int(any_abc.sum()),
            "d_needed": {"1": int((need == 1).sum()), "2": int((need == 2).sum()), "3 or more": int((need >= 3).sum()),
                         "not possible (final label none)": int(need.isna().sum())}}


pct = lambda x: f"{100 * x:.1f}%"
H, HAG, WT = {}, {}, {}
for ver in LEX:
    WT[ver] = word_table(WORDS[ver], LEX[ver])
    H[ver] = h1(ERR[ver], WT[ver], d, V[ver], ver)
    e_agreed = ERR[ver][ERR[ver]["resolved_by"] == "agreement"].reset_index(drop=True)
    HAG[ver] = h1(e_agreed, word_table(WORDS[ver][WORDS[ver]["agreed"]], LEX[ver]), d[d["agreed"]], V[ver], ver)
n_agreed = int(d["agreed"].sum())


def h1_lines(Hx, label):
    verdict = "would hold" if Hx["holds"] else "would not hold"
    return [f"#### {label}", "",
            f"- Wrong labels: **{Hx['n_wrong']}**.",
            f"- **Strict (the item 3 rule, applied to test for description):** the top {TOP_N} words cover **{Hx['strict_covered']} of "
            f"{Hx['n_wrong']}** ({pct(Hx['strict_share'])}); against the 50% threshold this {verdict}. H1 is judged on dev only.",
            f"- Wrong labels no single word can fix: **{Hx['no_single_word']} of {Hx['n_wrong']}**.",
            f"- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: {Hx['a']}; "
            f"(b) keeping only some of one word's hits: {Hx['b']} ({Hx['b_beyond_a']} not already covered by a); "
            + "; ".join(f"(c) none rule with k = {k}: {Hx['c'][k]} (it would turn {Hx['c_breaks_right'][k]} right labels to none)" for k in NONE_K)
            + f". Covered by at least one edit of types a to c: **{Hx['any_abc']} of {Hx['n_wrong']}**.",
            "- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: "
            + ", ".join(f"{k}: {v}" for k, v in Hx["d_needed"].items()) + ".", ""]


md = ["# Test error table (lexicon v1.2 and v2.0): summary", "",
      "**Descriptive only; H1 is judged on dev.** Produced by `final_19_test_error_table.py`. The 100 test excerpts against the "
      "corrected `final_label` (amendment 9). Labels from `test_scores_by_excerpt.csv`, the second F16 run (not re-scored); "
      "the words behind them from the frozen v1.2 and v2.0 matchers on the exact excerpt text, which give the same labels. "
      "Built as `dev_error_table.csv`: leave-one-word-out causes (items 2 and 5), the four rule types of amendment 4, item 3, "
      "in order, and the H1 numbers of item 3 and amendment 4, item 2. Rows no rule catches take their judged type from "
      "`test_judged_types.csv` (the judged types of the CA1 and dev tables: echo of the prompt, second meaning of the word, mixed "
      "text; one type per excerpt, used for both versions). Rows in `test_error_table.csv`.", "",
      "Document shares for the topic-word rule come from `hit_summary_v1_2.csv`, as on dev. *legal* (added in v2.0) is not in it, "
      f"and the error type of {len(depends)} v2.0 rows depends on its share. Its share was counted with the v2.0 matcher in the "
      "same documents (the document set chosen as in `final_03_hit_log.py`, checked to reproduce every document count in "
      f"`hit_summary_v1_2.csv`; no test document or near-copy): chatbot {LEGAL_DOCS['chatbot']} of {n_docs['chatbot']} "
      f"({pct(LEGAL_SHARE['chatbot'])}), news {LEGAL_DOCS['news']} of {n_docs['news']} ({pct(LEGAL_SHARE['news'])}).", "",
      "## Wrong labels and how they moved from v1.2 to v2.0", "",
      "| version | wrong labels | unchanged | became right | became wrong | wrong both (label changed) |", "|---|---|---|---|---|---|"]
for ver in LEX:
    mv = ERR[ver]["label_move_v1_2_to_v2_0"].value_counts()
    md.append(f"| {ver} | {len(ERR[ver])} | {mv.get('unchanged', 0)} | {mv.get('became right', 0) or ''} | {mv.get('became wrong', 0) or ''} | {mv.get('wrong both', 0)} |")
md += ["", "## Error types", "", "| error type | v1.2 | v1.2, also applies | v2.0 | v2.0, also applies |", "|---|---|---|---|---|"]
for t in RULE_TYPES + JUDGED_TYPES:
    md.append(f"| {t} | " + " | ".join(
        f"{int((ERR[v]['error_type'] == t).sum())} | {int(ERR[v]['other_types'].str.split('; ').map(lambda x: t in x).sum())}"
        for v in LEX) + " |")
md += ["", "The first rule that applies is the error type; later rules that also apply, and *echo of the prompt* (a dictionary-frame "
       "term also matches in the chatbot prompt), are listed under `other_types`, as on dev. Rows no rule catches have the judged "
       f"type (`error_type_basis`: {JUDGED_BASIS}).", "", "## H1 numbers on test (descriptive only)", ""]
for ver in LEX:
    md += [f"### {ver}", "", *h1_lines(H[ver], f"All 100 test excerpts"),
           *h1_lines(HAG[ver], f"The {n_agreed} excerpts A and B labelled identically before discussion (words re-ranked on these)"),
           f"#### Top 15 words by wrong labels caused ({ver}, all test excerpts)", "",
           "| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    top15 = WT[ver][WT[ver]["wrong_labels_pushed"] > 0].head(15)
    top10 = set(WT[ver].head(TOP_N)["term"])
    md += [f"| {k + 1} | {r.term} | {r.frame} | {'yes' if r.ambiguous else ''} | {r.wrong_labels_caused} | {r.hits_in_wrong_label_excerpts} | "
           f"{r.wrong_labels_pushed} | {r.right_labels_supported} | {r.right_labels_needed} | {'yes' if r.term in top10 else ''} |"
           for k, r in enumerate(top15.itertuples())]
    md.append("")

table = pd.concat([ERR["v1.2"], ERR["v2.0"]], ignore_index=True)
outputs = {OUT_TABLE: table.to_csv(index=False, lineterminator="\n"), OUT_MD: "\n".join(md) + "\n"}


def grams(t, k=5):
    x = re.findall(r"\w+", t.lower())
    return {tuple(x[i:i + k]) for i in range(len(x) - k + 1)}


test_grams = set().union(*(grams(t) for t in d["text"]))
leaks = {str(p): len(grams(s) & test_grams) for p, s in outputs.items() if grams(s) & test_grams}
if leaks:
    sys.exit(f"Stopped: word 5-grams of test excerpts found in {leaks}. Nothing written.")

# ---- data/test_examples.csv: the excerpts whose label changed v1.2 -> v2.0 (git-ignored, with text) -------------------------
def words_behind(ver, i, label):
    return "; ".join(f"{t} x{n}" for t, n in Counter(l for f, l in HITS[ver][i] if f == label).most_common())


etype = {ver: dict(zip(ERR[ver]["label_id"], ERR[ver]["error_type"])) for ver in LEX}
ch = d[d["v1.2"] != d["v2.0"]]
examples = pd.DataFrame({
    "label_id": ch["label_id"], "text": ch["text"], "final_label": ch["final_label"],
    "v1_2_label": ch["v1.2"], "v2_0_label": ch["v2.0"],
    "v1_2_words": [words_behind("v1.2", i, r["v1.2"]) for i, r in ch.iterrows()],
    "v2_0_words": [words_behind("v2.0", i, r["v2.0"]) for i, r in ch.iterrows()],
    "v1_2_error_type": [etype["v1.2"].get(i, "right") for i in ch["label_id"]],
    "v2_0_error_type": [etype["v2.0"].get(i, "right") for i in ch["label_id"]],
})

for p, s in outputs.items():
    p.write_text(s, encoding="utf-8")
examples.to_csv(OUT_EXAMPLES, index=False, encoding="utf-8-sig")

for ver in LEX:
    e = ERR[ver]
    print(f"{ver}: wrong {len(e)} | moves {e['label_move_v1_2_to_v2_0'].value_counts().to_dict()} | "
          f"types {e['error_type'].value_counts().to_dict()}")
    Hx, H6 = H[ver], HAG[ver]
    print(f"  H1 test (descriptive): strict {Hx['strict_covered']}/{Hx['n_wrong']} ({pct(Hx['strict_share'])}) | no single word "
          f"{Hx['no_single_word']} | a {Hx['a']} b {Hx['b']} (beyond a {Hx['b_beyond_a']}) c {Hx['c']} (breaks right {Hx['c_breaks_right']}) "
          f"| a-c {Hx['any_abc']} | d {Hx['d_needed']}")
    print(f"  agreed {n_agreed}: wrong {H6['n_wrong']} | strict {H6['strict_covered']} ({pct(H6['strict_share'])}) | no single word "
          f"{H6['no_single_word']} | a-c {H6['any_abc']}")
    print(f"  top 10: {', '.join(WT[ver].head(TOP_N)['term'])}")
print(f"test_examples.csv: {len(examples)} rows, ids {examples['label_id'].tolist()}")
print("written:", OUT_TABLE, OUT_MD, OUT_EXAMPLES, "(no word 5-gram of any test excerpt in the two dataset/final files)")
