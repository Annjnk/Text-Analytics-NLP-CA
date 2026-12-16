# Dev error table (lexicon v1.2): summary

The 50 dev excerpts against `final_label`: the dictionary's top frame differs for **23** of them. Produced by `final_10_dev_dictionary_v1_2.py`; rows in `dev_error_table.csv`, all words in `dev_error_words.csv`, agreement in `dev_v1_2_agreement.md`. Rules as in the pre-registration (items 2, 3 and 5) and amendments 4 and 5.

## Error types

| error type | basis | wrong labels | also applies (other type) |
|---|---|---|---|
| none-case | rule | 1 | 0 |
| excerpt does not match the article | rule | 0 | 1 |
| no vocabulary for the human's frame | rule | 3 | 0 |
| topic word that fits every text | rule | 4 | 1 |
| echo of the prompt | judged | 3 | 2 |
| second meaning of the word | judged | 3 | 1 |
| mixed text | judged | 9 | 2 |

Rule types are applied in the order listed (amendment 4, item 3); rows no rule applies to were judged from the keyword contexts and checked by Anujin and Laith; 8 of 23 differed on first pass (5 of 15 dev, 3 of 8 CA1); all settled to the recorded type (`error_type_basis` and `note`). *Topic word*: at least half of the dictionary frame's hits come from words found in at least 40% of the documents of that source (`hit_summary_v1_2.csv`); the 40% threshold is an arbitrary operational choice. For news excerpts, *excerpt does not match the article* applies the corpus on-topic rule to the excerpt.

## H1

### All 50 dev excerpts (the pre-registered test)

- Wrong labels: **23**.
- **Strict (pre-registered test):** the top 10 words cover **4 of 23** (17.4%). The threshold is 50%, so H1 **does not hold**.
- Wrong labels no single word can fix: **19 of 23**.
- *Exploratory (amendment 4, item 2), each edit applied on its own:* (a) removing one word, any word: 4; (b) keeping only some of one word's hits: 2 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 0 right labels to none); (c) none rule with k = 3: 1 (it would turn 0 right labels to none). Covered by at least one edit of types a to c: **4 of 23**.
- *Exploratory, type d (add vocabulary):* not countable before words are proposed. Extra hits the human frame would need: 1: 2, 2: 9, 3 or more: 11, not possible (final label none): 1.

### Sensitivity: the 28 excerpts labelled identically before discussion (amendment 5, item 2; words re-ranked on these)

- Wrong labels: **14**.
- **Strict (pre-registered test):** the top 10 words cover **2 of 14** (14.3%). The threshold is 50%, so H1 **does not hold**.
- Wrong labels no single word can fix: **12 of 14**.
- *Exploratory (amendment 4, item 2), each edit applied on its own:* (a) removing one word, any word: 2; (b) keeping only some of one word's hits: 1 (0 not already covered by a); (c) none rule with k = 2: 0 (it would turn 0 right labels to none); (c) none rule with k = 3: 0 (it would turn 0 right labels to none). Covered by at least one edit of types a to c: **2 of 14**.
- *Exploratory, type d (add vocabulary):* not countable before words are proposed. Extra hits the human frame would need: 1: 2, 2: 6, 3 or more: 6, not possible (final label none): 0.

## Top 15 words by wrong labels caused (all dev excerpts; the first 10 are the H1 top 10)

Ranked as in pre-registration item 3: wrong labels caused (leave-one-word-out), then total hits in the wrong-label excerpts, then alphabetically. Words that never added a hit to a wrong frame are left out of this table but kept in `dev_error_words.csv`. *Pushed* = wrong labels where the word added hits to the dictionary's (wrong) frame; *supported* = right labels where it added hits to the correct frame; *needed* = right labels that removing it would break.

| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed | top 10 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | safety | risk_safety |  | 1 | 22 | 3 | 8 | 0 | yes |
| 2 | potential | innovation_opportunity | yes | 1 | 14 | 4 | 0 | 0 | yes |
| 3 | standard | regulation_governance | yes | 1 | 13 | 4 | 3 | 1 | yes |
| 4 | industry | economy_labour | yes | 1 | 8 | 2 | 0 | 0 | yes |
| 5 | cost | economy_labour | yes | 1 | 5 | 1 | 4 | 1 | yes |
| 6 | risk | risk_safety |  | 0 | 18 | 5 | 6 | 1 | yes |
| 7 | governance | regulation_governance |  | 0 | 15 | 5 | 3 | 3 | yes |
| 8 | innovation | innovation_opportunity |  | 0 | 12 | 1 | 1 | 0 | yes |
| 9 | framework | regulation_governance | yes | 0 | 10 | 5 | 4 | 1 | yes |
| 10 | oversight | regulation_governance |  | 0 | 10 | 6 | 2 | 0 | yes |
| 11 | benefit | innovation_opportunity | yes | 0 | 7 | 1 | 0 | 0 |  |
| 12 | regulatory | regulation_governance |  | 0 | 7 | 4 | 3 | 1 |  |
| 13 | security | risk_safety | yes | 0 | 7 | 2 | 6 | 0 |  |
| 14 | market | economy_labour | yes | 0 | 6 | 1 | 3 | 0 |  |
| 15 | safe | risk_safety | yes | 0 | 6 | 3 | 2 | 0 |  |
