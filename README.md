# Framing AI regulation: chatbot answers vs news

Text Analytics & NLP, CA1 (50%), National College of Ireland (BSHDS4). Lecturer: Dr. Abdul Razzaq.

## Research question

How do AI chatbot answers and news articles differ in their emphasis on AI regulation frames, and how does this vary across prompt wording and news region?

- **H1:** chatbot answers spread their emphasis more evenly across six frames (higher rarefied frame entropy) than news articles.
- **H2:** that gap is smaller for leaning prompts (leaning_for / leaning_against) than for neutral prompts.
- **H3 (exploratory):** chatbot frame distributions are closer to some news regions (US, UK, EU, Other) than others (Jensen-Shannon divergence).

## Key findings

- **H1, partly supported:** Qwen answers spread their emphasis more evenly than news (+0.058, 95% CI [+0.037, +0.078]); Llama answers do not (−0.004 [−0.035, +0.027]); pooled, chatbots are slightly more even (+0.027 [+0.002, +0.051]).
- **H2, not supported:** prompt wording does not change the chatbot-minus-news gap.
- **H3, no region reliably closer:** the UK is nearest by point estimate, but no paired region difference excludes zero.
- **Style vs framing:** writing style separates chatbot answers from news almost perfectly (AUC 1.00); the six-frame mix alone reaches about 0.70.
- **Stance:** the two labellers agreed only weakly on the 20 shared texts (agreement 0.45, kappa 0.25 on four labels) before settling the disputed texts together. Against the adjudicated labels, the stance baselines (VADER, TF-IDF) score well above chance on all texts mostly because chatbot answers and news differ (kappa +0.19 and +0.50); within chatbot texts they reach +0.01 and +0.15, and within news texts +0.02 and +0.00.
- **Frame validation:** one labelled sheet (48 texts scored, 2 skipped). The dictionary's top frame agrees with the human label for 62.5% of texts (kappa 0.54; chatbot texts 0.64, news texts 0.42). Frames below the 0.6 bar: regulation/governance (0.31), economy/labour (0.58). There is no second labeller, so no frame reliability figure. Details and caveats are in `dataset/analysis/RESULTS.md`.

The six frames are innovation/opportunity, risk/safety, regulation/governance, rights/privacy, economy/labour and misinformation/integrity. Results are summarised in [`dataset/analysis/RESULTS.md`](dataset/analysis/RESULTS.md), and every analysis decision, with its date, is in [`dataset/analysis/DECISIONS.md`](dataset/analysis/DECISIONS.md).

## Data at a glance

| Corpus | Size | Source |
|---|---|---|
| Chatbot answers | 216 answers: 18 questions × 3 wordings × 2 models × 2 replicates | `llama3.1:8b` and `qwen3.5:9b`, run locally with Ollama |
| News articles | 420 articles from 285 outlets (US 133, Other 104, UK 101, EU 82), July 2025 to June 2026 | URLs from [`brewcoua/genai-gdelt-framing`](https://huggingface.co/datasets/brewcoua/genai-gdelt-framing) (CC BY 4.0), text scraped by us on 26–27 Oct 2026 |

## Repository structure

```
.
├── config.json                # every data path, read by all notebooks
├── framescore.py              # lexicon matcher and rarefied entropy
├── agreement.py               # Cohen's kappa and per-class agreement
├── report_numbers.py          # builds docs/report_numbers.md from the result files
├── requirements.txt           # dependencies (version ranges)
├── requirements.lock.txt      # exact versions used for the results
├── collect_answers.ipynb      # 01: collect the chatbot answers
├── news_corpus_v2.ipynb       # build the news corpus (current version)
├── news_corpus.ipynb          # first version, kept for the record; do not run
├── 02_ ... 10_*.ipynb         # analysis notebooks, run in order (see below)
├── dataset/                   # committed: everything except article text
│   ├── prompts.csv            # 54 prompts
│   ├── answers/               # answers.jsonl, run_metadata.json
│   ├── news/                  # URL lists, corpus log, corpus manifest (hashes)
│   ├── frames/                # lexicon v1.2, changelog, codebooks, review files
│   └── analysis/              # result tables and figures, RESULTS.md, DECISIONS.md
├── docs/                      # data_licensing_ethics.md, limitations.md, report_numbers.md
└── data/                      # NOT committed (git-ignored): article text, labelling sheets
```

`data/` holds publisher text and is never put on GitHub or in the submission ZIP. See [Getting the data](#getting-the-data).

## Setup

Tested with Python 3.12.

```bash
git clone https://github.com/Annjnk/Text-Analytics-NLP-CA
cd Text-Analytics-NLP-CA
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # or requirements.lock.txt for the exact versions (it also installs the spaCy model)
python -m spacy download en_core_web_sm
```

Main versions in `requirements.lock.txt` (a clean install; the committed results were reproduced from it, byte for byte): pandas 2.3.3, numpy 2.5.4, spaCy 3.8.18, scikit-learn 1.9.1, nltk 3.10.4, vaderSentiment 3.3.2, trafilatura 2.3.1, matplotlib 3.11.2.

Create a `.env` file in the repository root (it is git-ignored). It is only needed to scrape news:

```
NEWS_CONTACT=your-university-email
```

Ollama is only needed to regenerate the chatbot answers, which are already committed.

## Getting the data

**Chatbot answers** are committed in `dataset/answers/answers.jsonl`. Nothing to download.

**News articles.** The article text belongs to the publishers, so we do not redistribute it. The committed URL list (`dataset/news/urls_full.csv`), sampling settings and cleaning log let anyone rebuild the corpus:

1. Run `news_corpus_v2.ipynb`. It downloads the dataset parquet (about 90 MB) from Hugging Face into `data/` if it is missing, rebuilds the URL sample with seed 42, scrapes it (one request per second, robots.txt respected; our two runs took about 13 hours of wall-clock time including a pause), and cleans it into `data/news_clean.csv`.
2. Compare the result with `dataset/news/corpus_manifest.json` (row count and SHA-256 hash).

A rebuilt corpus will not be identical to ours: pages change, move or disappear after our access dates (26–27 Oct 2026, in `corpus_log.json`). The tables in `dataset/analysis/` were produced from the frozen 420-article corpus whose hash is in the manifest.

**Warning:** `news_corpus_v2.ipynb` writes to `data/news_clean.csv`. If you already have the frozen corpus there, back it up first, or point `news_corpus_csv` in `config.json` to a new file. Do not run `news_corpus.ipynb` (the first version) at all.

## Reproducing the results

Run the notebooks in this order. Every notebook reads its paths from `config.json` and writes its tables and figures to `dataset/analysis/` unless stated otherwise.

| Step | Notebook | What it does | Main outputs |
|---|---|---|---|
| 1 | `collect_answers.ipynb` | Runs the 54 prompts on both chatbots, 2 replicates each. Optional: the answers are committed | `dataset/answers/answers.jsonl`, `run_metadata.json` |
| 2 | `news_corpus_v2.ipynb` | Builds the news corpus (see above) | `data/news_clean.csv`, `dataset/news/*` |
| 3 | `02_chatbot_text_analysis.ipynb` | TF-IDF, n-grams, collocations, log-odds distinctive words, VADER tone | `tfidf_top_by_group.csv`, `ngrams_top.csv`, `collocations_by_chatbot.csv`, `chatbot_vs_news_log_odds.csv`, `vader_by_chatbot_wording.csv` |
| 4 | `03_frame_scoring.ipynb` | Scores every text on the six frames with lexicon v1.2 | `frame_scores_chatbot*.csv`, `frame_scores_news.csv`, `frame_mix_*.csv` |
| 5 | `04_corpus_audit.ipynb` | Deduplication, near-duplicate and on-topic checks. Changes nothing | `dedup_*.csv`, `near_duplicate*.csv` |
| 6 | `05_rarefied_entropy.ipynb` | **H1, H2, H3** with rarefied entropy and cluster bootstrap, plus all robustness runs | `h1_*.csv`, `h2_*.csv`, `h3_*.csv` |
| 7 | `06_style_vs_framing.ipynb` | Style vs framing classifiers, style-matched entropy, frame composition | `style_vs_framing_classifiers.csv`, `composition_*.csv` |
| 8 | `07_lexicon_signoff.ipynb` | Lexicon version, changelog and review files | `dataset/frames/*` |
| 9 | `08_validation_and_dataset_labels.ipynb` | Frame validation sheet, dictionary vs human labels, dictionary vs the dataset's own labels | `validation_*.csv`, `dataset_label_comparison_*.csv` |
| 10 | `09_stance_and_actors.ipynb` | Stance labelling sheets, inter-annotator agreement, stance baseline, named-entity actors | `stance_*.csv`, `actors_*.csv` |
| 11 | `10_limitations_and_ethics.ipynb` | Regenerates the ethics and limitations text and the report numbers from the result files | `docs/*.md` |

Step 3 (`02_chatbot_text_analysis.ipynb`) also runs on the chatbot answers alone. Steps 4 to 11 need `data/news_clean.csv` (steps 5, 8 and 11 also `data/scraped.csv`, step 9 also the dataset file `data/genai_gdelt_articles.parquet`): without it each of them stops at its first cell with a message that names the missing file, before reading or writing anything, so the committed tables in `dataset/analysis/` are never overwritten. Steps 9 and 10 also use the labelled sheets in `data/` (see `dataset/frames/validation_instructions.md` and `dataset/frames/stance_codebook.md`). Without them, those notebooks run their tests on dummy labels and skip the real scores.

## Final project (CA2): word-level fixes to the dictionary

The plan, hypotheses and every later change are in `dataset/analysis/DECISIONS.md`. Run the scripts from the repository root, in this order. Files in `data/` are git-ignored because they hold corpus text; everything in `dataset/final/` is committed.

| Step | Script | What it does | Main outputs |
|---|---|---|---|
| F1 | `final_01_draw_excerpts.py` | Draws the 150 excerpts (seed 42) and splits them into 50 dev and 100 test | `data/final_sheet_*.csv`, `dataset/final/excerpt_manifest.csv` |
| F2 | `final_02_check_framescore.py` | Checks that the hit-logging scorer gives the CA1 numbers | `dataset/final/framescore_v1_2_regression.csv` |
| F3 | `final_03_hit_log.py` | Logs every v1.2 hit in the documents the word work may use (no test documents) | `data/hit_log_v1_2.csv`, `dataset/final/hit_summary_v1_2.csv` |
| F4 | `final_04_ca1_error_table.py` | Which words caused the CA1 wrong labels | `dataset/final/ca1_error_*` |
| F5 | `final_05_check_val_vs_test.py` | Checks that no CA1 validation document is a test document or a near-copy of one | printed check |
| F6 | `final_06_kwic.py` | Keyword-in-context table for the governance and ambiguous terms | `data/final_kwic_v1_2.csv` |
| F7–F9 | `final_07_…`, `final_08_…`, `final_09_…` | Dev labeller agreement, the dev final-label file, and its checks | `dataset/final/dev_labeller_agreement.md`, `data/dev_final_labels.csv` |
| F10 | `final_10_dev_dictionary_v1_2.py` | v1.2 on dev, error table, H1 | `dataset/final/dev_*` |
| F11 | `final_11_v2_candidates.py` | Lists every word that could be changed for v2.0 | `data/v2_candidates.md` |
| F12 | `final_12_build_v2_0.py` | Builds v2.0 from `dataset/final/v2_0_decisions.csv`, writes the changelog, compares v1.2 and v2.0 on dev. Then `--sign-off NAME` and `--freeze` | `dataset/frames/frame_keywords_v2_0.json`, `dataset/final/CHANGELOG_v2_0.md`, `dev_v2_0_agreement.md`, `v2_0_freeze.md` |
| F13 | `final_13_bert_contexts.py` | Picks the 5 hard words (rule in `dataset/final/bert_setup.json`) and writes the BERT labelling sheets | `data/bert_lines_C.csv`, `data/bert_lines_B.csv`, `dataset/final/bert_lines_manifest.csv` |
| F14 | `final_14_bert_v2_1.py` | C vs B agreement, BERT + logistic regression per word (folds grouped by question for chatbot lines and by document for news lines, amendment 7), v2.0 vs v2.1 on dev | `dataset/final/bert_v2_1_models.joblib`, `bert_v2_1_results.md` |
| F15 | `final_15_rerun_ca1_h3.py --lexicon <file>` | H3: rescores the whole corpus and reruns the CA1 tests. With v1.2 it must reproduce CA1 exactly | `dataset/final/h3_before_after_<version>.md`, `h3_*.csv` |
| F17 | `final_17_test_final_labels.py` | Builds the test final-label file from the two test sheets and `data/test_agreed_labels.csv` (discussion and C), with the same checks as on dev | `data/test_final_labels.csv` |
| F18 | `final_18_test_labeller_agreement.py` | Test labeller agreement before discussion (A vs B, the ceiling for kappa), and the counts resolved by discussion and by C | `dataset/final/test_labeller_agreement.md` |
| F16 | `final_16_score_test.py --dry-run`, then `--unlock` | H2 and the test results: v1.2, v2.0 and v2.1 against the test final labels (agreement, kappa, labels changed, McNemar and paired bootstrap), chatbots and news, precision and recall per label, ablation. `--dry-run` runs on dev and must give the dev numbers; `--unlock` scores the test set once, from a clean commit with the frozen tags and hashes | `dataset/final/test_scores.md`, `test_scores_*.csv` |
| F19 | `final_19_test_error_table.py` | Test error table for v1.2 and v2.0 from the F16 labels, built as the dev one: wrong labels, how they moved from v1.2 to v2.0, the words behind them, leave-one-word-out causes, the rule error types, the judged type from `dataset/final/test_judged_types.csv` where no rule applies, and the H1 numbers, descriptive only | `dataset/final/test_error_table.csv`, `test_error_summary.md`, `data/test_examples.csv` |
| F21 | `final_21_bert_vs_labellers.py` | The BERT check against each labeller on the 70 lines labelled by both C and B: out-of-fold predictions of the F14 cross-validation (same configuration and seed, folds grouped as in amendment 7), accuracy and kappa against C and against B per word and in total, and keep every hit against both. Stops if it does not reproduce `bert_v2_1_results.md` | `dataset/final/bert_v2_1_vs_labellers.md` |
| test | `final_test_hit_log.py` | Regression test: the hit log gives the same hits as the scorer (runs on its own example texts, needs no data) | printed check |

**Order that matters.** F12 to F14 use dev and non-test documents only. v2.0 is frozen (F12 `--freeze`, then a git tag `lexicon-v2.0`), and `bert_setup.json` is final, before anyone scores the test excerpts. v2.1 is used through `v21.py` (`v21.label_texts(texts)`), so the test scoring runs exactly the same check as F14. F17 and F18 come before F16, which is run once with `--unlock`, after its `--dry-run` on dev. The first `--unlock` run used wrong final labels; amendment 9 in `DECISIONS.md` explains it. Its outputs are kept in `dataset/final/test_run1_wrong_labels/`, and `dataset/final/test_scores*` are from the second run.

The labelled sheets (`data/final_sheet_dev_*.csv`, `data/dev_final_labels.csv`, `data/bert_lines_*.csv`, `data/final_sheet_test_*.csv`, `data/test_agreed_labels.csv`, `data/test_final_labels.csv`) are not in the repository. Without them, the scripts that need them stop with a message that names the missing file, before writing anything.

F13, F14, F16 and F21 need three extra packages, listed in `requirements.txt`: `torch`, `transformers` and `joblib`. F14 downloads `bert-base-uncased` (about 440 MB) at the revision pinned in `bert_setup.json`, and runs on a CPU in a few minutes.

## Reproducibility

- Random seed 42 for sampling, rarefaction (1,000 draws at K = 5) and the 5,000-draw cluster bootstrap.
- Lexicon v1.2, signed off 27 Oct 2026, before any hypothesis test was run (`dataset/frames/CHANGELOG.md`).
- Corpus frozen 27 Oct 2026, with row count and SHA-256 hash in `dataset/news/corpus_manifest.json`.
- Model names, digests and generation settings for every chatbot run are in `dataset/answers/run_metadata.json`.
- Decisions that affect the analysis are dated in `dataset/analysis/DECISIONS.md`, written before the step they govern.

## Licence, ethics and limitations

- News URLs and metadata: `brewcoua/genai-gdelt-framing` (Couaran, Pathania and Nair, 2026), CC BY 4.0, built from GDELT (CC BY).
- Article text is scraped for non-commercial university research and not redistributed.
- Full details of collection conduct, model licences and ethics are in [`docs/data_licensing_ethics.md`](docs/data_licensing_ethics.md), and the study's limitations are in [`docs/limitations.md`](docs/limitations.md).
