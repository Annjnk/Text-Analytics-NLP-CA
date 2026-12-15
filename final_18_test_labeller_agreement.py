"""Final project: agreement between the two test labellers before any discussion (amendment 5, item 3, in
dataset/analysis/DECISIONS.md). The test counterpart of final_07_dev_labeller_agreement.py.

Run from the repository root:   python final_18_test_labeller_agreement.py

Labeller A = data/final_sheet_test_uuga.csv, labeller B = data/final_sheet_test_anujin.csv (both git-ignored), as on dev. The
dictionary is not run, and neither the sheet key nor the blank test sheet is read: each text is checked against its SHA-256 in
dataset/final/excerpt_manifest.csv instead.

1. Checks on each sheet alone; any failure stops the script before the two sheets are compared: 100 excerpt rows with the ids of
   the test split in the manifest, no duplicate id, every label one of the six frames, none or skip as spelled in codebook_v2.md,
   and every text identical to the manifest hash.
2. As in final_07 and CA1 (agreement.py): 'skip' is missing; the comparison uses the excerpts both labelled; labels = the six
   frames in lexicon order + none; agreement_report(A, B, LABELS) gives raw agreement and kappa.
3. Reports only what amendment 5 describes. No decision depends on this kappa (amendment 5, item 3).
4. If data/test_final_labels.csv exists (final_17_test_final_labels.py), the counts resolved by discussion and by C, and whether
   the final label of each disagreement equals A's, B's or neither (amendment 6, item 3); its label_A and label_B must equal
   the two sheets.
Writes dataset/final/test_labeller_agreement.md: ids, labels and numbers only. The script stops if any word 5-gram of a test
excerpt appears in it.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

from agreement import agreement_report

CFG = json.load(open("config.json"))
MANIFEST, CODEBOOK = Path("dataset/final/excerpt_manifest.csv"), Path("dataset/final/codebook_v2.md")
SHEETS = {"A": Path("data/final_sheet_test_uuga.csv"), "B": Path("data/final_sheet_test_anujin.csv")}
OUT = Path("dataset/final/test_labeller_agreement.md")
FINAL_LABELS = Path("data/test_final_labels.csv")          # after discussion and C; optional
_missing = [str(p) for p in (MANIFEST, CODEBOOK, *SHEETS.values()) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found.")

FRAMES = list(json.load(open(CFG["lexicon_json"]))["frames"])
LABELS = FRAMES + ["none"]
codebook = CODEBOOK.read_text(encoding="utf-8")
assert all(f"`{x}`" in codebook for x in LABELS + ["skip"]), "a label is not spelled in codebook_v2.md"

man = pd.read_csv(MANIFEST).set_index("label_id")
test_ids = sorted(man.index[man["split"] == "test"])
assert len(test_ids) == 100

# ---- 1. Checks on each sheet alone ----------------------------------------------------------------------------------------
sheets, texts, failed = {}, {}, False
for who, path in SHEETS.items():
    s = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    s = s[s["label_id"].str.strip() != "0"].copy()
    s["label_id"] = s["label_id"].astype(int)
    lab = s.set_index("label_id")["human_frame"]
    txt = s.set_index("label_id")["text"]
    fails = {
        "not 100 excerpt rows": [] if len(s) == 100 else [f"{len(s)} rows"],
        "duplicate id": sorted(s.loc[s["label_id"].duplicated(), "label_id"]),
        "id not in the test split": sorted(set(s["label_id"]) - set(test_ids)),
        "test id missing": sorted(set(test_ids) - set(s["label_id"])),
        "empty label": sorted(lab.index[lab == ""]),
        "label not a frame, none or skip": sorted(lab.index[(lab != "") & ~lab.isin(LABELS + ["skip"])]),
        "text differs from the manifest hash": sorted(i for i, t in txt.items() if i in man.index
                                                      and hashlib.sha256(t.encode("utf-8")).hexdigest() != man.loc[i, "sha256"]),
    }
    for name, ids in fails.items():
        if ids:
            failed = True
            print(f"FAIL {who}: {name}: {ids}")
    notes = s.set_index("label_id")["notes"] if "notes" in s.columns else pd.Series(dtype=str)
    sheets[who] = {"labels": lab, "flagged": sorted(notes.index[notes.str.strip() != ""]), "has_notes": "notes" in s.columns}
    texts.update(txt.to_dict())
    print(f"{who}: checks {'failed' if any(fails.values()) else 'passed'} | notes column: {'yes' if 'notes' in s.columns else 'no'}")
if failed:
    sys.exit("Stopped before the two sheets were compared. Nothing written.")

# ---- 2. Agreement before any discussion -----------------------------------------------------------------------------------
A, B = sheets["A"]["labels"], sheets["B"]["labels"]
skipped = {w: sorted(sheets[w]["labels"].index[sheets[w]["labels"] == "skip"]) for w in SHEETS}
both = [i for i in test_ids if A[i] != "skip" and B[i] != "skip"]
a, b = A.loc[both].to_numpy(), B.loc[both].to_numpy()
rep = agreement_report(a, b, LABELS)
n, same = rep["n"], int((a == b).sum())
disagree = [(i, A[i], B[i]) for i in both if A[i] != B[i]]
flagged = sorted(set(sheets["A"]["flagged"]) | set(sheets["B"]["flagged"]))
keep = [i for i in both if i not in flagged]
rep_unflagged = agreement_report(A.loc[keep].to_numpy(), B.loc[keep].to_numpy(), LABELS) if flagged else None
src = man.loc[both, "source"].to_numpy()
by_source = {s_: agreement_report(a[src == s_], b[src == s_], LABELS) for s_ in sorted(set(src))}
dist = pd.DataFrame({"A": pd.Series(a).value_counts(), "B": pd.Series(b).value_counts()}).reindex(LABELS).fillna(0).astype(int)

# ---- 4. After discussion and C (amendment 6, item 3) ----------------------------------------------------------------------
resolved_rows = ["| resolved by discussion | not yet done |", "| resolved by C | not yet done |"]
if FINAL_LABELS.exists():
    fl = pd.read_csv(FINAL_LABELS, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    fl["label_id"] = fl["label_id"].astype(int)
    fl = fl.set_index("label_id")
    assert fl.index.is_unique and set(fl.index) == set(test_ids), f"{FINAL_LABELS} does not have the test ids"
    assert (fl.loc[test_ids, "label_A"] == A.loc[test_ids]).all() and (fl.loc[test_ids, "label_B"] == B.loc[test_ids]).all(), \
        f"label_A or label_B in {FINAL_LABELS} differs from the sheets"
    assert set(fl.loc[fl["resolved_by"] != "agreement"].index) == {i for i, _, _ in disagree}
    res = fl["resolved_by"].value_counts()
    dis = fl[fl["resolved_by"] != "agreement"]
    eq_a, eq_b = int((dis["final_label"] == dis["label_A"]).sum()), int((dis["final_label"] == dis["label_B"]).sum())
    resolved_rows = [f"| resolved by discussion | {int(res.get('discussion', 0))} |", f"| resolved by C | {int(res.get('C', 0))} |",
                     f"| final label equals A / B / neither (of the {len(dis)} disagreements) | {eq_a} / {eq_b} / {len(dis) - eq_a - eq_b} |"]

# ---- 3. Report ------------------------------------------------------------------------------------------------------------
pct = lambda x: f"{100 * x:.1f}%"
notes_line = ("none (neither sheet has a notes column)" if not any(sheets[w]["has_notes"] for w in SHEETS)
              else ", ".join(str(i) for i in flagged) or "none")
md = [
    "# Test labels: agreement between labellers A and B before discussion",
    "",
    "Amendment 5, item 3, in `dataset/analysis/DECISIONS.md`. Produced by `final_18_test_labeller_agreement.py` from the two "
    "labelled test sheets, which are git-ignored. Labels are as given before any discussion; the dictionary was not run on any "
    "test excerpt and no dictionary output was used or shown. Same definitions as the dev report: `agreement.py`, labels = the "
    "six frames and none, `skip` counted as missing. No decision depends on this kappa.",
    "",
    "| measure | value |",
    "|---|---|",
    f"| excerpts on each sheet | {len(test_ids)} |",
    f"| skipped by A / by B | {len(skipped['A'])} / {len(skipped['B'])} |",
    f"| excerpts both labelled (n) | {n} |",
    f"| same label: final label by agreement | {same} of {n} ({pct(rep['accuracy'])}) |",
    f"| Cohen's kappa, A vs B | {rep['kappa']:.3f} |",
    *[f"| {s_}: same label, kappa | {int(round(r['accuracy'] * r['n']))} of {r['n']}, {r['kappa']:.3f} |" for s_, r in by_source.items()],
    f"| excerpts flagged in notes | {notes_line} |",
    *resolved_rows,
    "",
]
if flagged:
    md += [f"Without the {len(flagged)} flagged excerpts: same label {int(round(rep_unflagged['accuracy'] * rep_unflagged['n']))} of "
           f"{rep_unflagged['n']} ({pct(rep_unflagged['accuracy'])}), kappa {rep_unflagged['kappa']:.3f}.", ""]
else:
    md += ["No excerpt was flagged, so agreement without flagged excerpts is the same as above.", ""]
md += ["## Labels given", "", "| label | A | B |", "|---|---|---|", *[f"| {k} | {r.A} | {r.B} |" for k, r in dist.iterrows()], ""]
md += [f"## Disagreements ({len(disagree)})", "", "| label_id | A | B |", "|---|---|---|",
       *[f"| {i} | {x} | {y} |" for i, x, y in disagree], ""]
if any(skipped.values()):
    md += ["## Skipped", "", *[f"- {w}: {', '.join(map(str, skipped[w])) or 'none'}" for w in SHEETS], ""]
text = "\n".join(md)


def grams(t, k=5):
    w = re.findall(r"\w+", t.lower())
    return {tuple(w[i:i + k]) for i in range(len(w) - k + 1)}


leak = grams(text) & set().union(*(grams(t) for t in texts.values()))
if leak:
    sys.exit(f"Stopped: {len(leak)} word 5-gram(s) of the report also occur in a test excerpt. Nothing written.")
OUT.write_text(text, encoding="utf-8")

print(f"n {n} | same label {same} ({pct(rep['accuracy'])}) | kappa {rep['kappa']:.3f} | disagreements {len(disagree)} | "
      f"skipped A {len(skipped['A'])}, B {len(skipped['B'])} | flagged: {notes_line}")
for s_, r in by_source.items():
    print(f"  {s_}: n {r['n']} | agreement {pct(r['accuracy'])} | kappa {r['kappa']:.3f}")
print(f"written: {OUT} (no word 5-gram of any test excerpt in it)")
