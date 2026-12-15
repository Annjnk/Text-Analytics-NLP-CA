"""Final project: build data/test_final_labels.csv in the format of data/dev_final_labels.csv (amendments 5 and 6).
The test counterpart of final_08_dev_final_labels.py.

Run from the repository root:   python final_17_test_final_labels.py

Reads the blank test sheet, the two labelled test sheets and data/test_agreed_labels.csv (the final label of each of the A/B
disagreements, from discussion or C). No dictionary run; the key is not read. A = Uuga's sheet, B = Anujin's sheet (as on dev).
Stops without writing if the output already exists or a check fails. Prints counts only."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, ".")
from agreement import agreement_report

OUT = Path("data/test_final_labels.csv")
if OUT.exists():
    sys.exit(f"Stopped: {OUT} already exists. Nothing written.")
LABELS = list(json.load(open("dataset/frames/frame_keywords.json"))["frames"]) + ["none"]
MAP = {"discussion (A and B agreed)": "discussion", "third labeller (C)": "C"}


def sheet(path):
    s = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    s = s[s["label_id"] != "0"].copy()
    s["label_id"] = s["label_id"].astype(int)
    return s.set_index("label_id")


blank = sheet("data/final_sheet_test_blank.csv")
A, B = sheet("data/final_sheet_test_uuga.csv"), sheet("data/final_sheet_test_anujin.csv")
agreed = pd.read_csv("data/test_agreed_labels.csv", keep_default_na=False, dtype=str, encoding="utf-8-sig")
agreed["label_id"] = agreed["label_id"].astype(int)
agreed = agreed.set_index("label_id")

checks = {
    "blank sheet has 100 ids": len(blank) == 100 and blank.index.is_unique,
    "A and B sheets have the blank sheet's ids": set(A.index) == set(blank.index) == set(B.index),
    "A and B sheets have the blank sheet's text": (A.loc[blank.index, "text"] == blank["text"]).all() and (B.loc[blank.index, "text"] == blank["text"]).all(),
    "A and B labels all valid": A["human_frame"].isin(LABELS).all() and B["human_frame"].isin(LABELS).all(),
}
disagree = set(blank.index[A.loc[blank.index, "human_frame"].to_numpy() != B.loc[blank.index, "human_frame"].to_numpy()])
checks["agreed file ids = the A/B disagreements"] = set(agreed.index) == disagree and agreed.index.is_unique
checks["agreed file A/B labels = original sheets"] = (
    (agreed["human_frame_A"] == A.loc[agreed.index, "human_frame"]).all() and (agreed["human_frame_B"] == B.loc[agreed.index, "human_frame"]).all())
checks["agreed file resolved_by all mappable"] = agreed["resolved_by"].isin(MAP).all()
checks["agreed file final_label all valid"] = agreed["final_label"].isin(LABELS).all()
for k, v in checks.items():
    print(f"{'pass' if v else 'FAIL'}: {k}")
if not all(checks.values()):
    sys.exit("Stopped before writing anything.")

out = pd.DataFrame({"label_id": blank.index, "text": blank["text"].to_numpy(),
                    "label_A": A.loc[blank.index, "human_frame"].to_numpy(), "label_B": B.loc[blank.index, "human_frame"].to_numpy()})
same = out["label_A"] == out["label_B"]
out["final_label"] = out["label_A"].where(same, out["label_id"].map(agreed["final_label"]))
out["resolved_by"] = "agreement"
out.loc[~same, "resolved_by"] = out.loc[~same, "label_id"].map(agreed["resolved_by"]).map(MAP)
out.to_csv(OUT, index=False, encoding="utf-8-sig", lineterminator="\r\n")  # same encoding and line endings as dev_final_labels.csv

# ---- checks on the written file, as for dev ----
f = pd.read_csv(OUT, keep_default_na=False, dtype=str, encoding="utf-8-sig")
f["label_id"] = f["label_id"].astype(int)
dev_cols = list(pd.read_csv("data/dev_final_labels.csv", nrows=0, encoding="utf-8-sig").columns)
post = {
    "same columns as dev_final_labels.csv": list(f.columns) == dev_cols,
    "100 rows, same ids as the blank test sheet": len(f) == 100 and set(f["label_id"]) == set(blank.index) and f["label_id"].is_unique,
    "label_A identical to Uuga's sheet": (f.set_index("label_id")["label_A"] == A["human_frame"]).all(),
    "label_B identical to Anujin's sheet": (f.set_index("label_id")["label_B"] == B["human_frame"]).all(),
    "every final_label a valid frame or none": f["final_label"].isin(LABELS).all(),
    "every resolved_by filled and valid": f["resolved_by"].isin(["agreement", "discussion", "C"]).all(),
    "agreement rows: final = A = B": ((f["resolved_by"] != "agreement") | ((f["label_A"] == f["label_B"]) & (f["final_label"] == f["label_A"]))).all(),
    "other rows: A differs from B": ((f["resolved_by"] == "agreement") | (f["label_A"] != f["label_B"])).all(),
}
for k, v in post.items():
    print(f"{'pass' if v else 'FAIL'}: {k}")

neither = (f["final_label"] != f["label_A"]) & (f["final_label"] != f["label_B"])
print("by resolved_by:", f["resolved_by"].value_counts().to_dict())
print("final label equals neither original:", int(neither.sum()), "| by resolved_by:", f.loc[neither, "resolved_by"].value_counts().to_dict())
eq = f.loc[f["resolved_by"] != "agreement"]
print("non-agreement rows: final = A:", int((eq["final_label"] == eq["label_A"]).sum()), "| final = B:", int((eq["final_label"] == eq["label_B"]).sum()),
      "| neither:", int(((eq["final_label"] != eq["label_A"]) & (eq["final_label"] != eq["label_B"])).sum()))
r = agreement_report(f["label_A"], f["label_B"], LABELS)
print(f"original sheets: agreements {int(same.sum())} of {len(f)} | kappa A vs B {r['kappa']:.3f}")
print("test_labeller_agreement.md says: 33 of 100, kappa 0.202 (amendment 9) | same:", int(same.sum()) == 33 and f"{r['kappa']:.3f}" == "0.202")
