# Test error table (lexicon v1.2 and v2.0): summary

**Descriptive only; H1 is judged on dev.** Produced by `final_19_test_error_table.py`. The 100 test excerpts against the corrected `final_label` (amendment 9). Labels from `test_scores_by_excerpt.csv`, the second F16 run (not re-scored); the words behind them from the frozen v1.2 and v2.0 matchers on the exact excerpt text, which give the same labels. Built as `dev_error_table.csv`: leave-one-word-out causes (items 2 and 5), the four rule types of amendment 4, item 3, in order, and the H1 numbers of item 3 and amendment 4, item 2. Rows no rule catches take their judged type from `test_judged_types.csv` (the judged types of the CA1 and dev tables: echo of the prompt, second meaning of the word, mixed text; one type per excerpt, used for both versions). Rows in `test_error_table.csv`.

Document shares for the topic-word rule come from `hit_summary_v1_2.csv`, as on dev. *legal* (added in v2.0) is not in it, and the error type of 3 v2.0 rows depends on its share. Its share was counted with the v2.0 matcher in the same documents (the document set chosen as in `final_03_hit_log.py`, checked to reproduce every document count in `hit_summary_v1_2.csv`; no test document or near-copy): chatbot 36 of 166 (21.7%), news 130 of 363 (35.8%).

## Wrong labels and how they moved from v1.2 to v2.0

| version | wrong labels | unchanged | became right | became wrong | wrong both (label changed) |
|---|---|---|---|---|---|
| v1.2 | 62 | 55 | 2 |  | 5 |
| v2.0 | 63 | 55 |  | 3 | 5 |

## Error types

| error type | v1.2 | v1.2, also applies | v2.0 | v2.0, also applies |
|---|---|---|---|---|
| none-case | 2 | 0 | 2 | 0 |
| excerpt does not match the article | 2 | 0 | 2 | 0 |
| no vocabulary for the human's frame | 10 | 0 | 10 | 0 |
| topic word that fits every text | 9 | 2 | 9 | 2 |
| echo of the prompt | 10 | 6 | 10 | 6 |
| second meaning of the word | 4 | 0 | 5 | 0 |
| mixed text | 25 | 0 | 25 | 0 |

The first rule that applies is the error type; later rules that also apply, and *echo of the prompt* (a dictionary-frame term also matches in the chatbot prompt), are listed under `other_types`, as on dev. Rows no rule catches have the judged type (`error_type_basis`: judged; no rule applies).

## H1 numbers on test (descriptive only)

### v1.2

#### All 100 test excerpts

- Wrong labels: **62**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **14 of 62** (22.6%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **45 of 62**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 17; (b) keeping only some of one word's hits: 7 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 0 right labels to none); (c) none rule with k = 3: 0 (it would turn 0 right labels to none). Covered by at least one edit of types a to c: **17 of 62**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 11, 2: 15, 3 or more: 34, not possible (final label none): 2.

#### The 33 excerpts A and B labelled identically before discussion (words re-ranked on these)

- Wrong labels: **14**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **5 of 14** (35.7%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **9 of 14**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 5; (b) keeping only some of one word's hits: 2 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 0 right labels to none); (c) none rule with k = 3: 0 (it would turn 0 right labels to none). Covered by at least one edit of types a to c: **5 of 14**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 6, 2: 2, 3 or more: 6, not possible (final label none): 0.

#### Top 15 words by wrong labels caused (v1.2, all test excerpts)

| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | innovation | innovation_opportunity |  | 4 | 33 | 7 | 1 | 1 | yes |
| 2 | risk | risk_safety |  | 3 | 47 | 10 | 2 | 0 | yes |
| 3 | security | risk_safety | yes | 2 | 29 | 7 | 2 | 0 | yes |
| 4 | governance | regulation_governance |  | 2 | 15 | 6 | 2 | 0 | yes |
| 5 | safety | risk_safety |  | 1 | 28 | 7 | 3 | 0 | yes |
| 6 | potential | innovation_opportunity | yes | 1 | 26 | 7 | 0 | 0 | yes |
| 7 | accountability | regulation_governance |  | 1 | 21 | 7 | 8 | 2 | yes |
| 8 | framework | regulation_governance | yes | 1 | 20 | 7 | 9 | 1 | yes |
| 9 | oversight | regulation_governance |  | 1 | 19 | 5 | 7 | 0 | yes |
| 10 | copyright | rights_privacy |  | 1 | 15 | 2 | 2 | 2 | yes |
| 11 | market | economy_labour | yes | 1 | 15 | 3 | 5 | 1 |  |
| 12 | progress | innovation_opportunity | yes | 1 | 13 | 4 | 0 | 0 |  |
| 13 | human review | rights_privacy |  | 1 | 9 | 2 | 1 | 1 |  |
| 14 | lawsuit | regulation_governance |  | 1 | 6 | 3 | 0 | 0 |  |
| 15 | experimentation | innovation_opportunity |  | 1 | 5 | 3 | 0 | 0 |  |

### v2.0

#### All 100 test excerpts

- Wrong labels: **63**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **14 of 63** (22.2%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **46 of 63**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 17; (b) keeping only some of one word's hits: 11 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 1 right labels to none); (c) none rule with k = 3: 0 (it would turn 1 right labels to none). Covered by at least one edit of types a to c: **17 of 63**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 16, 2: 9, 3 or more: 36, not possible (final label none): 2.

#### The 33 excerpts A and B labelled identically before discussion (words re-ranked on these)

- Wrong labels: **14**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **4 of 14** (28.6%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **10 of 14**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 4; (b) keeping only some of one word's hits: 2 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 1 right labels to none); (c) none rule with k = 3: 0 (it would turn 1 right labels to none). Covered by at least one edit of types a to c: **4 of 14**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 6, 2: 1, 3 or more: 7, not possible (final label none): 0.

#### Top 15 words by wrong labels caused (v2.0, all test excerpts)

| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | risk | risk_safety |  | 3 | 46 | 10 | 2 | 1 | yes |
| 2 | innovation | innovation_opportunity |  | 3 | 34 | 6 | 1 | 1 | yes |
| 3 | security | risk_safety | yes | 3 | 30 | 8 | 2 | 1 | yes |
| 4 | safety | risk_safety |  | 3 | 27 | 7 | 3 | 0 | yes |
| 5 | accountability | regulation_governance |  | 2 | 21 | 8 | 9 | 2 | yes |
| 6 | legal | regulation_governance |  | 2 | 20 | 7 | 8 | 1 | yes |
| 7 | oversight | regulation_governance |  | 2 | 20 | 8 | 8 | 1 | yes |
| 8 | governance | regulation_governance |  | 2 | 15 | 6 | 2 | 0 | yes |
| 9 | harmful | risk_safety |  | 2 | 9 | 3 | 1 | 0 | yes |
| 10 | lawsuit | regulation_governance |  | 2 | 9 | 4 | 0 | 0 | yes |
| 11 | high stake | risk_safety |  | 2 | 7 | 4 | 0 | 0 |  |
| 12 | failure | risk_safety | yes | 2 | 3 | 3 | 0 | 0 |  |
| 13 | regulatory | regulation_governance |  | 1 | 34 | 11 | 6 | 2 |  |
| 14 | transparency | regulation_governance |  | 1 | 20 | 7 | 6 | 0 |  |
| 15 | framework | regulation_governance | yes | 1 | 19 | 8 | 10 | 2 |  |

