# Analysis decisions

Decisions are recorded here with their date, before the step they govern is run.

## 2026-10-29 – Main H1 scoring is full text; the 300-word cut becomes a robustness check

**Decision.** The main H1 analysis scores every text in full: chatbot answers whole, news articles whole (up to the 3,000-word corpus cap), with rarefied entropy (K = 5 frame hits drawn without replacement, at least 500 repeats, fixed seed, averaged).

**Robustness checks (not the main result):**
- topic-selected, length-matched news windows (target lengths drawn from each chatbot model's answer-length distribution)
- fixed 300 words from the start of every text
- fixed 150 words from the start of every text
- draw sizes K = 3 and K = 8
- bounds, pooled, and lexicon-variant runs (no governance frame, no ambiguous terms, with/without prompt-echo terms, no "lawsuit")

**What this replaces.** The earlier team rule "every text is cut to its first 300 words" (`MAX_WORDS` in `framescore.py`, used by notebooks 03 and 06) was the main scoring. It stays in the code and is now the "fixed 300" robustness check. `framescore.py` itself is not changed.

**Why.** A fixed cut treats the two groups unequally (it leaves Llama answers, median 224 words, untouched and trims Qwen and long articles), and the first words of a news article are not representative of the whole article. Rarefaction already controls the dependence of entropy on the number of hits, which is the part of length that matters for the estimator.

**Known limitation (to be stated next to the result).** Rarefaction fixes estimator bias, not real diversity: a longer article can genuinely cover more frames, which raises news entropy and so works against H1.

**State when written.** Lexicon v1.2, signed off 2026-10-27. `H_TESTS_ENABLED = False` in notebooks 05 and 06; no H1, H2 or H3 result file existed. This entry was written before the gates were opened.

## 2026-10-29 – "lawsuit" stays in the lexicon (v1.2 unchanged)
**Rule applied.** Add "lawsuit" to the ambiguous list (as v1.2.1) only if it does not fire in at least a handful of chatbot answers. A handful was read as 5 answers, fixed before looking at the H1 results.
**Result (full-text scoring).** It fires in 6 of 216 answers (7 hits; 2 Llama, 4 Qwen; 4 different questions; not in any prompt) and in 52 of 420 articles (122 hits). 6 is at least 5, so it stays and the lexicon stays v1.2. The count is close to the line, and the term is news-heavy, so the robustness table has a with/without-lawsuit row (`h1_lexicon_variants.csv`).

## 2026-10-29 – Housekeeping done before the gate was opened
- Corpus manifest: the lexicon hash now matches v1.2 and the stale-hash `lexicon_note` was removed.
- Codebooks: the human-review rule ("human review of automated decisions counts as rights_privacy; human oversight or human intervention as a control counts as regulation_governance") was added to `stance_codebook.md` and `validation_instructions.md`. The lexicon already agreed (`human review` in rights_privacy, `human intervention` in regulation_governance).
- Notebook 07: the gate check now passes when a gate is closed, or open with `signed_off` true in the lexicon; it fails if a gate is open or H1-H3 result files exist while the lexicon is unsigned.
- Notebook 03: test 3 (casing-fix regression) re-scores with the saved v1.1 lexicon snapshot, because the live lexicon is now v1.2.

## 2026-10-29 – Gates opened (`H_TESTS_ENABLED = True` in notebooks 05 and 06)
Full-text scoring, K = 5, 1,000 repeats, seed 42, 5,000-draw cluster bootstrap. Output tables are `h1_*.csv`, `h2_*.csv`, `h3_*.csv` in this folder.

Implementation choices not fixed in advance (stated so they can be questioned):
- "Prompt-echo terms" was run two ways: each answer loses the terms in its own prompt (chatbots only, as in notebook 03), and every term found in any prompt is dropped from both groups (symmetric). The symmetric run is the fairer between-group comparison.
- The pooled-counts interval uses the percentile bootstrap, with a bias-corrected "basic" interval added beside it because resampling 18 question clusters shifts the pooled bootstrap downward.
- H3 adds paired region-to-region JSD differences and a split-half noise floor, because overlapping per-region intervals cannot show that a chatbot is closer to one region.
- Windows: one target length per article per model; up to 3 non-overlapping windows; the window must itself pass the corpus on-topic rule; an article shorter than its target keeps all its words.
- The earlier "plain cut of each article to a target length" views in the old notebook 05 were replaced by the topic-selected windows.

## Final project, Day 1, before any excerpt is drawn

Written before any new analysis is run. Every point below was decided before looking at any new labels or test results.

1. **Design.** Dictionary v1.2 is the baseline. Fixing is done word by word. 150 new excerpts (75 chatbot, 75 news) are split into 50 dev and 100 test (dev = 25 chatbot + 25 news; test = 50 chatbot + 50 news), fixed seed 42. Nobody scores, prints or looks at dictionary output on the test excerpts until the dictionary version is frozen (git tag and hash).
2. **When a word "causes" a wrong label (leave-one-word-out).** For a text where the dictionary's top frame differs from the human frame, a word is a cause if removing all its hits changes the dictionary's top frame to the human's frame.
   - Ties between frames go to the first frame in lexicon order, as in CA1 notebook 08. The same rule applies after a word is removed.
3. **H1 success rule.** The top 10 words account for at least half of the wrong labels on dev. **Threshold, fixed now: at least 50% of the wrong labels on dev.**
   - Words are ranked by the number of dev wrong labels they cause; ties are broken by total hits in the wrong-label excerpts, then alphabetically.
   - If several words can each fix the same wrong label, each of them counts that label.
   - The H1 test: take the top 10 words; a wrong label is "covered" if at least one of them is a cause. H1 holds if covered labels are at least 50% of all dev wrong labels. Also report the count of wrong labels no single word can fix.
4. **H2 is judged on the test set only.** v1.2 versus v2.0, paired by excerpt: the difference in agreement and in kappa, with a cluster-free paired bootstrap 95% interval, plus an exact McNemar test, and the number of labels that changed.
   - Paired bootstrap resampling excerpts, 5,000 draws, seed 42, percentile 95% interval; McNemar exact two-sided.
5. **"none".** The dictionary outputs "none" when an excerpt has no hits, as in CA1. In the leave-one-word-out test, if removing a word's hits leaves zero hits, the new label is "none", and that counts as a fix only if the human label is "none". Agreement is reported on all excerpts and on the excerpts where the human chose a frame.
6. **H3 predictions, written now.** Qwen's balance score stays above news; the chatbots' economy-and-labour gap stays; the governance gap may shrink. Llama and pooled are reported as well, using the CA1 rarefied entropy (K = 5, 1,000 repeats, seed 42) and cluster bootstrap (5,000 draws, seed 42).
   - "Holds" means the point estimate keeps the CA1 sign and the 95% interval still excludes zero; "weakened" means the same sign but the interval includes zero; "reversed" means the sign changes. The governance gap "shrinks" if its point estimate is smaller than in CA1; report the interval either way.
   - "Holds", "weakened" and "reversed" are applied only to results whose CA1 interval excluded zero. The CA1 comparison values are:
     - Qwen balance score minus news: +0.058 [+0.037, +0.078] (`h1_main.csv`).
     - Pooled balance score minus news: +0.027 [+0.002, +0.051] (`h1_main.csv`), fragile (the interval excluded zero in 9 of the 14 CA1 robustness runs). Classified as holds / weakened / reversed, with no prediction.
     - Economy/labour gap: −0.114 pooled, with both models excluding zero (`composition_differences_vs_news.csv`).
     - Governance gap: +0.060 pooled [+0.006, +0.114] in the same file. "Shrinks" means the point estimate is below +0.060. If the 9 filter-overlap terms are still in the dictionary, also report the version without them and compare it with the CA1 value of +0.079.
     - Llama balance score (CA1 −0.004 [−0.035, +0.027], `h1_main.csv`), and Llama governance gap (CA1 +0.034 [−0.031, +0.100], `composition_differences_vs_news.csv`): the CA1 intervals included zero. For these, record "stays undetected" if the new interval includes zero and "emerges" if it excludes zero. No prediction is made for them.
7. **Exclusions when drawing the new excerpts.** The 50 CA1 validation excerpts, and every article whose chunk was read for the v1.2 review (the 60 chunks in notebook 07 section 4).
   - Exclusions apply at document level. A new excerpt may not come from any chatbot answer or news article that already has an excerpt in the CA1 validation sheet or was read in the v1.2 review, and no document is used twice in the new set. For chatbots, use at most one replicate per prompt and model. Each chosen answer is a separate document, and the same answer cannot be used twice.
8. **Fixed before the test set is unlocked.** The 5 hard words for the BERT check, the BERT model name and version, and its settings.

**State when written.** Lexicon v1.2 (signed off; 206 terms, 28 ambiguous terms). The CA1 repository ends at commit 78fb645. No new excerpt has been drawn, no new label collected and no dictionary output produced on any new excerpt; v2.0 does not exist. The 60 chunks of item 7 are 60 different news articles (24 with 0–1 hits and 36 with 2–4 hits, 15 per region); their ids are in the git-ignored `data/lexicon_review_lowhit_sample.csv`, and the ids of the 50 CA1 validation texts in `data/validation_sheet_key.csv`.

## Amendments made before any sheet was opened

All three amendments were made before anyone opened a labelling sheet, and no dictionary output had been produced on any excerpt. Amendments 1 and 2 were made after the first draw of the 150 excerpts: the five files of the first draw were deleted and the draw was rerun with `final_01_draw_excerpts.py` (seed 42). Amendment 3 was made after the rerun and does not change the draw. Everything else in the pre-registration is unchanged.

1. **Near-duplicates.** Two rules apply to the candidate pool.
   - At most one article per near-duplicate cluster in `dataset/analysis/near_duplicate_clusters.csv`. In each cluster, one eligible article is kept at random (seed 42) and the others are removed.
   - No two excerpts in the new set may share more than 50% of their wording, checked over all 150 excerpts, across dev and test. The wording share of a pair is the number of word 5-grams the two excerpts have in common, divided by the number of 5-grams in the shorter excerpt. If a pair is above 50%, the document with the higher id is removed from the pool and the whole draw is repeated with the same seed.

   The script prints the removed articles and saves them in `dataset/final/excerpt_pool_removed.csv`.
   **Reason.** In the first draw, two articles from the same cluster (news_0346 and news_0362) were both in the test set, and their excerpts were near copies: 94% of the shorter excerpt's word 5-grams also appeared in the other. One passage would have counted twice in the paired H2 comparison. A near-copy split across dev and test would also let words chosen on dev be checked on almost the same text in test.
2. **Split stratified by chatbot model × wording.** For chatbots, dev and test are now split within each model × wording cell; for news, within each region, as before. Dev stays at 25 chatbot + 25 news and test at 50 + 50.
   - Each cell gives a third of its excerpts to dev, rounded down. The one remaining dev place goes to the first cell listed (Llama, neutral), so dev keeps the CA1 split of 13 Llama and 12 Qwen.
   - Dev wording: 9 neutral, 8 leaning_for, 8 leaning_against. Test: 16, 17, 17.

   **Reason.** With the split stratified by model only, the first draw gave dev 6 neutral, 10 leaning_for and 9 leaning_against answers (test: 19, 15, 16). The wording changes what an answer argues and which words it uses. The words that cause wrong labels are chosen on dev, so dev should have the same wording mix as test.
3. **Test documents are kept out of the dictionary work.** The 100 test-set documents are excluded entirely from the keyword-in-context table, from the word-level error statistics and from the BERT context lines. These are the source chatbot answers and news articles of the test excerpts: the `source_doc_id` of every row with `split` = test in `dataset/final/excerpt_manifest.csv`. The 7 near-copies of test documents are excluded together with the 100 test documents from the hit log, the keyword-in-context table, the word-level error statistics and the BERT context lines: news_0025, news_0069, news_0085, news_0209, news_0254, news_0263 and news_0268. They are the documents in no excerpt that share a cluster in `dataset/analysis/near_duplicate_clusters.csv` with a test document, or are paired with one in `dataset/analysis/near_duplicates_remaining.csv`. Only dev documents and documents not used in any excerpt, apart from these 7, may be used for deciding keep, drop or "only in this phrase".
   **Reason.** H2 compares v1.2 with v2.0 on the test excerpts only, so v2.0 must be built without seeing any test text. Leaving out only the excerpts would not be enough. A test excerpt is a passage of its document: the first 300 words of an answer (the whole answer when it is shorter) or a 250 to 300 word window of an article. The rest of the document is about the same subject and uses the same words. A keyword-in-context line, an error count or a BERT context taken from it would therefore show how a word behaves in the test excerpt. A keep, drop or phrase decision based on that would be fitted to the test set and would bias the H2 comparison towards v2.0. The 7 near-copies are excluded for the same reason: they are in no excerpt themselves, but each repeats between 14% and 97% of a test excerpt's word 5-grams.

## Added after reading the CA1 error table, before any final-project label exists

Amendment 4 was made after lexicon v1.2 was compared with the human labels of the 48 scored CA1 validation excerpts (`final_04_ca1_error_table.py`, `dataset/final/ca1_error_table.csv`). No final-project label exists, and no dictionary output has been produced on any final-project excerpt. The strict H1 test in item 3 is kept exactly as pre-registered.

**CA1 result, recorded as a warning and not as a test.** Only 2 of the 18 CA1 wrong labels (11%) are fixable by removing one word. H1 is tested on the dev wrong labels only, so this result does not decide H1.

1. **Fix types, evaluated on dev in this order.**
   - (a) Remove a word.
   - (b) An "only in this phrase" restriction.
   - (c) A "none" rule: an excerpt is labelled none if its total hits are below k, with k chosen on dev only from {1, 2, 3}. k = 1 is the CA1 rule (none only when there is no hit).
   - (d) Add vocabulary for a frame, only from dev and CA1 contexts. Each addition is logged in `dataset/final/CHANGELOG_v2_0.md` with its source. None of the CA1 validation documents is a test document or a near-copy of one, so this stays within amendment 3.
2. **H1 is reported twice.** First, the strict single-word-removal coverage: the pre-registered test of item 3. Second, "covered by any word-level edit of types a to d", which is exploratory and labelled as such.
3. **Error taxonomy.** A new type, "no vocabulary for the human's frame", is assigned mechanically when the human frame has zero hits in the excerpt and the human label is not none. The CA1 rows that fit are reassigned by that rule, not by judgement: #30, #31, #32 and #48. "Topic word that fits every text" keeps its definition: at least half of the dictionary frame's hits come from words found in at least 40% of the documents of that source. The 40% threshold is an arbitrary operational choice.
   - **Rule order.** For each wrong label, the first rule that applies sets the error type, and the others are recorded as other types: (1) none-case, (2) excerpt does not match the article, (3) no vocabulary for the human's frame, (4) topic word that fits every text. Judged types apply only to rows that none of the four rules catches.
4. **CA1 labels are not changed.** No CA1 label is changed or relabelled.

## Keyword-in-context table

Settings fixed before `final_06_kwic.py` was first run. The script does not run the dictionary: it uses the hits already logged in `data/hit_log_v1_2.csv`.

- **Terms.** Every regulation_governance term of lexicon v1.2 and the 28 ambiguous terms.
- **Source.** Every corpus document in `data/hit_log_v1_2.csv` except the 100 test documents, the 7 near-copies named in amendment 3, and any document in a near-duplicate cluster with a test document (`dataset/analysis/near_duplicate_clusters.csv`). The script applies all three rules and reports which rule removed each document.
- **Window.** 8 words either side of the hit, within the same document. Words are the tokens of the dictionary's own spaCy tokenisation that contain at least one letter or digit, so punctuation and markdown symbols are not counted.
- **Sampling.** For each term, up to 20 hits at random (seed 42). Where a term has hits in both chatbot and news documents, they are taken evenly: up to 10 from each, and if one source has fewer than 10 hits, the other source fills the remaining places.
- **Columns.** term, frame, ambiguous flag, source type, doc id, context.
- **Output.** `data/final_kwic_v1_2.csv`. `data/` is git-ignored because the table holds corpus text; nothing from it goes into the repo.

A word with fewer than 10 contexts in this table is kept unchanged unless the dev errors give separate evidence against it.

## Added after the dev sheets were labelled, before the two sheets were compared

**Amendment 5.**

1. **Final label.** Two people (A and B) label each excerpt alone. If they gave the same label, that is the final label. If they differ, A and B discuss the excerpt using `codebook_v2.md` only, and the result is the final label. If they cannot agree, C decides, and C sees only the excerpt text and the two labels, never the dictionary output. The number of excerpts resolved by agreement, by discussion and by C is reported. The dictionary's labels are not seen by anyone until the final labels are fixed. This applies to the dev and the test sets. H1, H2, H3 and the error taxonomy use the final labels.
2. **Sensitivity for H1.** H1 is also reported on the dev excerpts that A and B labelled identically before any discussion.
3. **Human-human kappa.** Cohen's kappa between A and B, computed on their labels before any discussion, is reported for the dev set and for the test set. It is the ceiling for the dictionary-vs-human kappa. It is not a threshold, and no decision depends on it.
4. **Unclear excerpts.** There is no unclear category. Each labeller picks the best-fitting frame and notes the excerpt id in the notes column. Flagged excerpts stay in every analysis, and agreement is also reported without them. The "skip" rule in the codebook is unchanged: skipped excerpts are missing in the scoring, and their number is reported.

## Added after the dev final labels were set, before the dictionary was run on dev

**Amendment 6.**

1. The dev final labels were set as amendment 5 says: A and B discussed each disagreement using the codebook only, and C decided the ones they could not agree on. C saw only the excerpt text, the two original labels and the codebook, and no dictionary output.
2. Before that discussion, C had given a set of labels for all 22 disagreements. A and B did not see them before or during their discussion. That earlier set was not used as the final labels and is kept outside the repository as a record.
3. The counts by resolved_by (agreement, discussion, C) and by whether the final label equals A's, B's or neither are reported in the paper.
4. Amendment 5 is unchanged for the test set.

## Added after the hard words were chosen, before any BERT line is labelled

**Amendment 7.**

The cross-validation groups of the BERT check (`cv` in `dataset/final/bert_setup.json`) were `doc_id`. Chatbot answers to the same prompt share wording, so the groups are now `question_id` for chatbot lines and `doc_id` for news lines. The reason is that otherwise the cross-validation score would be inflated for words with mostly chatbot lines, such as mandate.

## Added before the test set is unlocked

**Amendment 8.**

In the paired bootstrap of item 4, a draw in which the kappa of either version is undefined is skipped: it is left out of the kappa interval, and the number of skipped draws is reported. Item 4 names v1.2 versus v2.0; the v2.1 versus v2.0 comparison uses the same bootstrap and the same McNemar test by extension.

## Added after the first test run, because its final labels were wrong

**Amendment 9.**

1. The first test run (commit `1e0fbe2`, outputs now in `dataset/final/test_run1_wrong_labels/`) scored the test set against wrong final labels. The two "original" test sheets it read were copies in which each labeller had already changed some labels after the discussion (Uuga 15, Anujin 17), so 32 disagreements were counted as agreements, and the final labels of the 35 rows left over did not come from the discussion record. Its human-human figure (65 of 100, kappa 0.583) is agreement after these changes, not before discussion.
2. The labels before discussion are the first sheets sent (Uuga's of 11 Dec, Anujin's original labels). Two separate records give the same labels: 33 of 100 agreed, and the same 67 disagreements.
3. The discussion record is `test_disagreements_to_discuss1.xlsx` (shared folder, 14 Dec), with the labellers' comments. It gives a final label for all 67 disagreements: 62 agreed in discussion, 4 decided by C (1010, 1115, 1124, 1144), and 1 with a final label but no entry in the resolved_by column (1147), counted as discussion.
4. `data/final_sheet_test_uuga.csv`, `data/final_sheet_test_anujin.csv` and `data/test_agreed_labels.csv` were rebuilt from these records, and F17, F18 and F16 were run again in that order. Nothing else changed: the lexicons, classifiers, settings and scripts are the frozen ones.
5. The first run's scores had been seen before this was found. The error was found by comparing the label files with the discussion record, not from the scores, and the new labels were fixed before the second run. Both runs are kept in the repository and reported. The second run is the result.

## Results freeze

The analysis is complete. The results are these committed files in `dataset/final/`, at commit `22f1ca69bdce9529e750b3c380528b4b3cab20bf`:

- dev: `dev_error_summary.md`, `dev_error_table.csv`, `dev_error_words.csv`, `dev_labeller_agreement.md`, `dev_v1_2_agreement.md`, `dev_v1_2_confusion.csv`, `dev_v1_2_confusion_agreed28.csv`, `dev_v2_0_agreement.md`
- test scores: `test_scores.md`, `test_scores_agreement.csv`, `test_scores_by_excerpt.csv`, `test_scores_comparisons.csv`, `test_scores_per_label.csv`
- test error table: `test_error_summary.md`, `test_error_table.csv`
- H3: `h3_before_after_v1_2.md`, `h3_balance_v1_2.csv`, `h3_composition_v1_2.csv`, `h3_before_after_v2_0.md`, `h3_balance_v2_0.csv`, `h3_composition_v2_0.csv`
- BERT check: `bert_v2_1_results.md`
- freeze records: `v2_0_freeze.md`, `v2_1_freeze.md`

The first test run is kept in `dataset/final/test_run1_wrong_labels/`; the second run is the result (amendment 9). The dev human-human figures (28 of 50, kappa 0.475) were checked by C against the dev discussion record. No new analysis is run after this entry, and any change to wording or presentation is not a change to a result. bert_v2_1_vs_labellers.md was added after this entry; it reproduces numbers reported before it, from the same configuration and seed.
