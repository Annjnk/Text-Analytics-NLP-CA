"""Final project, test set: lexicon v1.2, v2.0 and v2.1 against the test final labels (H2), with the ablation.

Run from the repository root:
    python final_16_score_test.py --dry-run [--out-dir DIR]   check the code on the 50 dev excerpts; reads no test file and,
                                                              without --out-dir, writes nothing
    python final_16_score_test.py --unlock                    score the 100 test excerpts (once: refuses if the outputs exist)

Applies pre-registration items 1 to 8 and amendments 3, 5, 6 and 7 in dataset/analysis/DECISIONS.md; no rule, setting or label is
chosen here. Never reads data/final_sheet_key.csv.

Versions, each on the exact excerpt text (checked against the SHA-256 in dataset/final/excerpt_manifest.csv):
    v1.2  the CA1 lexicon (config.json lexicon_json), none rule k = 1 (item 5; amendment 4(c): "k = 1 is the CA1 rule")
    v2.0  dataset/frames/frame_keywords_v2_0.json, its none_min_hits (= 1)
    v2.1  v21.label_texts: v2.0 with the five hard-word classifiers
Same definitions as CA1 and the dev scripts: agreement.py, labels = the six frames and none, ties to the first frame in lexicon
order (item 2), "skip" is missing in the scoring and counted (amendment 5, item 4).

Reported:
 1. Agreement and Cohen's kappa of each version against final_label, on all excerpts and on the excerpts whose final label is a
    frame (item 5); without flagged excerpts if any is flagged (amendment 5, item 4).
 2. Labels changed v1.2 -> v2.0 and v2.0 -> v2.1: how many became right, became wrong, or were wrong both times (item 4).
 3. For v2.0 vs v1.2 (H2, item 4) and v2.1 vs v2.0 (same settings): exact two-sided McNemar test on the discordant excerpts, and
    the paired bootstrap 95% percentile interval of the difference in agreement and in kappa, resampling excerpts, 5,000 draws,
    seed 42 (item 4). Draws as in CA1 (notebook 05, final_15): default_rng(seed).integers(0, n, (draws, n)). Both comparisons
    use the same draws. On all scored excerpts only. A draw in which the kappa of either version is undefined is skipped in the
    kappa interval, and the number skipped is reported (amendment 8).
 4. Descriptive only: chatbots and news separately (source in excerpt_manifest.csv) and per-label precision and recall.
 5. Human-human kappa (A vs B before discussion, amendment 5, item 3) recomputed from the two original sheets; it must equal the
    labeller-agreement record. Counts by resolved_by and by final = A / B / neither (amendment 6, item 3).
 6. Ablation, descriptive: v1.2; v1.2 + only the governance fix (add "legal"); v1.2 + only the ambiguous-word fixes (drop
    "potential" and "industry"); v2.0; v2.1; and v2.0 with each of its three changes switched off alone.

Guards (--unlock): the tags lexicon-v2.0 and v2.1-classifiers exist; the lexicon v2.0, bert_setup.json and the classifiers have the
SHA-256 in dataset/final/v2_1_freeze.md, on disk and at the tags (JSON hashed with CRLF read as LF); the lexicons, classifiers,
bert_setup.json, v21.py, framescore.py, agreement.py and this script are tracked, have no uncommitted change, and (except this
script) equal their version at tag v2.1-classifiers. The dry run checks the same and reports the uncommitted files instead of
stopping. Prints the commit hash.

Outputs (--unlock), dataset/final/, ids, labels, words and numbers only:
    test_scores.md, test_scores_agreement.csv, test_scores_comparisons.csv, test_scores_per_label.csv, test_scores_by_excerpt.csv
Nothing is written unless the whole run completes and no word 5-gram of any scored excerpt appears in any output.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

import v21
from agreement import agreement_report, cohen_kappa, per_class_report
from framescore import Lexicon, build_matcher, count_vector, find_hits, top_frame

# ---- Settings, all from DECISIONS.md --------------------------------------------------------------------------------------
N_BOOT, SEED = 5000, 42        # item 4: "Paired bootstrap resampling excerpts, 5,000 draws, seed 42, percentile 95% interval"
NONE_K_V12 = 1                 # item 5 and amendment 4(c): none only when an excerpt has no hit (the CA1 rule)

# ---- Files -----------------------------------------------------------------------------------------------------------------
SCRIPT = Path("final_16_score_test.py")
CFG = json.load(open("config.json"))
FINAL = Path("dataset/final")
V12_FILE = Path(CFG["lexicon_json"])
V20_FILE = v21.V20_FILE
MODELS_FILE = v21.MODELS_FILE
SETUP_FILE = v21.SETUP_FILE
FREEZE_MD = FINAL / "v2_1_freeze.md"
MANIFEST = FINAL / "excerpt_manifest.csv"
TAG_V20, TAG_V21 = "lexicon-v2.0", "v2.1-classifiers"
FROZEN = [(V20_FILE, "LF line endings", [TAG_V20, TAG_V21]),
          (SETUP_FILE, "LF line endings", [TAG_V21]),
          (MODELS_FILE, "raw bytes", [TAG_V21])]
AT_TAG = [V12_FILE, V20_FILE, MODELS_FILE, SETUP_FILE, Path("v21.py"), Path("framescore.py"), Path("agreement.py")]
GUARDED = AT_TAG + [SCRIPT]
SETS = {
    "test": {"split": "test", "n": 100, "blank": Path("data/final_sheet_test_blank.csv"), "labels": Path("data/test_final_labels.csv"),
             "sheets": {"A": Path("data/final_sheet_test_uuga.csv"), "B": Path("data/final_sheet_test_anujin.csv")},
             "hh_md": FINAL / "test_labeller_agreement.md", "prefix": "test_scores"},
    "dev": {"split": "dev", "n": 50, "blank": Path("data/final_sheet_dev_blank.csv"), "labels": Path("data/dev_final_labels.csv"),
            "sheets": {"A": Path("data/final_sheet_dev_uuga.csv"), "B": Path("data/final_sheet_dev_anujin.csv")},
            "hh_md": FINAL / "dev_labeller_agreement.md", "prefix": "dev_dry_run_scores"},
}
EXPECTED_DEV = {"v1.2": (27, "0.406"), "v2.0": (29, "0.457"), "v2.1": (30, "0.483")}   # final_12 and final_14 on dev

# ---- Command line ----------------------------------------------------------------------------------------------------------
parser = argparse.ArgumentParser(description="Score the test excerpts with v1.2, v2.0 and v2.1 (H2).")
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--unlock", action="store_true", help="score the 100 test excerpts")
mode.add_argument("--dry-run", action="store_true", help="run on the 50 dev excerpts instead; no test file is read")
parser.add_argument("--out-dir", type=Path, help="dry run only: write the dev outputs to this folder (default: write nothing)")
args = parser.parse_args()
if not (args.unlock or args.dry_run):
    sys.exit("Stopped: the test set is scored only with --unlock (use --dry-run to check the code on dev). Nothing was read.")
if args.out_dir and not args.dry_run:
    sys.exit("Stopped: --out-dir is for --dry-run only; the test outputs go to dataset/final/. Nothing was read.")
S = SETS["dev" if args.dry_run else "test"]
OUT_DIR = args.out_dir if args.dry_run else FINAL
OUT_NAMES = [f"{S['prefix']}{s}" for s in (".md", "_agreement.csv", "_comparisons.csv", "_per_label.csv", "_by_excerpt.csv")]


# ---- Guards ----------------------------------------------------------------------------------------------------------------
def git(*a, binary=False):
    r = subprocess.run(["git", *a], capture_output=True)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.decode().strip()}")
    return r.stdout if binary else r.stdout.decode().strip()


def digest(data, kind):
    return hashlib.sha256(data.replace(b"\r\n", b"\n") if kind == "LF line endings" else data).hexdigest()


def frozen_hash(path, kind):
    m = re.search(r"\| `" + re.escape(path.as_posix()) + r"` \|\s*\n\| SHA-256 \(([^)]*)\) \| `([0-9a-f]{64})`",
                  FREEZE_MD.read_text(encoding="utf-8"))
    if not m or m.group(1) != kind:
        sys.exit(f"Stopped: no SHA-256 ({kind}) for {path} in {FREEZE_MD}. Nothing was scored.")
    return m.group(2)


problems = []
if not FREEZE_MD.exists():
    sys.exit(f"Stopped: {FREEZE_MD} not found. Nothing was scored.")
tags = {t: subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/tags/{t}"], capture_output=True).returncode == 0
        for t in (TAG_V20, TAG_V21)}
problems += [f"git tag {t} not found" for t, ok in tags.items() if not ok]
for path, kind, at_tags in FROZEN:
    want = frozen_hash(path, kind)
    if not path.exists() or digest(path.read_bytes(), kind) != want:
        problems.append(f"{path} does not have the SHA-256 in {FREEZE_MD.name} ({want[:12]}...)")
    for t in at_tags:
        if tags[t] and digest(git("show", f"{t}:{path.as_posix()}", binary=True), kind) != want:
            problems.append(f"{path} at tag {t} does not have the SHA-256 in {FREEZE_MD.name}")
if tags[TAG_V21]:
    changed = git("diff", "--name-only", TAG_V21, "--", *[p.as_posix() for p in AT_TAG])
    problems += [f"{p} differs from its version at tag {TAG_V21}" for p in changed.splitlines()]
untracked = [p.as_posix() for p in GUARDED if not git("ls-files", "--", p.as_posix())]
dirty = [l for l in git("status", "--porcelain", "--", *[p.as_posix() for p in GUARDED]).splitlines()
         if l[3:] not in untracked]
uncommitted = [f"{p} is not committed" for p in untracked] + [f"uncommitted change: {l}" for l in dirty]
if args.unlock:
    problems += uncommitted
if problems:
    sys.exit("Stopped, nothing was scored:\n  " + "\n  ".join(problems))
HEAD = git("rev-parse", "HEAD")
SCRIPT_COMMIT = git("log", "-1", "--format=%H", "--", SCRIPT.as_posix()) if SCRIPT.as_posix() not in untracked else ""
COMMIT_LINE = (f"HEAD {HEAD}; {SCRIPT} last committed in {SCRIPT_COMMIT or '(not committed)'}"
               + (" (uncommitted changes: " + "; ".join(uncommitted) + ")" if uncommitted else ""))

if args.unlock:
    existing = [n for n in OUT_NAMES if (OUT_DIR / n).exists()]
    if existing:
        sys.exit(f"Stopped: {', '.join(existing)} already exist in {OUT_DIR}; the test set is scored once. Nothing was scored.")
_missing = [str(p) for p in (S["blank"], S["labels"], *S["sheets"].values(), S["hh_md"], MANIFEST, V12_FILE) if not p.exists()]
if _missing:
    sys.exit("Stopped: " + ", ".join(_missing) + " not found. Nothing was scored.")

# ---- Lexicons and the three changes of v2.0 --------------------------------------------------------------------------------
V12, V20 = Lexicon(V12_FILE), Lexicon(V20_FILE)
assert V12.version == "1.2" and V20.version == "2.0" and V20.frames == V12.frames
assert V20.raw["signed_off"] and V20.none_min_hits == 1
F = V12.frames
LABELS = F + ["none"]
CHANGES = {"drop potential": ("drop", "innovation_opportunity", "potential"),
           "drop industry": ("drop", "economy_labour", "industry"),
           "add legal": ("add", "regulation_governance", "legal")}
# the word changes of v2.0; its none_rule decision keeps the CA1 rule k = 1 (none_min_hits, asserted above)
assert [(c["action"], c["frame"], c["term"]) for c in V20.raw["changes_v2_0"]
        if c["action"] not in ("keep", "none_rule")] == list(CHANGES.values())


def variant_frames(on):
    """v1.2 with the named v2.0 changes switched on (drops first, then the addition at the end of its frame, as in v2.0)."""
    fr = {f: list(t) for f, t in V12.raw["frames"].items()}
    for name in sorted(on, key=list(CHANGES).index):
        action, frame, term = CHANGES[name]
        if action == "drop":
            assert term in fr[frame]
            fr[frame] = [t for t in fr[frame] if t != term]
        else:
            assert term not in fr[frame]
            fr[frame].append(term)
    return fr


assert variant_frames(set(CHANGES)) == V20.raw["frames"], "v2.0 differs from v1.2 by more than its three changes"
VARIANTS = {   # column name: (description, changes switched on; None = v2.1)
    "v1.2": ("v1.2", set()),
    "v1.2+legal": ("v1.2 + only the governance fix (add legal)", {"add legal"}),
    "v1.2-potential-industry": ("v1.2 + only the ambiguous-word fixes (drop potential, industry)", {"drop potential", "drop industry"}),
    "v2.0": ("v2.0", set(CHANGES)),
    "v2.1": ("v2.1 (v2.0 + the hard-word classifiers)", None),
    "v2.0+potential": ("v2.0 with drop potential switched off", {"drop industry", "add legal"}),
    "v2.0+industry": ("v2.0 with drop industry switched off", {"drop potential", "add legal"}),
    "v2.0-legal": ("v2.0 with add legal switched off", {"drop potential", "drop industry"}),
}
MAIN = ["v1.2", "v2.0", "v2.1"]

# ---- Excerpts and labels ---------------------------------------------------------------------------------------------------
man = pd.read_csv(MANIFEST, keep_default_na=False).set_index("label_id")


def read_sheet(path):
    s = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    s = s[s["label_id"].str.strip() != "0"].copy()        # row 0 is the instructions row
    s["label_id"] = s["label_id"].astype(int)
    assert s["label_id"].is_unique, f"duplicate label_id in {path}"
    return s.set_index("label_id")


blank = read_sheet(S["blank"])["text"]
ids = list(blank.index)
assert len(ids) == S["n"] and set(ids) == set(man.index[man["split"] == S["split"]]), f"{S['blank']} is not the {S['split']} set"
assert all(hashlib.sha256(t.encode("utf-8")).hexdigest() == man.loc[i, "sha256"] for i, t in blank.items()), \
    "excerpt text differs from the SHA-256 in the manifest"

lab = pd.read_csv(S["labels"], keep_default_na=False, dtype=str, encoding="utf-8-sig")
lab["label_id"] = lab["label_id"].astype(int)
assert list(lab.columns) == ["label_id", "text", "label_A", "label_B", "final_label", "resolved_by"]
lab = lab.set_index("label_id")
assert lab.index.is_unique and set(lab.index) == set(ids), f"{S['labels']} does not have the ids of {S['blank']}"
d = pd.DataFrame({"label_id": ids, "text": blank.to_numpy()})
d = d.join(lab[["text", "label_A", "label_B", "final_label", "resolved_by"]].rename(columns={"text": "text_labels"}), on="label_id")
assert (d["text"] == d["text_labels"]).all(), f"the text in {S['labels']} differs from {S['blank']}"
assert d["final_label"].isin(LABELS + ["skip"]).all() and d["resolved_by"].isin(["agreement", "discussion", "C"]).all()
assert ((d["label_A"] == d["label_B"]) == (d["resolved_by"] == "agreement")).all()
assert (d.loc[d["resolved_by"] == "agreement", "final_label"] == d.loc[d["resolved_by"] == "agreement", "label_A"]).all()
d["source"] = d["label_id"].map(man["source"])
assert d["source"].isin(["chatbot", "news"]).all()

flagged, has_notes = set(), False
for who, path in S["sheets"].items():          # the original sheets, labels before any discussion
    s = read_sheet(path)
    assert set(s.index) == set(ids), f"{path} does not have the ids of {S['blank']}"
    assert (s.loc[ids, "text"].to_numpy() == d["text"].to_numpy()).all(), f"the text in {path} differs from {S['blank']}"
    assert (s.loc[ids, "human_frame"].str.strip().to_numpy() == d[f"label_{who}"].to_numpy()).all(), \
        f"label_{who} in {S['labels']} differs from {path}"
    if "notes" in s.columns:                   # amendment 5, item 4: an excerpt id noted in the notes column is flagged
        has_notes = True
        flagged |= set(s.index[s["notes"].str.strip() != ""])

# ---- Human-human kappa before discussion (amendment 5, item 3) -------------------------------------------------------------
both = (d["label_A"] != "skip") & (d["label_B"] != "skip")


def hh_of(mask):
    sub = d[both & mask]
    r = agreement_report(sub["label_A"].to_numpy(), sub["label_B"].to_numpy(), LABELS)
    return {"n": r["n"], "same": int((sub["label_A"] == sub["label_B"]).sum()), "kappa": r["kappa"]}


HH = {"all": hh_of(d["label_id"] > 0), "chatbot": hh_of(d["source"] == "chatbot"), "news": hh_of(d["source"] == "news")}
hh_md = S["hh_md"].read_text(encoding="utf-8")
md_kappa = re.search(r"\| Cohen's kappa, A vs B \| ([0-9.]+) \|", hh_md).group(1)
md_same = re.search(r"\| same label: final label by agreement \| (\d+) of (\d+)", hh_md)
assert (f"{HH['all']['kappa']:.3f}", HH["all"]["same"], HH["all"]["n"]) == (md_kappa, int(md_same.group(1)), int(md_same.group(2))), \
    f"human-human agreement differs from {S['hh_md']}"
for src in ("chatbot", "news"):                # the test record also gives them per source
    m = re.search(rf"\| {src}: same label, kappa \| (\d+) of (\d+), ([0-9.]+) \|", hh_md)
    if m:
        assert (HH[src]["same"], HH[src]["n"], f"{HH[src]['kappa']:.3f}") == (int(m.group(1)), int(m.group(2)), m.group(3)), \
            f"human-human agreement for {src} differs from {S['hh_md']}"

# ---- The dictionary on the exact excerpt text ------------------------------------------------------------------------------
texts = d["text"].tolist()
official = {
    "v1.2": [top_frame(count_vector(h, F), F, NONE_K_V12) for h in find_hits(texts, V12.matcher, V12.owner)],
    "v2.0": [top_frame(count_vector(h, F), F, V20.none_min_hits) for h in find_hits(texts, V20.matcher, V20.owner)],
}
for col, (_, on) in VARIANTS.items():
    if on is None:
        d[col], N_DROPPED, N_HARD = v21.label_texts(texts, return_drops=True)
    else:
        matcher, owner = build_matcher(variant_frames(on))
        d[col] = [top_frame(count_vector(h, F), F, 1) for h in find_hits(texts, matcher, owner)]
assert d["v1.2"].tolist() == official["v1.2"] and d["v2.0"].tolist() == official["v2.0"]
assert d["v2.0-legal"].tolist() == d["v1.2-potential-industry"].tolist()      # the same lexicon, built two ways

# ---- Metrics ---------------------------------------------------------------------------------------------------------------
scored = d["final_label"] != "skip"                    # amendment 5, item 4: skipped excerpts are missing in the scoring
N_SKIPPED = int((~scored).sum())
SCOPES = {"all": scored, "human chose a frame": scored & (d["final_label"] != "none"),
          "chatbot": scored & (d["source"] == "chatbot"), "news": scored & (d["source"] == "news")}
if flagged:
    SCOPES["without flagged"] = scored & ~d["label_id"].isin(flagged)

agree_rows = []
for col in VARIANTS:
    for scope, mask in SCOPES.items():
        sub = d[mask]
        r = agreement_report(sub["final_label"].to_numpy(), sub[col].to_numpy(), LABELS)
        agree_rows.append({"version": col, "scope": scope, "n": r["n"], "same_label": int((sub["final_label"] == sub[col]).sum()),
                           "agreement": round(r["accuracy"], 4), "kappa": round(r["kappa"], 4)})
agree = pd.DataFrame(agree_rows)
A = {(r.version, r.scope): r for r in agree.itertuples()}

ds = d[scored].reset_index(drop=True)
y = ds["final_label"].to_numpy()
n = len(ds)


def compare(old, new):
    """Changed labels, exact two-sided McNemar test and paired percentile bootstrap (item 4)."""
    o, w = ds[old].to_numpy(), ds[new].to_numpy()
    o_ok, w_ok = o == y, w == y
    changed = o != w
    became_right, became_wrong = int((~o_ok & w_ok).sum()), int((o_ok & ~w_ok).sum())   # the discordant excerpts
    p = binomtest(min(became_right, became_wrong), became_right + became_wrong, 0.5).pvalue if became_right + became_wrong else 1.0
    idx = np.random.default_rng(SEED).integers(0, n, (N_BOOT, n))
    b_agr = w_ok[idx].mean(axis=1) - o_ok[idx].mean(axis=1)
    b_kap = np.array([cohen_kappa(y[i], w[i], LABELS) - cohen_kappa(y[i], o[i], LABELS) for i in idx])
    defined = ~np.isnan(b_kap)                 # amendment 8: a draw with undefined kappa is skipped, and counted
    if not defined.any():
        sys.exit(f"Stopped: kappa is undefined in every bootstrap draw ({old} vs {new}). Nothing written.")
    (al, ah), (kl, kh) = np.percentile(b_agr, [2.5, 97.5]), np.percentile(b_kap[defined], [2.5, 97.5])
    return {"comparison": f"{new} vs {old}", "n": n, "labels_changed": int(changed.sum()), "became_right": became_right,
            "became_wrong": became_wrong, "wrong_both_times": int((changed & ~o_ok & ~w_ok).sum()),
            "mcnemar_exact_p": p,
            "agreement_old": o_ok.mean(), "agreement_new": w_ok.mean(), "agreement_diff": w_ok.mean() - o_ok.mean(),
            "agreement_diff_lo": al, "agreement_diff_hi": ah,
            "kappa_old": cohen_kappa(y, o, LABELS), "kappa_new": cohen_kappa(y, w, LABELS),
            "kappa_diff": cohen_kappa(y, w, LABELS) - cohen_kappa(y, o, LABELS), "kappa_diff_lo": kl, "kappa_diff_hi": kh,
            "draws": N_BOOT, "seed": SEED, "kappa_draws_skipped": int((~defined).sum())}


COMP = [compare("v1.2", "v2.0"), compare("v2.0", "v2.1")]
comp = pd.DataFrame(COMP)

per_label = pd.concat([per_class_report(y, ds[col].to_numpy(), LABELS).assign(version=col) for col in MAIN])
per_label = per_label[["version", "label", "n_reference", "n_checked", "true_positive", "precision", "recall"]]

res_counts = d["resolved_by"].value_counts().reindex(["agreement", "discussion", "C"], fill_value=0)
fa, fb = d["final_label"] == d["label_A"], d["final_label"] == d["label_B"]
FINAL_EQ = {"A and B (agreement)": int((fa & fb).sum()), "A only": int((fa & ~fb).sum()), "B only": int((~fa & fb).sum()),
            "neither": int((~fa & ~fb).sum())}

# ---- Outputs ---------------------------------------------------------------------------------------------------------------
pct = lambda x: f"{100 * x:.1f}%"
sgn = lambda x: f"{x:+.3f}"
setname = "test" if args.unlock else "dev (dry run)"


def changed_table(old, new):
    ch = ds[ds[old] != ds[new]]
    return ["| label_id | source | final label | " + old + " | " + new + " | |", "|---|---|---|---|---|---|",
            *[f"| {r['label_id']} | {r['source']} | {r['final_label']} | {r[old]} | {r[new]} | "
              f"{'became right' if r[new] == r['final_label'] else 'became wrong' if r[old] == r['final_label'] else 'wrong both times'} |"
              for _, r in ch.iterrows()]]


def comp_lines(c, title):
    return [f"### {title}", "",
            f"- Labels changed: **{c['labels_changed']}** (became right {c['became_right']}, became wrong {c['became_wrong']}, "
            f"wrong both times {c['wrong_both_times']}).",
            f"- McNemar exact, two-sided, on the {c['became_right'] + c['became_wrong']} discordant excerpts: p = {c['mcnemar_exact_p']:.4f}.",
            f"- Agreement {pct(c['agreement_old'])} -> {pct(c['agreement_new'])}: difference {sgn(c['agreement_diff'])} "
            f"[{sgn(c['agreement_diff_lo'])}, {sgn(c['agreement_diff_hi'])}].",
            f"- Kappa {c['kappa_old']:.3f} -> {c['kappa_new']:.3f}: difference {sgn(c['kappa_diff'])} "
            f"[{sgn(c['kappa_diff_lo'])}, {sgn(c['kappa_diff_hi'])}].",
            f"- Paired bootstrap resampling excerpts, {N_BOOT:,} draws, seed {SEED}, percentile 95% interval; n = {c['n']}. "
            f"Draws skipped in the kappa interval because kappa was undefined (amendment 8): {c['kappa_draws_skipped']}.", ""]


def agree_table(cols, scopes):
    return ["| version | scope | n | same label | agreement | kappa |", "|---|---|---|---|---|---|",
            *[f"| {c} | {s} | {A[(c, s)].n} | {A[(c, s)].same_label} | {pct(A[(c, s)].agreement)} | {A[(c, s)].kappa:.3f} |"
              for c in cols for s in scopes]]


fmt = lambda x: "" if x != x else f"{x:.3f}"
md = [
    f"# {'Test' if args.unlock else 'Dev (dry run)'} set: lexicon v1.2, v2.0 and v2.1 against the final labels",
    "",
    f"Produced by `{SCRIPT}` ({'--unlock' if args.unlock else '--dry-run'}). Commit: {COMMIT_LINE}.",
    f"Pre-registration items 1 to 8 and amendments 3, 5, 6 and 7 in `dataset/analysis/DECISIONS.md`. The {S['n']} {S['split']} "
    "excerpts are scored on their exact text (SHA-256 checked against `excerpt_manifest.csv`) against `final_label`. Same "
    "definitions as CA1: `agreement.py`, labels = the six frames and none, ties go to the first frame in lexicon order. "
    f"None rule: none when an excerpt has no hit (k = 1) for v1.2, v2.0 (`none_min_hits` = {V20.none_min_hits}) and v2.1.",
    f"Frozen files (hashes as in `v2_1_freeze.md`, tags `{TAG_V20}` and `{TAG_V21}`): "
    + "; ".join(f"`{p.as_posix()}` {frozen_hash(p, k)[:12]}" for p, k, _ in FROZEN) + ".",
    "",
    "## Final labels",
    "",
    f"- Excerpts: {S['n']}; skipped (missing in the scoring): {N_SKIPPED}; scored: {n}.",
    "- Resolved by (amendments 5 and 6): " + ", ".join(f"{k} {v}" for k, v in res_counts.items()) + ".",
    "- Final label equals: " + ", ".join(f"{k} {v}" for k, v in FINAL_EQ.items()) + ".",
    "- Flagged excerpts: " + (", ".join(map(str, sorted(flagged))) if flagged else
                              "none" + ("" if has_notes else " (neither sheet has a notes column)")) + ".",
    "",
    "## Agreement with the final labels (items 4 and 5)",
    "",
    *agree_table(MAIN, ["all", "human chose a frame"] + (["without flagged"] if flagged else [])),
    "",
    f"Human-human ceiling, A vs B before discussion (amendment 5, item 3): same label {HH['all']['same']} of {HH['all']['n']}, "
    f"kappa **{HH['all']['kappa']:.3f}**; recomputed from the two original sheets and equal to `{S['hh_md'].name}`.",
    f"v2.1: {N_HARD} hard-word hits, {N_DROPPED} dropped by the classifiers.",
    "",
    "## Comparisons (item 4)",
    "",
    *comp_lines(COMP[0], "v2.0 vs v1.2 (H2)"),
    *changed_table("v1.2", "v2.0"), "",
    *comp_lines(COMP[1], "v2.1 vs v2.0 (same settings; item 4 names v1.2 vs v2.0 only)"),
    *changed_table("v2.0", "v2.1"), "",
    "## Chatbots and news separately (descriptive only)",
    "",
    *agree_table(MAIN, ["chatbot", "news"]),
    "",
    "Human-human, A vs B before discussion: " + "; ".join(
        f"{s} {HH[s]['same']} of {HH[s]['n']}, kappa {HH[s]['kappa']:.3f}" for s in ("chatbot", "news")) + ".",
    "",
    "## Precision and recall per label (descriptive only; all scored excerpts)",
    "",
    "| label | n final | " + " | ".join(f"{c} n / precision / recall" for c in MAIN) + " |",
    "|---|---|" + "---|" * len(MAIN),
    *[f"| {k} | {int(per_label[(per_label.version == MAIN[0]) & (per_label.label == k)].n_reference.iloc[0])} | "
      + " | ".join(f"{int(r.n_checked)} / {fmt(r.precision)} / {fmt(r.recall)}"
                   for r in (per_label[(per_label.version == c) & (per_label.label == k)].iloc[0] for c in MAIN)) + " |"
      for k in LABELS],
    "",
    "## Ablation (descriptive only)",
    "",
    "Each v2.0 change switched on alone in v1.2, and switched off alone in v2.0. v2.0 with add legal switched off is the same "
    "lexicon as v1.2 with only the ambiguous-word fixes; both rows are kept.",
    "",
    "| lexicon | column | scope | n | same label | agreement | kappa |", "|---|---|---|---|---|---|---|",
    *[f"| {desc} | {c} | {s} | {A[(c, s)].n} | {A[(c, s)].same_label} | {pct(A[(c, s)].agreement)} | {A[(c, s)].kappa:.3f} |"
      for c, (desc, _) in VARIANTS.items() for s in ("all", "human chose a frame")],
    "",
]
opts = dict(index=False, lineterminator="\n")
by_excerpt = d[["label_id", "source", "final_label", "resolved_by", "label_A", "label_B", *VARIANTS]]
outputs = dict(zip(OUT_NAMES, [
    "\n".join(md) + "\n",
    agree.to_csv(**opts),
    comp.to_csv(**opts, float_format="%.6g"),
    per_label.to_csv(**opts, float_format="%.6g"),
    by_excerpt.to_csv(**opts),
]))

# ---- Dry run: the dev numbers must be reproduced ---------------------------------------------------------------------------
if args.dry_run:
    got = {c: (A[(c, "all")].same_label, f"{A[(c, 'all')].kappa:.3f}") for c in MAIN}
    if got != EXPECTED_DEV:
        sys.exit(f"Stopped: the dry run gives {got}, expected {EXPECTED_DEV}. Nothing written.")


# ---- No excerpt text in any output, then write everything at once ----------------------------------------------------------
def grams(t, k=5):
    x = re.findall(r"\w+", t.lower())
    return {tuple(x[i:i + k]) for i in range(len(x) - k + 1)}


excerpt_grams = set().union(*(grams(t) for t in texts))
leaks = {name: len(grams(s) & excerpt_grams) for name, s in outputs.items() if grams(s) & excerpt_grams}
if leaks:
    sys.exit(f"Stopped: word 5-grams of {S['split']} excerpts found in {leaks}. Nothing written.")

written = []
if OUT_DIR:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = {OUT_DIR / name: OUT_DIR / f".{name}.partial" for name in outputs}
    try:
        for (final_path, t), s in zip(tmp.items(), outputs.values()):
            with open(t, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(s)
        for final_path, t in tmp.items():
            os.replace(t, final_path)
            written.append(final_path.as_posix())
    finally:
        for t in tmp.values():
            t.unlink(missing_ok=True)

# ---- Print -----------------------------------------------------------------------------------------------------------------
print(f"{setname}: {COMMIT_LINE}")
print(f"excerpts {S['n']}, skipped {N_SKIPPED}, scored {n}, flagged {len(flagged)}")
for c in MAIN:
    print(f"{c}: " + " | ".join(f"{s} {A[(c, s)].same_label}/{A[(c, s)].n} kappa {A[(c, s)].kappa:.3f}" for s in SCOPES))
for c in COMP:
    print(f"{c['comparison']}: changed {c['labels_changed']} (right {c['became_right']}, wrong {c['became_wrong']}, "
          f"wrong both {c['wrong_both_times']}) | McNemar p {c['mcnemar_exact_p']:.4f} | agreement {sgn(c['agreement_diff'])} "
          f"[{sgn(c['agreement_diff_lo'])}, {sgn(c['agreement_diff_hi'])}] | kappa {sgn(c['kappa_diff'])} "
          f"[{sgn(c['kappa_diff_lo'])}, {sgn(c['kappa_diff_hi'])}] | kappa draws skipped {c['kappa_draws_skipped']}")
print(f"human-human: {HH['all']['same']}/{HH['all']['n']} kappa {HH['all']['kappa']:.3f} (equals {S['hh_md'].name}); "
      + "; ".join(f"{s} {HH[s]['same']}/{HH[s]['n']} {HH[s]['kappa']:.3f}" for s in ("chatbot", "news")))
print("resolved_by: " + ", ".join(f"{k} {v}" for k, v in res_counts.items()) + " | final equals " +
      ", ".join(f"{k} {v}" for k, v in FINAL_EQ.items()))
print(f"v2.1 hard-word hits {N_HARD}, dropped {N_DROPPED}")
print("ablation (all): " + " | ".join(f"{c} {A[(c, 'all')].same_label} {A[(c, 'all')].kappa:.3f}" for c in VARIANTS))
if args.dry_run:
    print("dry run reproduces the dev numbers: " + ", ".join(f"{c} {v[0]}/50 kappa {v[1]}" for c, v in EXPECTED_DEV.items()))
print("written: " + (", ".join(written) if written else "nothing") + " (no word 5-gram of any scored excerpt in the outputs)")
