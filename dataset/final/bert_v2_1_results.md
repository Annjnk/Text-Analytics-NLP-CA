# BERT check on the hard words (v2.1)

Produced by `final_14_bert_v2_1.py`. Hard words: framework, standard, mandate, safe, security. Model: `google-bert/bert-base-uncased` at revision `86b5e0934494`; settings in `bert_setup.json`.

## C vs B on the shared lines

| word | lines | same label | kappa |
|---|---|---|---|
| all | 70 | 71.4% | 0.373 |
| framework | 14 | 64.3% | 0.222 |
| mandate | 14 | 71.4% | -0.120 |
| safe | 14 | 92.9% | 0.837 |
| security | 14 | 64.3% | 0.255 |
| standard | 14 | 64.3% | 0.364 |

## Cross-validation per word (folds grouped by question for chatbot lines, by document for news lines)

*keep all* = v2.0, which counts every use. *majority* = always the more common answer.

| word | lines | frame sense | keep all | majority | BERT + LR accuracy | macro F1 | note |
|---|---|---|---|---|---|---|---|
| framework | 70 | 75.7% | 75.7% | 75.7% | 85.7% | 0.797 | 5 folds |
| standard | 70 | 62.9% | 62.9% | 62.9% | 88.6% | 0.876 | 5 folds |
| mandate | 70 | 85.7% | 85.7% | 85.7% | 91.4% | 0.809 | 5 folds |
| safe | 70 | 80.0% | 80.0% | 80.0% | 88.6% | 0.811 | 5 folds |
| security | 70 | 52.9% | 52.9% | 52.9% | 65.7% | 0.655 | 5 folds |

## Dev excerpts: v2.0 vs v2.1

Hard-word hits in dev: 76; dropped by the classifiers: 19. Labels changed: 2.

| lexicon | same label (of 50) | agreement | kappa |
|---|---|---|---|
| v2.0 | 29 | 58.0% | 0.457 |
| v2.1 | 30 | 60.0% | 0.483 |

Dev was used to choose v2.0, so these dev numbers are optimistic. The comparison that counts is on the test set.
