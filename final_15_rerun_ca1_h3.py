"""H3: rescore the whole CA1 corpus with a lexicon and rerun the CA1 tests, to see whether the CA1 findings still hold.

Run from the repository root:
    python final_15_rerun_ca1_h3.py --lexicon dataset/frames/frame_keywords.json        check: must reproduce CA1 exactly
    python final_15_rerun_ca1_h3.py --lexicon dataset/frames/frame_keywords_v2_0.json   the H3 run (frozen v2.0)

The CA1 analysis (05_rarefied_entropy.ipynb, sections 7 and 11) is copied here unchanged:
    balance score = rarefied entropy, K = 5, 1,000 repeats, seed 42 + K
    intervals = cluster bootstrap, 5,000 draws, seed 42 (chatbots: clusters = questions; news: clusters = outlets)
Only the lexicon changes. Classification of each result (pre-registration item 6 in DECISIONS.md):
    CA1 interval excluded zero:  holds (same sign, still excludes zero) / weakened (same sign, includes zero) / reversed
    CA1 interval included zero:  stays undetected (still includes zero) / emerges (now excludes zero)
    governance gap:              also "shrinks" if the point estimate is smaller than in CA1

Writes (the run's lexicon version in the name, e.g. _v2_0):
    dataset/final/h3_balance_<v>.csv, h3_composition_<v>.csv, h3_before_after_<v>.md
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from framescore import Lexicon, count_vector, find_hits, rarefied_entropy

# ---- Settings copied from CA1 notebook 05 ----
SEED, REPS, N_BOOT, K = 42, 1000, 5000, 5
MODELS = {"Llama": "llama3.1:8b", "Qwen": "qwen3.5:9b"}
CA1 = Path("dataset/analysis")
OUT = Path("dataset/final")

# ---- Command-line options ----
parser = argparse.ArgumentParser()
parser.add_argument("--lexicon", type=Path, required=True)  # the lexicon to rescore with
args = parser.parse_args()

CFG = json.load(open("config.json"))
for p in (args.lexicon, Path(CFG["news_corpus_csv"]), Path(CFG["answers_jsonl"])):
    if not p.exists():
        sys.exit(f"Stopped: {p} not found. Nothing written.")

LEX = Lexicon(args.lexicon)
FRAMES = LEX.frames
TAG = "v" + LEX.version.replace(".", "_")  # e.g. v2_0
print("lexicon", LEX.version, "from", args.lexicon)

# ==== 1. The CA1 texts, in the CA1 order ====
chat = pd.read_csv(CA1 / "frame_scores_chatbot_full.csv")  # one row per chatbot answer (CA1 metadata)
chat["group"] = chat["chatbot"].map({v: k for k, v in MODELS.items()})
chat["cluster"] = chat["question_id"]                       # chatbot clusters = the 18 questions
news = pd.read_csv(CA1 / "frame_scores_news_full.csv")      # one row per news article
news["group"] = "news"
news["cluster"] = news["outlet"]                            # news clusters = outlets

ans = pd.read_json(CFG["answers_jsonl"], lines=True)
ans["text_id"] = ans["prompt_id"] + "|" + ans["chatbot"] + "|" + ans["replicate"].astype(str)
answer_of = dict(zip(ans["text_id"], ans["answer"]))
chat_text = [answer_of[p + "|" + c + "|" + str(r)] for p, c, r in zip(chat["prompt_id"], chat["chatbot"], chat["replicate"])]
news_raw = pd.read_csv(CFG["news_corpus_csv"], keep_default_na=False)
assert news_raw["doc_id"].tolist() == news["doc_id"].tolist()
news_text = news_raw["text"].tolist()

# ==== 2. Score every text in full ====
print("scoring", len(chat_text), "answers and", len(news_text), "articles ...")
hits_chat = find_hits(chat_text, LEX.matcher, LEX.owner)
hits_news = find_hits(news_text, LEX.matcher, LEX.owner)
M_chat = np.array([count_vector(h, FRAMES) for h in hits_chat])  # texts x frames
M_news = np.array([count_vector(h, FRAMES) for h in hits_news])

# with v1.2 the counts must equal CA1's committed counts
HC = [f"hits_{f}" for f in FRAMES]
if LEX.version == "1.2":
    assert (M_chat == chat[HC].to_numpy()).all() and (M_news == news[HC].to_numpy()).all(), "v1.2 counts differ from CA1"
    print("check: v1.2 counts equal CA1's committed counts")


# ==== 3. CA1 functions, unchanged ====
def rar(M, k=K):
    # rarefied entropy of every text (NaN when a text has fewer than k hits)
    r = np.random.default_rng(SEED + k)
    return np.array([rarefied_entropy(row, k, r, REPS) for row in M])


def boot_means(values, clusters, seed):
    # cluster bootstrap of a group mean: resample whole clusters
    v = pd.Series(np.asarray(values, float))
    g = v.groupby(np.asarray(clusters))
    sums, counts = g.sum().to_numpy(), g.count().to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(sums), (N_BOOT, len(sums)))
    return v.mean(), sums[idx].sum(axis=1) / np.maximum(counts[idx].sum(axis=1), 1)


def compare(va, ca, vb, cb):
    # chatbot mean minus news mean, with a 95% cluster-bootstrap interval
    ma, ba = boot_means(va, ca, SEED)
    mb, bb = boot_means(vb, cb, SEED + 1)
    lo, hi = np.percentile(ba - bb, [2.5, 97.5])
    return ma - mb, lo, hi


GROUPS = {"Llama": chat["group"] == "Llama", "Qwen": chat["group"] == "Qwen", "chatbots pooled": chat["group"].notna()}

# ==== 4. Balance score: chatbot minus news (CA1 H1) ====
chat["rar5"] = rar(M_chat)
news["rar5"] = rar(M_news)
balance = []
for g, m in GROUPS.items():
    d, lo, hi = compare(chat.loc[m, "rar5"], chat.loc[m, "cluster"], news["rar5"], news["cluster"])
    balance.append({"comparison": f"{g} vs news", "diff": d, "lo": lo, "hi": hi})
balance = pd.DataFrame(balance)


# ==== 5. Frame composition: chatbot minus news share per frame (CA1 section 11) ====
def composition(Mc, Mn):
    # mean share of each frame per text, and chatbot minus news with intervals
    boots, rows = {}, []
    parts = {"Llama": (Mc, GROUPS["Llama"], chat), "Qwen": (Mc, GROUPS["Qwen"], chat),
             "chatbots pooled": (Mc, GROUPS["chatbots pooled"], chat), "news (all)": (Mn, news["group"].notna(), news)}
    means = {}
    for gname, (M, mask, df) in parts.items():
        cnt = M[mask.to_numpy()]
        tot = cnt.sum(axis=1)
        ok = tot > 0                                     # texts with at least one hit
        shares = cnt[ok] / tot[ok][:, None]
        clusters = df.loc[mask, "cluster"].to_numpy()[ok]
        seed = SEED + 1 if gname.startswith("news") else SEED
        for j, f in enumerate(FRAMES):
            means[(gname, f)], boots[(gname, f)] = boot_means(shares[:, j], clusters, seed)
    for g in ("Llama", "Qwen", "chatbots pooled"):
        for f in FRAMES:
            lo, hi = np.percentile(boots[(g, f)] - boots[("news (all)", f)], [2.5, 97.5])
            rows.append({"chatbot": g, "frame": f, "diff": means[(g, f)] - means[("news (all)", f)], "lo": lo, "hi": hi})
    return pd.DataFrame(rows)


comp = composition(M_chat, M_news)

# the 9 governance terms that overlap the on-topic filter (CA1 section 11): rerun without them if they are still there
REG_WORDS = re.compile(r"\b(regulat\w*|legislat\w*|laws?|AI Act|bills?|rules?|oversight|ban|governance|policy|lawmakers?)\b", re.I)
overlap = sorted(t for t, f in LEX.owner.items() if f == "regulation_governance" and REG_WORDS.search(t))
if overlap:
    Mc_no = np.array([count_vector(h, FRAMES, drop=set(overlap)) for h in hits_chat])  # counts without those terms
    Mn_no = np.array([count_vector(h, FRAMES, drop=set(overlap)) for h in hits_news])
    comp_no = composition(Mc_no, Mn_no)
    gov_no = comp_no[comp_no["frame"] == "regulation_governance"].set_index("chatbot")

# ==== 6. Compare with CA1 and classify ====
ca1_bal = pd.read_csv(CA1 / "h1_main.csv").set_index("comparison")
ca1_comp = pd.read_csv(CA1 / "composition_differences_vs_news.csv").set_index(["chatbot", "frame"])


def verdict(ca1_d, ca1_lo, ca1_hi, d, lo, hi):
    # holds / weakened / reversed, or stays undetected / emerges (pre-registration item 6)
    ca1_excl = ca1_lo > 0 or ca1_hi < 0
    now_excl = lo > 0 or hi < 0
    if ca1_excl:
        if np.sign(d) != np.sign(ca1_d):
            return "reversed"
        return "holds" if now_excl else "weakened"
    return "emerges" if now_excl else "stays undetected"


def cell(d, lo, hi):
    # "+0.058 [+0.037, +0.078]"
    return f"{d:+.3f} [{lo:+.3f}, {hi:+.3f}]"


table = ["| result | CA1 (v1.2) | this run (v" + LEX.version + ") | verdict |", "|---|---|---|---|"]
rows = []
for _, r in balance.iterrows():
    c = ca1_bal.loc[r["comparison"]]
    v = verdict(c["diff"], c["diff_lo"], c["diff_hi"], r["diff"], r["lo"], r["hi"])
    table.append(f"| balance score, {r['comparison']} | {cell(c['diff'], c['diff_lo'], c['diff_hi'])} | {cell(r['diff'], r['lo'], r['hi'])} | {v} |")
    rows.append({"result": "balance score", "group": r["comparison"], "ca1_diff": c["diff"], "ca1_lo": c["diff_lo"], "ca1_hi": c["diff_hi"],
                 "diff": r["diff"], "lo": r["lo"], "hi": r["hi"], "verdict": v})
for _, r in comp.iterrows():
    c = ca1_comp.loc[(r["chatbot"], r["frame"])]
    v = verdict(c["diff_share"], c["lo"], c["hi"], r["diff"], r["lo"], r["hi"])
    if r["frame"] == "regulation_governance":
        v += "; shrinks" if round(r["diff"], 4) < c["diff_share"] else "; does not shrink"  # CA1 file is rounded to 4 places
    if r["frame"] in ("economy_labour", "regulation_governance"):  # the two gaps H3 names
        table.append(f"| {r['frame']} share gap, {r['chatbot']} | {cell(c['diff_share'], c['lo'], c['hi'])} | {cell(r['diff'], r['lo'], r['hi'])} | {v} |")
    rows.append({"result": f"{r['frame']} share gap", "group": r["chatbot"], "ca1_diff": c["diff_share"], "ca1_lo": c["lo"], "ca1_hi": c["hi"],
                 "diff": r["diff"], "lo": r["lo"], "hi": r["hi"], "verdict": v})
results = pd.DataFrame(rows)

# with v1.2 every number must equal CA1's committed tables (to their 4 decimal places)
if LEX.version == "1.2":
    assert np.allclose(results[["diff", "lo", "hi"]].round(4), results[["ca1_diff", "ca1_lo", "ca1_hi"]], atol=1e-4), "v1.2 rerun differs from CA1"
    if overlap:
        ca1_no = pd.read_csv(CA1 / "composition_differences_no_filter_overlap.csv")
        ca1_no = ca1_no[ca1_no["frame"] == "regulation_governance"].set_index("chatbot")
        assert np.allclose(gov_no["diff"].round(4), ca1_no.loc[gov_no.index, "diff_share"], atol=1e-4)
    print("check: v1.2 rerun equals CA1's committed results")

# ==== 7. Write ====
balance.round(4).to_csv(OUT / f"h3_balance_{TAG}.csv", index=False)
results.round(4).to_csv(OUT / f"h3_composition_{TAG}.csv", index=False)
md = [
    f"# H3: CA1 findings rescored with lexicon v{LEX.version}", "",
    f"Produced by `final_15_rerun_ca1_h3.py --lexicon {args.lexicon.as_posix()}`. CA1 method unchanged (rarefied entropy K = 5, "
    f"1,000 repeats; cluster bootstrap 5,000 draws, seed 42). Differences are chatbot minus news, 95% intervals.", "",
    "The same corpus was used to choose the v2.0 fixes (dev documents are part of it), which we state as a limitation.", "",
    *table, "",
]
if overlap:
    md += [f"Without the {len(overlap)} governance terms that overlap the on-topic filter ({', '.join(overlap)}); CA1 value pooled +0.079:", "",
           "| group | governance share gap |", "|---|---|"]
    md += [f"| {g} | {cell(r['diff'], r['lo'], r['hi'])} |" for g, r in gov_no.iterrows()]
md += ["", f"All six frames are in `h3_composition_{TAG}.csv`."]
(OUT / f"h3_before_after_{TAG}.md").write_text("\n".join(md) + "\n", encoding="utf-8")

# ---- Print a short summary ----
print("\n".join(table))
print("written:", OUT / f"h3_before_after_{TAG}.md")
