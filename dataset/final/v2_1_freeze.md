# Lexicon v2.1 freeze record

v2.1 = frozen lexicon v2.0 + the BERT check on the 5 hard words (`v21.py`; rule `v2_1_rule` in `bert_setup.json`). The classifiers were trained by `final_14_bert_v2_1.py` on C's labels of the 350 BERT lines; cross-validation and dev results are in `bert_v2_1_results.md`. Pre-registration item 8: these are fixed before the test set is unlocked.

| field | value |
|---|---|
| classifiers | `dataset/final/bert_v2_1_models.joblib` |
| SHA-256 (raw bytes) | `cb55f298f7ac8b2bc14ae4202ea78e1512e6122b91d5d4c99688a90261a91151` |
| size | 17,589 bytes |
| contents | one scikit-learn LogisticRegression per hard word (framework, standard, mandate, safe, security), 768 features each; no text |
| BERT settings | `dataset/final/bert_setup.json` |
| SHA-256 (LF line endings) | `e2e97806df6d71292a4ab9dc4ef2285afcb23a5f5af639f68b1612acb924d8cf` |
| lexicon v2.0 | `dataset/frames/frame_keywords_v2_0.json` |
| SHA-256 (LF line endings) | `743620401150d805f925755ac209d9a3ef9b26464e62ac25987203459665e093` (tag `lexicon-v2.0`; see the note in `v2_0_freeze.md`) |
| BERT model | `google-bert/bert-base-uncased` |
| BERT revision | `86b5e0934494bd15c9632b12f734a8a67f723594` |
| torch | 2.15.0 |
| transformers | 5.27.1 |
| scikit-learn | 1.9.1 |
| joblib | 1.6.0 |
| git tag | `v2.1-classifiers` |

The two JSON files are hashed with CRLF read as LF, as `file_hash` in `final_12_build_v2_0.py` does, so a Windows and a Mac or Linux copy give the same value. The joblib file is binary and is hashed as it is.

Check later with:

```
git show v2.1-classifiers:dataset/final/bert_v2_1_models.joblib | shasum -a 256
git show v2.1-classifiers:dataset/final/bert_setup.json | shasum -a 256
git show v2.1-classifiers:dataset/frames/frame_keywords_v2_0.json | shasum -a 256
```
