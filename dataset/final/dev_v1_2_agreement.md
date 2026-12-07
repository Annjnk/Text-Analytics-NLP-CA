# Dev set: lexicon v1.2 against the final labels

Pre-registration items 4 and 5 and amendments 5 and 6 in `dataset/analysis/DECISIONS.md`. Produced by `final_10_dev_dictionary_v1_2.py`: lexicon v1.2 (unchanged) on the exact text of the 50 dev excerpts, compared with `final_label`. Same definitions as CA1: `agreement.py`, labels = the six frames and none, the dictionary says none only when an excerpt has no hit, ties go to the first frame in lexicon order.

| scope | n | same label | agreement | kappa |
|---|---|---|---|---|
| all dev excerpts | 50 | 27 | 54.0% | 0.406 |
| final label is a frame | 49 | 27 | 55.1% | 0.414 |
| labelled identically by A and B before discussion | 28 | 14 | 50.0% | 0.304 |
| labelled identically, final label is a frame | 28 | 14 | 50.0% | 0.304 |

Human-human kappa, A vs B before discussion: **0.475** (agreement 56.0%, n = 50); it equals `dev_labeller_agreement.md`. Amendment 5 makes it the ceiling for the dictionary-vs-human kappa; it is not a threshold.

## Confusion matrix, all dev excerpts

| final label \ dictionary | innovation_opportunity | risk_safety | regulation_governance | rights_privacy | economy_labour | misinformation_integrity | none |
|---|---|---|---|---|---|---|---|
| innovation_opportunity | 1 | 3 | 1 | 0 | 0 | 0 | 0 |
| risk_safety | 0 | 10 | 4 | 1 | 1 | 0 | 0 |
| regulation_governance | 2 | 2 | 6 | 0 | 1 | 0 | 0 |
| rights_privacy | 0 | 1 | 0 | 2 | 0 | 0 | 0 |
| economy_labour | 1 | 1 | 3 | 0 | 6 | 0 | 0 |
| misinformation_integrity | 0 | 0 | 1 | 0 | 0 | 2 | 0 |
| none | 1 | 0 | 0 | 0 | 0 | 0 | 0 |

## Confusion matrix, the 28 excerpts labelled identically before discussion

| final label \ dictionary | innovation_opportunity | risk_safety | regulation_governance | rights_privacy | economy_labour | misinformation_integrity | none |
|---|---|---|---|---|---|---|---|
| innovation_opportunity | 0 | 2 | 1 | 0 | 0 | 0 | 0 |
| risk_safety | 0 | 8 | 2 | 1 | 1 | 0 | 0 |
| regulation_governance | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| rights_privacy | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| economy_labour | 0 | 1 | 2 | 0 | 4 | 0 | 0 |
| misinformation_integrity | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| none | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
