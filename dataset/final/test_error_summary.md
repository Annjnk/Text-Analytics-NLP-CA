# Test error table (lexicon v1.2 and v2.0): summary

**Descriptive only.** The 100 test excerpts against `final_label`. Labels from `test_scores_by_excerpt.csv` (not re-scored); the words behind them from the frozen v1.2 and v2.0 matchers on the exact excerpt text, which give the same labels. Built as `dev_error_table.csv`: leave-one-word-out causes (items 2 and 5), the four rule types of amendment 4, item 3, in order, and the H1 numbers of item 3 and amendment 4, item 2. Rows no rule catches have error type *judge* and are not judged here. Rows in `test_error_table.csv`.

Document shares for the topic-word rule come from `hit_summary_v1_2.csv`, as on dev. *legal* (added in v2.0) is not in it, and the error type of 3 v2.0 rows depends on its share. Its share was counted with the v2.0 matcher in the same documents (the document set chosen as in `final_03_hit_log.py`, checked to reproduce every document count in `hit_summary_v1_2.csv`; no test document or near-copy): chatbot 36 of 166 (21.7%), news 130 of 363 (35.8%).

## Wrong labels and how they moved from v1.2 to v2.0

| version | wrong labels | unchanged | became right | became wrong | wrong both (label changed) |
|---|---|---|---|---|---|
| v1.2 | 63 | 56 | 2 |  | 5 |
| v2.0 | 64 | 56 |  | 3 | 5 |

## Error types

| error type | v1.2 | v1.2, also applies | v2.0 | v2.0, also applies |
|---|---|---|---|---|
| none-case | 4 | 0 | 4 | 0 |
| excerpt does not match the article | 2 | 0 | 2 | 0 |
| no vocabulary for the human's frame | 12 | 0 | 13 | 0 |
| topic word that fits every text | 10 | 2 | 9 | 3 |
| echo of the prompt | 0 | 12 | 0 | 13 |
| judge | 35 | 0 | 36 | 0 |

The first rule that applies is the error type; later rules that also apply, and *echo of the prompt* (a dictionary-frame term also matches in the chatbot prompt), are listed under `other_types`, as on dev.

## H1 numbers on test (descriptive only)

### v1.2

#### All 100 test excerpts

- Wrong labels: **63**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **12 of 63** (19.0%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **47 of 63**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 16; (b) keeping only some of one word's hits: 8 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 0 right labels to none); (c) none rule with k = 3: 0 (it would turn 0 right labels to none). Covered by at least one edit of types a to c: **16 of 63**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 11, 2: 11, 3 or more: 37, not possible (final label none): 4.

#### The 65 excerpts A and B labelled identically before discussion (words re-ranked on these)

- Wrong labels: **37**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **8 of 37** (21.6%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **28 of 37**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 9; (b) keeping only some of one word's hits: 3 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 0 right labels to none); (c) none rule with k = 3: 0 (it would turn 0 right labels to none). Covered by at least one edit of types a to c: **9 of 37**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 8, 2: 6, 3 or more: 22, not possible (final label none): 1.

#### Top 15 words by wrong labels caused (v1.2, all test excerpts)

| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | innovation | innovation_opportunity |  | 4 | 32 | 6 | 2 | 1 | yes |
| 2 | risk | risk_safety |  | 2 | 45 | 8 | 4 | 1 | yes |
| 3 | potential | innovation_opportunity | yes | 2 | 28 | 4 | 3 | 0 | yes |
| 4 | benefit | innovation_opportunity | yes | 2 | 17 | 2 | 4 | 0 | yes |
| 5 | governance | regulation_governance |  | 2 | 13 | 6 | 2 | 0 | yes |
| 6 | safety | risk_safety |  | 1 | 30 | 6 | 4 | 0 | yes |
| 7 | security | risk_safety | yes | 1 | 22 | 6 | 3 | 1 | yes |
| 8 | framework | regulation_governance | yes | 1 | 21 | 11 | 5 | 1 | yes |
| 9 | oversight | regulation_governance |  | 1 | 21 | 9 | 3 | 0 | yes |
| 10 | market | economy_labour | yes | 1 | 14 | 3 | 5 | 1 | yes |
| 11 | progress | innovation_opportunity | yes | 1 | 12 | 2 | 2 | 0 |  |
| 12 | safe | risk_safety | yes | 1 | 12 | 4 | 0 | 0 |  |
| 13 | child | rights_privacy | yes | 1 | 10 | 1 | 1 | 0 |  |
| 14 | copyright | rights_privacy |  | 1 | 9 | 1 | 3 | 3 |  |
| 15 | regulator | regulation_governance |  | 1 | 9 | 3 | 3 | 0 |  |

### v2.0

#### All 100 test excerpts

- Wrong labels: **64**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **11 of 64** (17.2%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **49 of 64**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 15; (b) keeping only some of one word's hits: 9 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 1 right labels to none); (c) none rule with k = 3: 0 (it would turn 1 right labels to none). Covered by at least one edit of types a to c: **15 of 64**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 14, 2: 7, 3 or more: 39, not possible (final label none): 4.

#### The 65 excerpts A and B labelled identically before discussion (words re-ranked on these)

- Wrong labels: **39**.
- **Strict (the item 3 rule, applied to test for description):** the top 10 words cover **8 of 39** (20.5%); against the 50% threshold this would not hold. H1 is judged on dev only.
- Wrong labels no single word can fix: **29 of 39**.
- *Exploratory (amendment 4, item 2), each edit on its own:* (a) removing one word, any word: 10; (b) keeping only some of one word's hits: 5 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 1 right labels to none); (c) none rule with k = 3: 0 (it would turn 1 right labels to none). Covered by at least one edit of types a to c: **10 of 39**.
- *Exploratory, type d (add vocabulary):* extra hits the human frame would need: 1: 11, 2: 4, 3 or more: 23, not possible (final label none): 1.

#### Top 15 words by wrong labels caused (v2.0, all test excerpts)

| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | innovation | innovation_opportunity |  | 3 | 33 | 5 | 2 | 1 | yes |
| 2 | risk | risk_safety |  | 2 | 46 | 8 | 4 | 2 | yes |
| 3 | safety | risk_safety |  | 2 | 31 | 6 | 4 | 1 | yes |
| 4 | accountability | regulation_governance |  | 2 | 26 | 12 | 5 | 1 | yes |
| 5 | framework | regulation_governance | yes | 2 | 22 | 13 | 5 | 1 | yes |
| 6 | legal | regulation_governance |  | 2 | 22 | 12 | 3 | 0 | yes |
| 7 | oversight | regulation_governance |  | 2 | 22 | 13 | 3 | 0 | yes |
| 8 | security | risk_safety | yes | 2 | 22 | 6 | 4 | 3 | yes |
| 9 | governance | regulation_governance |  | 2 | 13 | 6 | 2 | 0 | yes |
| 10 | accountable | regulation_governance |  | 2 | 12 | 6 | 1 | 0 | yes |
| 11 | safe | risk_safety | yes | 2 | 12 | 4 | 0 | 0 |  |
| 12 | lawsuit | regulation_governance |  | 2 | 9 | 4 | 0 | 0 |  |
| 13 | regulatory | regulation_governance |  | 1 | 34 | 13 | 4 | 1 |  |
| 14 | transparency | regulation_governance |  | 1 | 22 | 10 | 3 | 0 |  |
| 15 | benefit | innovation_opportunity | yes | 1 | 17 | 1 | 4 | 1 |  |

