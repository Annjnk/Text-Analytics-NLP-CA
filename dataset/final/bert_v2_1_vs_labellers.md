# BERT check (v2.1) against each labeller

Produced by `final_21_bert_vs_labellers.py`, with the configuration and seed of `final_14_bert_v2_1.py` (`bert_setup.json`: `google-bert/bert-base-uncased` at revision `86b5e0934494`, logistic regression with C = 1.0, balanced class weights and threshold 0.5; StratifiedGroupKFold with shuffle and seed 42, folds grouped by question for chatbot lines and by document for news lines, amendment 7).

Lines: the 70 lines labelled by both C and B. *BERT*: the out-of-fold predictions of the cross-validation in `bert_v2_1_results.md`; the classifiers are trained on C's labels, and each line is predicted by the classifier of the fold that held it out. *keep every hit*: v2.0, which counts every use, so it gives the frame sense for every line; only its accuracy is shown. Accuracy: share of lines with the same answer (frame sense or not). Kappa: Cohen's kappa over the two answers (`agreement.py`).

| word | lines | BERT vs C accuracy | BERT vs C kappa | BERT vs B accuracy | BERT vs B kappa | keep every hit vs C accuracy | keep every hit vs B accuracy |
|---|---|---|---|---|---|---|---|
| framework | 14 | 0.929 | 0.811 | 0.714 | 0.391 | 0.786 | 0.571 |
| standard | 14 | 0.929 | 0.837 | 0.714 | 0.472 | 0.714 | 0.357 |
| mandate | 14 | 0.929 | 0.632 | 0.643 | -0.207 | 0.929 | 0.786 |
| safe | 14 | 0.786 | 0.432 | 0.714 | 0.317 | 0.714 | 0.643 |
| security | 14 | 0.500 | 0.039 | 0.571 | 0.160 | 0.643 | 0.571 |
| all | 70 | 0.814 | 0.541 | 0.671 | 0.298 | 0.757 | 0.586 |

Checked by the script before writing: the cross-validation accuracy and macro F1 per word, and C vs B on the shared lines, equal `bert_v2_1_results.md`; the totals equal the numbers reported before this file was written.
