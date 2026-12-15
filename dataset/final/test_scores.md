# Test set: lexicon v1.2, v2.0 and v2.1 against the final labels

Produced by `final_16_score_test.py` (--unlock). Commit: HEAD 3488d24e838d1fb33396bf37af40d99e8cc6d97b; final_16_score_test.py last committed in c04aca8e9b74f58ee03c2c4a2cdd44180fdc1659.
Pre-registration items 1 to 8 and amendments 3, 5, 6 and 7 in `dataset/analysis/DECISIONS.md`. The 100 test excerpts are scored on their exact text (SHA-256 checked against `excerpt_manifest.csv`) against `final_label`. Same definitions as CA1: `agreement.py`, labels = the six frames and none, ties go to the first frame in lexicon order. None rule: none when an excerpt has no hit (k = 1) for v1.2, v2.0 (`none_min_hits` = 1) and v2.1.
Frozen files (hashes as in `v2_1_freeze.md`, tags `lexicon-v2.0` and `v2.1-classifiers`): `dataset/frames/frame_keywords_v2_0.json` 743620401150; `dataset/final/bert_setup.json` e2e97806df6d; `dataset/final/bert_v2_1_models.joblib` cb55f298f7ac.

## Final labels

- Excerpts: 100; skipped (missing in the scoring): 0; scored: 100.
- Resolved by (amendments 5 and 6): agreement 33, discussion 63, C 4.
- Final label equals: A and B (agreement) 33, A only 26, B only 35, neither 6.
- Flagged excerpts: none (neither sheet has a notes column).

## Agreement with the final labels (items 4 and 5)

| version | scope | n | same label | agreement | kappa |
|---|---|---|---|---|---|
| v1.2 | all | 100 | 38 | 38.0% | 0.225 |
| v1.2 | human chose a frame | 98 | 38 | 38.8% | 0.230 |
| v2.0 | all | 100 | 37 | 37.0% | 0.196 |
| v2.0 | human chose a frame | 98 | 37 | 37.8% | 0.201 |
| v2.1 | all | 100 | 39 | 39.0% | 0.220 |
| v2.1 | human chose a frame | 98 | 39 | 39.8% | 0.225 |

Human-human ceiling, A vs B before discussion (amendment 5, item 3): same label 33 of 100, kappa **0.202**; recomputed from the two original sheets and equal to `test_labeller_agreement.md`.
v2.1: 152 hard-word hits, 35 dropped by the classifiers.

## Comparisons (item 4)

### v2.0 vs v1.2 (H2)

- Labels changed: **10** (became right 2, became wrong 3, wrong both times 5).
- McNemar exact, two-sided, on the 5 discordant excerpts: p = 1.0000.
- Agreement 38.0% -> 37.0%: difference -0.010 [-0.050, +0.030].
- Kappa 0.225 -> 0.196: difference -0.029 [-0.090, +0.028].
- Paired bootstrap resampling excerpts, 5,000 draws, seed 42, percentile 95% interval; n = 100. Draws skipped in the kappa interval because kappa was undefined (amendment 8): 0.

| label_id | source | final label | v1.2 | v2.0 | |
|---|---|---|---|---|---|
| 1002 | chatbot | risk_safety | innovation_opportunity | regulation_governance | wrong both times |
| 1017 | news | misinformation_integrity | risk_safety | regulation_governance | wrong both times |
| 1052 | news | innovation_opportunity | innovation_opportunity | regulation_governance | became wrong |
| 1060 | chatbot | economy_labour | economy_labour | regulation_governance | became wrong |
| 1075 | chatbot | misinformation_integrity | innovation_opportunity | risk_safety | wrong both times |
| 1100 | news | misinformation_integrity | innovation_opportunity | misinformation_integrity | became right |
| 1116 | news | risk_safety | economy_labour | regulation_governance | wrong both times |
| 1128 | news | rights_privacy | rights_privacy | regulation_governance | became wrong |
| 1129 | chatbot | regulation_governance | rights_privacy | regulation_governance | became right |
| 1143 | news | innovation_opportunity | economy_labour | regulation_governance | wrong both times |

### v2.1 vs v2.0 (same settings; item 4 names v1.2 vs v2.0 only)

- Labels changed: **5** (became right 3, became wrong 1, wrong both times 1).
- McNemar exact, two-sided, on the 4 discordant excerpts: p = 0.6250.
- Agreement 37.0% -> 39.0%: difference +0.020 [-0.020, +0.060].
- Kappa 0.196 -> 0.220: difference +0.024 [-0.026, +0.075].
- Paired bootstrap resampling excerpts, 5,000 draws, seed 42, percentile 95% interval; n = 100. Draws skipped in the kappa interval because kappa was undefined (amendment 8): 0.

| label_id | source | final label | v2.0 | v2.1 | |
|---|---|---|---|---|---|
| 1026 | news | innovation_opportunity | regulation_governance | innovation_opportunity | became right |
| 1064 | chatbot | regulation_governance | risk_safety | regulation_governance | became right |
| 1075 | chatbot | misinformation_integrity | risk_safety | innovation_opportunity | wrong both times |
| 1126 | news | risk_safety | risk_safety | regulation_governance | became wrong |
| 1130 | chatbot | regulation_governance | risk_safety | regulation_governance | became right |

## Chatbots and news separately (descriptive only)

| version | scope | n | same label | agreement | kappa |
|---|---|---|---|---|---|
| v1.2 | chatbot | 50 | 20 | 40.0% | 0.218 |
| v1.2 | news | 50 | 18 | 36.0% | 0.217 |
| v2.0 | chatbot | 50 | 20 | 40.0% | 0.194 |
| v2.0 | news | 50 | 17 | 34.0% | 0.190 |
| v2.1 | chatbot | 50 | 22 | 44.0% | 0.240 |
| v2.1 | news | 50 | 17 | 34.0% | 0.190 |

Human-human, A vs B before discussion: chatbot 15 of 50, kappa 0.158; news 18 of 50, kappa 0.227.

## Precision and recall per label (descriptive only; all scored excerpts)

| label | n final | v1.2 n / precision / recall | v2.0 n / precision / recall | v2.1 n / precision / recall |
|---|---|---|---|---|
| innovation_opportunity | 12 | 14 / 0.214 / 0.250 | 10 / 0.200 / 0.167 | 12 / 0.250 / 0.250 |
| risk_safety | 18 | 20 / 0.200 / 0.222 | 20 / 0.200 / 0.222 | 16 / 0.188 / 0.167 |
| regulation_governance | 32 | 34 / 0.441 / 0.469 | 42 / 0.381 / 0.500 | 44 / 0.409 / 0.562 |
| rights_privacy | 12 | 13 / 0.462 / 0.500 | 11 / 0.455 / 0.417 | 11 / 0.455 / 0.417 |
| economy_labour | 12 | 15 / 0.467 / 0.583 | 12 / 0.500 / 0.500 | 12 / 0.500 / 0.500 |
| misinformation_integrity | 12 | 4 / 0.750 / 0.250 | 5 / 0.800 / 0.333 | 5 / 0.800 / 0.333 |
| none | 2 | 0 /  / 0.000 | 0 /  / 0.000 | 0 /  / 0.000 |

## Ablation (descriptive only)

Each v2.0 change switched on alone in v1.2, and switched off alone in v2.0. v2.0 with add legal switched off is the same lexicon as v1.2 with only the ambiguous-word fixes; both rows are kept.

| lexicon | column | scope | n | same label | agreement | kappa |
|---|---|---|---|---|---|---|
| v1.2 | v1.2 | all | 100 | 38 | 38.0% | 0.225 |
| v1.2 | v1.2 | human chose a frame | 98 | 38 | 38.8% | 0.230 |
| v1.2 + only the governance fix (add legal) | v1.2+legal | all | 100 | 37 | 37.0% | 0.203 |
| v1.2 + only the governance fix (add legal) | v1.2+legal | human chose a frame | 98 | 37 | 37.8% | 0.208 |
| v1.2 + only the ambiguous-word fixes (drop potential, industry) | v1.2-potential-industry | all | 100 | 38 | 38.0% | 0.219 |
| v1.2 + only the ambiguous-word fixes (drop potential, industry) | v1.2-potential-industry | human chose a frame | 98 | 38 | 38.8% | 0.224 |
| v2.0 | v2.0 | all | 100 | 37 | 37.0% | 0.196 |
| v2.0 | v2.0 | human chose a frame | 98 | 37 | 37.8% | 0.201 |
| v2.1 (v2.0 + the hard-word classifiers) | v2.1 | all | 100 | 39 | 39.0% | 0.220 |
| v2.1 (v2.0 + the hard-word classifiers) | v2.1 | human chose a frame | 98 | 39 | 39.8% | 0.225 |
| v2.0 with drop potential switched off | v2.0+potential | all | 100 | 36 | 36.0% | 0.186 |
| v2.0 with drop potential switched off | v2.0+potential | human chose a frame | 98 | 36 | 36.7% | 0.191 |
| v2.0 with drop industry switched off | v2.0+industry | all | 100 | 38 | 38.0% | 0.213 |
| v2.0 with drop industry switched off | v2.0+industry | human chose a frame | 98 | 38 | 38.8% | 0.218 |
| v2.0 with add legal switched off | v2.0-legal | all | 100 | 38 | 38.0% | 0.219 |
| v2.0 with add legal switched off | v2.0-legal | human chose a frame | 98 | 38 | 38.8% | 0.224 |

