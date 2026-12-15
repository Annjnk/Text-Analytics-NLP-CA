# Dev set: lexicon v2.0 against v1.2

Produced by `final_12_build_v2_0.py` on the 50 dev excerpts, against `final_label`.
**The v2.0 edits were chosen on dev, so these numbers are optimistic. H2 is judged on the test set only.**

| scope | lexicon | n | same label | agreement | kappa |
|---|---|---|---|---|---|
| all dev excerpts | v1.2 | 50 | 27 | 54.0% | 0.406 |
| all dev excerpts | v2.0 | 50 | 29 | 58.0% | 0.457 |
| final label is a frame | v1.2 | 49 | 27 | 55.1% | 0.414 |
| final label is a frame | v2.0 | 49 | 28 | 57.1% | 0.439 |

Labels changed: 3 (fixed 2, broken 0, wrong both times 1).

| label_id | final label | v1.2 | v2.0 |
|---|---|---|---|
| 1051 | regulation_governance | economy_labour | regulation_governance |
| 1068 | economy_labour | innovation_opportunity | regulation_governance |
| 1084 | none | innovation_opportunity | none |
