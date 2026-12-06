"""Final project, step 1: draw the 150 new excerpts and write the blind labelling sheets.

Run from the repository root:   python final_01_draw_excerpts.py

What it does (dataset/analysis/DECISIONS.md: the pre-registration "Final project, Day 1, before any excerpt is drawn" and
"Amendments made before any sheet was opened"):
- 75 chatbot answers and 75 news articles, seed 42, drawn at random within strata; split into dev (25 chatbot + 25 news)
  and test (50 chatbot + 50 news), stratified by chatbot model x wording and by news region.
- Exclusions at document level: the 50 texts of the CA1 validation sheet and the 60 articles whose chunks were read in
  notebook 07 section 4. At most one replicate per prompt and model; no document is used twice.
- Near-duplicates (amendment 1): at most one article per cluster in dataset/analysis/near_duplicate_clusters.csv, and no two
  of the 150 excerpts may share more than 50% of their wording (word 5-grams in common / 5-grams of the shorter excerpt).
- Excerpts use the CA1 logic of 08_validation_and_dataset_labels.ipynb, section 1. `head_words` and `topic_window` are copied
  below unchanged. Chatbot excerpt = first 300 words of the answer; news excerpt = the 250 to 300 word window chosen by the
  AI-word and regulation-word rule.
- The dictionary is never run: framescore is not imported and no frame-score file is read.

Writes:
  data/final_sheet_dev_blank.csv       blind sheet: label_id, text, human_frame (row 0 = instructions)   git-ignored
  data/final_sheet_test_blank.csv      blind sheet, same layout                                          git-ignored
  data/final_sheet_key.csv             label_id -> split, source, model or region, source document       git-ignored
  dataset/final/excerpt_manifest.csv   the key without text, plus the SHA-256 of each excerpt text       committed
  dataset/final/excerpt_strata.csv     availability, quota and draw per stratum (no text)                committed
  dataset/final/excerpt_pool_removed.csv  documents removed from the pool by the near-duplicate rules    committed
Existing files are never overwritten (labels may already be in the sheets): a rerun redraws in memory and compares
the result with the saved manifest.
"""
import bisect
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CFG = json.load(open("config.json"))
DATA, FINAL, CA1_OUT = Path("data"), Path("dataset/final"), Path(CFG["analysis_dir"])
SEED = 42
MAX_SHARE = 0.5                                          # amendment 1: no two excerpts share more than 50% of their wording
CA1_KEY = DATA / "validation_sheet_key.csv"              # the 50 CA1 validation texts (25 chatbot, 25 news)
CA1_SHEET = DATA / "validation_sheet_blank.csv"          # their excerpts (used only for an overlap report)
REVIEW = DATA / "lexicon_review_lowhit_sample.csv"       # the 60 news articles read in notebook 07 section 4
CLUSTERS = CA1_OUT / "near_duplicate_clusters.csv"       # CA1 corpus audit
SHEET = {"dev": DATA / "final_sheet_dev_blank.csv", "test": DATA / "final_sheet_test_blank.csv"}
KEY, MANIFEST = DATA / "final_sheet_key.csv", FINAL / "excerpt_manifest.csv"
STRATA, REMOVED = FINAL / "excerpt_strata.csv", FINAL / "excerpt_pool_removed.csv"
FIRST_ID = 1001                                          # CA1 sheet ids are 1-50; starting at 1001 keeps the two sets apart

# Guard: stop before reading or writing anything if a needed file is missing (publisher text is not in the repository).
_missing = [str(p) for p in (Path(CFG["news_corpus_csv"]), Path(CFG["answers_jsonl"]), CA1_KEY, CA1_SHEET, REVIEW) if not p.exists()]
if _missing:
    sys.exit("Stopped before changing anything: " + ", ".join(_missing) + " not found (see README, 'Getting the data').")

# ---- Quotas -------------------------------------------------------------------------------------------------------------
# 75 does not divide evenly. As in CA1 (13 Llama / 12 Qwen; 7 US / 6 UK / 6 EU / 6 Other), the extra item goes to the
# stratum listed first. Chatbots: 25 per wording; within each wording the extra item goes to Llama, Qwen, Llama in turn,
# so the totals are Llama 38 and Qwen 37. News: US, UK and EU 19, Other 18.
MODELS = ["llama3.1:8b", "qwen3.5:9b"]
WORDINGS = ["neutral", "leaning_for", "leaning_against"]          # order of dataset/prompts.csv
REGIONS = ["US", "UK", "EU", "Other"]                             # CA1 order
CHAT_QUOTA = {("llama3.1:8b", "neutral"): 13, ("qwen3.5:9b", "neutral"): 12,
              ("llama3.1:8b", "leaning_for"): 12, ("qwen3.5:9b", "leaning_for"): 13,
              ("llama3.1:8b", "leaning_against"): 13, ("qwen3.5:9b", "leaning_against"): 12}
NEWS_QUOTA = {"US": 19, "UK": 19, "EU": 19, "Other": 18}
# Dev (amendment 2): each chatbot model x wording cell gives a third of its excerpts to dev, rounded down; the one remaining
# dev place goes to the first cell listed (Llama, neutral), so dev keeps the CA1 split of 13 Llama and 12 Qwen.
# News dev uses the CA1 split of 25. Test gets the rest.
CHAT_DEV = {("llama3.1:8b", "neutral"): 5, ("qwen3.5:9b", "neutral"): 4,
            ("llama3.1:8b", "leaning_for"): 4, ("qwen3.5:9b", "leaning_for"): 4,
            ("llama3.1:8b", "leaning_against"): 4, ("qwen3.5:9b", "leaning_against"): 4}
NEWS_DEV = {"US": 7, "UK": 6, "EU": 6, "Other": 6}                # test: 12, 13, 13, 12
assert sum(CHAT_QUOTA.values()) == 75 and sum(NEWS_QUOTA.values()) == 75
assert all(sum(q for (m, w), q in CHAT_QUOTA.items() if w == x) == 25 for x in WORDINGS)
assert CHAT_DEV == {c: q // 3 + (c == next(iter(CHAT_QUOTA))) for c, q in CHAT_QUOTA.items()}
assert sum(CHAT_DEV.values()) == 25 and sum(NEWS_DEV.values()) == 25
assert [sum(n for (m, w), n in CHAT_DEV.items() if m == x) for x in MODELS] == [13, 12]

# ---- Copied unchanged from 08_validation_and_dataset_labels.ipynb, section 1 ---------------------------------------------
# the corpus on-topic rule (the same two regexes as in notebooks 04, 05 and the corpus builder): at least 2 AI words and 2 regulation words
AI_WORDS  = re.compile(r"\b(AI|artificial intelligence|chatbots?|ChatGPT|large language models?|LLMs?|OpenAI|Gemini)\b")
REG_WORDS = re.compile(r"\b(regulat\w*|legislat\w*|laws?|AI Act|bills?|rules?|oversight|ban|governance|policy|lawmakers?)\b", re.I)


def head_words(text, n=300):
    for k, m in enumerate(re.finditer(r"\S+", text)):
        if k == n - 1:
            return text[:m.end()]
    return text


def topic_window(text, L):
    """The window of L words (the whole text if it is shorter) with the most AI-word + regulation-word matches among the windows that
    pass the on-topic rule (at least 2 of each inside the window); ties go to the earliest window. If no window passes, the window with
    the most matches is returned and flagged. No frame hit or lexicon term is used."""
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]; n = len(spans); L = min(L, n); starts = [a for a, _ in spans]
    def cum(rx):
        c = np.zeros(n + 1)
        for m in rx.finditer(text): c[bisect.bisect_right(starts, m.start())] += 1
        return np.cumsum(c)
    ca, cr = cum(AI_WORDS), cum(REG_WORDS)
    s = np.arange(0, n - L + 1); ai, rg = ca[s + L] - ca[s], cr[s + L] - cr[s]
    ok = (ai >= 2) & (rg >= 2); score = np.where(ok, ai + rg, -1) if ok.any() else ai + rg
    j = int(score.argmax())
    return {"start_word": j, "words": L, "ai_words": int(ai[j]), "reg_words": int(rg[j]), "passes_rule": bool(ok[j]), "text": text[spans[j][0]: spans[j + L - 1][1]]}
# ---- end of the copy ------------------------------------------------------------------------------------------------------


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def grams(text, n=5):
    w = re.findall(r"\w+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def share(a, b):
    """Wording share of two texts (sets of word 5-grams): 5-grams in common / 5-grams of the shorter text."""
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def pairs_over(texts, limit):
    """All pairs of {doc: text} whose wording share is above `limit`, highest first, as (share, doc_a, doc_b)."""
    g = {d: grams(t) for d, t in texts.items()}
    out = [(share(g[a], g[b]), a, b) for a, b in itertools.combinations(sorted(g), 2)]
    return sorted([p for p in out if p[0] > limit], reverse=True), max(out)


def mask(df, cols, key):
    key = key if isinstance(key, tuple) else (key,)
    return np.logical_and.reduce([df[c] == v for c, v in zip(cols, key)])


# ---- Load and exclude -----------------------------------------------------------------------------------------------------
ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans = ans[ans["chatbot"].isin(MODELS)].reset_index(drop=True)
ans["doc"] = ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"]     # the CA1 key's `ref` format
news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
ca1 = pd.read_csv(CA1_KEY, keep_default_na=False)
review = pd.read_csv(REVIEW, keep_default_na=False)
EXCL_CHAT = set(ca1.loc[ca1["source"] == "chatbot", "ref"])
EXCL_NEWS = set(ca1.loc[ca1["source"] == "news", "ref"]) | set(review["doc_id"])
assert len(EXCL_CHAT) == 25 and EXCL_CHAT <= set(ans["doc"]), "CA1 chatbot refs do not match the answers file"
assert review["doc_id"].nunique() == 60 and EXCL_NEWS <= set(news["doc_id"]), "excluded news ids do not match the corpus"
clusters = pd.read_csv(CLUSTERS)
CLUSTER_OF = {d.strip(): int(c) for c, docs in zip(clusters["cluster"], clusters["docs"]) for d in docs.split(",")}
assert set(CLUSTER_OF) <= set(news["doc_id"]) and len(CLUSTER_OF) == clusters["size"].sum()

el_a = ans[~ans["doc"].isin(EXCL_CHAT)]
el_n = news[~news["doc_id"].isin(EXCL_NEWS)].assign(cluster=lambda d: d["doc_id"].map(CLUSTER_OF))
eligible_counts = {("chatbot", m, w): int(mask(el_a, ["chatbot", "wording"], (m, w)).sum()) for m, w in CHAT_QUOTA}
eligible_counts.update({("news", r, ""): int((el_n["region"] == r).sum()) for r in NEWS_QUOTA})

# Amendment 1, rule 1: at most one article per near-duplicate cluster. In each cluster one eligible article is kept at random.
in_cluster = el_n[el_n["cluster"].notna()]
kept = in_cluster.sample(frac=1, random_state=SEED).drop_duplicates("cluster").set_index("cluster")["doc_id"]
removed = [{"doc_id": r["doc_id"], "source": "news", "model_or_region": r["region"], "wording": "", "rule": "same near-duplicate cluster",
            "cluster": int(r["cluster"]), "other_doc": kept[r["cluster"]], "wording_share": ""}
           for _, r in in_cluster[~in_cluster["doc_id"].isin(kept)].sort_values("doc_id").iterrows()]
el_n = el_n[~el_n["doc_id"].isin([r["doc_id"] for r in removed])]


# ---- Draw (repeated if amendment 1, rule 2 removes a document) ------------------------------------------------------------
def availability(el_a, el_n):
    one_rep = el_a.sample(frac=1, random_state=SEED).drop_duplicates(["prompt_id", "chatbot"])   # one replicate per prompt and model
    av = {("chatbot", m, w): int(mask(one_rep, ["chatbot", "wording"], (m, w)).sum()) for m, w in CHAT_QUOTA}
    av.update({("news", r, ""): int((el_n["region"] == r).sum()) for r in NEWS_QUOTA})
    return one_rep, av


def split(df, cols, dev_sizes):
    """Stratified split: within each stratum a seeded shuffle, the first n_dev go to dev, the rest to test."""
    parts = []
    for k, n_dev in dev_sizes.items():
        g = df[mask(df, cols, k)].sample(frac=1, random_state=SEED)
        parts.append(g.assign(split=["dev"] * n_dev + ["test"] * (len(g) - n_dev)))
    return pd.concat(parts)


def draw(one_rep, el_n):
    pick_a = pd.concat([one_rep[mask(one_rep, ["chatbot", "wording"], c)].sample(q, random_state=SEED) for c, q in CHAT_QUOTA.items()])
    pick_n = pd.concat([el_n[el_n["region"] == r].sample(q, random_state=SEED) for r, q in NEWS_QUOTA.items()])
    pick_n["target_words"] = np.random.default_rng(SEED).integers(250, 301, size=len(pick_n))   # as in CA1: one per article, in draw order
    pick_a, pick_n = split(pick_a, ["chatbot", "wording"], CHAT_DEV), split(pick_n, ["region"], NEWS_DEV)
    rows = [{"split": r["split"], "source": "chatbot", "model_or_region": r["chatbot"], "wording": r["wording"],
             "source_doc_id": r["doc"], "text": head_words(r["answer"])} for _, r in pick_a.iterrows()]
    for _, r in pick_n.iterrows():
        w = topic_window(r["text"], int(r["target_words"]))
        rows.append({"split": r["split"], "source": "news", "model_or_region": r["region"], "wording": "", "source_doc_id": r["doc_id"],
                     "text": w["text"], "article_words": len(r["text"].split()), "target_words": int(r["target_words"]),
                     **{k: w[k] for k in ("start_word", "words", "ai_words", "reg_words", "passes_rule")}})
    return pd.DataFrame(rows), pick_a


rounds = 0
while True:
    rounds += 1
    one_rep, avail = availability(el_a, el_n)
    short = {k: (avail[k], q) for k, q in [(("chatbot", m, w), q) for (m, w), q in CHAT_QUOTA.items()]
             + [(("news", r, ""), q) for r, q in NEWS_QUOTA.items()] if avail[k] < q}
    if short:
        sys.exit("Stopped before writing anything: these strata cannot supply their quota (available, quota): " + str(short)
                 + "\nThe quotas were not changed. Decide how to change them before rerunning.")
    ex, pick_a = draw(one_rep, el_n)
    over, _ = pairs_over(dict(zip(ex["source_doc_id"], ex["text"])), MAX_SHARE)
    if not over:
        break
    s, a, b = over[0]                       # amendment 1, rule 2: the document with the higher id leaves the pool; draw again
    drop, other = max(a, b), min(a, b)
    if drop in set(el_n["doc_id"]):
        r = el_n.loc[el_n["doc_id"] == drop].iloc[0]; info = ("news", r["region"], "")
        el_n = el_n[el_n["doc_id"] != drop]
    else:
        r = el_a.loc[el_a["doc"] == drop].iloc[0]; info = ("chatbot", r["chatbot"], r["wording"])
        el_a = el_a[el_a["doc"] != drop]
    removed.append({"doc_id": drop, "source": info[0], "model_or_region": info[1], "wording": info[2],
                    "rule": "excerpt wording share above 50%", "cluster": "", "other_doc": other, "wording_share": round(s, 3)})

# ---- Ids, sheets, key, manifest, strata -----------------------------------------------------------------------------------
ex = ex.sample(frac=1, random_state=SEED).reset_index(drop=True)        # as in CA1: shuffle, then number, so an id says
ex.insert(0, "label_id", range(FIRST_ID, FIRST_ID + len(ex)))           # nothing about source or split
ex["sha256"] = ex["text"].map(sha256)

FRAMES = list(json.load(open(CFG["lexicon_json"]))["frames"])   # frame names only, in lexicon order; the dictionary is not built
INSTR = ("INSTRUCTIONS (row 0, ignore when scoring): read each text and put in human_frame the ONE frame it emphasises most: "
         + ", ".join(FRAMES) + ", or none. If two frames seem equal, choose the one that appears first in the text. "
         "Judge emphasis, not keywords. Do not discuss labels with the other labellers. "
         "Definitions and the rule for none: dataset/final/codebook_v2.md")


def blank_sheet(part):
    s = ex.loc[ex["split"] == part, ["label_id", "text"]].sort_values("label_id").assign(human_frame="")
    return pd.concat([pd.DataFrame([{"label_id": 0, "text": INSTR, "human_frame": ""}]), s], ignore_index=True)


key = ex.drop(columns=["text", "sha256"]).sort_values("label_id").reset_index(drop=True)
key = key[["label_id", "split", "source", "model_or_region", "wording", "source_doc_id",
           "article_words", "target_words", "start_word", "words", "ai_words", "reg_words", "passes_rule"]]
manifest = ex[["label_id", "source", "model_or_region", "split", "source_doc_id", "sha256"]].sort_values("label_id").reset_index(drop=True)
removed_df = pd.DataFrame(removed, columns=["doc_id", "source", "model_or_region", "wording", "rule", "cluster", "other_doc", "wording_share"])
strata = pd.DataFrame([{"source": s, "model_or_region": m, "wording": w,
                        "documents": int(mask(ans, ["chatbot", "wording"], (m, w)).sum()) if s == "chatbot" else int((news["region"] == m).sum()),
                        "eligible_after_exclusions": eligible_counts[(s, m, w)],
                        "removed_near_duplicates": int(mask(removed_df, ["source", "model_or_region", "wording"], (s, m, w)).sum()),
                        "available": avail[(s, m, w)], "quota": q}
                       for (s, m, w), q in [(("chatbot", m, w), q) for (m, w), q in CHAT_QUOTA.items()]
                       + [(("news", r, ""), q) for r, q in NEWS_QUOTA.items()]])
drawn = ex.groupby(["source", "model_or_region", "wording", "split"]).size().unstack("split", fill_value=0).reset_index()
strata = strata.merge(drawn, on=["source", "model_or_region", "wording"], how="left")
strata["drawn"] = strata["dev"] + strata["test"]

# ---- Write (never overwrite) ----------------------------------------------------------------------------------------------
outputs = [SHEET["dev"], SHEET["test"], KEY, MANIFEST, STRATA, REMOVED]
if any(p.exists() for p in outputs):
    same = MANIFEST.exists() and pd.read_csv(MANIFEST, keep_default_na=False).astype(str).equals(manifest.astype(str))
    print("Existing files kept (never overwritten):", ", ".join(str(p) for p in outputs if p.exists()))
    print("A fresh draw gives the same manifest:", same)
else:
    FINAL.mkdir(parents=True, exist_ok=True)
    opts = dict(index=False, encoding="utf-8", lineterminator="\n")
    for part, path in SHEET.items():
        blank_sheet(part).to_csv(path, **opts)
    key.to_csv(KEY, **opts)
    manifest.to_csv(MANIFEST, **opts)
    strata.to_csv(STRATA, **opts)
    removed_df.to_csv(REMOVED, **opts)
    print("Written:", ", ".join(str(p) for p in outputs))

# ---- Report and checks (on the files as saved) ----------------------------------------------------------------------------
print(f"\nDocuments removed from the candidate pool by the near-duplicate rules ({len(removed_df)}; draw rounds: {rounds}):")
print(removed_df.to_string(index=False) if len(removed_df) else "  none")
print("\nStrata (chatbot 'available' = prompts with an eligible answer, since at most one replicate per prompt and model may be drawn):")
print(pd.read_csv(STRATA, keep_default_na=False).to_string(index=False))

sheets = {part: pd.read_csv(path, keep_default_na=False) for part, path in SHEET.items()}
saved = pd.read_csv(MANIFEST, keep_default_na=False)
saved_key = pd.read_csv(KEY, keep_default_na=False)
ids = {part: set(s.loc[s["label_id"] != 0, "label_id"]) for part, s in sheets.items()}
by_id = saved.set_index("label_id")
texts = {int(i): t for s in sheets.values() for i, t in zip(s["label_id"], s["text"]) if i != 0}
doc_of = dict(zip(saved["label_id"], saved["source_doc_id"]))
split_of = dict(zip(saved["source_doc_id"], saved["split"]))
over, top = pairs_over({doc_of[i]: t for i, t in texts.items()}, MAX_SHARE)
ck = saved_key[saved_key["source"] == "chatbot"]
drawn_clusters = [CLUSTER_OF[d] for d in saved["source_doc_id"] if d in CLUSTER_OF]
count = lambda d, cols: d.groupby(["split", *cols]).size().to_dict()
checks = {
    "150 excerpts: 75 chatbot, 75 news": len(saved) == 150 and (saved["source"].value_counts() == 75).all(),
    "dev = 25 chatbot + 25 news, test = 50 + 50":
        saved.groupby(["split", "source"]).size().to_dict() == {("dev", "chatbot"): 25, ("dev", "news"): 25, ("test", "chatbot"): 50, ("test", "news"): 50},
    "split per model x wording: dev 5/4/4/4/4/4, test the rest of each cell": count(ck, ["model_or_region", "wording"])
        == {**{("dev", *c): n for c, n in CHAT_DEV.items()}, **{("test", *c): CHAT_QUOTA[c] - n for c, n in CHAT_DEV.items()}},
    "split per model: dev 13/12, test 25/25": count(ck, ["model_or_region"]) == {("dev", MODELS[0]): 13, ("dev", MODELS[1]): 12, ("test", MODELS[0]): 25, ("test", MODELS[1]): 25},
    "split per region: dev 7/6/6/6, test 12/13/13/12": count(saved[saved["source"] == "news"], ["model_or_region"])
        == {**{("dev", r): n for r, n in NEWS_DEV.items()}, **{("test", r): NEWS_QUOTA[r] - NEWS_DEV[r] for r in REGIONS}},
    "chatbot quota met in every model x wording cell": ck.groupby(["model_or_region", "wording"]).size().to_dict() == CHAT_QUOTA,
    "label_ids unique; no id in both dev and test": saved["label_id"].is_unique and not (ids["dev"] & ids["test"]),
    "sheet ids match the manifest, split by split": all(ids[p] == set(saved.loc[saved["split"] == p, "label_id"]) for p in SHEET),
    "no CA1 validation answer drawn": not (set(saved["source_doc_id"]) & EXCL_CHAT),
    "no CA1 validation article or v1.2 review article drawn": not (set(saved["source_doc_id"]) & EXCL_NEWS),
    "no document drawn twice": saved["source_doc_id"].is_unique,
    "at most one replicate per prompt and model": pick_a.groupby(["prompt_id", "chatbot"]).size().max() == 1,
    "at most one article per near-duplicate cluster": len(drawn_clusters) == len(set(drawn_clusters)),
    "no two of the 150 excerpts share more than 50% of their wording (dev and test together)": not over,
    "sheets hold only label_id, text, human_frame; human_frame empty":
        all(list(s.columns) == ["label_id", "text", "human_frame"] and (s["human_frame"] == "").all() for s in sheets.values()),
    "SHA-256 of every text read back from the sheets equals the manifest":
        len(texts) == 150 and all(by_id.loc[i, "sha256"] == sha256(t) for i, t in texts.items()),
    "dictionary never loaded (framescore not imported)": "framescore" not in sys.modules,
}
print("\nChecks:")
for name, ok in checks.items():
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")

print("\nWording per split (chatbot):")
print(ck.groupby(["split", "wording"]).size().unstack("wording")[WORDINGS].to_string())
s, a, b = top
print(f"\nHighest wording share between any two of the 150 excerpts: {s:.3f} ({a} in {split_of[a]}, {b} in {split_of[b]})")
nk = saved_key[saved_key["source"] == "news"].copy()
for c in ("article_words", "target_words", "words"):
    nk[c] = pd.to_numeric(nk[c])
lens = pd.Series([len(t.split()) for i, t in texts.items() if by_id.loc[i, "source"] == "chatbot"])
print("Chatbot excerpt length in words: max", int(lens.max()), "| answers shorter than 300 words:", int((lens < 300).sum()))
print("News windows: length", int(nk["words"].min()), "to", int(nk["words"].max()), "words;",
      int((nk["passes_rule"].astype(str) == "True").sum()), "of", len(nk), "pass the on-topic rule;",
      int((nk["article_words"] < nk["target_words"]).sum()), "articles shorter than their target (whole article used)")

# Reported only (the pre-registered exclusions are not extended here): overlap with texts already read in CA1.
ca1_texts = pd.read_csv(CA1_SHEET, keep_default_na=False).query("label_id != 0")["text"].map(grams)
rev_texts = review["text"].map(grams)
new_g = {i: grams(t) for i, t in texts.items()}
best = lambda pool: max((share(g, p), doc_of[i]) for i, g in new_g.items() for p in pool)
print("Highest wording share between a new excerpt and a CA1 validation excerpt: %.3f (%s)" % best(ca1_texts))
print("Highest wording share between a new excerpt and an article read in the v1.2 review: %.3f (%s)" % best(rev_texts))
excl_cl = {CLUSTER_OF[d] for d in EXCL_NEWS if d in CLUSTER_OF}
print("Drawn articles in the same near-duplicate cluster as an excluded article:",
      sorted(d for d in saved["source_doc_id"] if CLUSTER_OF.get(d) in excl_cl) or "none")
if not all(checks.values()):
    sys.exit("\nAt least one check failed.")
