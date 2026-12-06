"""Final project: prove that adding hit logging to framescore.py changed no CA1 number (lexicon v1.2).

Run from the repository root:   python final_02_check_framescore.py

Re-scores all 216 answers and 420 articles in memory with both find_hits (unchanged) and the new find_hits_logged, and checks:
  (a) per-text frame hit counts, totals and plug-in entropies equal frame_scores_chatbot_full.csv and frame_scores_news_full.csv;
      rarefied entropy (K = 3, 5, 8; 1,000 repeats; seed 42 + K, as in notebook 05) equals rarefied_entropy_per_text.csv;
  (b) the H1 main result (cluster bootstrap, 5,000 draws, seed 42) equals h1_main.csv;
  (c) on the CA1 validation sheet the dictionary labels equal the key and agreement / kappa equal validation_summary.csv.
Nothing in dataset/analysis/ is written. Only pass/fail summaries are printed, never per-document values (the corpus includes the
test documents, whose dictionary output nobody looks at before the dictionary version is frozen). The table of checks is saved to
dataset/final/framescore_v1_2_regression.csv.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from agreement import agreement_report
from framescore import Lexicon, count_vector, entropy, find_hits, find_hits_logged, rarefied_entropy

CFG = json.load(open("config.json"))
CA1, DATA, OUT_FILE = Path(CFG["analysis_dir"]), Path("data"), Path("dataset/final/framescore_v1_2_regression.csv")
SEED, REPS, N_BOOT, KS = 42, 1000, 5000, (3, 5, 8)
CHATBOTS = {"Llama": "llama3.1:8b", "Qwen": "qwen3.5:9b"}
SHEET, LABELLED, KEY = DATA / "validation_sheet_blank.csv", DATA / "validation_sheet_labelled.csv", DATA / "validation_sheet_key.csv"
_missing = [str(p) for p in (Path(CFG["news_corpus_csv"]), SHEET, LABELLED, KEY) if not p.exists()]
if _missing:
    sys.exit("Stopped before changing anything: " + ", ".join(_missing) + " not found.")

LEX = Lexicon(CFG["lexicon_json"]); FRAMES = LEX.frames; HC = [f"hits_{f}" for f in FRAMES]
assert LEX.version == "1.2"
CHECKS = []


def check(part, name, expected, observed, ok, max_abs_diff=""):
    CHECKS.append({"part": part, "check": name, "expected": expected, "observed": observed,
                   "max_abs_diff": max_abs_diff, "result": "PASS" if ok else "FAIL"})


def same_floats(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    both = np.isfinite(a) & np.isfinite(b)
    ok = bool((np.isnan(a) == np.isnan(b)).all() and np.allclose(a[both], b[both], rtol=0, atol=1e-12))
    return ok, (float(np.abs(a[both] - b[both]).max()) if both.any() else 0.0)


def log_counts(log, ids):
    lg = pd.DataFrame(log, columns=["doc_id", "frame", "term", "surface", "token_start", "token_end", "ambiguous"])
    m = lg.pivot_table(index="doc_id", columns="frame", values="term", aggfunc="count", fill_value=0)
    return m.reindex(index=list(ids), columns=FRAMES, fill_value=0).to_numpy(int)


# ---- (a) re-score every text ----------------------------------------------------------------------------------------------
ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans = ans[ans["chatbot"].isin(CHATBOTS.values())].reset_index(drop=True)
news = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
ref = {"chatbot": pd.read_csv(CA1 / "frame_scores_chatbot_full.csv"), "news": pd.read_csv(CA1 / "frame_scores_news_full.csv")}
assert (ref["chatbot"][["prompt_id", "chatbot", "replicate"]].to_numpy() == ans[["prompt_id", "chatbot", "replicate"]].to_numpy()).all()
assert (ref["news"]["doc_id"] == news["doc_id"]).all()
prompts = pd.read_csv(CFG["prompts_csv"]).set_index("prompt_id")
prompt_terms = {p: {l for _, l in h} for p, h in zip(prompts.index, find_hits(prompts["prompt"], LEX.matcher, LEX.owner))}

corpora = {"chatbot": (ans["prompt_id"] + "|" + ans["chatbot"] + "|" + ans["replicate"].astype(str), ans["answer"]),
           "news": (news["doc_id"], news["text"])}
M, LOGS = {}, {}
for src, (ids, texts) in corpora.items():
    old = find_hits(texts, LEX.matcher, LEX.owner)
    new, log = find_hits_logged(texts, LEX.matcher, LEX.owner, ids, LEX.ambiguous)
    LOGS[src] = log
    r = ref[src]; n = len(texts)
    check("a", f"{src}: find_hits_logged returns exactly the hits of find_hits", f"{n} identical hit lists",
          f"{sum(a == b for a, b in zip(old, new))} identical", old == new)
    cv = np.array([count_vector(h, FRAMES) for h in new])
    lc = log_counts(log, ids)
    check("a", f"{src}: frame counts from the log equal count_vector", f"{n} x 6 equal", f"{int((lc == cv).all(axis=1).sum())} rows equal", (lc == cv).all())
    eq = (cv == r[HC].to_numpy()).all(axis=1)
    check("a", f"{src}: hits per frame equal the CA1 file", f"{n} of {n} texts", f"{int(eq.sum())} of {n}", eq.all())
    check("a", f"{src}: hits_total equals the CA1 file", f"{n} of {n}", f"{int((cv.sum(1) == r['hits_total']).sum())} of {n}", (cv.sum(1) == r["hits_total"]).all())
    n_words = texts.map(lambda t: len(t.split())).to_numpy()
    check("a", f"{src}: n_words equals the CA1 file", f"{n} of {n}", f"{int((n_words == r['n_words']).sum())} of {n}", (n_words == r["n_words"]).all())
    noext = [f for f in FRAMES if f != "regulation_governance"]
    cols = {"entropy": [entropy(c) for c in cv],
            "entropy_no_ambiguous": [entropy(count_vector(h, FRAMES, LEX.ambiguous)) for h in new],
            "entropy_no_governance": [entropy(count_vector(h, noext)) for h in new],
            "hits_per_100w": 100 * cv.sum(1) / n_words}
    if src == "chatbot":
        cols["entropy_no_prompt_echo"] = [entropy(count_vector(h, FRAMES, prompt_terms[p])) for h, p in zip(new, ans["prompt_id"])]
    for c, v in cols.items():
        ok, d = same_floats(v, r[c])
        check("a", f"{src}: {c} equals the CA1 file", f"{n} of {n}", f"{n if ok else 'not all'} of {n}", ok, d)
    M[src] = cv
    aligned = sum(len(t) == len(t.lower()) for t in texts)
    check("a", f"{src}: surface text taken from the original text (lower-casing keeps the length)", "reported", f"{aligned} of {n} texts", True)

# rarefied entropy, as notebook 05: rng = default_rng(SEED + K), texts in file order, chatbots and news separately
rar_ref = pd.read_csv(CA1 / "rarefied_entropy_per_text.csv").set_index("text_id")
chat = ref["chatbot"].assign(text_id=corpora["chatbot"][0].to_numpy(), group=ans["chatbot"].map({v: k for k, v in CHATBOTS.items()}).to_numpy(),
                             cluster=ref["chatbot"]["question_id"])
nws = ref["news"].assign(text_id=news["doc_id"].to_numpy(), group="news", cluster=ref["news"]["outlet"])
for src, d in (("chatbot", chat), ("news", nws)):
    for k in KS:
        rng = np.random.default_rng(SEED + k)
        d[f"rar{k}"] = [rarefied_entropy(row, k, rng, REPS) for row in M[src]]
    d["plugin5"] = [entropy(row, 5) for row in M[src]]
    for c in ["plugin5"] + [f"rar{k}" for k in KS]:
        ok, diff = same_floats(d[c], rar_ref.loc[d["text_id"], c])
        check("a", f"{src}: {c} equals rarefied_entropy_per_text.csv", f"{len(d)} of {len(d)}", f"{len(d) if ok else 'not all'} of {len(d)}", ok, diff)


# ---- (b) H1 main result, as notebook 05 ----------------------------------------------------------------------------------
def boot_means(values, clusters, seed):
    v = pd.Series(np.asarray(values, float)); c = pd.Series(np.asarray(clusters))
    g = v.groupby(c.values); sums, cnts = g.sum().to_numpy(), g.count().to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(sums), (N_BOOT, len(sums)))
    return v.mean(), sums[idx].sum(axis=1) / np.maximum(cnts[idx].sum(axis=1), 1)


h1_ref = pd.read_csv(CA1 / "h1_main.csv").set_index("comparison")
for gname, a in (("Llama", chat[chat.group == "Llama"]), ("Qwen", chat[chat.group == "Qwen"]), ("chatbots pooled", chat)):
    ma, ba = boot_means(a["rar5"], a["cluster"], SEED); mb, bb = boot_means(nws["rar5"], nws["cluster"], SEED + 1)
    lo, hi = np.percentile(ba - bb, [2.5, 97.5])
    got = {"n_chatbot": int(np.isfinite(a["rar5"]).sum()), "n_news": int(np.isfinite(nws["rar5"]).sum()),
           "chatbot_mean": round(ma, 4), "news_mean": round(mb, 4), "diff": round(ma - mb, 4), "diff_lo": round(lo, 4), "diff_hi": round(hi, 4)}
    exp = {k: h1_ref.loc[f"{gname} vs news", k] for k in got}
    fmt = lambda x: f"{x['diff']:+.4f} [{x['diff_lo']:+.4f}, {x['diff_hi']:+.4f}], means {x['chatbot_mean']:.4f} / {x['news_mean']:.4f}, n {x['n_chatbot']} / {x['n_news']}"
    check("b", f"H1 main, {gname} minus news", fmt(exp), fmt(got), all(np.isclose(got[k], exp[k], rtol=0, atol=1e-9) for k in got))

# ---- (c) CA1 validation sheet -------------------------------------------------------------------------------------------
sheet = pd.read_csv(SHEET, keep_default_na=False).query("label_id != 0")
key = pd.read_csv(KEY, keep_default_na=False).set_index("label_id").loc[sheet["label_id"]]
vh, _ = find_hits_logged([" ".join(t.split()) for t in sheet["text"]], LEX.matcher, LEX.owner, sheet["label_id"], LEX.ambiguous)
V = np.array([count_vector(h, FRAMES) for h in vh])
top = np.array(["none" if v.sum() == 0 else FRAMES[int(np.argmax(v))] for v in V])
check("c", "dictionary top frame equals the CA1 key", "50 of 50", f"{int((top == key['lexicon_top_frame'].to_numpy()).sum())} of 50", (top == key["lexicon_top_frame"].to_numpy()).all())
check("c", "dictionary hit count equals the CA1 key", "50 of 50", f"{int((V.sum(1) == key['lexicon_hits'].to_numpy()).sum())} of 50", (V.sum(1) == key["lexicon_hits"].to_numpy()).all())
lab = pd.read_csv(LABELLED, keep_default_na=False).query("label_id != 0").set_index("label_id").loc[sheet["label_id"], "human_frame"].str.strip().to_numpy()
summ = pd.read_csv(CA1 / "validation_summary.csv").set_index("scope")
src = key["source"].to_numpy()
for scope, m in (("all", lab != "skip"), ("chatbot", (lab != "skip") & (src == "chatbot")), ("news", (lab != "skip") & (src == "news"))):
    rep = agreement_report(lab[m], top[m], FRAMES + ["none"])
    exp = (int(summ.loc[scope, "n"]), summ.loc[scope, "accuracy"], summ.loc[scope, "kappa"])
    got = (rep["n"], round(rep["accuracy"], 3), round(rep["kappa"], 3))
    check("c", f"validation agreement and kappa, {scope}", f"n {exp[0]}, {exp[1]:.3f}, {exp[2]:.3f}", f"n {got[0]}, {got[1]:.3f}, {got[2]:.3f}",
          got[0] == exp[0] and np.isclose(got[1], exp[1]) and np.isclose(got[2], exp[2]))

# ---- Report -------------------------------------------------------------------------------------------------------------
table = pd.DataFrame(CHECKS)
OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
table.to_csv(OUT_FILE, index=False, encoding="utf-8", lineterminator="\n")
with pd.option_context("display.max_colwidth", 70, "display.width", 250):
    print(table.to_string(index=False))
print(f"\n{(table['result'] == 'PASS').sum()} of {len(table)} checks passed; table saved to {OUT_FILE}")
if (table["result"] != "PASS").any():
    sys.exit("At least one check failed: stop and report the difference before doing anything else.")
