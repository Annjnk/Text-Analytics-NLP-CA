"""Final project: agreement between the two dev labellers before any discussion (amendment 5 in dataset/analysis/DECISIONS.md).

Run from the repository root:   python final_07_dev_labeller_agreement.py

Labeller A = data/final_sheet_dev_uuga.csv, labeller B = data/final_sheet_dev_anujin.csv (both git-ignored). The sheet key and
the hit log are not read, and the dictionary is not run.

1. Checks on each sheet alone; any failure stops the script before the two sheets are compared: 50 excerpt rows with the ids of
   the blank dev sheet, no duplicate id, every label one of the six frames, none or skip as spelled in codebook_v2.md, and every
   text identical to the blank sheet (whose texts match the SHA-256 in dataset/final/excerpt_manifest.csv).
2. As in CA1 (agreement.py; notebook 09 for two human labellers): 'skip' is missing; the comparison uses the excerpts both
   labelled; labels = the six frames in lexicon order + none; agreement_report(A, B, LABELS) gives raw agreement and kappa.
3. Reports only what amendment 5 describes: excerpts with the same label (final by agreement; also the H1 sensitivity set),
   Cohen's kappa, the disagreeing ids with both labels, skips, flagged excerpts (a non-empty 'notes' cell, if a sheet has that
   column) and agreement without them. Excerpts resolved by discussion and by C are filled in later.
Writes dataset/final/dev_labeller_agreement.md: ids, labels and numbers only. The script stops if any word 5-gram of a dev excerpt
appears in it.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

from agreement import agreement_report

CFG = json.load(open("config.json"))
BLANK, MANIFEST, CODEBOOK = Path("data/final_sheet_dev_blank.csv"), Path("dataset/final/excerpt_manifest.csv"), Path("dataset/final/codebook_v2.md")
SHEETS = {"A": Path("data/final_sheet_dev_uuga.csv"), "B": Path("data/final_sheet_dev_anujin.csv")}
OUT = Path("dataset/final/dev_labeller_agreement.md")
_missing = [str(p) for p in (BLANK, MANIFEST, CODEBOOK, *SHEETS.values()) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")

FRAMES = list(json.load(open(CFG["lexicon_json"]))["frames"])
LABELS = FRAMES + ["none"]                                       # as in CA1 notebook 08
codebook = CODEBOOK.read_text(encoding="utf-8")
assert all(f"`{x}`" in codebook for x in LABELS + ["skip"]), "a label is not spelled in codebook_v2.md"

# ---- 1. Checks on each sheet alone ----------------------------------------------------------------------------------------
blank = pd.read_csv(BLANK, keep_default_na=False).query("label_id != 0").set_index("label_id")["text"]
man = pd.read_csv(MANIFEST).set_index("label_id")
assert len(blank) == 50 and (man.loc[blank.index, "split"] == "dev").all()
assert all(hashlib.sha256(t.encode("utf-8")).hexdigest() == man.loc[i, "sha256"] for i, t in blank.items()), "blank sheet differs from the manifest"

sheets, failed = {}, False
for who, path in SHEETS.items():
    s = pd.read_csv(path, keep_default_na=False, dtype=str)
    s = s[s["label_id"].str.strip() != "0"].copy()
    s["label_id"] = s["label_id"].astype(int)
    lab = s.set_index("label_id")["human_frame"]
    txt = s.set_index("label_id")["text"]
    fails = {
        "not 50 excerpt rows": [] if len(s) == 50 else [f"{len(s)} rows"],
        "duplicate id": sorted(s.loc[s["label_id"].duplicated(), "label_id"]),
        "id not on the blank sheet": sorted(set(s["label_id"]) - set(blank.index)),
        "id of the blank sheet missing": sorted(set(blank.index) - set(s["label_id"])),
        "empty label": sorted(lab.index[lab == ""]),
        "label not a frame, none or skip": sorted(lab.index[(lab != "") & ~lab.isin(LABELS + ["skip"])]),
        "text differs from the blank sheet": sorted(i for i in txt.index if i in blank.index and txt[i] != blank[i]),
    }
    for name, ids in fails.items():
        if ids:
            failed = True
            print(f"FAIL {who}: {name}: {ids}")
    notes = s.set_index("label_id")["notes"] if "notes" in s.columns else pd.Series(dtype=str)
    sheets[who] = {"labels": lab, "flagged": sorted(notes.index[notes.str.strip() != ""]), "has_notes": "notes" in s.columns}
    print(f"{who}: checks {'failed' if any(fails.values()) else 'passed'} | notes column: {'yes' if 'notes' in s.columns else 'no'}")
if failed:
    sys.exit("Stopped before the two sheets were compared. Nothing written.")

# ---- 2. Agreement before any discussion -----------------------------------------------------------------------------------
A, B = sheets["A"]["labels"], sheets["B"]["labels"]
skipped = {w: sorted(sheets[w]["labels"].index[sheets[w]["labels"] == "skip"]) for w in SHEETS}
both = sorted(i for i in blank.index if A[i] != "skip" and B[i] != "skip")   # excerpts both labelled
a, b = A.loc[both].to_numpy(), B.loc[both].to_numpy()
rep = agreement_report(a, b, LABELS)
n, same = rep["n"], int((a == b).sum())
disagree = [(i, A[i], B[i]) for i in both if A[i] != B[i]]
flagged = sorted(set(sheets["A"]["flagged"]) | set(sheets["B"]["flagged"]))
keep = [i for i in both if i not in flagged]
rep_unflagged = agreement_report(A.loc[keep].to_numpy(), B.loc[keep].to_numpy(), LABELS) if flagged else None

# ---- 3. Report ------------------------------------------------------------------------------------------------------------
pct = lambda x: f"{100 * x:.1f}%"
notes_line = ("none (neither sheet has a notes column)" if not any(sheets[w]["has_notes"] for w in SHEETS)
              else ", ".join(str(i) for i in flagged) or "none")
md = [
    "# Dev labels: agreement between labellers A and B before discussion",
    "",
    "Amendment 5 in `dataset/analysis/DECISIONS.md`. Produced by `final_07_dev_labeller_agreement.py` from the two labelled dev "
    "sheets, which are git-ignored. Labels are as given before any discussion; no dictionary output was used or shown. Same "
    "definitions as CA1: `agreement.py`, labels = the six frames and none, `skip` counted as missing.",
    "",
    "| measure | value |",
    "|---|---|",
    f"| excerpts on each sheet | {len(blank)} |",
    f"| skipped by A / by B | {len(skipped['A'])} / {len(skipped['B'])} |",
    f"| excerpts both labelled (n) | {n} |",
    f"| same label: final label by agreement | {same} of {n} ({pct(rep['accuracy'])}) |",
    f"| Cohen's kappa, A vs B | {rep['kappa']:.3f} |",
    f"| excerpts flagged in notes | {notes_line} |",
    "| resolved by discussion | not yet done |",
    "| resolved by C | not yet done |",
    "",
    f"The {same} excerpts with the same label are the set on which H1 is also reported (amendment 5, item 2).",
    "",
]
if flagged:
    md += [f"Without the {len(flagged)} flagged excerpts: same label {int(rep_unflagged['accuracy'] * rep_unflagged['n'] + 0.5)} of "
           f"{rep_unflagged['n']} ({pct(rep_unflagged['accuracy'])}), kappa {rep_unflagged['kappa']:.3f}.", ""]
else:
    md += ["No excerpt was flagged, so agreement without flagged excerpts is the same as above.", ""]
md += [f"## Disagreements ({len(disagree)})", "", "| label_id | A | B |", "|---|---|---|",
       *[f"| {i} | {x} | {y} |" for i, x, y in disagree], ""]
if any(skipped.values()):
    md += ["## Skipped", "", *[f"- {w}: {', '.join(map(str, skipped[w])) or 'none'}" for w in SHEETS], ""]
text = "\n".join(md)


def grams(t, k=5):
    w = re.findall(r"\w+", t.lower())
    return {tuple(w[i:i + k]) for i in range(len(w) - k + 1)}


leak = grams(text) & set().union(*(grams(t) for t in blank))
if leak:
    sys.exit(f"Stopped: {len(leak)} word 5-gram(s) of the report also occur in a dev excerpt. Nothing written.")
OUT.write_text(text, encoding="utf-8")

print(f"n {n} | same label {same} ({pct(rep['accuracy'])}) | kappa {rep['kappa']:.3f} | disagreements {len(disagree)} | "
      f"skipped A {len(skipped['A'])}, B {len(skipped['B'])} | flagged: {notes_line}")
for i, x, y in disagree:
    print(f"  {i}: A {x} | B {y}")
print(f"written: {OUT} (no word 5-gram of any dev excerpt in it)")
