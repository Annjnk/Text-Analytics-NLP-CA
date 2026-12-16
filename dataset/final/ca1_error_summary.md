# CA1 error table: summary

Lexicon v1.2, the 48 scored excerpts of the CA1 validation sheet (24 chatbot, 24 news). The dictionary's top frame differs from the human frame for **18** of them. Produced by `final_04_ca1_error_table.py`; rows in `ca1_error_table.csv`, all words in `ca1_error_words.csv`. This is CA1 data, not the final-project dev set: the leave-one-word-out result below is a warning, not a test of H1 (amendment 4 in `dataset/analysis/DECISIONS.md`). No CA1 label is changed.

## Error types

| error type | basis | wrong labels | also applies (other type) |
|---|---|---|---|
| none-case | rule | 5 | 0 |
| excerpt does not match the article | rule | 1 | 0 |
| no vocabulary for the human's frame | rule | 4 | 0 |
| topic word that fits every text | rule | 0 | 1 |
| echo of the prompt | judged | 1 | 4 |
| second meaning of the word | judged | 2 | 1 |
| mixed text | judged | 5 | 2 |

The four rule types are applied in the order listed; the first that applies is the error type and any other that applies is listed under `other_types`. *No vocabulary for the human's frame*: the human frame has zero hits in the excerpt and the human label is not none. *Topic word that fits every text*: at least half of the dictionary frame's hits come from words found in at least 40% of the documents of that source (`hit_summary_v1_2.csv`); the 40% threshold is an arbitrary operational choice. Rows no rule applies to were judged from the keyword contexts and checked by Anujin and Laith; 8 of 23 differed on first pass (5 of 15 dev, 3 of 8 CA1); all settled to the recorded type (`error_type_basis` and `note` in the table). As an other type, *echo of the prompt* is a rule: a term of the dictionary's frame also matches in the chatbot prompt.

## Leave-one-word-out

- Wrong labels that one word's removal would fix: **2 of 18** (ids 9, 37).
- Wrong labels no single word can fix: **16 of 18**, of which 5 are none-cases.
- The top 10 words by wrong labels caused fix (cover) **2 of 18** wrong labels (11%). The pre-registered H1 threshold is 50% of the dev wrong labels; this CA1 figure is a warning only.

## Top 15 words by wrong labels caused

Ranked as in pre-registration item 3: wrong labels caused (leave-one-word-out), then total hits in the wrong-label excerpts, then alphabetically. Only 6 words cause a wrong label, so the rows below them are ordered by the tie-break alone. Words that never added a hit to a wrong frame (for example 'risk', whose hits in wrong-label excerpts all went to the human's frame) are left out of this table but kept in `ca1_error_words.csv`. *Pushed* = wrong labels where the word added hits to the dictionary's (wrong) frame; *supported* = right labels where it added hits to the correct frame; *needed* = right labels that removing it would break.

| # | term | frame | ambiguous | wrong caused | hits in wrong-label excerpts | wrong pushed | right supported | right needed |
|---|---|---|---|---|---|---|---|---|
| 1 | transparency | regulation_governance |  | 1 | 10 | 5 | 1 | 0 |
| 2 | accountability | regulation_governance |  | 1 | 7 | 6 | 1 | 0 |
| 3 | automation | economy_labour |  | 1 | 3 | 1 | 3 | 1 |
| 4 | accountable | regulation_governance |  | 1 | 1 | 1 | 0 | 0 |
| 5 | labour | economy_labour |  | 1 | 1 | 1 | 0 | 0 |
| 6 | productivity | economy_labour |  | 1 | 1 | 1 | 1 | 0 |
| 7 | market | economy_labour | yes | 0 | 18 | 4 | 4 | 1 |
| 8 | innovation | innovation_opportunity |  | 0 | 14 | 2 | 4 | 2 |
| 9 | approval | regulation_governance | yes | 0 | 13 | 3 | 0 | 0 |
| 10 | potential | innovation_opportunity | yes | 0 | 11 | 2 | 4 | 3 |
| 11 | safety | risk_safety |  | 0 | 9 | 1 | 4 | 4 |
| 12 | compliance | regulation_governance |  | 0 | 8 | 4 | 1 | 0 |
| 13 | regulatory | regulation_governance |  | 0 | 8 | 3 | 3 | 1 |
| 14 | regulator | regulation_governance |  | 0 | 7 | 3 | 2 | 0 |
| 15 | standard | regulation_governance | yes | 0 | 6 | 2 | 3 | 0 |
