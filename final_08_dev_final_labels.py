"""Final project: start the dev final-label file (amendment 5, item 1, in dataset/analysis/DECISIONS.md).

Run from the repository root:   python final_08_dev_final_labels.py

Reads labeller A = data/final_sheet_dev_uuga.csv, labeller B = data/final_sheet_dev_anujin.csv and the excerpt texts of
data/final_sheet_dev_blank.csv. The sheet key and the hit log are not read, and the dictionary is not run.
Writes data/dev_final_labels.csv (git-ignored: it holds excerpt text), one row per dev excerpt:
  label_id, text, label_A, label_B, final_label, resolved_by
Where A and B gave the same label, final_label is that label and resolved_by is 'agreement'. Where they differ, both are left
empty, to be filled after the discussion (resolved_by 'discussion') or by C (resolved_by 'C').
The script never overwrites the file, because the discussion results are entered in it by hand. Prints row counts only.
"""
import json
import sys
from pathlib import Path

import pandas as pd

CFG = json.load(open("config.json"))
BLANK = Path("data/final_sheet_dev_blank.csv")
SHEETS = {"A": Path("data/final_sheet_dev_uuga.csv"), "B": Path("data/final_sheet_dev_anujin.csv")}
OUT = Path("data/dev_final_labels.csv")
RESOLVED_BY = ["agreement", "discussion", "C"]                  # allowed values of resolved_by
if OUT.exists():
    sys.exit(f"Stopped: {OUT} already exists and is never overwritten.")
_missing = [str(p) for p in (BLANK, *SHEETS.values()) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")

LABELS = list(json.load(open(CFG["lexicon_json"]))["frames"]) + ["none"]
blank = pd.read_csv(BLANK, keep_default_na=False).query("label_id != 0").set_index("label_id")["text"]
assert len(blank) == 50

lab = {}
for who, path in SHEETS.items():
    s = pd.read_csv(path, keep_default_na=False, dtype=str)
    s = s[s["label_id"].str.strip() != "0"].assign(label_id=lambda d: d["label_id"].astype(int)).set_index("label_id")
    if len(s) != 50 or not s.index.is_unique or set(s.index) != set(blank.index):
        sys.exit(f"Stopped: {path} does not have the 50 dev ids exactly once. Nothing written.")
    bad = sorted(s.index[~s["human_frame"].isin(LABELS + ["skip"])])
    changed = sorted(i for i in blank.index if s.loc[i, "text"] != blank[i])
    if bad or changed:
        sys.exit(f"Stopped: {path}: invalid or empty labels at {bad}; text differs from the blank sheet at {changed}. Nothing written.")
    lab[who] = s["human_frame"]

out = pd.DataFrame({"label_id": blank.index, "text": blank.to_numpy(),
                    "label_A": lab["A"].loc[blank.index].to_numpy(), "label_B": lab["B"].loc[blank.index].to_numpy()})
same = (out["label_A"] == out["label_B"]) & (out["label_A"] != "skip")
out["final_label"] = out["label_A"].where(same, "")
out["resolved_by"] = pd.Series("agreement", index=out.index).where(same, "")
assert out["resolved_by"].isin(RESOLVED_BY + [""]).all() and ((out["final_label"] == "") == (out["resolved_by"] == "")).all()

OUT.parent.mkdir(exist_ok=True)
out.to_csv(OUT, index=False, encoding="utf-8", lineterminator="\n")
print(f"rows: {len(out)} | resolved by agreement: {int(same.sum())} | final_label empty (to resolve): {int((~same).sum())}")
print(f"written: {OUT} (git-ignored)")
