"""Build lexicon v2.0 from the word decisions, write the changelog, and compare v1.2 and v2.0 on dev.

Run from the repository root:
    python final_12_build_v2_0.py                   build v2.0 and check it on dev
    python final_12_build_v2_0.py --sign-off NAME   the same, and mark v2.0 as signed off
    python final_12_build_v2_0.py --freeze          print the hash of the signed-off v2.0 and write the freeze record

Input: dataset/final/v2_0_decisions.csv, one row per word, with these columns:
    term, frame, action, phrases, new_frame, k, reason, source
    action is one of:
        keep       word checked and left as it is
        drop       remove the word (fix type a)
        phrase     keep the word only inside the phrases in `phrases`, separated by ";" (fix type b)
        move       move the word to `new_frame`
        add        add a new word to `frame` (fix type d)
        none_rule  label "none" when an excerpt has fewer than k hits, k = 1, 2 or 3 (fix type c)
    source is where the evidence comes from: dev:<label_id>, ca1:<label_id>, doc:<doc_id> or kwic (several joined by ";").
The test excerpts are never read here (pre-registration item 1, amendment 3).
"""
import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from agreement import agreement_report
from framescore import Lexicon, count_vector, find_hits, lem, top_frame

# ---- File paths ----
CFG = json.load(open("config.json"))
V12_FILE = Path(CFG["lexicon_json"])                        # lexicon v1.2, never changed
V20_FILE = Path("dataset/frames/frame_keywords_v2_0.json")  # lexicon v2.0, written here
DECISIONS = Path("dataset/final/v2_0_decisions.csv")        # B's word decisions
CHANGELOG = Path("dataset/final/CHANGELOG_v2_0.md")
DEV_MD = Path("dataset/final/dev_v2_0_agreement.md")
FREEZE_MD = Path("dataset/final/v2_0_freeze.md")
MANIFEST = Path("dataset/final/excerpt_manifest.csv")
DEV_SHEET = Path("data/final_sheet_dev_blank.csv")
DEV_LABELS = Path("data/dev_final_labels.csv")
CA1_KEY = Path("data/validation_sheet_key.csv")
CLUSTERS = Path("dataset/analysis/near_duplicate_clusters.csv")
PAIRS = Path("dataset/analysis/near_duplicates_remaining.csv")
TAG = "lexicon-v2.0"
FROZEN_SHA256 = "743620401150d805f925755ac209d9a3ef9b26464e62ac25987203459665e093"  # v2.0 under the tag, LF line endings
ACTIONS = ["keep", "drop", "phrase", "move", "add", "none_rule"]

# ---- Command-line options ----
parser = argparse.ArgumentParser()
parser.add_argument("--decisions", type=Path, default=DECISIONS)  # another decisions file (for testing)
parser.add_argument("--sign-off", metavar="NAME")                 # who signs v2.0 off
parser.add_argument("--freeze", action="store_true")              # hash and record the signed-off v2.0
parser.add_argument("--out-dir", type=Path)                       # write outputs somewhere else (for testing)
args = parser.parse_args()
if args.out_dir:
    args.out_dir.mkdir(parents=True, exist_ok=True)
    V20_FILE, CHANGELOG, DEV_MD, FREEZE_MD = [args.out_dir / p.name for p in (V20_FILE, CHANGELOG, DEV_MD, FREEZE_MD)]


def file_hash(path):
    # SHA-256 of a file, with CRLF read as LF, so a Windows and a Mac or Linux copy give the same value
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


# ==== Check: a signed-off v2.0 must be the frozen file (LF hash, see the note in v2_0_freeze.md) ====
if not args.out_dir and V20_FILE.exists() and json.load(open(V20_FILE))["signed_off"]:
    if file_hash(V20_FILE) != FROZEN_SHA256:
        sys.exit(f"Stopped: {V20_FILE} has SHA-256 {file_hash(V20_FILE)}, not the frozen {FROZEN_SHA256} (tag {TAG}).")
    print(f"check: {V20_FILE} has the frozen SHA-256 {FROZEN_SHA256} (tag {TAG})")


# ==== Freeze: record the hash of the signed-off v2.0, then stop ====
if args.freeze:
    if not V20_FILE.exists():
        sys.exit(f"Stopped: {V20_FILE} not found. Build v2.0 first.")
    v20 = json.load(open(V20_FILE))
    if not v20["signed_off"]:
        sys.exit("Stopped: v2.0 is not signed off yet. Run with --sign-off NAME first.")
    h = file_hash(V20_FILE)
    lines = [
        "# Lexicon v2.0 freeze record", "",
        "Pre-registration item 1: the test excerpts are scored only after this point.", "",
        "| field | value |", "|---|---|",
        f"| file | `{V20_FILE.as_posix()}` |",
        f"| SHA-256 | `{h}` |",
        f"| signed off by | {v20['signed_off_by']} |",
        f"| date | {v20['date']} |",
        f"| git tag | `{TAG}` |", "",
        "Commit and tag with:", "", "```",
        f"git add {V20_FILE.as_posix()} {CHANGELOG.as_posix()} {DEV_MD.as_posix()} {FREEZE_MD.as_posix()}",
        'git commit -m "Freeze lexicon v2.0"',
        f'git tag -a {TAG} -m "Lexicon v2.0, sha256 {h}"',
        f"git push && git push origin {TAG}", "```", "",
        f"Check later with: `git show {TAG}:{V20_FILE.as_posix()} | sha256sum`",
    ]
    FREEZE_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("v2.0 SHA-256:", h)
    print("written:", FREEZE_MD, "- now commit and tag (the commands are in that file)")
    sys.exit(0)

# ==== Build ====
# stop if a file is missing
for p in (args.decisions, MANIFEST, DEV_SHEET, DEV_LABELS, CA1_KEY):
    if not p.exists():
        sys.exit(f"Stopped: {p} not found. Nothing written.")

# never rebuild a signed-off v2.0
if V20_FILE.exists() and json.load(open(V20_FILE))["signed_off"]:
    sys.exit(f"Stopped: {V20_FILE} is signed off and is never rebuilt.")

v12 = Lexicon(V12_FILE)
assert v12.version == "1.2"
FRAMES = v12.frames

# ---- Documents that may not be used as evidence (amendment 3) ----
manifest = pd.read_csv(MANIFEST)
test_docs = set(manifest.loc[manifest["split"] == "test", "source_doc_id"])  # the 100 test documents
dev_ids = set(manifest.loc[manifest["split"] == "dev", "label_id"])          # the 50 dev label ids

clusters = pd.read_csv(CLUSTERS)
forbidden = set(test_docs)
for docs in clusters["docs"]:
    members = [d.strip() for d in docs.split(",")]
    if any(d in test_docs for d in members):  # a cluster with a test document
        forbidden.update(members)             # all its documents are off limits
pairs = pd.read_csv(PAIRS)
for a, b in zip(pairs["doc_a"], pairs["doc_b"]):
    if a in test_docs or b in test_docs:      # a near-copy pair with a test document
        forbidden.update([a, b])

ca1_key = pd.read_csv(CA1_KEY)
ca1_doc = dict(zip(ca1_key["label_id"], ca1_key["ref"]))  # CA1 label id -> document


def source_problems(source, required):
    # list what is wrong with one row's source field
    parts = [s.strip() for s in source.split(";") if s.strip()]
    if required and not parts:
        return ["source is required for add and move"]
    problems = []
    for s in parts:
        kind, _, value = s.partition(":")
        if kind == "kwic" and value == "":
            continue                                                     # the KWIC table in general
        elif kind == "dev" and value.isdigit() and int(value) in dev_ids:
            continue                                                     # a dev excerpt
        elif kind == "ca1" and value.isdigit() and int(value) in ca1_doc:
            if ca1_doc[int(value)] in forbidden:
                problems.append(f"{s} is a test document or a near-copy of one")
        elif kind == "doc" and value:
            if value in forbidden:
                problems.append(f"{s} is a test document or a near-copy of one")
        else:
            problems.append(f"'{s}' must be dev:<dev label_id>, ca1:<1-50>, doc:<doc_id> or kwic")
    return problems


# ---- Read the decisions ----
dec = pd.read_csv(args.decisions, keep_default_na=False, dtype=str, encoding="utf-8-sig")
columns = ["term", "frame", "action", "phrases", "new_frame", "k", "reason", "source"]
missing_cols = [c for c in columns if c not in dec.columns]
if missing_cols:
    sys.exit(f"Stopped: the decisions file has no column(s) {missing_cols}.")
dec = dec[columns].apply(lambda col: col.str.strip())  # remove stray spaces
dec["action"] = dec["action"].str.lower()

# every v1.2 term in lemma form -> its frame
v12_frame_of = {lem(t): f for f, terms in v12.raw["frames"].items() for t in terms}

# ---- Check every row before changing anything ----
problems = []
seen = set()
for i, r in dec.iterrows():
    where = f"row {i + 2} ({r['term'] or r['action']})"   # row number as in a spreadsheet
    word = lem(r["term"])

    if r["action"] not in ACTIONS:
        problems.append(f"{where}: action must be one of {ACTIONS}")
        continue
    if r["reason"] == "":
        problems.append(f"{where}: reason is empty")
    for p in source_problems(r["source"], required=r["action"] in ("add", "move")):
        problems.append(f"{where}: {p}")

    if r["action"] == "none_rule":
        if r["k"] not in ("1", "2", "3"):
            problems.append(f"{where}: k must be 1, 2 or 3")
        word = "(none rule)"
    elif r["frame"] not in FRAMES:
        problems.append(f"{where}: frame must be one of {FRAMES}")
    elif r["action"] == "add":
        if word in v12_frame_of:
            problems.append(f"{where}: '{r['term']}' is already a v1.2 term")
    elif word not in v12_frame_of:
        problems.append(f"{where}: '{r['term']}' is not a v1.2 term")
    elif v12_frame_of[word] != r["frame"]:
        problems.append(f"{where}: '{r['term']}' is in {v12_frame_of[word]}, not {r['frame']}")

    if r["action"] == "phrase":
        phrases = [p.strip() for p in r["phrases"].split(";") if p.strip()]
        if not phrases:
            problems.append(f"{where}: no phrases given")
        for p in phrases:
            if word not in lem(p) or len(p.split()) < 2:
                problems.append(f"{where}: phrase '{p}' must have 2+ words and contain '{r['term']}'")
    if r["action"] == "move" and (r["new_frame"] not in FRAMES or r["new_frame"] == r["frame"]):
        problems.append(f"{where}: new_frame must be a different frame")

    if word in seen:
        problems.append(f"{where}: this word already has a decision")
    seen.add(word)

if problems:
    sys.exit("Stopped, nothing written. Fix these in the decisions file:\n  " + "\n  ".join(problems))

# ---- Apply the decisions to a copy of v1.2 ----
frames = {f: list(terms) for f, terms in v12.raw["frames"].items()}  # frame -> list of terms
ambiguous = list(v12.raw["ambiguous_terms"])
none_k = 1                                                            # CA1 rule unless the decisions change it
changes = []


def remove_term(frame, term):
    # take a term out of a frame
    frames[frame] = [t for t in frames[frame] if lem(t) != lem(term)]


def add_term(frame, term):
    # put a term into a frame, unless another frame already has it
    for f, terms in frames.items():
        if lem(term) in [lem(t) for t in terms]:
            sys.exit(f"Stopped, nothing written: '{term}' is already in {f}.")
    frames[frame].append(term)


for _, r in dec.iterrows():
    detail = ""
    if r["action"] == "drop":
        remove_term(r["frame"], r["term"])
    elif r["action"] == "phrase":
        phrases = [p.strip() for p in r["phrases"].split(";") if p.strip()]
        remove_term(r["frame"], r["term"])
        for p in phrases:
            add_term(r["frame"], p)
        detail = "only in: " + "; ".join(phrases)
    elif r["action"] == "move":
        remove_term(r["frame"], r["term"])
        add_term(r["new_frame"], r["term"])
        detail = "moved to " + r["new_frame"]
    elif r["action"] == "add":
        add_term(r["frame"], r["term"])
    elif r["action"] == "none_rule":
        none_k = int(r["k"])
        detail = f"none if fewer than {none_k} hit(s)"

    # a dropped or phrased word also leaves the ambiguous list
    if r["action"] in ("drop", "phrase") and lem(r["term"]) in [lem(t) for t in ambiguous]:
        ambiguous = [t for t in ambiguous if lem(t) != lem(r["term"])]
        detail = (detail + "; " if detail else "") + "removed from ambiguous list"

    changes.append({"action": r["action"], "frame": r["frame"], "term": r["term"], "detail": detail,
                    "reason": r["reason"], "source": r["source"]})

# ---- Write v2.0 ----
today = datetime.date.today().isoformat()
v20 = dict(v12.raw)  # start from v1.2's fields
for old_key in ("changes_v1_1", "changes_v1_2", "v1_2_note", "version_note"):
    v20.pop(old_key, None)  # v1.2 notes stay in the v1.2 file
v20["version"] = "2.0"
v20["based_on"] = {"version": "1.2", "file": V12_FILE.as_posix(), "sha256": file_hash(V12_FILE)}
v20["frames"] = frames
v20["ambiguous_terms"] = ambiguous
v20["none_min_hits"] = none_k
v20["date"] = today
v20["signed_off"] = bool(args.sign_off)
v20["signed_off_by"] = args.sign_off or ""
v20["changes_v2_0"] = changes
v20["version_note"] = f"v2.0 = v1.2 + {DECISIONS.as_posix()}, built by final_12_build_v2_0.py. Frozen when signed off and tagged {TAG}."
V20_FILE.write_text(json.dumps(v20, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

v2 = Lexicon(V20_FILE)  # loading it again also checks that no term is in two frames
assert v2.frames == FRAMES

# ---- Write the changelog ----
n12 = sum(len(t) for t in v12.raw["frames"].values())
n20 = sum(len(t) for t in frames.values())
md = [
    "# Lexicon v2.0 changelog", "",
    f"Built by `final_12_build_v2_0.py` from `{args.decisions.as_posix()}` on {today}.",
    f"v1.2: {n12} terms, {len(v12.raw['ambiguous_terms'])} ambiguous. v2.0: {n20} terms, {len(ambiguous)} ambiguous, none rule k = {none_k}.",
    f"Signed off: {'yes, by ' + args.sign_off if args.sign_off else 'no'}.",
    "No source is a test document or a near-copy of one (checked by the script).", "",
    "| # | action | frame | term | detail | reason | source |",
    "|---|---|---|---|---|---|---|",
]
for n, c in enumerate(changes, 1):
    md.append(f"| {n} | {c['action']} | {c['frame']} | {c['term']} | {c['detail']} | {c['reason']} | {c['source']} |")
CHANGELOG.write_text("\n".join(md) + "\n", encoding="utf-8")

# ==== Dev check: v1.2 vs v2.0 on the 50 dev excerpts ====
dev = pd.read_csv(DEV_SHEET, keep_default_na=False, encoding="utf-8-sig")
dev = dev[dev["label_id"] != 0][["label_id", "text"]]  # row 0 is the instructions row
labels = pd.read_csv(DEV_LABELS, keep_default_na=False, dtype=str, encoding="utf-8-sig")
labels["label_id"] = labels["label_id"].astype(int)
dev = dev.merge(labels[["label_id", "final_label"]], on="label_id")
LABELS = FRAMES + ["none"]
assert len(dev) == 50 and dev["final_label"].isin(LABELS).all()

# the dictionary's label for every dev excerpt, with each lexicon
dev["v1.2"] = [top_frame(count_vector(h, FRAMES), FRAMES, 1) for h in find_hits(dev["text"], v12.matcher, v12.owner)]
dev["v2.0"] = [top_frame(count_vector(h, FRAMES), FRAMES, none_k) for h in find_hits(dev["text"], v2.matcher, v2.owner)]

table = ["| scope | lexicon | n | same label | agreement | kappa |", "|---|---|---|---|---|---|"]
for scope, part in (("all dev excerpts", dev), ("final label is a frame", dev[dev["final_label"] != "none"])):
    for name in ("v1.2", "v2.0"):
        r = agreement_report(part["final_label"], part[name], LABELS)
        same = int((part["final_label"] == part[name]).sum())
        table.append(f"| {scope} | {name} | {len(part)} | {same} | {r['accuracy']:.1%} | {r['kappa']:.3f} |")

changed = dev[dev["v1.2"] != dev["v2.0"]]                        # excerpts whose label changed
fixed = int((changed["v2.0"] == changed["final_label"]).sum())   # wrong before, right now
broken = int((changed["v1.2"] == changed["final_label"]).sum())  # right before, wrong now

md = [
    "# Dev set: lexicon v2.0 against v1.2", "",
    "Produced by `final_12_build_v2_0.py` on the 50 dev excerpts, against `final_label`.",
    "**The v2.0 edits were chosen on dev, so these numbers are optimistic. H2 is judged on the test set only.**", "",
    *table, "",
    f"Labels changed: {len(changed)} (fixed {fixed}, broken {broken}, wrong both times {len(changed) - fixed - broken}).", "",
    "| label_id | final label | v1.2 | v2.0 |", "|---|---|---|---|",
]
for _, r in changed.iterrows():
    md.append(f"| {r['label_id']} | {r['final_label']} | {r['v1.2']} | {r['v2.0']} |")
DEV_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

# ---- Print a short summary ----
print(f"decisions: {len(dec)} | terms: v1.2 {n12} -> v2.0 {n20} | none rule k = {none_k}")
print("\n".join(table[2:]))
print(f"dev labels changed: {len(changed)} (fixed {fixed}, broken {broken})")
print("written:", V20_FILE, CHANGELOG, DEV_MD)
print("signed off:", bool(args.sign_off), "| SHA-256:", file_hash(V20_FILE))
