"""Final project: check data/dev_final_labels.csv (amendment 5, item 1). Stops at the first failed check.

Run from the repository root:   python final_09_check_dev_final_labels.py

Reads data/dev_final_labels.csv (utf-8-sig), the blank dev sheet and the two labelled dev sheets (A = uuga, B = anujin).
The sheet key, the hit log and the test sheet are not read, and the dictionary is not run. Prints counts only.
Checks:
- 50 rows, the ids of the blank dev sheet, each once; label_A and label_B identical to the two original sheets;
- final_label filled on every row and one of the six frames or none, as spelled in codebook_v2.md;
- resolved_by is 'agreement' exactly where label_A = label_B, and there final_label is the shared label; 'discussion' or 'C'
  on every other row; no other value.
"""
import json
import sys
from pathlib import Path

import pandas as pd

CFG = json.load(open("config.json"))
FINAL, BLANK, CODEBOOK = Path("data/dev_final_labels.csv"), Path("data/final_sheet_dev_blank.csv"), Path("dataset/final/codebook_v2.md")
SHEETS = {"label_A": Path("data/final_sheet_dev_uuga.csv"), "label_B": Path("data/final_sheet_dev_anujin.csv")}
_missing = [str(p) for p in (FINAL, BLANK, CODEBOOK, *SHEETS.values()) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")

LABELS = list(json.load(open(CFG["lexicon_json"]))["frames"]) + ["none"]
codebook = CODEBOOK.read_text(encoding="utf-8")
assert all(f"`{x}`" in codebook for x in LABELS), "a label is not spelled in codebook_v2.md"


def stop(msg):
    sys.exit(f"STAGE 1 FAILED: {msg}")


f = pd.read_csv(FINAL, keep_default_na=False, dtype=str, encoding="utf-8-sig")
need = ["label_id", "label_A", "label_B", "final_label", "resolved_by"]
if [c for c in need if c not in f.columns]:
    stop(f"missing columns {[c for c in need if c not in f.columns]}")
f["label_id"] = f["label_id"].str.strip()
if not f["label_id"].str.fullmatch(r"\d+").all():
    stop(f"non-numeric ids in rows {f.index[~f['label_id'].str.fullmatch(r'[0-9]+')].tolist()}")
f["label_id"] = f["label_id"].astype(int)
blank_ids = set(pd.read_csv(BLANK, keep_default_na=False, encoding="utf-8-sig").query("label_id != 0")["label_id"])
if len(f) != 50:
    stop(f"{len(f)} rows, not 50")
if not f["label_id"].is_unique or set(f["label_id"]) != blank_ids:
    stop(f"ids differ from the dev sheet: duplicates {sorted(f.loc[f['label_id'].duplicated(), 'label_id'])}, "
         f"extra {sorted(set(f['label_id']) - blank_ids)}, missing {sorted(blank_ids - set(f['label_id']))}")
f = f.set_index("label_id")
for col, path in SHEETS.items():
    s = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    s = s[s["label_id"].str.strip() != "0"].assign(label_id=lambda d: d["label_id"].astype(int)).set_index("label_id")["human_frame"]
    diff = sorted(i for i in f.index if f.loc[i, col] != s[i])
    if diff:
        stop(f"{col} differs from {path} at ids {diff}")
bad = sorted(f.index[~f["final_label"].isin(LABELS)])
if bad:
    stop(f"final_label empty or not a frame or none at ids {bad}")
same = f["label_A"] == f["label_B"]
wrong_agree = sorted(f.index[same & ((f["resolved_by"] != "agreement") | (f["final_label"] != f["label_A"]))])
wrong_other = sorted(f.index[~same & ~f["resolved_by"].isin(["discussion", "C"])])
if wrong_agree or wrong_other:
    stop(f"resolved_by or final_label wrong where A = B at ids {wrong_agree}; resolved_by not discussion or C where A != B at ids {wrong_other}")

print("stage 1 passed: 50 rows, dev ids, label_A and label_B equal to the original sheets, final_label valid, resolved_by valid")
print("counts by resolved_by:", {k: int(v) for k, v in f["resolved_by"].value_counts().reindex(["agreement", "discussion", "C"], fill_value=0).items()})
d = f[~same]
for by in ["discussion", "C"]:
    g = d[d["resolved_by"] == by]
    print(f"{by} rows: {len(g)} | final = label_A: {int((g['final_label'] == g['label_A']).sum())} | final = label_B: "
          f"{int((g['final_label'] == g['label_B']).sum())} | neither: {int(((g['final_label'] != g['label_A']) & (g['final_label'] != g['label_B'])).sum())}")
print(f"all {len(d)} discussion and C rows | final = label_A: {int((d['final_label'] == d['label_A']).sum())} | final = label_B: "
      f"{int((d['final_label'] == d['label_B']).sum())} | neither: {int(((d['final_label'] != d['label_A']) & (d['final_label'] != d['label_B'])).sum())}")
