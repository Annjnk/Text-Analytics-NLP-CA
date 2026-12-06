"""Final project: keyword-in-context table for the regulation_governance terms and the 28 ambiguous terms of lexicon v1.2.

Run from the repository root:   python final_06_kwic.py

Settings are fixed in the "Keyword-in-context table" entry of dataset/analysis/DECISIONS.md:
- Source: every corpus document in data/hit_log_v1_2.csv except the 100 test documents, the 7 near-copies named in amendment 3,
  and any document in a near-duplicate cluster with a test document.
- Window: 8 words either side of the hit, within the document; words are tokens of the dictionary's spaCy tokenisation with at
  least one letter or digit.
- Sampling: per term up to 20 hits at random (seed 42); up to 10 from chatbot and 10 from news documents, and if one source has
  fewer than 10 hits the other fills the remaining places.
The dictionary is not run: the hits come from the hit log. spaCy only re-tokenises the documents that have a sampled hit (none
is a test document), and every sampled hit is checked against its logged term.

Writes data/final_kwic_v1_2.csv (git-ignored: the context column is corpus text). Prints counts and ids only, never context.
"""
import json
import sys
from pathlib import Path

import pandas as pd

from framescore import Lexicon, nlp, norm

CFG = json.load(open("config.json"))
LOG_FILE, OUT = Path("data/hit_log_v1_2.csv"), Path("data/final_kwic_v1_2.csv")
MANIFEST, CLUSTERS = Path("dataset/final/excerpt_manifest.csv"), Path(CFG["analysis_dir"]) / "near_duplicate_clusters.csv"
SEVEN = {"news_0025", "news_0069", "news_0085", "news_0209", "news_0254", "news_0263", "news_0268"}   # amendment 3
WINDOW, PER_TERM, SEED = 8, 20, 42
SOURCES = ["chatbot", "news"]
_missing = [str(p) for p in (LOG_FILE, MANIFEST, CLUSTERS, Path(CFG["news_corpus_csv"])) if not p.exists()]
if _missing:
    sys.exit("Stopped before changing anything: " + ", ".join(_missing) + " not found.")

LEX = Lexicon(CFG["lexicon_json"])
assert LEX.version == "1.2" and len(LEX.ambiguous) == 28
gov = {t for t, f in LEX.owner.items() if f == "regulation_governance"}
TERMS = gov | set(LEX.ambiguous)

# ---- Documents and exclusions -----------------------------------------------------------------------------------------------
ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans = ans[ans["chatbot"].isin(["llama3.1:8b", "qwen3.5:9b"])]
news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
corpus = pd.concat([
    pd.DataFrame({"doc_id": ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"], "text": ans["answer"]}),
    pd.DataFrame({"doc_id": news["doc_id"], "text": news["text"]})], ignore_index=True)
assert len(corpus) == 636 and corpus["doc_id"].is_unique

man = pd.read_csv(MANIFEST)
test = set(man.loc[man["split"] == "test", "source_doc_id"])
cl = pd.read_csv(CLUSTERS)
cluster_of = {d.strip(): c for c, ds in zip(cl["cluster"], cl["docs"]) for d in ds.split(",")}
test_clusters = {cluster_of[d] for d in test if d in cluster_of}
assert len(test) == 100 and test <= set(corpus["doc_id"]) and SEVEN <= set(corpus["doc_id"])
RULES = {"test document": lambda d: d in test,
         "one of the 7 named near-copies": lambda d: d in SEVEN,
         "in a near-duplicate cluster with a test document": lambda d: d not in test and cluster_of.get(d) in test_clusters}
excluded = {d: [r for r, f in RULES.items() if f(d)] for d in corpus["doc_id"]}
excluded = {d: rs for d, rs in excluded.items() if rs}

print(f"corpus documents: {len(corpus)} | excluded by the three rules: {len(excluded)}")
for r in RULES:
    hit = [d for d, rs in excluded.items() if r in rs]
    only = [d for d in hit if len(excluded[d]) == 1]
    ids = "" if r == "test document" else ": " + ", ".join(sorted(hit))
    print(f"  {r}: {len(hit)} (removed by this rule alone: {len(only)}){ids}")
for d in sorted(d for d, rs in excluded.items() if len(rs) > 1):
    print(f"  {d}: {' + '.join(excluded[d])}")

log = pd.read_csv(LOG_FILE, keep_default_na=False)
log_docs = set(log["doc_id"])
in_log = sorted(log_docs & set(excluded))
print(f"hit-log documents: {len(log_docs)} | removed from the hit log by the rules: {len(in_log)}"
      + ("".join(f"\n  {d}: {' + '.join(excluded[d])}" for d in in_log)))
log = log[~log["doc_id"].isin(excluded)]
assert not set(log["doc_id"]) & (test | SEVEN)
print(f"source documents for the table: {log['doc_id'].nunique()} "
      f"({', '.join(f'{s} {n}' for s, n in log.groupby('source')['doc_id'].nunique().items())})")

# ---- Sampling -------------------------------------------------------------------------------------------------------------
log = log[log["term"].isin(TERMS)].sort_values(["term", "source", "doc_id", "token_start"]).reset_index(drop=True)
picked = []
for term, g in log.groupby("term"):
    pool = {s: g[g["source"] == s].sample(frac=1, random_state=SEED) for s in SOURCES}
    n = {s: min(len(pool[s]), PER_TERM // 2) for s in SOURCES}
    spare = PER_TERM - sum(n.values())
    for s in SOURCES:                                   # a source with fewer than 10 hits leaves its places to the other
        extra = min(spare, len(pool[s]) - n[s]); n[s] += extra; spare -= extra
    picked += [pool[s].head(n[s]) for s in SOURCES]
sample = pd.concat(picked, ignore_index=True)

# ---- Contexts -------------------------------------------------------------------------------------------------------------
text_of = dict(zip(corpus["doc_id"], corpus["text"]))
need = sorted(set(sample["doc_id"]))
assert not set(need) & set(excluded)
parsed = {}
for d, doc in zip(need, nlp.pipe([norm(text_of[d]) for d in need], batch_size=64)):
    assert len(doc.text) == len(text_of[d])          # norm keeps the length, so offsets point into the original text
    parsed[d] = doc


def context(doc, text, s, e):
    words = [t.i for t in doc if any(ch.isalnum() for ch in t.text)]
    left = [i for i in words if i < s][-WINDOW:]
    right = [i for i in words if i >= e][:WINDOW]
    end = lambda i: doc[i].idx + len(doc[i])
    a = doc[left[0]].idx if left else doc[s].idx
    b = end(right[-1]) if right else end(e - 1)
    return " ".join((text[a:doc[s].idx] + "[[" + text[doc[s].idx:end(e - 1)] + "]]" + text[end(e - 1):b]).split())


rows = []
for r in sample.itertuples():
    doc = parsed[r.doc_id]
    assert " ".join(t.lemma_.lower() for t in doc[r.token_start:r.token_end]) == r.term, (r.doc_id, r.term)
    rows.append({"term": r.term, "frame": LEX.owner[r.term], "ambiguous": r.term in LEX.ambiguous, "source_type": r.source,
                 "doc_id": r.doc_id, "context": context(doc, text_of[r.doc_id], r.token_start, r.token_end)})
kwic = pd.DataFrame(rows, columns=["term", "frame", "ambiguous", "source_type", "doc_id", "context"])
kwic["_f"] = kwic["frame"].map(LEX.frames.index)
kwic = kwic.sort_values(["_f", "term", "source_type", "doc_id"]).drop(columns="_f").reset_index(drop=True)

OUT.parent.mkdir(exist_ok=True)
kwic.to_csv(OUT, index=False, encoding="utf-8", lineterminator="\n")

# ---- Counts ---------------------------------------------------------------------------------------------------------------
counts = kwic.groupby(["term", "source_type"]).size().unstack(fill_value=0).reindex(columns=SOURCES, fill_value=0)
hits = log.groupby(["term", "source"]).size().unstack(fill_value=0).reindex(columns=SOURCES, fill_value=0)
table = pd.DataFrame({"frame": [LEX.owner[t] for t in sorted(TERMS)], "ambiguous": [t in LEX.ambiguous for t in sorted(TERMS)]},
                     index=sorted(TERMS))
table = table.join(hits.add_prefix("hits_")).join(counts.add_prefix("rows_")).fillna(0)
for c in table.columns[2:]:
    table[c] = table[c].astype(int)
table["rows"] = table["rows_chatbot"] + table["rows_news"]
table = table.assign(_f=table["frame"].map(LEX.frames.index)).sort_values(["_f"]).drop(columns="_f")
no_hit = table.index[table["rows"] == 0].tolist()
print(f"\nterms in scope: {len(TERMS)} ({len(gov)} regulation_governance, {len(set(LEX.ambiguous) - gov)} ambiguous in other frames)"
      f" | covered (at least one row): {len(TERMS) - len(no_hit)} | no hit in the source documents: {len(no_hit)}"
      + (f" ({', '.join(no_hit)})" if no_hit else ""))
print(f"rows: {len(kwic)} from {kwic['doc_id'].nunique()} documents | terms with 20 rows: {int((table['rows'] == PER_TERM).sum())}")
print(table.rename_axis("term").reset_index().to_string(index=False))
print(f"written: {OUT} (git-ignored)")
