"""Pick the 5 hard words and write the BERT labelling sheets (one line = one use of a hard word in context).

Run from the repository root, after v2.0 is built and before the test set is unlocked:
    python final_13_bert_contexts.py

What it does:
1. If dataset/final/bert_setup.json has no hard words yet, picks them with the rule written in that file and saves them.
2. For each hard word, draws `lines_per_word` uses from the hit log (dev documents and documents in no excerpt only;
   the test documents and their near-copies are not in the log, amendment 3). Seed 42.
3. Writes a sheet for C (all lines) and one for B (20% of the lines), with an empty `frame_sense` column to fill in:
   1 = the word is used in its frame's sense here, 0 = it is not.
Sheets are never overwritten, because labels may already be in them.

Writes:
    data/bert_lines_C.csv                 all lines, for C to label             git-ignored (corpus text)
    data/bert_lines_B.csv                 20% of the lines, for B to label      git-ignored (corpus text)
    dataset/final/bert_lines_manifest.csv line ids, words and documents, no text committed
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from framescore import Lexicon, lem, nlp, norm
from v21 import context_window

# ---- File paths ----
CFG = json.load(open("config.json"))
SETUP = Path("dataset/final/bert_setup.json")
V12_FILE = Path(CFG["lexicon_json"])
V20_FILE = Path("dataset/frames/frame_keywords_v2_0.json")
ERROR_WORDS = Path("dataset/final/dev_error_words.csv")
HIT_LOG = Path("data/hit_log_v1_2.csv")
SHEET_C = Path("data/bert_lines_C.csv")
SHEET_B = Path("data/bert_lines_B.csv")
MANIFEST_OUT = Path("dataset/final/bert_lines_manifest.csv")

# ---- Command-line options ----
parser = argparse.ArgumentParser()
parser.add_argument("--lexicon", type=Path, default=V20_FILE)  # another v2.0 file (for testing)
parser.add_argument("--out-dir", type=Path)                    # write everything somewhere else (for testing)
args = parser.parse_args()
if args.out_dir:
    args.out_dir.mkdir(parents=True, exist_ok=True)
    SETUP_OUT = args.out_dir / SETUP.name
    SHEET_C, SHEET_B, MANIFEST_OUT = [args.out_dir / p.name for p in (SHEET_C, SHEET_B, MANIFEST_OUT)]
else:
    SETUP_OUT = SETUP

# stop if a file is missing or a sheet already exists
for p in (SETUP, args.lexicon, ERROR_WORDS, HIT_LOG, Path(CFG["news_corpus_csv"]), Path(CFG["answers_jsonl"])):
    if not p.exists():
        sys.exit(f"Stopped: {p} not found. Nothing written.")
for p in (SHEET_C, SHEET_B):
    if p.exists():
        sys.exit(f"Stopped: {p} already exists and is never overwritten.")

setup = json.load(open(SETUP))
N_LINES = setup["lines"]["lines_per_word"]           # lines per hard word
PER_DOC = setup["lines"]["max_lines_per_document"]   # at most this many lines from one document
SHARE_B = setup["lines"]["second_labeller_share"]    # share of lines B also labels
SEED = setup["lines"]["seed"]
EACH_SIDE = setup["model"]["context_words_each_side"]

v12 = Lexicon(V12_FILE)
v20 = Lexicon(args.lexicon)
log = pd.read_csv(HIT_LOG, keep_default_na=False)


def draw_lines(word):
    # pick up to N_LINES uses of one word: at most PER_DOC per document, half chatbot and half news
    hits = log[log["term"] == word].sample(frac=1, random_state=SEED)  # shuffle with the seed
    hits = hits.groupby("doc_id").head(PER_DOC)                        # cap per document
    chat = hits[hits["source"] == "chatbot"]
    news = hits[hits["source"] == "news"]
    n_chat = min(len(chat), max(N_LINES // 2, N_LINES - len(news)))    # half each, the other side fills any gap
    n_news = min(len(news), N_LINES - n_chat)
    return pd.concat([chat.head(n_chat), news.head(n_news)])


# ==== 1. The hard words ====
if setup["hard_words"]:
    hard_words = setup["hard_words"]  # already fixed: only read
    print("hard words (already fixed):", hard_words)
else:
    v20_ambiguous = {lem(t) for t in v20.raw["ambiguous_terms"]}
    words = pd.read_csv(ERROR_WORDS)
    # rank by wrong labels pushed, then hits for the wrong frame, then alphabetically
    words = words.sort_values(["wrong_labels_pushed", "hits_for_wrong_frame", "term"], ascending=[False, False, True])
    hard_words = []
    for _, w in words.iterrows():
        t = w["term"]
        unchanged = v12.owner.get(t) is not None and v12.owner.get(t) == v20.owner.get(t)  # same frame in v1.2 and v2.0
        if w["wrong_labels_pushed"] > 0 and unchanged and t in v20_ambiguous and len(draw_lines(t)) >= N_LINES:
            hard_words.append(t)
        if len(hard_words) == 5:
            break
    if len(hard_words) < 5:
        sys.exit(f"Stopped: the rule finds only {len(hard_words)} hard words: {hard_words}. Nothing written.")
    setup["hard_words"] = hard_words
    SETUP_OUT.write_text(json.dumps(setup, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("hard words chosen by the rule and saved in", SETUP_OUT, ":", hard_words)

# ==== 2. Draw the lines ====
lines = pd.concat([draw_lines(w) for w in hard_words], ignore_index=True)

# the full text of every document we need
ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans["doc_id"] = ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"]
news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
text_of = {**dict(zip(ans["doc_id"], ans["answer"])), **dict(zip(news["doc_id"], news["text"]))}

# cut a window of EACH_SIDE words around each use, and mark the word with [[ ]]
needed = lines["doc_id"].unique().tolist()
parsed = dict(zip(needed, nlp.pipe([norm(text_of[d]) for d in needed], batch_size=32)))  # same tokens as the hit log
rows = []
for _, h in lines.iterrows():
    context, s, e = context_window(text_of[h["doc_id"]], parsed[h["doc_id"]], h["token_start"], h["token_end"], EACH_SIDE)
    rows.append({
        "term": h["term"], "frame": h["frame"], "source": h["source"], "doc_id": h["doc_id"],
        "target_start": s, "target_end": e,                                 # where the word is in the context
        "context": context[:s] + "[[" + context[s:e] + "]]" + context[e:],  # the word marked for the labeller
        "context_plain": context,
    })
out = pd.DataFrame(rows)
out.insert(0, "line_id", range(1, len(out) + 1))
out["frame_sense"] = ""  # to fill in: 1 or 0

# ==== 3. Write the sheets ====
b_ids = out.groupby("term").sample(frac=SHARE_B, random_state=SEED)["line_id"]  # 20% of each word's lines for B
sheet_cols = ["line_id", "term", "frame", "context", "frame_sense"]
out[sheet_cols].to_csv(SHEET_C, index=False, encoding="utf-8-sig")
out[out["line_id"].isin(b_ids)][sheet_cols].to_csv(SHEET_B, index=False, encoding="utf-8-sig")

# manifest without text: what the model needs to find each line again, plus a hash of the context
manifest = out[["line_id", "term", "frame", "source", "doc_id", "target_start", "target_end"]].copy()
manifest["in_B_sheet"] = manifest["line_id"].isin(b_ids)
manifest["sha256"] = [hashlib.sha256(c.encode("utf-8")).hexdigest() for c in out["context_plain"]]
manifest.to_csv(MANIFEST_OUT, index=False)

# ---- Print a short summary ----
print(out.groupby(["term", "source"]).size().unstack(fill_value=0).to_string())
print(f"lines: {len(out)} | for B: {len(b_ids)} | documents: {out['doc_id'].nunique()}")
print("written:", SHEET_C, SHEET_B, MANIFEST_OUT)
print("Fill frame_sense with 1 (frame sense) or 0 (not) in both sheets, then run final_14_bert_v2_1.py.")
