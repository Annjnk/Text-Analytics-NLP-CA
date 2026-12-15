# Test labels: agreement between labellers A and B before discussion

Amendment 5, item 3, in `dataset/analysis/DECISIONS.md`. Produced by `final_18_test_labeller_agreement.py` from the two labelled test sheets, which are git-ignored. Labels are as given before any discussion; the dictionary was not run on any test excerpt and no dictionary output was used or shown. Same definitions as the dev report: `agreement.py`, labels = the six frames and none, `skip` counted as missing. No decision depends on this kappa.

| measure | value |
|---|---|
| excerpts on each sheet | 100 |
| skipped by A / by B | 0 / 0 |
| excerpts both labelled (n) | 100 |
| same label: final label by agreement | 33 of 100 (33.0%) |
| Cohen's kappa, A vs B | 0.202 |
| chatbot: same label, kappa | 15 of 50, 0.158 |
| news: same label, kappa | 18 of 50, 0.227 |
| excerpts flagged in notes | none (neither sheet has a notes column) |
| resolved by discussion | 63 |
| resolved by C | 4 |
| final label equals A / B / neither (of the 67 disagreements) | 26 / 35 / 6 |

No excerpt was flagged, so agreement without flagged excerpts is the same as above.

## Labels given

| label | A | B |
|---|---|---|
| innovation_opportunity | 13 | 12 |
| risk_safety | 33 | 15 |
| regulation_governance | 14 | 26 |
| rights_privacy | 13 | 18 |
| economy_labour | 20 | 13 |
| misinformation_integrity | 7 | 13 |
| none | 0 | 3 |

## Disagreements (67)

| label_id | A | B |
|---|---|---|
| 1001 | regulation_governance | economy_labour |
| 1002 | rights_privacy | risk_safety |
| 1006 | risk_safety | economy_labour |
| 1008 | innovation_opportunity | economy_labour |
| 1009 | risk_safety | innovation_opportunity |
| 1010 | rights_privacy | regulation_governance |
| 1012 | innovation_opportunity | rights_privacy |
| 1013 | economy_labour | regulation_governance |
| 1014 | regulation_governance | none |
| 1016 | economy_labour | risk_safety |
| 1017 | misinformation_integrity | risk_safety |
| 1018 | economy_labour | innovation_opportunity |
| 1019 | risk_safety | regulation_governance |
| 1022 | innovation_opportunity | economy_labour |
| 1024 | regulation_governance | rights_privacy |
| 1025 | rights_privacy | regulation_governance |
| 1028 | economy_labour | innovation_opportunity |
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
| 1123 | risk_safety | rights_privacy |
| 1124 | risk_safety | misinformation_integrity |
| 1128 | risk_safety | rights_privacy |
| 1129 | regulation_governance | rights_privacy |
| 1130 | risk_safety | regulation_governance |
| 1132 | risk_safety | rights_privacy |
| 1137 | risk_safety | rights_privacy |
| 1138 | rights_privacy | risk_safety |
| 1141 | regulation_governance | none |
| 1142 | risk_safety | misinformation_integrity |
| 1144 | risk_safety | regulation_governance |
| 1145 | regulation_governance | misinformation_integrity |
| 1147 | risk_safety | regulation_governance |
| 1149 | rights_privacy | regulation_governance |
| 1150 | innovation_opportunity | economy_labour |
