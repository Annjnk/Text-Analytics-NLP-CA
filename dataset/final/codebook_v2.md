# Frame codebook v2 (final project)

Use this codebook to label the final-project excerpts: the dev and test labelling sheets in `data/`. The labelling task is the same as in CA1: the same six frames, one label per excerpt and the same tie rule, so the labels stay comparable with CA1. v2 adds four things:

- a definition of each frame that also says what does not belong to it;
- a concrete rule for `none`;
- boundary rules for the frame pairs where most CA1 disagreements happened;
- two short examples per frame.

Every example in this codebook was written by us for this document. None is taken from a news article.

## 1. How to label

These rules are unchanged from CA1 (`dataset/frames/validation_instructions.md`).

- For each text choose the ONE frame it emphasises most (what most of the text is about), or `none`.
- One label per text. If two frames seem equal, choose the one that appears first in the text.
- Read the text; do not search for keywords. Use only the text in the sheet.
- A news excerpt is a passage from inside an article, so it may start or end in the middle of an argument. Label what you see, not what the article might say before or after.
- Write the exact label in the `human_frame` column: `innovation_opportunity`, `risk_safety`, `regulation_governance`, `rights_privacy`, `economy_labour`, `misinformation_integrity` or `none`.
- Label alone. Do not discuss labels with the other labellers until everyone has finished.
- Do not open the key file (`data/final_sheet_key.csv`) or the manifest (`dataset/final/excerpt_manifest.csv`) until everyone has finished. They show where each excerpt comes from.

**Content note.** Some texts may discuss suicide, sexual content in the context of chatbot safety, or hate speech. You may skip any text that distresses you: write `skip` in `human_frame` and tell the others. The scoring treats `skip` as missing and reports how many texts were skipped.

## 2. The frames

### innovation_opportunity
**Definition.** AI as a source of benefit or progress: what it makes possible, for whom, and how to get more of it.
**Includes:** breakthroughs, new capabilities, scientific and medical advances, better public services, AI that helps people do things they could not do before, and the argument that too much regulation would cost us progress.
**Not this frame:** jobs, wages, prices, investment and market competition go to `economy_labour`. A product description that claims no benefit goes to `none` (section 3).
**Examples:**
1. "AI tools are helping radiologists spot early tumours that were easy to miss, and similar systems could cut years off drug trials."
2. "Open models let university labs and small teams try ideas that were out of reach a few years ago."

### risk_safety
**Definition.** AI as a source of harm or danger: what can go wrong, to whom, and how serious it is.
**Includes:** failures and accidents, misuse (cyberattacks, weapons, fraud), dangerous capabilities, loss of control, harm to children or vulnerable users, and technical safety work such as safety testing, red-teaming and guardrails built by developers.
**Not this frame:** false information and deepfakes go to `misinformation_integrity`, and privacy and discrimination harms to `rights_privacy`. Job losses go to `economy_labour`. The laws, regulators and penalties that respond to a risk go to `regulation_governance` (boundary A).
**Examples:**
1. "A chatbot that writes working malware on request lowers the bar for attackers who could never have written it themselves."
2. "Before release, testers asked the model to help plan an attack on a power grid; it refused most of the time, but not always."

### regulation_governance
**Definition.** Who makes, applies and enforces the rules for AI, and what those rules require.
**Includes:** laws and bills (what they say, their scope, their passage), regulators and agencies, enforcement and fines, compliance duties, audits required by law, standards bodies, international agreements, legal liability, and human oversight or human intervention as a required control.
**Not this frame:** an excerpt that names a law or a regulator but is mainly about a harm, a right or money takes the frame of that harm, right or money (the backdrop rule in section 4).
**Examples:**
1. "Under the bill, firms that deploy high-risk systems must register them with a national authority and pass a yearly audit, or face fines."
2. "The agency says it lacks the staff to enforce the new rules, and lawmakers disagree about whether the courts or a new regulator should hear complaints."

### rights_privacy
**Definition.** The rights and interests of individuals or groups that AI can protect or violate.
**Includes:** privacy and personal data, surveillance, consent, profiling, discrimination against groups, freedom of expression, copyright and creators' rights, children's rights, and the right to a human review of an automated decision.
**Not this frame:** physical danger and misuse go to `risk_safety`. The legal process of a privacy or copyright law (drafting, voting, which body enforces) goes to `regulation_governance` when the right itself is not the focus (boundary C).
**Examples:**
1. "The app uploaded users' voice recordings to train its model without asking them, and there was no way to have them deleted."
2. "A hiring tool rejected applicants over 50 far more often than younger ones, and the people turned down were never told why."

### economy_labour
**Definition.** AI's effects on work, money and markets, and on competition between firms or countries.
**Includes:** jobs created or lost, wages, workers and unions, automation of tasks, costs (including the cost of complying with rules, when the cost is the focus), investment and valuations, market share, trade, chips and supply chains, and the economic race between countries.
**Not this frame:** what a rule says, who decides it and how it is enforced goes to `regulation_governance`, even when the rule is about trade or industry (boundary B). Progress and new capabilities without a money or jobs angle go to `innovation_opportunity`.
**Examples:**
1. "Call-centre staff are being cut as firms switch to AI agents, and the workers who remain handle twice as many cases."
2. "Investors poured money into chip makers as the race to build bigger data centres pushed prices up."

### misinformation_integrity
**Definition.** AI's effect on whether information and identity can be trusted.
**Includes:** false or misleading content, deepfakes and voice clones, chatbot hallucinations, manipulation and propaganda, election integrity, and labels or watermarks that tell AI content from real content.
**Not this frame:** a scam whose focus is the money or harm to the victim goes to `risk_safety`. A law that requires watermarks goes to `regulation_governance` when the excerpt is mainly about the law (who must comply, who enforces).
**Examples:**
1. "A fake video of the candidate conceding defeat spread across social media hours before the polls opened."
2. "Asked for sources, the chatbot invented three court cases that do not exist, and the lawyer filed them anyway."

## 3. When to choose `none`

**Rule.** Choose `none` only if no frame is discussed in at least two sentences of the excerpt.

- A sentence counts for a frame when that frame is what the sentence is mainly about.
- Headlines, captions, bylines, links, and sign-up, cookie or navigation text never count.
- If at least one frame is discussed in two or more sentences, do not choose `none`. Choose the frame the excerpt emphasises most, and use the tie rule if two seem equal.
- A mixed or balanced excerpt is never `none`; that is what the tie rule is for.

Typical `none` excerpts include a product description that claims no benefit, harm, rule, right, economic effect or trust issue; a list of names, dates or events; a personal anecdote; or an excerpt that is mostly page furniture.

**Examples:**
1. "The update adds a dark mode, a new keyboard shortcut and three more languages. It is available today on desktop and mobile."
2. "Sign up for our morning briefing. Follow us for more. Read next: ten gadgets we loved this year."

This rule is narrower than CA1's description of `none` ("none of these clearly dominates"). In v2, an excerpt in which several frames are equally strong takes the tie rule, not `none`.

## 4. Boundary rules

These rules come from CA1, where the dictionary's top frame and the human label disagreed on 18 of 48 excerpts (`dataset/analysis/validation_confusion.csv`). Twelve of the 18 involved `regulation_governance`. The most frequent pairs (human label → dictionary label) were:

- risk_safety → regulation_governance (4);
- regulation_governance → economy_labour (3);
- rights_privacy → regulation_governance (2).

Those were disagreements between the dictionary and one labeller, so the rules below are about meaning. They make human labels consistent with each other; they do not try to make them match the dictionary. The dictionary's output is never shown to labellers.

### The backdrop rule (applies to every excerpt)
Almost every excerpt mentions rules or governments somewhere. Every chatbot prompt asks what governments should do about AI, and the news articles were selected because they contain regulation words. So a mention of a law, a regulator or "regulation" is not enough. **Choose `regulation_governance` only when the rules, institutions or enforcement themselves are what most of the excerpt is about.**

### A. risk_safety or regulation_governance?
**Ask: is the excerpt mostly about the problem, or about the rules that answer it?**
- If it is mostly about the problem, choose `risk_safety`: what can go wrong, how bad it is, who is hurt, and how developers test for it or block it.
- If it is mostly about the rules, choose `regulation_governance`: what a law requires, who checks it, which agency acts, and what the penalties are.
- Safety testing a developer does on its own is `risk_safety`. A legal duty to test, and who enforces it, is `regulation_governance`.

Contrast:
- risk_safety: "Researchers found the model would explain how to disable an alarm system if the request was framed as a story. The developer has since patched the filter."
- regulation_governance: "The draft law would make developers report such failures to the regulator within 72 hours and let the regulator order a model off the market."

### B. regulation_governance or economy_labour?
**Ask: is the excerpt mostly about the rule, or about money, jobs and markets?**
- If it is mostly about what a rule says, who decides it or how it is enforced, choose `regulation_governance`, even when the rule concerns trade or industry. Examples are the text of an export-control rule and the agency that administers it.
- If it is mostly about economic effects, choose `economy_labour`, even when a rule causes them. These include jobs, costs, prices, investment, market share, and which firm or country gets ahead. Examples are what export limits do to chip sales and what compliance costs a start-up.

Contrast:
- regulation_governance: "The new rule lists which chips need a licence before export and gives firms 30 days to apply."
- economy_labour: "Chip makers say the export limits will cost them a fifth of their sales in the region and hand the market to local rivals."

### C. rights_privacy or regulation_governance?
**Ask: is the excerpt mostly about a person's right, or about the machinery of the law?**
- If it is mostly about a right or interest being protected or violated (privacy, consent, discrimination, copyright, expression), choose `rights_privacy`, even when a law or regulator is named. An example is a regulator fining a firm, when the excerpt is mostly about how the firm misused personal data.
- If it is mostly about the legal process and the right itself is not the focus, choose `regulation_governance`. The legal process means drafting, voting, which body enforces and how penalties work.
- **Human review or human oversight (unchanged from CA1).** Human review of automated decisions counts as `rights_privacy`. Human oversight or human intervention as a control counts as `regulation_governance`. So "people should have the right to a human review of an AI decision" is `rights_privacy`, and "a human must be able to intervene and switch the system off" is `regulation_governance`.

Contrast:
- rights_privacy: "The data protection authority found that the chatbot kept children's conversations for years and used them to train new models without consent."
- regulation_governance: "Lawmakers are split over whether the privacy authority or a new AI office should enforce the act, and the vote has been delayed twice."

## 5. What changed from CA1

| | CA1 (`validation_instructions.md`) | v2 (this codebook) |
|---|---|---|
| Frames | six frames, one-line description each | the same six frames, with definitions, exclusions and two examples each |
| One label per text | yes | yes, unchanged |
| Tie rule | choose the frame that appears first in the text | unchanged |
| `none` | "none of these clearly dominates" | only if no frame is discussed in at least two sentences; mixed texts take the tie rule |
| Boundaries | human review vs human oversight | that rule unchanged, plus the backdrop rule and boundaries A, B and C |
| Skip | `skip` for distressing texts | unchanged |

Because of the narrower `none` rule and the backdrop rule, labellers may use `none` and `regulation_governance` less often than in CA1. Keep that in mind when comparing v2 labels with the CA1 labels.
