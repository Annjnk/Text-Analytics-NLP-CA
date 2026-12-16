"""Final project: the BERT check (v2.1) against each labeller, on the lines that both C and B labelled.

Run from the repository root:   python final_21_bert_vs_labellers.py

Same configuration and seed as final_14_bert_v2_1.py (dataset/final/bert_setup.json): the same sheets and line order, the same
BERT vectors (v21.embed), the same logistic regression, and the same cross-validation per hard word (StratifiedGroupKFold with
shuffle and seed 42; folds grouped by question for chatbot lines and by document for news lines, amendment 7). Each line's BERT
answer is its out-of-fold prediction in that cross-validation: the classifiers are trained on C's labels, and a line is predicted
by the classifier of the fold that held it out. Nothing is trained on all lines; bert_v2_1_models.joblib is not read or written.

On the 70 lines labelled by both C and B, per hard word and in total:
    BERT accuracy and Cohen's kappa against C and against B;
    "keep every hit" (v2.0 counts every use, so it gives the frame sense for every line): accuracy against C and against B.

Checks, before anything is written (the script stops if one fails):
    the cross-validation accuracy and macro F1 per word equal those in dataset/final/bert_v2_1_results.md;
    C vs B on the shared lines equals the table in bert_v2_1_results.md;
    the totals equal the numbers reported before this script was written (REPORTED below).
Writes dataset/final/bert_v2_1_vs_labellers.md (words and numbers only; stops if a word 5-gram of any line's context is in it).
Stops without writing if that file already exists. BERT is loaded from the local cache only: nothing is downloaded.
"""
import os

os.environ["HF_HUB_OFFLINE"] = "1"         # local cache only
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

import v21
from agreement import cohen_kappa

SETUP = Path("dataset/final/bert_setup.json")
SHEET_C, SHEET_B = Path("data/bert_lines_C.csv"), Path("data/bert_lines_B.csv")
LINES_MANIFEST = Path("dataset/final/bert_lines_manifest.csv")
RESULTS_MD = Path("dataset/final/bert_v2_1_results.md")
OUT = Path("dataset/final/bert_v2_1_vs_labellers.md")
ANSWERS = Path(json.load(open("config.json"))["answers_jsonl"])
# totals on the 70 shared lines, reported before this script was written; the script must give them exactly (3 decimals)
REPORTED = {"BERT vs C accuracy": 0.814, "BERT vs C kappa": 0.541, "BERT vs B accuracy": 0.671, "BERT vs B kappa": 0.298,
            "keep every hit vs C accuracy": 0.757, "keep every hit vs B accuracy": 0.586}

for p in (SETUP, SHEET_C, SHEET_B, LINES_MANIFEST, RESULTS_MD, ANSWERS):
    if not p.exists():
        sys.exit(f"Stopped: {p} not found. Nothing written.")
if OUT.exists():
    sys.exit(f"Stopped: {OUT} already exists. Nothing written.")

setup = json.load(open(SETUP))
HARD, CLF, SEED = setup["hard_words"], setup["classifier"], setup["lines"]["seed"]


def read_sheet(path):
    # as final_14: frame_sense to 0/1, empty stays missing
    s = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    s["line_id"] = s["line_id"].astype(int)
    s["frame_sense"] = s["frame_sense"].str.strip()
    bad = s.loc[~s["frame_sense"].isin(["0", "1", ""]), "line_id"].tolist()
    if bad:
        sys.exit(f"Stopped: {path} has frame_sense values other than 0, 1 or empty at line_id {bad[:10]}.")
    s["frame_sense"] = s["frame_sense"].replace("", np.nan).astype(float)
    return s


def md_table(s, header_start):
    # the markdown table whose header row starts with header_start, as a DataFrame of strings
    rows = [ln for ln in s.splitlines() if ln.startswith("|")]
    k = next(i for i, ln in enumerate(rows) if ln.startswith(header_start))
    out = []
    for ln in rows[k:]:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if out and len(cells) != len(out[0]):
            break
        out.append(cells)
    return pd.DataFrame(out[2:], columns=out[0])


# ---- Labels and lines (as final_14) -----------------------------------------------------------------------------------------
c, b = read_sheet(SHEET_C), read_sheet(SHEET_B)
if c["frame_sense"].isna().any():
    sys.exit(f"Stopped: {int(c['frame_sense'].isna().sum())} lines in {SHEET_C} have no label. Nothing written.")
lines = c.merge(pd.read_csv(LINES_MANIFEST)[["line_id", "doc_id", "source"]], on="line_id")
both = c[["line_id", "term", "frame_sense"]].merge(b[["line_id", "frame_sense"]], on="line_id", suffixes=("_C", "_B")).dropna()

# ---- BERT vectors (as final_14) ---------------------------------------------------------------------------------------------
plain, spans = [], []
for text in lines["context"]:
    m = re.search(r"\[\[(.+?)\]\]", text, flags=re.S)
    plain.append(text[:m.start()] + m.group(1) + text[m.end():])
    spans.append((m.start(), m.start() + len(m.group(1))))
print(f"embedding {len(plain)} lines with {setup['model']['name']} (local cache only) ...")
X = v21.embed(plain, spans, setup)
y = lines["frame_sense"].astype(int).to_numpy()

ans = pd.read_json(ANSWERS, lines=True)
question_of = dict(zip(ans["prompt_id"] + "|r" + ans["replicate"].astype(str) + "|" + ans["chatbot"], ans["question_id"]))
is_chat = (lines["source"] == "chatbot").to_numpy()
assert lines.loc[is_chat, "doc_id"].isin(question_of).all(), "a chatbot line's document is not in the answers file"
groups = np.where(is_chat, lines["doc_id"].map(question_of), lines["doc_id"]).astype(str)

# ---- Cross-validation per word (as final_14), keeping each line's out-of-fold prediction -------------------------------------
oof = np.full(len(lines), -1)
cv = {}
for term in HARD:
    rows = (lines["term"] == term).to_numpy()
    Xw, yw, gw = X[rows], y[rows], groups[rows]
    n_folds = min(5, int(min(yw.sum(), len(yw) - yw.sum())))
    if n_folds < 2:
        sys.exit(f"Stopped: {term} has one class only, so it has no cross-validation predictions. Nothing written.")
    pred = np.zeros_like(yw)
    folds = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=SEED)
    for train, test in folds.split(Xw, yw, gw):
        model = LogisticRegression(C=CLF["C"], class_weight=CLF["class_weight"], max_iter=CLF["max_iter"]).fit(Xw[train], yw[train])
        pred[test] = (model.predict_proba(Xw[test])[:, 1] >= CLF["threshold"]).astype(int)
    oof[rows] = pred
    cv[term] = (accuracy_score(yw, pred), f1_score(yw, pred, average="macro"))
assert (oof >= 0).all()

# ---- Check 1: the cross-validation and C vs B equal bert_v2_1_results.md ------------------------------------------------------
res = RESULTS_MD.read_text(encoding="utf-8")
cv_md = md_table(res, "| word | lines | frame sense").set_index("word")
cb_md = md_table(res, "| word | lines | same label").set_index("word")
diff = [f"{t}: cross-validation {acc:.1%} / {f1:.3f}, file {cv_md.loc[t, 'BERT + LR accuracy']} / {cv_md.loc[t, 'macro F1']}"
        for t, (acc, f1) in cv.items() if (f"{acc:.1%}", f"{f1:.3f}") != (cv_md.loc[t, "BERT + LR accuracy"], cv_md.loc[t, "macro F1"])]
for term, part in [("all", both)] + list(both.groupby("term")):
    same = float((part["frame_sense_C"] == part["frame_sense_B"]).mean())
    kappa = cohen_kappa(part["frame_sense_C"], part["frame_sense_B"], [0.0, 1.0])
    if (str(len(part)), f"{same:.1%}", f"{kappa:.3f}") != tuple(cb_md.loc[term, ["lines", "same label", "kappa"]]):
        diff.append(f"C vs B {term}: {len(part)} lines, {same:.1%}, {kappa:.3f}; file {tuple(cb_md.loc[term, ['lines', 'same label', 'kappa']])}")
if diff:
    sys.exit("Stopped: does not reproduce bert_v2_1_results.md: " + "; ".join(diff) + ". Nothing written.")

# ---- On the shared lines: BERT and keep every hit against C and against B ----------------------------------------------------
s = both.merge(pd.DataFrame({"line_id": lines["line_id"], "bert": oof}), on="line_id", validate="1:1")
s["C"], s["B"] = s["frame_sense_C"].astype(int), s["frame_sense_B"].astype(int)
assert (s["C"].to_numpy() == lines.set_index("line_id").loc[s["line_id"], "frame_sense"].astype(int).to_numpy()).all()


def measures(p):
    k = {who: cohen_kappa(p[who], p["bert"], [0, 1]) for who in ("C", "B")}
    return {"lines": len(p),
            "BERT vs C accuracy": float((p["bert"] == p["C"]).mean()), "BERT vs C kappa": k["C"],
            "BERT vs B accuracy": float((p["bert"] == p["B"]).mean()), "BERT vs B kappa": k["B"],
            "keep every hit vs C accuracy": float((p["C"] == 1).mean()), "keep every hit vs B accuracy": float((p["B"] == 1).mean())}


table = pd.DataFrame([{"word": t, **measures(s[s["term"] == t])} for t in HARD] + [{"word": "all", **measures(s)}])
assert table.loc[table["word"] != "all", "lines"].sum() == len(s) == 70

# ---- Check 2: the totals equal the numbers reported before --------------------------------------------------------------------
tot = table.set_index("word").loc["all"]
off = {k: f"{tot[k]:.3f} (reported {v:.3f})" for k, v in REPORTED.items() if f"{tot[k]:.3f}" != f"{v:.3f}"}
if off:
    sys.exit(f"Stopped: totals differ from the reported numbers: {off}. Nothing written.")

# ---- Write ---------------------------------------------------------------------------------------------------------------
fmt = lambda x: "undefined" if x != x else f"{x:.3f}"
cols = list(REPORTED)
md = ["# BERT check (v2.1) against each labeller", "",
      f"Produced by `final_21_bert_vs_labellers.py`, with the configuration and seed of `final_14_bert_v2_1.py` (`bert_setup.json`: "
      f"`{setup['model']['name']}` at revision `{setup['model']['revision'][:12]}`, logistic regression with C = {CLF['C']}, "
      f"{CLF['class_weight']} class weights and threshold {CLF['threshold']}; StratifiedGroupKFold with shuffle and seed {SEED}, folds "
      "grouped by question for chatbot lines and by document for news lines, amendment 7).", "",
      f"Lines: the {len(s)} lines labelled by both C and B. *BERT*: the out-of-fold predictions of the cross-validation in "
      "`bert_v2_1_results.md`; the classifiers are trained on C's labels, and each line is predicted by the classifier of the fold "
      "that held it out. *keep every hit*: v2.0, which counts every use, so it gives the frame sense for every line; only its "
      "accuracy is shown. Accuracy: share of lines with the same answer (frame sense or not). Kappa: Cohen's kappa over the two "
      "answers (`agreement.py`).", "",
      "| word | " + " | ".join(["lines"] + cols) + " |", "|" + "---|" * (len(cols) + 2)]
md += [f"| {r['word']} | {r['lines']} | " + " | ".join(fmt(r[k]) for k in cols) + " |" for _, r in table.iterrows()]
md += ["", "Checked by the script before writing: the cross-validation accuracy and macro F1 per word, and C vs B on the shared "
       "lines, equal `bert_v2_1_results.md`; the totals equal the numbers reported before this file was written."]
out = "\n".join(md) + "\n"


def grams(t, k=5):
    x = re.findall(r"\w+", t.lower())
    return {tuple(x[i:i + k]) for i in range(len(x) - k + 1)}


if grams(out) & set().union(*(grams(t) for t in plain)):
    sys.exit("Stopped: a word 5-gram of a line's context is in the output. Nothing written.")
OUT.write_text(out, encoding="utf-8")
print(table.to_string(index=False, formatters={k: fmt for k in cols}))
print("written:", OUT)
