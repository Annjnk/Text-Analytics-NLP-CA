"""Final project: builds docs/final_numbers.md from the committed result files in dataset/final/, the way report_numbers.py builds
docs/report_numbers.md for CA1. Every number is read from a committed file and shown with that file as its source; nothing is
recomputed (the only arithmetic is counting the rows of excerpt_manifest.csv and of the changelog table where a count is shown).
Numbers from the first test run are marked "run 1, wrong labels, not the result" (amendment 9 in dataset/analysis/DECISIONS.md).

Run from the repository root:   python final_20_final_numbers.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

D = Path("dataset/final")
R1 = D / "test_run1_wrong_labels"
OUT = Path("docs/final_numbers.md")
RUN1 = "run 1, wrong labels, not the result"
FINAL, DEV_CAVEAT = "FINAL", "FINAL, with a caveat: dev was used to choose v2.0, so dev numbers are optimistic"
NUM = re.compile(r"[-+−]?\d+(?:\.\d+)?%?")
_missing = [str(p) for p in [D / f for f in ("excerpt_manifest.csv", "dev_labeller_agreement.md", "test_labeller_agreement.md",
            "ca1_error_summary.md", "dev_error_summary.md", "test_error_summary.md", "dev_v1_2_agreement.md", "dev_v2_0_agreement.md",
            "bert_v2_1_results.md", "bert_v2_1_vs_labellers.md", "test_scores.md", "test_scores_agreement.csv", "test_scores_comparisons.csv",
            "h3_before_after_v1_2.md", "h3_before_after_v2_0.md", "CHANGELOG_v2_0.md")]
            + [R1 / f for f in ("test_labeller_agreement.md", "test_error_summary.md", "test_scores.md", "test_scores_agreement.csv",
                                "test_scores_comparisons.csv")] if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found. Nothing written.")


# ---- Reading helpers -------------------------------------------------------------------------------------------------------
def text(p):
    return Path(p).read_text(encoding="utf-8")


def must(pattern, s, what=""):
    m = re.search(pattern, s, re.S)
    if not m:
        sys.exit(f"Stopped: '{pattern}' not found {what}. Nothing written.")
    return m.groups()


def md_tables(s):
    """Every markdown table in s, as DataFrames of strings."""
    out, cur = [], []
    for ln in s.splitlines() + [""]:
        if ln.startswith("|"):
            cur.append(ln)
        elif cur:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in cur]
            out.append(pd.DataFrame(rows[2:], columns=rows[0]))
            cur = []
    return out


def part(s, start, end=None):
    """The text of s from the line matching `start` up to the next line matching `end`."""
    a = re.search(start, s, re.M)
    if not a:
        sys.exit(f"Stopped: section '{start}' not found. Nothing written.")
    rest = s[a.end():]
    b = re.search(end, rest, re.M) if end else None
    return rest[:b.start()] if b else rest


def h1_numbers(s, where):
    """The H1 bullets written by final_10 / final_19 for one set of excerpts."""
    cov = must(r"cover \*\*(\d+) of (\d+)\*\* \(([\d.]+)%\)", s, where)
    nsw = must(r"no single word can fix: \*\*(\d+) of (\d+)\*\*", s, where)
    a = must(r"\(a\) removing one word, any word: (\d+)", s, where)
    b = must(r"\(b\) keeping only some of one word's hits: (\d+) \((\d+) not already covered by a\)", s, where)
    c2 = must(r"none rule with k = 2: (\d+) \(it would turn (\d+) right labels to none\)", s, where)
    c3 = must(r"none rule with k = 3: (\d+) \(it would turn (\d+) right labels to none\)", s, where)
    abc = must(r"types a to c: \*\*(\d+) of (\d+)\*\*", s, where)
    d = must(r"1: (\d+), 2: (\d+), 3 or more: (\d+), not possible \(final label none\): (\d+)", s, where)
    return {"wrong labels": cov[1], "strict: top 10 cover": f"{cov[0]} of {cov[1]} ({cov[2]}%)",
            "no single word fixes": f"{nsw[0]} of {nsw[1]}", "a: one word": a[0], "b: part of one word (beyond a)": f"{b[0]} ({b[1]})",
            "c: k = 2 (right labels lost)": f"{c2[0]} ({c2[1]})", "c: k = 3 (right labels lost)": f"{c3[0]} ({c3[1]})",
            "a to c": f"{abc[0]} of {abc[1]}", "d: hits needed 1 / 2 / 3+ / not possible": " / ".join(d)}


pct = lambda x: f"{100 * float(x):.1f}%"
k3 = lambda x: f"{float(x):.3f}"
sg = lambda x: f"{float(x):+.3f}"

# ---- Writing helpers -------------------------------------------------------------------------------------------------------
L, SECTIONS, N_VALUES = [], [], [0]


def H(level, title):
    L.extend(["", "#" * level + " " + title, ""])
    if level == 2:
        SECTIONS.append(title)


def T(title, df, labels, source, status, note=None):
    """A block: title, table, source and status. Numbers in the columns not in `labels` are counted as values."""
    df = df.astype(str)
    if status == RUN1:
        title += f" ({RUN1})"
    L.extend([f"**{title}**", "", "| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)])
    L.extend("| " + " | ".join(v.replace("|", "/") for v in r) + " |" for r in df.to_numpy())
    N_VALUES[0] += sum(len(NUM.findall(v)) for c in df.columns if c not in labels for v in df[c])
    L.extend(["", f"- Source: {source}", f"- Status: {status}"] + ([f"- Note: {note}"] if note else []) + [""])


def with_run1(df):
    return df.assign(run=RUN1)[["run"] + list(df.columns)]


L.extend(["# Final project numbers", "",
          "Every number the final-project paper needs, read from the committed result files in `dataset/final/`, each with the file it "
          "comes from. Generated by `final_20_final_numbers.py`; nothing is typed by hand except the notes, and nothing is recomputed. "
          "Numbers from the first test run, which used wrong final labels (amendment 9 in `dataset/analysis/DECISIONS.md`), are in "
          f"rows marked *{RUN1}*. The second test run is the result.", "",
          "**Status legend.** FINAL: read from a final result file. FINAL with a caveat: settled, but quote it with the caveat. "
          f"*{RUN1}*: kept for the record only.", "",
          "**Conventions.** Agreement and Cohen's kappa are against the final labels, labels = the six frames and none (`agreement.py`). "
          "Test comparisons: exact two-sided McNemar test and paired bootstrap 95% percentile intervals, 5,000 draws, seed 42 (item 4, "
          "amendment 8). H3 differences are chatbot minus news with 95% cluster-bootstrap intervals."])

# ==== 1. Design =============================================================================================================
H(2, "1. Design")
man = pd.read_csv(D / "excerpt_manifest.csv", keep_default_na=False)
ct = pd.crosstab(man["split"], man["source"], margins=True, margins_name="all").reindex(["dev", "test", "all"])
T("Excerpts by split and source", ct.reset_index().rename(columns={"split": "split"}), ["split"],
  "`dataset/final/excerpt_manifest.csv` (rows counted)", FINAL)
ct2 = pd.crosstab([man["source"], man["model_or_region"]], man["split"]).reset_index()
T("Excerpts by chatbot model or news region", ct2, ["source", "model_or_region"], "`dataset/final/excerpt_manifest.csv` (rows counted)", FINAL)

# ==== 2. Human-human agreement ==============================================================================================
H(2, "2. Human-human agreement before discussion (A vs B)")
dev_hh = text(D / "dev_labeller_agreement.md")
dsame = must(r"same label: final label by agreement \| (\d+) of (\d+) \(([\d.]+)%\)", dev_hh)
dkap = must(r"Cohen's kappa, A vs B \| ([\d.]+)", dev_hh)


def hh_rows(s):
    same = must(r"same label: final label by agreement \| (\d+) of (\d+) \(([\d.]+)%\)", s)
    rows = [{"scope": "all", "same label": f"{same[0]} of {same[1]}", "agreement": f"{same[2]}%",
             "kappa": must(r"Cohen's kappa, A vs B \| ([\d.]+)", s)[0]}]
    for src in ("chatbot", "news"):
        m = must(rf"{src}: same label, kappa \| (\d+) of (\d+), ([\d.]+)", s)
        rows.append({"scope": src, "same label": f"{m[0]} of {m[1]}", "agreement": "", "kappa": m[2]})
    return pd.DataFrame(rows)


T("Dev, 50 excerpts", pd.DataFrame([{"scope": "all", "same label": f"{dsame[0]} of {dsame[1]}", "agreement": f"{dsame[2]}%", "kappa": dkap[0]},
                                    {"scope": "chatbot, news", "same label": "not in a committed result file", "agreement": "", "kappa": ""}]),
  ["scope"], "`dataset/final/dev_labeller_agreement.md`", FINAL, "Checked by C against the dev discussion record (results freeze in DECISIONS.md).")
test_hh, r1_hh = text(D / "test_labeller_agreement.md"), text(R1 / "test_labeller_agreement.md")
T("Test, 100 excerpts", hh_rows(test_hh), ["scope"], "`dataset/final/test_labeller_agreement.md`", FINAL)
T("Test, 100 excerpts", with_run1(hh_rows(r1_hh)), ["run", "scope"], "`dataset/final/test_run1_wrong_labels/test_labeller_agreement.md`", RUN1,
  "Agreement after some labels had been changed following the discussion, not before it (amendment 9).")


def resolved(s):
    m = must(r"resolved by discussion \| (\d+) \|.*resolved by C \| (\d+) \|.*of the (\d+) disagreements\) \| (\d+) / (\d+) / (\d+)", s)
    return pd.DataFrame([{"disagreements": m[2], "resolved by discussion": m[0], "resolved by C": m[1],
                          "final = A / B / neither": f"{m[3]} / {m[4]} / {m[5]}"}])


T("Test: how the disagreements were resolved (amendment 6, item 3)", resolved(test_hh), [], "`dataset/final/test_labeller_agreement.md`", FINAL)
T("Test: how the disagreements were resolved", with_run1(resolved(r1_hh)), ["run"],
  "`dataset/final/test_run1_wrong_labels/test_labeller_agreement.md`", RUN1)

# ==== 3. CA1 error table ====================================================================================================
H(2, "3. CA1 error table (lexicon v1.2, CA1 validation sheet)")
ca1 = text(D / "ca1_error_summary.md")
sc = must(r"the (\d+) scored excerpts of the CA1 validation sheet \((\d+) chatbot, (\d+) news\)\. The dictionary's top frame differs from the human frame for \*\*(\d+)\*\*", ca1)
fix = must(r"one word's removal would fix: \*\*(\d+) of (\d+)\*\* \(ids ([\d, ]+)\)", ca1)
nsw = must(r"no single word can fix: \*\*(\d+) of (\d+)\*\*, of which (\d+) are none-cases", ca1)
cov = must(r"fix \(cover\) \*\*(\d+) of (\d+)\*\* wrong labels \((\d+)%\)", ca1)
T("Wrong labels and leave-one-word-out", pd.DataFrame([{
    "scored excerpts (chatbot / news)": f"{sc[0]} ({sc[1]} / {sc[2]})", "wrong labels": sc[3], "fixable by one word": f"{fix[0]} of {fix[1]}",
    "ids": fix[2], "no single word (none-cases)": f"{nsw[0]} of {nsw[1]} ({nsw[2]})", "top 10 words cover": f"{cov[0]} of {cov[1]} ({cov[2]}%)"}]),
  ["ids"], "`dataset/final/ca1_error_summary.md`", FINAL, "CA1 data, a warning and not a test of H1 (amendment 4).")
T("Error types", md_tables(ca1)[0], ["error type", "basis"], "`dataset/final/ca1_error_summary.md`", FINAL)

# ==== 4. Dev and test error tables, H1 coverage =============================================================================
H(2, "4. Dev and test error tables, and H1 coverage")
dev_e = text(D / "dev_error_summary.md")
T("Dev error types (lexicon v1.2, 50 excerpts, " + must(r"differs for \*\*(\d+)\*\*", dev_e)[0] + " wrong labels)",
  md_tables(dev_e)[0], ["error type", "basis"], "`dataset/final/dev_error_summary.md`", FINAL)
dev_h1 = pd.DataFrame([{"excerpts": "all 50 dev (the pre-registered test)", **h1_numbers(part(dev_e, r"^### All 50 dev", r"^### "), "dev all")},
                       {"excerpts": "28 labelled identically before discussion", **h1_numbers(part(dev_e, r"^### Sensitivity", r"^## "), "dev 28")}])
T("Dev H1 (lexicon v1.2)", dev_h1, ["excerpts"], "`dataset/final/dev_error_summary.md`", FINAL,
  "Strict coverage is the pre-registered H1 test (item 3, threshold 50%); a to d are exploratory (amendment 4, item 2).")


def test_error_blocks(s, src, status, mark):
    moves = md_tables(s)[0]
    types = md_tables(s)[1]
    rows = []
    for ver in ("v1.2", "v2.0"):
        sec = part(s, rf"^### {re.escape(ver)}$", r"^### v" if ver == "v1.2" else None)
        n_ag = must(r"#### The (\d+) excerpts A and B", sec)[0]
        rows.append({"version": ver, "excerpts": "all 100 test", **h1_numbers(part(sec, r"^#### All 100", r"^#### "), f"{src} {ver}")})
        rows.append({"version": ver, "excerpts": f"{n_ag} labelled identically before discussion",
                     **h1_numbers(part(sec, r"^#### The \d+ excerpts", r"^#### "), f"{src} {ver} agreed")})
    h1 = pd.DataFrame(rows)
    f = with_run1 if mark else (lambda x: x)
    lab = ["run"] if mark else []
    T("Test wrong labels and how they moved from v1.2 to v2.0", f(moves), lab + ["version"], f"`{src}`", status)
    kind = ("rule types; judge = no rule applies, not judged" if "judge" in set(types["error type"])
            else "rule types, and the judged type from `test_judged_types.csv` where no rule applies")
    T(f"Test error types ({kind})", f(types), lab + ["error type"], f"`{src}`", status)
    T("Test H1 numbers (descriptive only)", f(h1), lab + ["version", "excerpts"], f"`{src}`", status,
      "H1 is judged on dev; on test these numbers are descriptive.")
    return h1


test_h1 = test_error_blocks(text(D / "test_error_summary.md"), "dataset/final/test_error_summary.md", FINAL, False)
r1_h1 = test_error_blocks(text(R1 / "test_error_summary.md"), "dataset/final/test_run1_wrong_labels/test_error_summary.md", RUN1, True)
cov_rows = [{"set": "CA1 validation, v1.2", "top 10 cover": f"{cov[0]} of {cov[1]} ({cov[2]}%)", "source": "`ca1_error_summary.md`"},
            {"set": "dev, v1.2 (the H1 test)", "top 10 cover": dev_h1.loc[0, "strict: top 10 cover"], "source": "`dev_error_summary.md`"}]
for h, name, src in ((test_h1, "test", "`test_error_summary.md`"), (r1_h1, f"test, {RUN1}", "`test_run1_wrong_labels/test_error_summary.md`")):
    for ver in ("v1.2", "v2.0"):
        cov_rows.append({"set": f"{name}, {ver}", "top 10 cover": h[(h["version"] == ver) & (h["excerpts"] == "all 100 test")]["strict: top 10 cover"].iloc[0],
                         "source": src})
T("H1 strict coverage on CA1, dev and test (threshold 50%)", pd.DataFrame(cov_rows), ["set", "source"], "as in the table (all in `dataset/final/`)",
  "FINAL; the run-1 rows are marked")

# ==== 5. Agreement and kappa: v1.2, v2.0, v2.1 =============================================================================
H(2, "5. Dictionary against the final labels: v1.2, v2.0 and v2.1")
d12, d20, bert = md_tables(text(D / "dev_v1_2_agreement.md"))[0], md_tables(text(D / "dev_v2_0_agreement.md"))[0], text(D / "bert_v2_1_results.md")
rows = [{"version": "v1.2", "scope": r["scope"], "n": r["n"], "same label": r["same label"], "agreement": r["agreement"], "kappa": r["kappa"],
         "source": "`dev_v1_2_agreement.md`"} for _, r in d12.iterrows()]
rows += [{"version": r["lexicon"], "scope": r["scope"], "n": r["n"], "same label": r["same label"], "agreement": r["agreement"], "kappa": r["kappa"],
          "source": "`dev_v2_0_agreement.md`"} for _, r in d20[d20["lexicon"] == "v2.0"].iterrows()]
bdev = md_tables(bert)[2]
rows += [{"version": "v2.1", "scope": "all dev excerpts", "n": "50", "same label": r["same label (of 50)"], "agreement": r["agreement"], "kappa": r["kappa"],
          "source": "`bert_v2_1_results.md`"} for _, r in bdev[bdev["lexicon"] == "v2.1"].iterrows()]
T("Dev, 50 excerpts", pd.DataFrame(rows), ["version", "scope", "source"], "as in the table (all in `dataset/final/`)", DEV_CAVEAT)
ch20 = must(r"Labels changed: (\d+) \(fixed (\d+), broken (\d+), wrong both times (\d+)\)", text(D / "dev_v2_0_agreement.md"))
ch21 = must(r"Labels changed: (\d+)\.", bert)
T("Dev: labels changed", pd.DataFrame([{"comparison": "v2.0 vs v1.2", "changed": ch20[0], "became right": ch20[1], "became wrong": ch20[2],
                                        "wrong both": ch20[3], "source": "`dev_v2_0_agreement.md`"},
                                       {"comparison": "v2.1 vs v2.0", "changed": ch21[0], "became right": "", "became wrong": "", "wrong both": "",
                                        "source": "`bert_v2_1_results.md`"}]),
  ["comparison", "source"], "as in the table", DEV_CAVEAT, "No McNemar test or bootstrap interval on dev is in a committed result file.")


def test_agreement(path, mark):
    a = pd.read_csv(path, keep_default_na=False, dtype=str)
    a = a[a["version"].isin(["v1.2", "v2.0", "v2.1"])]
    df = pd.DataFrame({"version": a["version"], "scope": a["scope"], "n": a["n"], "same label": a["same_label"],
                       "agreement": a["agreement"].map(pct), "kappa": a["kappa"].map(k3)})
    return with_run1(df) if mark else df


def comparisons(path, mark):
    c = pd.read_csv(path, keep_default_na=False, dtype=str)
    df = pd.DataFrame({"comparison": c["comparison"], "n": c["n"], "changed": c["labels_changed"], "became right": c["became_right"],
                       "became wrong": c["became_wrong"], "wrong both": c["wrong_both_times"],
                       "McNemar p": c["mcnemar_exact_p"].map(lambda x: f"{float(x):.4f}"),
                       "agreement": [f"{pct(o)} -> {pct(n)}" for o, n in zip(c["agreement_old"], c["agreement_new"])],
                       "agreement diff [95%]": [f"{sg(e)} [{sg(l)}, {sg(h)}]" for e, l, h in zip(c["agreement_diff"], c["agreement_diff_lo"], c["agreement_diff_hi"])],
                       "kappa": [f"{k3(o)} -> {k3(n)}" for o, n in zip(c["kappa_old"], c["kappa_new"])],
                       "kappa diff [95%]": [f"{sg(e)} [{sg(l)}, {sg(h)}]" for e, l, h in zip(c["kappa_diff"], c["kappa_diff_lo"], c["kappa_diff_hi"])],
                       "kappa draws skipped": c["kappa_draws_skipped"]})
    return with_run1(df) if mark else df


T("Test, 100 excerpts", test_agreement(D / "test_scores_agreement.csv", False), ["version", "scope"], "`dataset/final/test_scores_agreement.csv`", FINAL)
T("Test comparisons (v2.0 vs v1.2 is H2, item 4; v2.1 vs v2.0 by extension, amendment 8)", comparisons(D / "test_scores_comparisons.csv", False),
  ["comparison"], "`dataset/final/test_scores_comparisons.csv`", FINAL)
T("Test, 100 excerpts", test_agreement(R1 / "test_scores_agreement.csv", True), ["run", "version", "scope"],
  "`dataset/final/test_run1_wrong_labels/test_scores_agreement.csv`", RUN1)
T("Test comparisons", comparisons(R1 / "test_scores_comparisons.csv", True), ["run", "comparison"],
  "`dataset/final/test_run1_wrong_labels/test_scores_comparisons.csv`", RUN1)

# ==== 6. Ablation ===========================================================================================================
H(2, "6. Ablation on test (descriptive only)")
desc = md_tables(text(D / "test_scores.md"))
desc = next(t for t in desc if "column" in t.columns)
desc = dict(zip(desc["column"], desc["lexicon"]))


def ablation(path, mark):
    a = pd.read_csv(path, keep_default_na=False, dtype=str)
    a = a[a["scope"].isin(["all", "human chose a frame"])]
    df = pd.DataFrame({"lexicon": a["version"].map(desc), "column": a["version"], "scope": a["scope"], "n": a["n"], "same label": a["same_label"],
                       "agreement": a["agreement"].map(pct), "kappa": a["kappa"].map(k3)})
    df = df.set_index("column").loc[list(desc)].reset_index()[["lexicon", "column", "scope", "n", "same label", "agreement", "kappa"]]
    return with_run1(df) if mark else df


T("Each v2.0 change on its own", ablation(D / "test_scores_agreement.csv", False), ["lexicon", "column", "scope"],
  "`dataset/final/test_scores_agreement.csv` (descriptions from `test_scores.md`)", FINAL,
  "v2.0 with add legal switched off is the same lexicon as v1.2 with only the ambiguous-word fixes.")
T("Each v2.0 change on its own", ablation(R1 / "test_scores_agreement.csv", True), ["run", "lexicon", "column", "scope"],
  "`dataset/final/test_run1_wrong_labels/test_scores_agreement.csv`", RUN1)

# ==== 7. BERT check =========================================================================================================
H(2, "7. BERT check on the hard words (v2.1)")
bt = md_tables(bert)
T("C vs B on the 70 shared lines", bt[0], ["word"], "`dataset/final/bert_v2_1_results.md`", FINAL)
T("Cross-validation per word, against C's labels (keep all = v2.0)", bt[1], ["word", "note"], "`dataset/final/bert_v2_1_results.md`", FINAL,
  "Folds grouped by question for chatbot lines and by document for news lines (amendment 7).")
hd = must(r"Hard-word hits in dev: (\d+); dropped by the classifiers: (\d+)", bert)
ht = must(r"v2\.1: (\d+) hard-word hits, (\d+) dropped", text(D / "test_scores.md"))
h1t = must(r"v2\.1: (\d+) hard-word hits, (\d+) dropped", text(R1 / "test_scores.md"))
T("Hard-word hits and drops", pd.DataFrame([{"set": "dev", "hard-word hits": hd[0], "dropped": hd[1], "source": "`bert_v2_1_results.md`"},
                                            {"set": "test", "hard-word hits": ht[0], "dropped": ht[1], "source": "`test_scores.md`"},
                                            {"set": f"test, {RUN1}", "hard-word hits": h1t[0], "dropped": h1t[1],
                                             "source": "`test_run1_wrong_labels/test_scores.md`"}]),
  ["set", "source"], "as in the table", "FINAL; the run-1 row is marked", "The hits and drops do not depend on the labels, so both runs give the same.")
T("BERT and keep every hit against each labeller, on the 70 lines labelled by both C and B", md_tables(text(D / "bert_v2_1_vs_labellers.md"))[0],
  ["word"], "`dataset/final/bert_v2_1_vs_labellers.md`", FINAL,
  "BERT: out-of-fold predictions of the F14 cross-validation (same configuration and seed; classifiers trained on C's labels). "
  "The file was added after the results freeze and reproduces numbers reported before it (DECISIONS.md, results freeze).")

# ==== 8. H3 =================================================================================================================
H(2, "8. H3: CA1 findings rescored with v1.2 and v2.0")
h12, h20 = md_tables(text(D / "h3_before_after_v1_2.md")), md_tables(text(D / "h3_before_after_v2_0.md"))
m = h12[0].merge(h20[0], on="result", suffixes=(" (v1.2)", " (v2.0)"))
assert (m["CA1 (v1.2) (v1.2)"] == m["CA1 (v1.2) (v2.0)"]).all()
T("Before and after", pd.DataFrame({"result": m["result"], "CA1": m["CA1 (v1.2) (v1.2)"], "rerun, v1.2": m["this run (v1.2)"],
                                    "verdict, v1.2": m["verdict (v1.2)"], "v2.0": m["this run (v2.0)"], "verdict, v2.0": m["verdict (v2.0)"]}),
  ["result", "verdict, v1.2", "verdict, v2.0"], "`dataset/final/h3_before_after_v1_2.md`, `h3_before_after_v2_0.md`", FINAL,
  "The v1.2 rerun reproduces CA1. The corpus also holds the documents used to choose the v2.0 fixes (a limitation stated in the files). "
  "All six frames are in `h3_composition_v1_2.csv` and `h3_composition_v2_0.csv`.")
g = h12[1].merge(h20[1], on="group", suffixes=(" (v1.2)", " (v2.0)"))
T("Governance gap without the 9 filter-overlap terms (CA1 value pooled +0.079)", g.rename(columns={
    "governance share gap (v1.2)": "v1.2", "governance share gap (v2.0)": "v2.0"}), ["group"],
  "`dataset/final/h3_before_after_v1_2.md`, `h3_before_after_v2_0.md`", FINAL)

# ==== 9. Changelog ==========================================================================================================
H(2, "9. Lexicon v2.0 changelog")
cl = text(D / "CHANGELOG_v2_0.md")
c = must(r"v1\.2: (\d+) terms, (\d+) ambiguous\. v2\.0: (\d+) terms, (\d+) ambiguous, none rule k = (\d+)\.", cl)
T("Size", pd.DataFrame([{"lexicon": "v1.2", "terms": c[0], "ambiguous": c[1], "none rule k": "not set"},
                        {"lexicon": "v2.0", "terms": c[2], "ambiguous": c[3], "none rule k": c[4]}]), ["lexicon"],
  "`dataset/final/CHANGELOG_v2_0.md`", FINAL, "v1.2 has no none rule setting; the CA1 rule is k = 1 in amendment 4(c).")
acts = md_tables(cl)[0]["action"].value_counts().reindex(["drop", "phrase", "move", "add", "none_rule", "keep"], fill_value=0)
T("Decisions by action", acts.rename("decisions").reset_index().rename(columns={"index": "action"}), ["action"],
  "`dataset/final/CHANGELOG_v2_0.md` (table rows counted)", FINAL)

# ==== 10. Both test runs ====================================================================================================
H(2, "10. The two test runs side by side")


def runs_row(measure, run2, run1):
    return {"measure": measure, "run 2 (the result)": run2, f"{RUN1}": run1}


a2 = pd.read_csv(D / "test_scores_agreement.csv", keep_default_na=False, dtype=str).set_index(["version", "scope"])
a1 = pd.read_csv(R1 / "test_scores_agreement.csv", keep_default_na=False, dtype=str).set_index(["version", "scope"])
c2 = pd.read_csv(D / "test_scores_comparisons.csv", keep_default_na=False, dtype=str).set_index("comparison")
c1 = pd.read_csv(R1 / "test_scores_comparisons.csv", keep_default_na=False, dtype=str).set_index("comparison")
hh2, hh1 = hh_rows(test_hh).iloc[0], hh_rows(r1_hh).iloc[0]
rows = [runs_row("human-human, same label and kappa", f"{hh2['same label']}, {hh2['kappa']}", f"{hh1['same label']}, {hh1['kappa']}")]
for v in ("v1.2", "v2.0", "v2.1"):
    rows.append(runs_row(f"{v}, same label of 100 and kappa", f"{a2.loc[(v, 'all'), 'same_label']}, {k3(a2.loc[(v, 'all'), 'kappa'])}",
                         f"{a1.loc[(v, 'all'), 'same_label']}, {k3(a1.loc[(v, 'all'), 'kappa'])}"))
for cmp_ in ("v2.0 vs v1.2", "v2.1 vs v2.0"):
    for col, name in (("agreement", "agreement diff"), ("kappa", "kappa diff")):
        rows.append(runs_row(f"{cmp_}, {name} [95%]",
                             *[f"{sg(x.loc[cmp_, col + '_diff'])} [{sg(x.loc[cmp_, col + '_diff_lo'])}, {sg(x.loc[cmp_, col + '_diff_hi'])}]" for x in (c2, c1)]))
    rows.append(runs_row(f"{cmp_}, McNemar p", *[f"{float(x.loc[cmp_, 'mcnemar_exact_p']):.4f}" for x in (c2, c1)]))
for ver in ("v1.2", "v2.0"):
    rows.append(runs_row(f"{ver}, wrong labels; strict top-10 coverage (descriptive)",
                         *[f"{h[(h['version'] == ver) & (h['excerpts'] == 'all 100 test')]['wrong labels'].iloc[0]}; "
                           f"{h[(h['version'] == ver) & (h['excerpts'] == 'all 100 test')]['strict: top 10 cover'].iloc[0]}" for h in (test_h1, r1_h1)]))
T("Main test numbers in both runs", pd.DataFrame(rows), ["measure"],
  "`dataset/final/test_*` (run 2) and `dataset/final/test_run1_wrong_labels/test_*` (run 1)", f"FINAL for run 2; the run-1 column is {RUN1}")

L.extend(["", f"*{len(SECTIONS)} sections, {N_VALUES[0]} values.*", ""])
OUT.parent.mkdir(exist_ok=True)
OUT.write_text("\n".join(L).lstrip("\n") + "\n", encoding="utf-8")
print("sections:")
for s in SECTIONS:
    print(f"  {s}")
print(f"values: {N_VALUES[0]}")
print(f"written: {OUT}")
