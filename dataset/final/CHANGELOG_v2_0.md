# Lexicon v2.0 changelog

Built by `final_12_build_v2_0.py` from `dataset/final/v2_0_decisions.csv` on 2026-12-15.
v1.2: 206 terms, 28 ambiguous. v2.0: 205 terms, 26 ambiguous, none rule k = 1.
Signed off: yes, by ANUJIN.
No source is a test document or a near-copy of one (checked by the script).

| # | action | frame | term | detail | reason | source |
|---|---|---|---|---|---|---|
| 1 | drop | innovation_opportunity | potential | removed from ambiguous list | Mostly an adjective in front of a risk (potential harm, potential misuse), not the opportunity sense; causes dev error 1084 and removing it breaks nothing | dev:1084;kwic |
| 2 | drop | economy_labour | industry | removed from ambiguous list | Names the AI sector or its actors (industry leaders, telco industry) rather than jobs or the economy; causes dev error 1051 and removing it breaks nothing | dev:1051;kwic |
| 3 | add | regulation_governance | legal |  | Missing governance word (legal frameworks, legal duty); fixes dev error 1051 and breaks nothing; not one of the on-topic filter words | dev:1051 |
| 4 | keep | risk_safety | safety |  | Core word of the frame; its one dev error (1136) is a mixed text, not a wrong sense | dev:1136 |
| 5 | keep | regulation_governance | standard |  | Most contexts are rules or technical standards (governance sense); removing it fixes 1003 but breaks 1095 | dev:1003;kwic |
| 6 | keep | economy_labour | cost |  | Contexts are economic (compliance costs, lower costs for consumers); removing it fixes 1051 but breaks 1085 | dev:1051;kwic |
| 7 | keep | regulation_governance | governance |  | Governance sense in the KWIC contexts; removing it breaks 3 dev labels | kwic |
| 8 | keep | regulation_governance | framework |  | Mostly regulatory or legal frameworks; removing it breaks 1139 | kwic |
| 9 | keep | regulation_governance | oversight |  | Governance sense in all KWIC contexts checked; no dev error | kwic |
| 10 | keep | regulation_governance | regulatory |  | Governance sense; removing it breaks 1095 | kwic |
| 11 | keep | economy_labour | market |  | Economic sense (AI market, market conditions); no dev error | kwic |
| 12 | keep | risk_safety | security |  | Mostly national or cyber security; no dev error; left for the BERT check | kwic |
| 13 | none_rule |  |  | none if fewer than 1 hit(s) | Keep the CA1 rule: k = 2 changes nothing on dev and k = 3 only fixes 1084, which dropping potential already fixes |  |
