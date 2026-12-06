"""Final project: check that no CA1 validation document is a test document or a near-copy of one (amendment 4, fix type d).

Run from the repository root:   python final_05_check_val_vs_test.py

Prints ids and numbers only, never excerpt or article text. The dictionary is not run on anything.
1. CA1 validation documents (data/validation_sheet_key.csv) that are the source document of any new excerpt
   (dataset/final/excerpt_manifest.csv, dev or test).
2. Validation documents in the same near-duplicate cluster as a test document (dataset/analysis/near_duplicate_clusters.csv)
   or paired with one (dataset/analysis/near_duplicates_remaining.csv).
3. Validation documents among the 7 near-copies named in amendment 3.
4. Highest wording share between a CA1 validation excerpt and a test excerpt: word 5-grams in common / 5-grams of the shorter
   excerpt (the measure of amendment 1).
5. Highest share of a test excerpt's word 5-grams found in a whole CA1 validation document (the measure of amendment 3).
6. CA1 validation answers that are another replicate of the same prompt and model as a test answer.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

CFG = json.load(open("config.json"))
KEY, VAL_SHEET = Path("data/validation_sheet_key.csv"), Path("data/validation_sheet_blank.csv")
MANIFEST, TEST_SHEET = Path("dataset/final/excerpt_manifest.csv"), Path("data/final_sheet_test_blank.csv")
CLUSTERS, PAIRS = Path(CFG["analysis_dir"]) / "near_duplicate_clusters.csv", Path(CFG["analysis_dir"]) / "near_duplicates_remaining.csv"
SEVEN = {"news_0025", "news_0069", "news_0085", "news_0209", "news_0254", "news_0263", "news_0268"}   # amendment 3
_missing = [str(p) for p in (KEY, VAL_SHEET, MANIFEST, TEST_SHEET, CLUSTERS, PAIRS, Path(CFG["news_corpus_csv"])) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")


def grams(text, n=5):                                   # as in final_01_draw_excerpts.py
    w = re.findall(r"\w+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


key = pd.read_csv(KEY, keep_default_na=False)
val_ids = set(key["ref"])
man = pd.read_csv(MANIFEST)
test = set(man.loc[man["split"] == "test", "source_doc_id"])
assert len(val_ids) == 50 and len(test) == 100
print("1. CA1 validation docs:", len(val_ids), "| also a source document of any new excerpt:", sorted(val_ids & set(man["source_doc_id"])) or "none")

cl = pd.read_csv(CLUSTERS)
cluster_of = {d.strip(): c for c, ds in zip(cl["cluster"], cl["docs"]) for d in ds.split(",")}
test_cl = {cluster_of[d] for d in test if d in cluster_of}
pairs = pd.read_csv(PAIRS)
paired = set(pairs.loc[pairs["doc_a"].isin(test), "doc_b"]) | set(pairs.loc[pairs["doc_b"].isin(test), "doc_a"])
print("2. validation docs in a near-duplicate cluster at all:", sorted(d for d in val_ids if d in cluster_of) or "none")
print("   in the same cluster as a test doc:", sorted(d for d in val_ids if cluster_of.get(d) in test_cl) or "none",
      "| paired with a test doc:", sorted(val_ids & paired) or "none")
print("3. among the 7 named near-copies:", sorted(val_ids & SEVEN) or "none")

# wording overlap: numbers and ids only
sheet = pd.read_csv(VAL_SHEET, keep_default_na=False).query("label_id != 0")[["label_id", "text"]].merge(key[["label_id", "ref"]])
tsheet = pd.read_csv(TEST_SHEET, keep_default_na=False).query("label_id != 0")[["label_id", "text"]].merge(man[["label_id", "source_doc_id"]])
assert len(sheet) == 50 and len(tsheet) == 100
vg = {r: grams(t) for r, t in zip(sheet["ref"], sheet["text"])}
tg = {d: grams(t) for d, t in zip(tsheet["source_doc_id"], tsheet["text"])}
best = max((len(a & b) / min(len(a), len(b)), v, t) for v, a in vg.items() for t, b in tg.items())
print("4. highest wording share, CA1 validation excerpt vs test excerpt (amendment 1 measure): %.3f (%s vs %s)" % best)

ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans["doc_id"] = ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"]
news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
full = dict(zip(ans["doc_id"], ans["answer"])) | dict(zip(news["doc_id"], news["text"]))
fg = {v: grams(full[v]) for v in val_ids}
best = max((len(a & b) / len(b), v, t) for v, a in fg.items() for t, b in tg.items())
print("5. highest share of a test excerpt's 5-grams found in a whole CA1 validation document (amendment 3 measure): %.3f (%s vs %s)" % best)
same_cell = sorted(v for v in val_ids if "|" in v and any(t.split("|")[0] == v.split("|")[0] and t.split("|")[2] == v.split("|")[2] for t in test))
print("6. CA1 validation answers with another replicate of the same prompt and model in test:", len(same_cell), "of", sum("|" in v for v in val_ids))
