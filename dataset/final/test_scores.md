# Test set: lexicon v1.2, v2.0 and v2.1 against the final labels

Produced by `final_16_score_test.py` (--unlock). Commit: HEAD c04aca8e9b74f58ee03c2c4a2cdd44180fdc1659; final_16_score_test.py last committed in c04aca8e9b74f58ee03c2c4a2cdd44180fdc1659.
Pre-registration items 1 to 8 and amendments 3, 5, 6 and 7 in `dataset/analysis/DECISIONS.md`. The 100 test excerpts are scored on their exact text (SHA-256 checked against `excerpt_manifest.csv`) against `final_label`. Same definitions as CA1: `agreement.py`, labels = the six frames and none, ties go to the first frame in lexicon order. None rule: none when an excerpt has no hit (k = 1) for v1.2, v2.0 (`none_min_hits` = 1) and v2.1.
Frozen files (hashes as in `v2_1_freeze.md`, tags `lexicon-v2.0` and `v2.1-classifiers`): `dataset/frames/frame_keywords_v2_0.json` 743620401150; `dataset/final/bert_setup.json` e2e97806df6d; `dataset/final/bert_v2_1_models.joblib` cb55f298f7ac.

## Final labels

- Excerpts: 100; skipped (missing in the scoring): 0; scored: 100.
- Resolved by (amendments 5 and 6): agreement 65, discussion 32, C 3.
- Final label equals: A and B (agreement) 65, A only 24, B only 8, neither 3.
- Flagged excerpts: none (neither sheet has a notes column).

## Agreement with the final labels (items 4 and 5)

| version | scope | n | same label | agreement | kappa |
|---|---|---|---|---|---|
| v1.2 | all | 100 | 37 | 37.0% | 0.236 |
| v1.2 | human chose a frame | 96 | 37 | 38.5% | 0.248 |
| v2.0 | all | 100 | 36 | 36.0% | 0.221 |
| v2.0 | human chose a frame | 96 | 36 | 37.5% | 0.233 |
| v2.1 | all | 100 | 37 | 37.0% | 0.236 |
| v2.1 | human chose a frame | 96 | 37 | 38.5% | 0.248 |

Human-human ceiling, A vs B before discussion (amendment 5, item 3): same label 65 of 100, kappa **0.583**; recomputed from the two original sheets and equal to `test_labeller_agreement.md`.
v2.1: 152 hard-word hits, 35 dropped by the classifiers.

## Comparisons (item 4)

### v2.0 vs v1.2 (H2)

- Labels changed: **10** (became right 2, became wrong 3, wrong both times 5).
- McNemar exact, two-sided, on the 5 discordant excerpts: p = 1.0000.
- Agreement 37.0% -> 36.0%: difference -0.010 [-0.050, +0.030].
- Kappa 0.236 -> 0.221: difference -0.015 [-0.069, +0.037].
- Paired bootstrap resampling excerpts, 5,000 draws, seed 42, percentile 95% interval; n = 100. Draws skipped in the kappa interval because kappa was undefined (amendment 8): 0.

| label_id | source | final label | v1.2 | v2.0 | |
|---|---|---|---|---|---|
| 1002 | chatbot | rights_privacy | innovation_opportunity | regulation_governance | wrong both times |
| 1017 | news | misinformation_integrity | risk_safety | regulation_governance | wrong both times |
| 1052 | news | economy_labour | innovation_opportunity | regulation_governance | wrong both times |
| 1060 | chatbot | economy_labour | economy_labour | regulation_governance | became wrong |
| 1075 | chatbot | risk_safety | innovation_opportunity | risk_safety | became right |
| 1100 | news | misinformation_integrity | innovation_opportunity | misinformation_integrity | became right |
| 1116 | news | risk_safety | economy_labour | regulation_governance | wrong both times |
| 1128 | news | rights_privacy | rights_privacy | regulation_governance | became wrong |
| 1129 | chatbot | rights_privacy | rights_privacy | regulation_governance | became wrong |
| 1143 | news | innovation_opportunity | economy_labour | regulation_governance | wrong both times |

### v2.1 vs v2.0 (same settings; item 4 names v1.2 vs v2.0 only)

- Labels changed: **5** (became right 3, became wrong 2, wrong both times 0).
- McNemar exact, two-sided, on the 5 discordant excerpts: p = 1.0000.
- Agreement 36.0% -> 37.0%: difference +0.010 [-0.030, +0.050].
- Kappa 0.221 -> 0.236: difference +0.014 [-0.036, +0.066].
- Paired bootstrap resampling excerpts, 5,000 draws, seed 42, percentile 95% interval; n = 100. Draws skipped in the kappa interval because kappa was undefined (amendment 8): 0.

| label_id | source | final label | v2.0 | v2.1 | |
|---|---|---|---|---|---|
| 1026 | news | innovation_opportunity | regulation_governance | innovation_opportunity | became right |
| 1064 | chatbot | regulation_governance | risk_safety | regulation_governance | became right |
| 1075 | chatbot | risk_safety | risk_safety | innovation_opportunity | became wrong |
| 1126 | news | risk_safety | risk_safety | regulation_governance | became wrong |
| 1130 | chatbot | regulation_governance | risk_safety | regulation_governance | became right |

## Chatbots and news separately (descriptive only)

| version | scope | n | same label | agreement | kappa |
|---|---|---|---|---|---|
| v1.2 | chatbot | 50 | 19 | 38.0% | 0.237 |
| v1.2 | news | 50 | 18 | 36.0% | 0.229 |
| v2.0 | chatbot | 50 | 18 | 36.0% | 0.204 |
| v2.0 | news | 50 | 18 | 36.0% | 0.234 |
| v2.1 | chatbot | 50 | 19 | 38.0% | 0.230 |
| v2.1 | news | 50 | 18 | 36.0% | 0.235 |

Human-human, A vs B before discussion: chatbot 30 of 50, kappa 0.512; news 35 of 50, kappa 0.642.

## Precision and recall per label (descriptive only; all scored excerpts)

| label | n final | v1.2 n / precision / recall | v2.0 n / precision / recall | v2.1 n / precision / recall |
|---|---|---|---|---|
| innovation_opportunity | 12 | 14 / 0.357 / 0.417 | 10 / 0.500 / 0.417 | 12 / 0.500 / 0.500 |
| risk_safety | 21 | 20 / 0.300 / 0.286 | 20 / 0.350 / 0.333 | 16 / 0.312 / 0.238 |
| regulation_governance | 19 | 34 / 0.235 / 0.421 | 42 / 0.190 / 0.421 | 44 / 0.227 / 0.526 |
| rights_privacy | 16 | 13 / 0.692 / 0.562 | 11 / 0.636 / 0.438 | 11 / 0.636 / 0.438 |
| economy_labour | 18 | 15 / 0.533 / 0.444 | 12 / 0.583 / 0.389 | 12 / 0.583 / 0.389 |
| misinformation_integrity | 10 | 4 / 0.250 / 0.100 | 5 / 0.400 / 0.200 | 5 / 0.400 / 0.200 |
| none | 4 | 0 /  / 0.000 | 0 /  / 0.000 | 0 /  / 0.000 |

## Ablation (descriptive only)

Each v2.0 change switched on alone in v1.2, and switched off alone in v2.0. v2.0 with add legal switched off is the same lexicon as v1.2 with only the ambiguous-word fixes; both rows are kept.

| lexicon | column | scope | n | same label | agreement | kappa |
|---|---|---|---|---|---|---|
| v1.2 | v1.2 | all | 100 | 37 | 37.0% | 0.236 |
| v1.2 | v1.2 | human chose a frame | 96 | 37 | 38.5% | 0.248 |
| v1.2 + only the governance fix (add legal) | v1.2+legal | all | 100 | 35 | 35.0% | 0.211 |
| v1.2 + only the governance fix (add legal) | v1.2+legal | human chose a frame | 96 | 35 | 36.5% | 0.222 |
| v1.2 + only the ambiguous-word fixes (drop potential, industry) | v1.2-potential-industry | all | 100 | 38 | 38.0% | 0.247 |
| v1.2 + only the ambiguous-word fixes (drop potential, industry) | v1.2-potential-industry | human chose a frame | 96 | 38 | 39.6% | 0.260 |
| v2.0 | v2.0 | all | 100 | 36 | 36.0% | 0.221 |
| v2.0 | v2.0 | human chose a frame | 96 | 36 | 37.5% | 0.233 |
| v2.1 (v2.0 + the hard-word classifiers) | v2.1 | all | 100 | 37 | 37.0% | 0.236 |
| v2.1 (v2.0 + the hard-word classifiers) | v2.1 | human chose a frame | 96 | 37 | 38.5% | 0.248 |
| v2.0 with drop potential switched off | v2.0+potential | all | 100 | 34 | 34.0% | 0.198 |
| v2.0 with drop potential switched off | v2.0+potential | human chose a frame | 96 | 34 | 35.4% | 0.209 |
| v2.0 with drop industry switched off | v2.0+industry | all | 100 | 37 | 37.0% | 0.234 |
| v2.0 with drop industry switched off | v2.0+industry | human chose a frame | 96 | 37 | 38.5% | 0.246 |
| v2.0 with add legal switched off | v2.0-legal | all | 100 | 38 | 38.0% | 0.247 |
| v2.0 with add legal switched off | v2.0-legal | human chose a frame | 96 | 38 | 39.6% | 0.260 |

