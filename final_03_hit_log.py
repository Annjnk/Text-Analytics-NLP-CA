"""Final project: log every lexicon v1.2 hit in the documents the dictionary work may use, and summarise hits per term.

Run from the repository root:   python final_03_hit_log.py

Which documents (amendment 3 in dataset/analysis/DECISIONS.md, plus one stricter choice):
- the 100 test documents (source_doc_id of the test rows in dataset/final/excerpt_manifest.csv) are left out entirely;
- also left out: every document in no excerpt that is a near-copy of a test document, i.e. in the same cluster of
  dataset/analysis/near_duplicate_clusters.csv as a test document or paired with one in near_duplicates_remaining.csv;
- logged: the 50 dev documents and every other document in no excerpt.
The left-out documents are dropped before scoring, so the dictionary is never run on them here.

Writes:
  data/hit_log_v1_2.csv                  one row per hit (git-ignored: the surface column is publisher text)
  dataset/final/hit_summary_v1_2.csv     hits and documents per term and frame, no text (committed)
"""
import json
import sys
from pathlib import Path

import pandas as pd

from framescore import Lexicon, find_hits_logged

CFG = json.load(open("config.json"))
CA1 = Path(CFG["analysis_dir"])
MANIFEST, LOG_FILE, SUMMARY_FILE = Path("dataset/final/excerpt_manifest.csv"), Path("data/hit_log_v1_2.csv"), Path("dataset/final/hit_summary_v1_2.csv")
_missing = [str(p) for p in (Path(CFG["news_corpus_csv"]), MANIFEST) if not p.exists()]
if _missing:
    sys.exit("Stopped before changing anything: " + ", ".join(_missing) + " not found.")

LEX = Lexicon(CFG["lexicon_json"])
assert LEX.version == "1.2"

# ---- Documents --------------------------------------------------------------------------------------------------------
ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans = ans[ans["chatbot"].isin(["llama3.1:8b", "qwen3.5:9b"])].reset_index(drop=True)
news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
docs = pd.concat([
    pd.DataFrame({"doc_id": ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"],   # excerpt_manifest format
                  "ca1_text_id": ans["prompt_id"] + "|" + ans["chatbot"] + "|" + ans["replicate"].astype(str),  # term_hits_full format
                  "source": "chatbot", "text": ans["answer"]}),
    pd.DataFrame({"doc_id": news["doc_id"], "ca1_text_id": news["doc_id"], "source": "news", "text": news["text"]})], ignore_index=True)
assert len(docs) == 636 and docs["doc_id"].is_unique

manifest = pd.read_csv(MANIFEST)
split_of = dict(zip(manifest["source_doc_id"], manifest["split"]))
test = {d for d, s in split_of.items() if s == "test"}
assert len(test) == 100 and test <= set(docs["doc_id"])

clusters = pd.read_csv(CA1 / "near_duplicate_clusters.csv")
cluster_of = {d.strip(): c for c, ds in zip(clusters["cluster"], clusters["docs"]) for d in ds.split(",")}
test_clusters = {cluster_of[d] for d in test if d in cluster_of}
pairs = pd.read_csv(CA1 / "near_duplicates_remaining.csv")
paired = set(pairs.loc[pairs["doc_a"].isin(test), "doc_b"]) | set(pairs.loc[pairs["doc_b"].isin(test), "doc_a"])
near_copies = {d for d in docs["doc_id"] if d not in split_of and (cluster_of.get(d) in test_clusters or d in paired)}

docs["split"] = docs["doc_id"].map(split_of).fillna("none")            # dev, test, or none (in no excerpt)
keep = docs[(docs["split"] != "test") & ~docs["doc_id"].isin(near_copies)].reset_index(drop=True)
print(f"documents: {len(docs)} | left out: {len(test)} test + {len(near_copies)} near-copies of test documents ({', '.join(sorted(near_copies))})")
print("logged:", keep.groupby(["source", "split"]).size().to_dict(), "| total", len(keep))

# ---- Log ----------------------------------------------------------------------------------------------------------------
hits, log = find_hits_logged(keep["text"], LEX.matcher, LEX.owner, keep["doc_id"], LEX.ambiguous)
log = pd.DataFrame(log, columns=["doc_id", "frame", "term", "surface", "token_start", "token_end", "ambiguous"])
log = log.merge(keep[["doc_id", "source", "split"]], on="doc_id", how="left")
log = log[["doc_id", "source", "split", "frame", "term", "surface", "token_start", "token_end", "ambiguous"]]

# checks: nothing left out was logged, and the log agrees with CA1's committed per-document term counts
assert not (set(log["doc_id"]) & (test | near_copies)), "a left-out document was logged"
assert len(log) == sum(len(h) for h in hits)
ca1_terms = pd.read_csv(CA1 / "term_hits_full.csv")
ca1_terms = ca1_terms[ca1_terms["text_id"].isin(keep["ca1_text_id"])]
to_ca1 = dict(zip(keep["doc_id"], keep["ca1_text_id"]))
mine = log.assign(text_id=log["doc_id"].map(to_ca1)).groupby(["text_id", "term", "frame"]).size().rename("n").reset_index()
both = mine.merge(ca1_terms[["text_id", "term", "frame", "n"]], on=["text_id", "term", "frame"], how="outer", suffixes=("", "_ca1"))
assert both["n"].notna().all() and both["n_ca1"].notna().all() and (both["n"] == both["n_ca1"]).all(), "log differs from term_hits_full.csv"
print(f"hits logged: {len(log)}; per document and term they equal CA1's term_hits_full.csv ({len(both)} document-term pairs)")

# ---- Summary: every lexicon term, including terms with no hit --------------------------------------------------------------
terms = pd.DataFrame(sorted(LEX.owner.items(), key=lambda x: (LEX.frames.index(x[1]), x[0])), columns=["term", "frame"])
terms["ambiguous"] = terms["term"].isin(LEX.ambiguous)
g = log.groupby(["term", "source"])
summary = terms.merge(g.size().unstack(fill_value=0).add_prefix("hits_").reset_index(), on="term", how="left") \
               .merge(g["doc_id"].nunique().unstack(fill_value=0).add_prefix("docs_").reset_index(), on="term", how="left")
for c in ["hits_chatbot", "hits_news", "docs_chatbot", "docs_news"]:
    if c not in summary:
        summary[c] = 0
    summary[c] = summary[c].fillna(0).astype(int)
summary["hits_total"] = summary["hits_chatbot"] + summary["hits_news"]
summary = summary[["frame", "term", "ambiguous", "hits_chatbot", "hits_news", "hits_total", "docs_chatbot", "docs_news"]]
assert summary["hits_total"].sum() == len(log)

LOG_FILE.parent.mkdir(exist_ok=True); SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
log.to_csv(LOG_FILE, index=False, encoding="utf-8", lineterminator="\n")
summary.to_csv(SUMMARY_FILE, index=False, encoding="utf-8", lineterminator="\n")
n_docs = keep.groupby("source").size()
print(f"written: {LOG_FILE} ({len(log)} rows) and {SUMMARY_FILE} ({len(summary)} terms; {int((summary['hits_total'] == 0).sum())} with no hit)")
print(f"summary covers {n_docs.get('chatbot', 0)} answers and {n_docs.get('news', 0)} articles (no test document, no near-copy of one)")
print(summary.groupby("frame")[["hits_chatbot", "hits_news", "hits_total"]].sum().loc[LEX.frames].to_string())
