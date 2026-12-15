# Test labels: agreement between labellers A and B before discussion

Amendment 5, item 3, in `dataset/analysis/DECISIONS.md`. Produced by `final_18_test_labeller_agreement.py` from the two labelled test sheets, which are git-ignored. Labels are as given before any discussion; the dictionary was not run on any test excerpt and no dictionary output was used or shown. Same definitions as the dev report: `agreement.py`, labels = the six frames and none, `skip` counted as missing. No decision depends on this kappa.

| measure | value |
|---|---|
| excerpts on each sheet | 100 |
| skipped by A / by B | 0 / 0 |
| excerpts both labelled (n) | 100 |
| same label: final label by agreement | 65 of 100 (65.0%) |
| Cohen's kappa, A vs B | 0.583 |
| chatbot: same label, kappa | 30 of 50, 0.512 |
| news: same label, kappa | 35 of 50, 0.642 |
| excerpts flagged in notes | none (neither sheet has a notes column) |
| resolved by discussion | 32 |
| resolved by C | 3 |
| final label equals A / B / neither (of the 35 disagreements) | 24 / 8 / 3 |

No excerpt was flagged, so agreement without flagged excerpts is the same as above.

## Labels given

| label | A | B |
|---|---|---|
| innovation_opportunity | 12 | 12 |
| risk_safety | 25 | 15 |
| regulation_governance | 15 | 25 |
| rights_privacy | 16 | 19 |
| economy_labour | 21 | 13 |
| misinformation_integrity | 10 | 14 |
| none | 1 | 2 |

## Disagreements (35)

| label_id | A | B |
|---|---|---|
| 1029 | regulation_governance | misinformation_integrity |
| 1031 | misinformation_integrity | regulation_governance |
| 1034 | risk_safety | regulation_governance |
| 1035 | risk_safety | rights_privacy |
| 1036 | rights_privacy | misinformation_integrity |
| 1040 | risk_safety | misinformation_integrity |
| 1042 | innovation_opportunity | none |
| 1045 | innovation_opportunity | regulation_governance |
| 1050 | economy_labour | innovation_opportunity |
| 1052 | economy_labour | innovation_opportunity |
| 1055 | risk_safety | regulation_governance |
| 1056 | economy_labour | regulation_governance |
| 1059 | regulation_governance | risk_safety |
| 1062 | risk_safety | misinformation_integrity |
| 1064 | regulation_governance | risk_safety |
| 1075 | risk_safety | misinformation_integrity |
| 1077 | risk_safety | rights_privacy |
| 1080 | economy_labour | risk_safety |
| 1081 | risk_safety | regulation_governance |
| 1082 | risk_safety | regulation_governance |
| 1086 | innovation_opportunity | regulation_governance |
| 1089 | misinformation_integrity | rights_privacy |
| 1090 | risk_safety | regulation_governance |
| 1092 | economy_labour | innovation_opportunity |
| 1093 | rights_privacy | risk_safety |
| 1096 | risk_safety | rights_privacy |
| 1097 | misinformation_integrity | regulation_governance |
| 1104 | economy_labour | misinformation_integrity |
| 1106 | economy_labour | regulation_governance |
| 1107 | risk_safety | rights_privacy |
| 1108 | risk_safety | regulation_governance |
| 1112 | risk_safety | regulation_governance |
| 1115 | economy_labour | innovation_opportunity |
| 1117 | risk_safety | misinformation_integrity |
| 1118 | innovation_opportunity | risk_safety |
