"""Train the BERT check for the 5 hard words (v2.1) and report how well it works, before the test set is unlocked.

Run from the repository root, after both BERT sheets are labelled:
    python final_14_bert_v2_1.py

What it does:
1. Reads C's labelled sheet (all lines) and B's sheet (20%), and reports C vs B agreement and kappa.
2. Turns every line into a BERT vector (settings in dataset/final/bert_setup.json).
3. Per hard word: cross-validated logistic regression, folds grouped by question for chatbot lines and by document for
   news lines (amendment 7), so answers to one question, or one news document, are never in both training and testing.
   Compared with "keep every hit" (what v2.0 does) and with the majority class.
4. Trains the final classifier per word on all lines and saves it for v21.py.
5. Compares v2.0 and v2.1 on the 50 dev excerpts (dev only; the test set is scored later, by the test script).

Writes:
    dataset/final/bert_v2_1_models.joblib   one classifier per hard word (numbers only, no text)   committed
    dataset/final/bert_v2_1_results.md      agreement, cross-validation and dev results           committed
"""
import json
import re
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

import v21
from agreement import agreement_report, cohen_kappa
from framescore import Lexicon, count_vector, find_hits, top_frame

# ---- File paths ----
SETUP = Path("dataset/final/bert_setup.json")
SHEET_C = Path("data/bert_lines_C.csv")
SHEET_B = Path("data/bert_lines_B.csv")
LINES_MANIFEST = Path("dataset/final/bert_lines_manifest.csv")
DEV_SHEET = Path("data/final_sheet_dev_blank.csv")
DEV_LABELS = Path("data/dev_final_labels.csv")
MODELS_OUT = v21.MODELS_FILE
RESULTS_MD = Path("dataset/final/bert_v2_1_results.md")
ANSWERS = Path(json.load(open("config.json"))["answers_jsonl"])  # gives the question_id of each chatbot document

# stop if a file is missing
for p in (SETUP, SHEET_C, SHEET_B, LINES_MANIFEST, v21.V20_FILE, DEV_SHEET, DEV_LABELS, ANSWERS):
    if not p.exists():
        sys.exit(f"Stopped: {p} not found. Nothing written.")

setup = json.load(open(SETUP))
HARD = setup["hard_words"]
CLF = setup["classifier"]
SEED = setup["lines"]["seed"]
if len(HARD) != 5:
    sys.exit("Stopped: bert_setup.json must list the 5 hard words (run final_13_bert_contexts.py first).")


def read_sheet(path):
    # read a labelled sheet and turn frame_sense into 0/1 (empty stays missing)
    s = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    s["line_id"] = s["line_id"].astype(int)
    s["frame_sense"] = s["frame_sense"].str.strip()
    bad = s.loc[~s["frame_sense"].isin(["0", "1", ""]), "line_id"].tolist()
    if bad:
        sys.exit(f"Stopped: {path} has frame_sense values other than 0, 1 or empty at line_id {bad[:10]}.")
    s["frame_sense"] = s["frame_sense"].replace("", np.nan).astype(float)
    return s


# ==== 1. Labels and C vs B agreement ====
c = read_sheet(SHEET_C)
b = read_sheet(SHEET_B)
if c["frame_sense"].isna().any():
    sys.exit(f"Stopped: {int(c['frame_sense'].isna().sum())} lines in {SHEET_C} have no label yet.")
lines = c.merge(pd.read_csv(LINES_MANIFEST)[["line_id", "doc_id", "source"]], on="line_id")  # add the documents

both = c[["line_id", "term", "frame_sense"]].merge(b[["line_id", "frame_sense"]], on="line_id", suffixes=("_C", "_B"))
both = both.dropna()  # lines B has labelled
agree_rows = []
for term, part in [("all", both)] + list(both.groupby("term")):
    if len(part):
        same = float((part["frame_sense_C"] == part["frame_sense_B"]).mean())
        kappa = cohen_kappa(part["frame_sense_C"], part["frame_sense_B"], [0.0, 1.0])
        agree_rows.append(f"| {term} | {len(part)} | {same:.1%} | {kappa:.3f} |")

# ==== 2. BERT vectors ====
plain, spans = [], []
for text in lines["context"]:
    m = re.search(r"\[\[(.+?)\]\]", text, flags=re.S)  # the marked word
    plain.append(text[:m.start()] + m.group(1) + text[m.end():])
    spans.append((m.start(), m.start() + len(m.group(1))))
print(f"embedding {len(plain)} lines with {setup['model']['name']} ...")
X = v21.embed(plain, spans, setup)
y = lines["frame_sense"].astype(int).to_numpy()

# cross-validation groups (amendment 7): chatbot lines by question_id, news lines by doc_id
ans = pd.read_json(ANSWERS, lines=True)
question_of = dict(zip(ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"], ans["question_id"]))
is_chat = (lines["source"] == "chatbot").to_numpy()
assert lines.loc[is_chat, "doc_id"].isin(question_of).all(), "a chatbot line's document is not in the answers file"
groups = np.where(is_chat, lines["doc_id"].map(question_of), lines["doc_id"]).astype(str)


def new_classifier():
    # the classifier fixed in bert_setup.json
    return LogisticRegression(C=CLF["C"], class_weight=CLF["class_weight"], max_iter=CLF["max_iter"])


# ==== 3. Cross-validation per word ====
cv_rows = []
models = {}
for term in HARD:
    rows = (lines["term"] == term).to_numpy()
    Xw, yw, gw = X[rows], y[rows], groups[rows]
    share = yw.mean()                                 # share of uses that are the frame sense
    keep_all = share                                  # v2.0 keeps every hit: right exactly on frame-sense uses
    majority = max(share, 1 - share)                  # always guess the more common answer
    n_folds = min(5, int(min(yw.sum(), len(yw) - yw.sum())))  # each fold needs both classes
    if n_folds >= 2:
        pred = np.zeros_like(yw)
        folds = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=SEED)
        for train, test in folds.split(Xw, yw, gw):  # a question (chatbot) or a document (news) is never in both
            model = new_classifier().fit(Xw[train], yw[train])
            pred[test] = (model.predict_proba(Xw[test])[:, 1] >= CLF["threshold"]).astype(int)
        acc, f1 = accuracy_score(yw, pred), f1_score(yw, pred, average="macro")
        cv_note = f"{n_folds} folds"
    else:
        acc = f1 = float("nan")
        cv_note = "one class only: no cross-validation"
    # final classifier on all lines (a single-class word keeps that answer for every use)
    models[term] = new_classifier().fit(Xw, yw) if len(set(yw)) == 2 else float(yw[0])
    cv_rows.append(f"| {term} | {len(yw)} | {share:.1%} | {keep_all:.1%} | {majority:.1%} | {acc:.1%} | {f1:.3f} | {cv_note} |")

joblib.dump(models, MODELS_OUT)

# ==== 4. Dev check: v2.0 vs v2.1 on the 50 dev excerpts ====
dev = pd.read_csv(DEV_SHEET, keep_default_na=False, encoding="utf-8-sig")
dev = dev[dev["label_id"] != 0][["label_id", "text"]]
labels = pd.read_csv(DEV_LABELS, keep_default_na=False, dtype=str, encoding="utf-8-sig")
labels["label_id"] = labels["label_id"].astype(int)
dev = dev.merge(labels[["label_id", "final_label"]], on="label_id")
assert len(dev) == 50

lex = Lexicon(v21.V20_FILE)
LABELS = lex.frames + ["none"]
dev["v2.0"] = [top_frame(count_vector(h, lex.frames), lex.frames, lex.none_min_hits)
               for h in find_hits(dev["text"], lex.matcher, lex.owner)]
dev["v2.1"], n_dropped, n_hard = v21.label_texts(dev["text"], return_drops=True)

dev_rows = []
for name in ("v2.0", "v2.1"):
    r = agreement_report(dev["final_label"], dev[name], LABELS)
    dev_rows.append(f"| {name} | {int((dev['final_label'] == dev[name]).sum())} | {r['accuracy']:.1%} | {r['kappa']:.3f} |")
changed = dev[dev["v2.0"] != dev["v2.1"]]

# ==== 5. Write the results ====
md = [
    "# BERT check on the hard words (v2.1)", "",
    f"Produced by `final_14_bert_v2_1.py`. Hard words: {', '.join(HARD)}. "
    f"Model: `{setup['model']['name']}` at revision `{setup['model']['revision'][:12]}`; settings in `bert_setup.json`.", "",
    "## C vs B on the shared lines", "",
    "| word | lines | same label | kappa |", "|---|---|---|---|", *(agree_rows or ["| (B has not labelled yet) | 0 | | |"]), "",
    "## Cross-validation per word (folds grouped by question for chatbot lines, by document for news lines)", "",
    "*keep all* = v2.0, which counts every use. *majority* = always the more common answer.", "",
    "| word | lines | frame sense | keep all | majority | BERT + LR accuracy | macro F1 | note |",
    "|---|---|---|---|---|---|---|---|", *cv_rows, "",
    "## Dev excerpts: v2.0 vs v2.1", "",
    f"Hard-word hits in dev: {n_hard}; dropped by the classifiers: {n_dropped}. Labels changed: {len(changed)}.", "",
    "| lexicon | same label (of 50) | agreement | kappa |", "|---|---|---|---|", *dev_rows, "",
    "Dev was used to choose v2.0, so these dev numbers are optimistic. The comparison that counts is on the test set.",
]
RESULTS_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

# ---- Print a short summary ----
print("\n".join(agree_rows + cv_rows + dev_rows))
print("written:", MODELS_OUT, RESULTS_MD)
