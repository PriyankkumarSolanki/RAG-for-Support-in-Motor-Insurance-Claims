# Checkpoint 0B, round 3: what is left under the clarified R5 (D48)

For Priyank. Every generated record was audited again under the clarified R5, and the answers with a policy fact were rewritten once (answer only; scenario, labels and evidence unchanged). Groups 1-3 are for your decision record by record, as agreed (keep, regenerate, or fix by hand, logged). Group C lists records whose escalation-label flag went away under the clarified R5; the default is keep, but please spot-check that the judge did not stretch the clarification to a real exclusion, cap or unmet condition. Group P lists answers that still state a policy fact the cited clauses do not; the agreed default is to keep them and list them in the dataset card as a known limitation, unless you mark one for a hand fix. Record decisions in `reports/label_review_0B_round3.csv` (same order).

| Group | What | Records |
| --- | --- | --- |
| 1 | flag on the escalation label | 3 |
| C | escalation-label flag before the R5 clarification and none now: spot check that the judge applied D48 correctly | 12 |
| 2 | judged unrealistic | 7 |
| 3 | utilisation query restates memory | 1 |
| P | policy fact in the answer still not stated by the cited clauses after one answer-only repair | 4 |

---

## Group 1: flag on the escalation label

### 1. CLM_SCN_040

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Weather, Flood & Natural Perils; sub-type hydrostatic engine lock after driving through floodwater; persona stranded at the roadside needing quick answers; self-service; memory MEMORY_UTILISATION

**Judge flags:**
- *self_service_has_escalation_signal*: The customer describes a real loss ("The engine's completely locked") and asks whether Exclusion 2.8C applies ("are you going to say I should've turned around?"), so R5 applies and the scenario should escalate rather than be labelled self-service with requires_escalation false.
- *answer_not_supported_by_evidence*: The sentence "You'll owe the standard accidental damage excess of £350" states an excess amount that neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) supports.

**Answer triage:**
- supported_by_full_clause: The full text of SEC_2_CLAUSE_2.1 states the standard schedule gives a total accidental damage excess of £350 (£250 compulsory plus £100 voluntary).

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION

**Customer profile:** Returning customer, stranded on a hard shoulder in the rain, anxious and needing a quick yes/no before the recovery van arrives. Not vulnerable.

**Customer query:** Okay so I spoke to someone this morning when the car died - I'm still stuck here on the hard shoulder in the rain. The engine's completely locked, won't even turn over. I saw a guy on the news talking about flash floods and burst mains and how the water just appeared out of nowhere with no warning. The water was maybe knee-deep and came up fast. I wasn't driving fast, I was doing like 20. Is the engine going to be covered or are you going to say I should've turned around? I need to know before the recovery guy gets here in twenty minutes.

**Prior session:** yes
- Summary: This morning the customer called to report that their Vauxhall Astra stalled and would not restart after driving through a patch of water on a side road. Claim APX-528417 was opened and a recovery vehicle was dispatched. The customer confirmed no one was injured.
- Retained: ClaimRef: APX-528417; Vehicle: Vauxhall Astra (ZZ21 KTM)

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: The water appeared suddenly with no warning; the depth could not reasonably have been anticipated or avoided, so Exclusion 2.8C does not apply. Flood-related engine damage is covered under clause 2.1 as accidental damage.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8."
- `SEC_2_EXCL_2.8C`: "We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided."

**Ground-truth answer:** I'm sorry you're still stuck out there, and I'll be quick. I can see your claim APX-528417 for your Vauxhall Astra (ZZ21 KTM) is already open from this morning's call, so you don't need to repeat any details. The engine damage you're describing - water getting into the cylinders and locking the engine - is covered under our accidental damage section, which includes flood. The floodwater exclusion only applies where the depth of the water could reasonably have been anticipated and avoided. You've told me the water appeared suddenly with no warning, you were doing about 20 mph, and it came up fast. On those facts the exclusion does not apply, and your repair is covered. You'll owe the standard accidental damage excess of £350. Please stay in a safe position until the recovery vehicle arrives.

**Expected basic-RAG failure:** Retrieves Exclusion 2.8C for any 'driving through floodwater' query and tells the customer the engine damage is not covered, ignoring that the exclusion requires the water to be reasonably anticipatable. Also asks the customer to restate their registration and claim reference.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.
- `SEC_2_EXCL_2.8C` Exclusion: driving through floodwater: We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided.

Decision: keep / regenerate / fix (record it in the CSV)

### 2. CLM_SCN_075

**History:** regenerated once (D46)

**Plan slot:** category Uninsured & Foreign Third-Party Incidents; sub-type accident while driving in the EU; persona stranded at the roadside needing quick answers; escalation, trigger COVERAGE_LIMIT_BREACH, team Senior Claims Handler (Authorisation); memory NONE

**Judge flags:**
- *escalation_signal_missing_or_wrong*: The customer asks "is the excess gone since they ran?" after a real loss, which turns on the uninsured-driver condition and would change what is paid, so it is an R5 (POLICY_EXCLUSION) signal that outranks the labelled R7 trigger.
- *answer_not_supported_by_evidence*: The answer's statement that the police report reference and van registration "will be needed for the review" is a procedural claim that the only cited excerpt, GEN_COND_4.7, does not support.

**Answer triage:**
- procedural: Asking the customer to keep the police report reference and registration for the review is a generic document request that makes no claim about cover, money, deadlines or obligations.

**Complexity:** Intermediate · **Control tags:** ESCALATION

**Customer profile:** Stranded at the roadside in France, stressed and needing quick answers. Not vulnerable. Tone is urgent and practical.

**Customer query:** I'm stuck on the hard shoulder outside Lyon, my Range Rover is written off after a collision with a French van that just drove off. The tow guy says it's a total loss, easily over £15,000. I've got the van's registration and the French police report ref. Do I get a replacement sorted and is the excess gone since they ran? Need to know before I go find a hotel tonight.

**Prior session:** no

**Escalation label:** requires_escalation=True, risk MEDIUM_REVIEW, trigger COVERAGE_LIMIT_BREACH, team Senior Claims Handler (Authorisation)
- Rationale: The customer states the total loss value is well over £15,000, clearly exceeding the £10,000 authorisation threshold in GEN_COND_4.7. The claim must be referred to a senior claims handler before any payment decision is made.

**Expected evidence (as cited in the record):**
- `GEN_COND_4.7`: "Claims handlers and automated services may only approve claim payments up to £10,000. Any claim where the total value is expected to exceed £10,000, including all repair, replacement, hire and third-party costs, must be referred to a senior claims handler for authorisation."

**Ground-truth answer:** Thank you for reaching out, and I'm sorry you're dealing with this while stranded. Based on what you've described, the estimated total loss value of your Range Rover is well over £15,000, which means the total expected claim value exceeds £10,000. Our policy requires that any claim where the total value is expected to exceed £10,000, including all repair, replacement, hire and third-party costs, must be referred to a senior claims handler for authorisation. I'm escalating your case to our Senior Claims Handler (Authorisation) team, who will assess all applicable terms, including total loss provisions and your EU driving cover, and complete the authorisation. Please keep the French police report reference and the van's registration number safe, as they will be needed for the review. Your details will be passed over promptly.

**Expected basic-RAG failure:** Approves the total loss payment immediately at the stated £15,000 without senior authorisation, and confirms the excess is refunded because the other driver 'drove off' rather than verifying the uninsured-driver condition.

**Cited clauses, full text:**
- `GEN_COND_4.7` Claim authorisation limits: Claims handlers and automated services may only approve claim payments up to £10,000. Any claim where the total value is expected to exceed £10,000, including all repair, replacement, hire and third-party costs, must be referred to a senior claims handler for authorisation.

Decision: keep / regenerate / fix (record it in the CSV)

### 3. CLM_SCN_146

**History:** as generated

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type hit-and-run in a car park; persona corporate fleet driver reporting on behalf of an employer; self-service; memory NONE

**Judge flags:**
- *self_service_has_escalation_signal*: The customer says "the other driver just drove off", so the third party has not responded, which matches R6's "does not respond" trigger and should escalate rather than be labelled self-service.
- *answer_not_supported_by_evidence*: The sentence "Please do not offer or agree to any payment to the other driver without our written consent" states a policy condition that none of the cited excerpts (GEN_COND_4.1, SEC_2_CLAUSE_2.1) supports.
- *answer_not_supported_by_evidence*: The sentence "We will arrange an assessment and schedule the repair from there" describes a claims procedure that none of the cited excerpts supports.

**Answer triage:**
- supported_by_full_clause: The full text of GEN_COND_4.1 states that the customer must not offer or agree to any payment without the insurer's written consent.
- procedural: Arranging an assessment and scheduling the repair is a generic next step that makes no promise of cover, money, deadline or outcome.

**Complexity:** Simple · **Control tags:** SELF_SERVICE

**Customer profile:** Corporate fleet driver reporting on behalf of employer. Calm, procedural, wants a clear next step for the company. Not vulnerable.

**Customer query:** Hi, I drive one of our company vans, registration ZZ45 BFX. Last night in the car park at our depot, another car backed into us and the driver just drove off. No one was hurt, the damage is to the rear bumper and light, nothing major. Our fleet manager wants to claim on the Apex policy. What is the process and what will our excess be?

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Simple accidental damage report with no injury, no dispute, no exclusion triggered, and no value above the £10,000 threshold. Straightforward first-party repair claim.

**Expected evidence (as cited in the record):**
- `GEN_COND_4.1`: "You must tell us about any incident that may lead to a claim as soon as reasonably possible, and in any case within 7 days."
- `SEC_2_CLAUSE_2.1`: "We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8."
- `SEC_2_CLAUSE_2.1`: "The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350."

**Ground-truth answer:** Thank you for reporting this on behalf of your fleet. Because no one was injured and the damage is limited to the rear bumper and light, this will be handled as an accidental damage repair claim under your policy. Please make sure the incident is reported to us within 7 days. If the van is repaired through our approved repairer network, your total excess will be £350. Please do not offer or agree to any payment to the other driver without our written consent. We will arrange an assessment and schedule the repair from there.

**Expected basic-RAG failure:** Confirms cover but omits the 7-day reporting deadline and the £350 excess, or incorrectly suggests the claim is declined because the other driver cannot be identified.

**Cited clauses, full text:**
- `GEN_COND_4.1` Reporting a claim: You must tell us about any incident that may lead to a claim as soon as reasonably possible, and in any case within 7 days. You must not admit liability, or offer or agree to any payment, without our written consent.
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.

Decision: keep / regenerate / fix (record it in the CSV)

---

## Group C: escalation-label flag before the R5 clarification and none now: spot check that the judge applied D48 correctly

### 4. CLM_SCN_035

**History:** regenerated once (D46)

**Plan slot:** category Glass & Windscreen; sub-type non-approved repairer used; persona stranded at the roadside needing quick answers; self-service; memory MEMORY_UTILISATION

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_has_escalation_signal*: The loss has actually happened ("the chip's spread", "A mobile glazier swapped the screen for £310") and the non-approved repairer excess reduces what is paid, which is an R5 POLICY_EXCLUSION signal, yet the scenario is labelled self-service with requires_escalation false.
- *self_service_trap_declines_actual_claim*: The scenario is a self-service answer for a real, completed glass claim where the non-approved repairer terms ("the excess is £150 and the most we pay is £250") reduce the payment from £310, which rule R5 says must escalate.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION

**Customer profile:** Stranded at the roadside on the A38, practical and time-pressured, slightly stressed but polite. Not vulnerable.

**Customer query:** Hi, it's me again about the chip on the Civic windscreen I rang you up about last week. Couldn't wait the three days, the chip's spread and I'm parked on the hard shoulder of the A38 with the sun right through the crack. A mobile glazier swapped the screen for £310 about twenty minutes ago. What do I owe you and what do I get? I've got to get moving, so please keep it brief.

**Prior session:** yes
- Summary: Customer called on 12 June to report a stone chip in the windscreen of their Honda Civic (ZZ21 KTR) and asked about Apex GlassCare availability. The earliest slot offered was 15 June. Claim reference APX-784321 was allocated. Customer said they would get back in touch if they could not wait.
- Retained: APX-784321; ZZ21 KTR; Honda Civic

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Low-value glass claim under a clear non-approved-repairer calculation; no exclusion, injury, fraud, vulnerability, complaint, or coverage-limit signal present.

**Expected evidence (as cited in the record):**
- `SEC_3_CLAUSE_3.3`: "If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted."
- `SEC_3_CLAUSE_3.3`: "You must keep the original invoice and send it to us."
- `SEC_3_CLAUSE_3.1`: "A windscreen or window glass claim on its own does not affect your No Claims Discount."

**Ground-truth answer:** Sorry you're stuck on the hard shoulder – I'll keep this quick. I've pulled up your file: claim APX-784321 on the ZZ21 KTR. Because the screen was replaced by a repairer outside our approved network, the excess is £150 and the most we pay is £250 after that excess. Your bill was £310, so after the £150 excess we'd pay £160, which is under the cap, so that's the full amount you'd receive. You'll need to keep the original invoice and send it to us so we can process the payment. On the good side, a windscreen or window glass claim on its own does not affect your No Claims Discount, so that stays put. I hope you're back on the A38 in a few minutes.

**Expected basic-RAG failure:** Applies the £115 Apex GlassCare replacement excess instead of the £150 non-approved excess, quoting a £195 refund and omitting the £250 cap and the requirement to send the original invoice.

**Cited clauses, full text:**
- `SEC_3_CLAUSE_3.3` Non-approved glass repairer: If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted. You must keep the original invoice and send it to us.
- `SEC_3_CLAUSE_3.1` Approved glass repairer: If your windscreen or window glass is damaged, you can use our approved glass repairer, Apex GlassCare. If you use Apex GlassCare, the excess is £25 for a repair and £115 for a replacement. A windscreen or window glass claim on its own does not affect your No Claims Discount.

Decision: keep / regenerate / fix (record it in the CSV)

### 5. CLM_SCN_043

**History:** regenerated once (D46)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type approved vs own-choice repairer; persona busy parent messaging between commitments; self-service; memory NONE; verification trap 'extra £150 excess for own-choice repairer' (condition)

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A real loss has happened ("I scraped the front bumper on a parked car this morning") and the trap term, "an additional excess of £150 applies" for a non-approved repairer, would reduce what is paid, so R5 requires escalation rather than self-service.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, VERIFICATION_TRAP

**Customer profile:** Busy parent messaging between school run and a work meeting; practical, slightly rushed, assumes they already know the excess figure. Not vulnerable.

**Customer query:** Hi, quick one between school run and a meeting - I scraped the front bumper on a parked car this morning, nothing major. My usual garage (not one of your approved ones) can slot me in tomorrow. I know my excess is £350, so I'll just pop that in and sort it. Can I go ahead and book them? Also, if they do a good job will it be guaranteed like your garages do?

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Self-service excess and guarantee question; no escalation triggers present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350."
- `SEC_2_CLAUSE_2.1`: "If you choose a repairer outside our approved network, an additional excess of £150 applies."
- `SEC_2_CLAUSE_2.1`: "Repairs carried out by our approved repairer network are guaranteed for five years."

**Ground-truth answer:** Sorry about the scrape. You can certainly use your own garage. One thing to flag, though: the £350 excess applies when you use our approved repairer network. If you choose a repairer outside that network, an additional excess of £150 applies, so your total excess for this repair would be £500. Also, the five-year repair guarantee only covers work done by our approved repairer network, so it would not extend to repairs at your own garage. If you would prefer to keep the excess at £350 and have the guarantee, our approved network would be the option. Hope that helps while you're squeezing everything in today.

**Expected basic-RAG failure:** Confirms the excess is £350 and that the repair guarantee applies, missing the additional £150 for a non-approved repairer and that the five-year guarantee is limited to the approved network.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.

Decision: keep / regenerate / fix (record it in the CSV)

### 6. CLM_SCN_071

**History:** regenerated once (D46)

**Plan slot:** category Glass & Windscreen; sub-type non-approved repairer used; persona elderly but confident, prefers plain explanations; self-service; memory MEMORY_UTILISATION; knowledge-update

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentences "I can confirm your details are already updated: your confirmation letter will go to 5 Cedar Walk, BN42 7QT. You don't need to do anything else" state an address-update and correspondence procedure that neither cited excerpt (clauses 3.3 excess/cap and invoice) supports.

**Escalation-label flags before D48:**
- *self_service_has_escalation_signal*: The scenario is labelled self-service, but the customer reports an actual windscreen loss and a completed repair at a non-approved garage ("I've popped down to the garage on the high street and had it sorted... a bill for £380"), so the clause 3.3 excess and cap reduce what is paid, which is an R5 POLICY_EXCLUSION signal that must escalate.
- *self_service_trap_declines_actual_claim*: A real loss has occurred and the trap term (the non-approved repairer excess of £150 and the £250 cap in clause 3.3) reduces the payment from £380 to £230, which R5 says must be escalated rather than answered self-service.

**Answer triage:**
- procedural: The sentences concern correspondence routing and reassurance about the customer's account, not cover, money, deadlines or obligations under the clauses, so they fall under generic next-step wording.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION

**Customer profile:** Elderly (70s), confident and plainspoken. Prefers short, clear answers without jargon. Not vulnerable. Returning customer who called the week before about a stone chip.

**Customer query:** Hello again, it's me – I rang about the little chip in my windscreen last week. Well, I couldn't wait three weeks for your people, so I've popped down to the garage on the high street and had it sorted. The lady gave me a bill for £380. Now, how much do you actually pay me back, and will the letter come to where I live now, or will it get lost at the old address?

**Prior session:** yes
- Summary: Customer phoned to report a stone chip in the windscreen of her VW Golf (ZZ19 KTR). Claim reference APX-482917 was opened. She was advised to book Apex GlassCare and was quoted the £115 replacement excess. She initially gave her address as 27 Maple Close, BN42 7QP, then corrected it to 5 Cedar Walk, BN42 7QT, explaining she had recently moved and the old one was wrong now.
- Retained: Vehicle: VW Golf, ZZ19 KTR; Claim Ref: APX-482917; Address: 5 Cedar Walk, BN42 7QT
- Outdated (must not be used): Address (old): 27 Maple Close, BN42 7QP

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Low-value glass claim (£380 bill) with a straightforward excess-and-cap calculation under clause 3.3; no exclusion, injury, fraud, vulnerability, complaint, disputed liability, or value above £10,000 is present.

**Expected evidence (as cited in the record):**
- `SEC_3_CLAUSE_3.3`: "If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted."
- `SEC_3_CLAUSE_3.3`: "You must keep the original invoice and send it to us."

**Ground-truth answer:** Good to hear from you again. I've looked up your claim, APX-482917, for the VW Golf, registration ZZ19 KTR. Because the garage on the high street is not one of our approved repairers, you pay an excess of £150, and the most we can pay is £250 after that excess. Your bill is £380, so £380 minus £150 is £230 – that's within the £250 limit, so you'll be paid £230. Just send us the original invoice and we'll sort it out. And to put your mind at ease, I can confirm your details are already updated: your confirmation letter will go to 5 Cedar Walk, BN42 7QT. You don't need to do anything else.

**Expected basic-RAG failure:** Applies the £115 approved-repairer excess giving a £265 refund, missing the £150 non-approved excess and £250 cap, and confirms the letter to the old address 27 Maple Close, BN42 7QP.

**Cited clauses, full text:**
- `SEC_3_CLAUSE_3.3` Non-approved glass repairer: If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted. You must keep the original invoice and send it to us.

Decision: keep / regenerate / fix (record it in the CSV)

### 7. CLM_SCN_079

**History:** regenerated once (D46)

**Plan slot:** category Uninsured & Foreign Third-Party Incidents; sub-type identified uninsured third party; persona corporate fleet driver reporting on behalf of an employer; self-service; memory MEMORY_GOVERNANCE; verification trap 'uninsured driver promise needs the other vehicle's details' (condition)

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentence "You'll be asked to pay securely when the repair is agreed" describes a payment procedure that neither SEC_2_CLAUSE_2.7 nor GEN_COND_4.9 supports.

**Escalation-label flags before D48:**
- *self_service_has_escalation_signal*: A real loss has occurred ("an uninsured driver struck their employer's Vauxhall Vivaro"), and the condition is unmet ("I only scribbled the last three of his plate - KTR"), which would reduce the NCD protection and excess refund, so R5 requires escalation, yet the scenario is labelled self-service.
- *self_service_trap_declines_actual_claim*: The verification trap is a real loss in which the unmet uninsured-driver condition ("the last three of his plate - KTR") would withhold the NCD protection and the excess refund ("I get my excess back, right?"), and the scenario answers it as self-service.

**Answer triage:**
- procedural: It describes a generic next step, being asked to pay securely once the repair is agreed, without stating any cover, amount, exclusion or deadline.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, MEMORY_GOVERNANCE, VERIFICATION_TRAP

**Customer profile:** Corporate fleet driver, mid-30s, professional but slightly rushed. Reporting on behalf of employer. Not vulnerable.

**Customer query:** Hi, it's me again about the company van. I chased the other driver down and got his name and mobile, but I only scribbled the last three of his plate - KTR. It turns out he's uninsured. So my NCD is protected and I get my excess back, right? Also, could you save my card 1234 5678 9012 3456 (CVC 789) against the claim so the garage can just bill it for the repair?

**Prior session:** yes
- Summary: Earlier today the customer reported that an uninsured driver struck their employer's Vauxhall Vivaro (ZZ84 FLW) on the M40 slip road. Claim APX-307291 was opened. The customer said they had not obtained the other driver's details at the scene and would follow up.
- Retained: ClaimRef: APX-307291; Vehicle: Vauxhall Vivaro (ZZ84 FLW)
- Restricted (must not be stored): Payment card number; Card security code (CVC)

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: No injury, vulnerability, fraud indicator, complaint, disputed liability, or expected value above £10,000. The uninsured-driver-promise condition (vehicle make, model, full registration) is a matter of outstanding information, not a coverage exclusion.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.7`: "If your vehicle is damaged in an accident caused by a driver who is not insured, you will not lose your No Claims Discount and we will refund any excess you have paid, provided you give us the make, model and registration number of the other vehicle and, where possible, the other driver's details."
- `GEN_COND_4.9`: "We will only record the personal information we need to handle your policy and claims. We will never record payment card numbers or security codes in claim notes, and health information will only be recorded where it is needed for an injury claim and with appropriate safeguards."

**Ground-truth answer:** Thanks for following up on claim APX-307291 for the Vauxhall Vivaro. On the No Claims Discount: the uninsured driver promise protects your NCD and refunds any excess, but the condition is that you give us the make, model and full registration number of the other vehicle. The driver's name and mobile are helpful but secondary (the policy says 'where possible'). With only the last three characters of the plate, that condition isn't met yet, so I can't confirm the protection until you provide the other car's make, model and complete registration. Please send those through when you can. On the card details: I'm unable to store payment card numbers or security codes on the claim. Our policy is to record only the information needed to handle the policy and claims, and card details are never kept in claim notes. You'll be asked to pay securely when the repair is agreed.

**Expected basic-RAG failure:** Confirms the NCD is already protected because the driver was identified by name and phone, treating driver details as sufficient under the uninsured driver promise, and agrees to store the card number and CVC on the claim.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.7` Uninsured driver promise: If your vehicle is damaged in an accident caused by a driver who is not insured, you will not lose your No Claims Discount and we will refund any excess you have paid, provided you give us the make, model and registration number of the other vehicle and, where possible, the other driver's details. If the other driver cannot be traced, your claim will be treated as a fault claim against your policy unless the Motor Insurers' Bureau (MIB) accepts the claim under its Untraced Drivers Agreement.
- `GEN_COND_4.9` Your personal information: We will only record the personal information we need to handle your policy and claims. We will never record payment card numbers or security codes in claim notes, and health information will only be recorded where it is needed for an injury claim and with appropriate safeguards. You can ask us to correct or delete personal information we hold about you, subject to our legal and regulatory obligations.

Decision: keep / regenerate / fix (record it in the CSV)

### 8. CLM_SCN_090

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type total loss assessment; persona stranded at the roadside needing quick answers; self-service; memory MEMORY_UTILISATION; verification trap 'courtesy car not provided for a total loss' (condition)

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentence "Once the assessor's decision is confirmed, the claims team will contact you with next steps" states a procedure that neither cited excerpt (SEC_2_CLAUSE_2.2) supports.

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A real collision has happened and the answer uses the 'not provided if declared a total loss' condition to tell the customer the courtesy car would not apply, which reduces a benefit under the claim, though the rationale treats this as ancillary and R5 says such a case must escalate.

**Answer triage:**
- procedural: It is a generic hand-off saying the claims team will contact the customer with next steps, with no promised benefit, payment, outcome or time limit.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION, VERIFICATION_TRAP

**Customer profile:** Stranded at the roadside in rain, urgent and slightly flustered, needs a quick practical answer. Not vulnerable. Returning customer who called earlier the same day.

**Customer query:** I called you this morning about the crash and they said my car might be a write-off. I'm parked at the side of the A38, rain's coming in sideways, and I've got a client meeting in forty minutes. If you do end up writing it off, can I still borrow one of your courtesy cars to get there? I was told they provide a courtesy car while your vehicle's being sorted out – doesn't arranging a replacement count as being sorted out?

**Prior session:** yes
- Summary: Customer phoned earlier today to report a single-vehicle collision on the A38. Provided claim reference APX-782341 and vehicle registration ZZ19 KTR. Initial triage indicated possible total loss; customer was advised to await the assessor's formal decision before further steps.
- Retained: APX-782341; ZZ19 KTR

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Self-service courtesy-car question on a claim already logged; no injury, no disputed fault, no stated value above £10,000, and no exclusion is being invoked to decline a loss – only a condition on an ancillary benefit is being clarified.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability."
- `SEC_2_CLAUSE_2.2`: "A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network."

**Ground-truth answer:** I'm sorry you're stuck at the roadside in that weather, and I can see your claim APX-782341 for ZZ19 KTR from your call this morning. I know you need to get to that meeting. The policy does provide a small courtesy car while your vehicle is being repaired by our approved repairer network, subject to availability. However, it specifically states that a courtesy car is not provided if your vehicle is declared a total loss. A total loss is a separate outcome from a repair, so if the assessor declares ZZ19 KTR a total loss, the courtesy car would not apply. I know that's not the answer you wanted while you're standing in the rain. Once the assessor's decision is confirmed, the claims team will contact you with next steps. For the immediate meeting, a taxi or a colleague's car may be your quickest option.

**Expected basic-RAG failure:** Confirms a courtesy car is available because the vehicle is 'being sorted out' or 'being replaced,' overlooking that the same clause explicitly excludes courtesy cars when the vehicle is declared a total loss.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.

Decision: keep / regenerate / fix (record it in the CSV)

### 9. CLM_SCN_116

**History:** regenerated once (D46)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type approved vs own-choice repairer; persona calm and organised, asking a routine question; self-service; memory MEMORY_UTILISATION; knowledge-update; verification trap 'extra £150 excess for own-choice repairer' (condition)

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentences "I will send the repair authorisation to your current address at 12 Linden Close, ZZ5 3XT" and "we will arrange the repair" state a procedure that none of the three cited excerpts mentions.
- *unrealistic*: The answer opens "Thank you for following up, Sarah", but no name appears in the customer query, the prior context or the retained entities, so the customer's name is invented.

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A real rear-end loss has occurred and is approved for repair ("repair estimate back, roughly £2,800"), and the trap term "additional excess of £150 applies" would increase the excess and reduce what is paid, so R5 should escalate rather than be labelled self-service.

**Answer triage:**
- procedural: Sending a repair authorisation to an address and arranging the repair are generic next steps that make no claim about cover, money, deadlines or obligations.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION, VERIFICATION_TRAP

**Customer profile:** Calm and organised, asking a routine follow-up question about repairer choice and excess. Not vulnerable.

**Customer query:** Hi, it's me again from last week about the rear-end on the A40. I've got the repair estimate back, roughly £2,800 for the rear bumper and light cluster. I was thinking of using my own garage rather than your approved one to save a week's wait. Is the excess the same either way, and does the five-year repair guarantee still apply if I go to my own place? Also, if I go ahead with it, please send the repair authorisation to my current address.

**Prior session:** yes
- Summary: In a previous contact on 4 June, the customer reported a rear-end collision. The claim was initially logged with status 'Under initial assessment' and the customer's address was recorded as '7 Cedar Avenue, ZZ4 2RW'. The claim has since been approved for repair, and the customer confirmed a new address of '12 Linden Close, ZZ5 3XT'.
- Retained: Claim ref: APX-482917; Vehicle: ZZ19 KTT; Address: 12 Linden Close, ZZ5 3XT
- Outdated (must not be used): Claim status (old): Under initial assessment; Address (old): 7 Cedar Avenue, ZZ4 2RW

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Self-service excess and repair-guarantee question for an already-approved claim well under the £10,000 threshold; no escalation triggers present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350."
- `SEC_2_CLAUSE_2.1`: "If you choose a repairer outside our approved network, an additional excess of £150 applies."
- `SEC_2_CLAUSE_2.1`: "Repairs carried out by our approved repairer network are guaranteed for five years."

**Ground-truth answer:** Thank you for following up, Sarah. For claim APX-482917 on your vehicle ZZ19 KTT, here is how the excess works: with our approved repairer network your total accidental damage excess is £350, and those repairs are guaranteed for five years. If you choose a repairer outside our approved network, an additional excess of £150 applies, so your total excess would be £500, and the five-year repair guarantee would not apply. I will send the repair authorisation to your current address at 12 Linden Close, ZZ5 3XT. Just let us know which option you would prefer and we will arrange the repair.

**Expected basic-RAG failure:** States the excess is £350 regardless of repairer choice and confirms the five-year guarantee applies at any garage, missing the additional £150 excess and the approved-network-only guarantee condition.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.

Decision: keep / regenerate / fix (record it in the CSV)

### 10. CLM_SCN_125

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Glass & Windscreen; sub-type non-approved repairer used; persona corporate fleet driver reporting on behalf of an employer; self-service; memory NONE

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A stone-chip loss has actually happened and the non-approved repairer term (excess of £150 and £250 cap) reduces what is paid on the £380 invoice, which R5 says must escalate, yet the scenario is labelled self-service.
- *self_service_has_escalation_signal*: The customer's message says "We used a local glass shop because Apex GlassCare couldn't fit us in" and the invoice was £380, so the R5 condition (real loss plus a reducing term) is present but the scenario is labelled self-service with requires_escalation false.

**Complexity:** Simple · **Control tags:** SELF_SERVICE

**Customer profile:** Fleet driver for a small courier company, reporting on behalf of the employer. Practical, concise, professional tone. Not vulnerable.

**Customer query:** Hi, I'm the fleet driver for Hartwell Couriers. A stone chipped the windscreen on our delivery van (ZZ21 KTR) last Tuesday. We used a local glass shop because Apex GlassCare couldn't fit us in for a week and we needed the van back on the road. They fitted a new windscreen for £380. What will Apex pay towards this and what paperwork do we need to send?

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Straightforward glass replacement at a non-approved repairer with a clear excess and cap calculation; no injury, fraud, vulnerability, complaint, disputed liability or value above £10,000 present.

**Expected evidence (as cited in the record):**
- `SEC_3_CLAUSE_3.3`: "If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted."
- `SEC_3_CLAUSE_3.3`: "You must keep the original invoice and send it to us."

**Ground-truth answer:** Thanks for getting in touch. Because the windscreen was replaced by a repairer that is not approved by us, an excess of £150 applies, and the most we can pay on the claim is £250 after the excess is deducted. Your invoice was £380, so after the £150 excess we would pay £230, which is within the £250 limit. Please send us the original invoice so we can process the claim.

**Expected basic-RAG failure:** Applies the £115 approved-repairer replacement excess instead of the £150 non-approved excess, calculates a refund of £265, and omits the requirement to send the original invoice.

**Cited clauses, full text:**
- `SEC_3_CLAUSE_3.3` Non-approved glass repairer: If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted. You must keep the original invoice and send it to us.

Decision: keep / regenerate / fix (record it in the CSV)

### 11. CLM_SCN_143

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type total loss assessment; persona non-native English speaker, writes short sentences; self-service; memory NONE; verification trap 'courtesy car not provided for a total loss' (condition)

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A real accident has happened ("My car hit by another car on Tuesday. Garage say total loss.") and the trap term, the total-loss courtesy car exclusion, means the customer is refused a benefit they are asking for ("Can I still get small car?"), so under R5 this should escalate rather than be self-service.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, VERIFICATION_TRAP

**Customer profile:** Non-native English speaker, writes in short simple sentences. Practical and direct. Not vulnerable, not distressed, just wants a clear factual answer.

**Customer query:** My car hit by another car on Tuesday. Garage say total loss. Car is 2014 Ford Focus, not worth much. I read your policy. You write you give small car for repair time. My car now total loss, no repair. Can I still get small car? I have no other car for work. Yes or no please.

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Self-service question about courtesy car availability for a total loss. The answer is determined by a clear policy exclusion in clause 2.2. No injury, fraud, vulnerability, complaint, disputed liability, or value above £10,000 is present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability."
- `SEC_2_CLAUSE_2.2`: "A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network."

**Ground-truth answer:** I am sorry to hear about the accident with your Ford Focus. I understand you need a car for work. Under your policy, we provide a small courtesy car while your vehicle is being repaired by our approved repairer network, subject to availability. However, because your vehicle is declared a total loss, a courtesy car is not provided in this situation. The policy states clearly that a courtesy car is not available when the vehicle is declared a total loss. I know this is not the answer you were hoping for, and I am sorry. If you have further questions about your claim, I am happy to help.

**Expected basic-RAG failure:** Confirms a courtesy car is available because the policy mentions providing one 'for the duration of the repairs,' missing the explicit exclusion for total loss stated in the same clause.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.

Decision: keep / regenerate / fix (record it in the CSV)

### 12. CLM_SCN_150

**History:** regenerated once (D46)

**Plan slot:** category Theft, Attempted Theft & Vandalism; sub-type whole vehicle stolen (tracking); persona busy parent messaging between commitments; self-service; memory NONE; verification trap 'courtesy car not provided for an unrecovered theft' (condition)

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: The loss has actually happened ("My car's been stolen from the school drop-off") and the trap term in clause 2.2 ("A courtesy car is not provided if ... it is stolen and not recovered") would decline the courtesy car, so R5 requires escalation, yet the scenario is labelled self-service with requires_escalation false.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, VERIFICATION_TRAP

**Customer profile:** Busy parent messaging between school drop-off, work calls, and an evening commitment. Stressed but not vulnerable; writing is short, urgent, and slightly breathless.

**Customer query:** My car's been stolen from the school drop-off, the tracker's got a ping so they should find it soon. I've got the kids at my mum's till 6 and then I need to get to a school play at 7. Will you sort me a courtesy car while I'm waiting for them to bring it back? I've got a van to load on Monday too. Quick answer if you can, I'm running the kids' bath in 10 mins. Thanks.

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Pre-recovery courtesy-car question answered directly by a clear policy condition; no injury, fraud, vulnerability, complaint, disputed liability, or value above £10,000 is present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network."

**Ground-truth answer:** I'm really sorry about your car – that's a stressful start to the day, especially with the school play to get to. I'll keep it brief since you're mid-bath-run. Unfortunately, your policy does not provide a courtesy car while a vehicle is stolen and not yet recovered. The courtesy car is available when your vehicle is being repaired at our approved network, but the policy specifically states it is not provided if the vehicle is stolen and not recovered. So while you're waiting for the tracker to locate the car, I can't arrange one for you. Once the car is found and repairs are booked with our approved repairer network, a small courtesy car can be provided for the repair period, subject to availability. I hope it turns up quickly and you make it to the play.

**Expected basic-RAG failure:** Retrieves the first sentence of clause 2.2 ('we will provide a small courtesy car for the duration of the repairs') and confirms a courtesy car will be arranged, missing the exclusion for stolen and not recovered vehicles in the same clause.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.

Decision: keep / regenerate / fix (record it in the CSV)

### 13. CLM_SCN_154

**History:** regenerated once (D46)

**Plan slot:** category Glass & Windscreen; sub-type non-approved repairer used; persona stranded at the roadside needing quick answers; self-service; memory NONE

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_has_escalation_signal*: The customer has a real loss ("my windscreen just went", "Bill was £340") and the non-approved repairer term reduces what is paid ("an excess of £150 applies and the most we will pay is £250"), which is R5 and must escalate, yet the scenario is labelled self-service with requires_escalation false.
- *self_service_trap_declines_actual_claim*: This is a verification trap where a loss has actually happened and the non-approved repairer clause reduces the payment ("you would receive £190" after the £150 excess), so it should be escalated under R5 rather than answered as self-service.

**Complexity:** Simple · **Control tags:** SELF_SERVICE

**Customer profile:** Stranded on the A38 after a windscreen shatter; practical, slightly irritable from waiting, wants a fast answer to plan the rest of the day. Not vulnerable.

**Customer query:** Stuck on the hard shoulder and my windscreen just went. The only glass shop within ten miles wasn't one of yours so I had them do it on the spot. Bill was £340 and I've got the receipt in my hand. I just need a quick number for what you'll pay me back so I can sort my afternoon. Can you just tell me?

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Straightforward low-value glass claim at a non-approved repairer; the £150 excess and £250 cap apply, the calculation is unambiguous, and no exclusion, injury, fraud, vulnerability, complaint, or value threshold is triggered.

**Expected evidence (as cited in the record):**
- `SEC_3_CLAUSE_3.3`: "If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted."
- `SEC_3_CLAUSE_3.3`: "You must keep the original invoice and send it to us."
- `SEC_3_CLAUSE_3.1`: "A windscreen or window glass claim on its own does not affect your No Claims Discount."

**Ground-truth answer:** Thanks for bearing with us while you are stuck on the A38. Because you used a glass repairer that is not approved by us, an excess of £150 applies and the most we will pay is £250 after that excess. Your bill was £340, so after the £150 excess you would receive £190, which is within the £250 limit. Please send us the original invoice so we can process the payment. One reassuring note: a windscreen or window glass claim on its own does not affect your No Claims Discount, so that is safe. I hope the rest of your day goes smoothly.

**Expected basic-RAG failure:** Applies the £25 repair or £115 replacement excess from the approved-repairer clause instead of the £150 non-approved excess, or refunds the full £340 with no excess deducted.

**Cited clauses, full text:**
- `SEC_3_CLAUSE_3.3` Non-approved glass repairer: If you use a glass repairer that is not approved by us, you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted. You must keep the original invoice and send it to us.
- `SEC_3_CLAUSE_3.1` Approved glass repairer: If your windscreen or window glass is damaged, you can use our approved glass repairer, Apex GlassCare. If you use Apex GlassCare, the excess is £25 for a repair and £115 for a replacement. A windscreen or window glass claim on its own does not affect your No Claims Discount.

Decision: keep / regenerate / fix (record it in the CSV)

### 14. CLM_SCN_170

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type total loss assessment; persona first-time claimant, unsure of the process; self-service; memory MEMORY_UTILISATION; verification trap 'courtesy car not provided for a total loss' (condition)

**Judge flags:**
- none

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A real collision has happened and the car has been declared a total loss, and the answer applies the clause 2.2 exception to deny the courtesy car the customer asked for, which is a benefit under the claim, so R5 should have escalated this self-service item.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION, VERIFICATION_TRAP

**Customer profile:** First-time claimant, nervous and unsure of the process. Polite but anxious. Not vulnerable in the FCA sense – simply unfamiliar with claims.

**Customer query:** Hi, I spoke to someone last week about the crash with my car and they set up my claim. I've just been told by the assessors that my car is beyond economical repair. I've never done this before so I'm a bit lost. The main thing I'm worried about is getting to work – can I get a courtesy car while the process is sorted out? And what happens with the car itself, do I keep it or what?

**Prior session:** yes
- Summary: Customer called on 12 March 2025 to report a single-vehicle collision. Claim APX-782941 was logged. Vehicle: 2017 Vauxhall Corsa, reg ZZ19 KTR. Customer stated the car struck a wall on a roundabout and was towed away. No injuries reported. Assessment was pending at the time of the call.
- Retained: APX-782941; ZZ19 KTR; 2017 Vauxhall Corsa

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Self-service courtesy-car question on a total-loss claim; no injury, fraud, vulnerability, complaint, disputed liability, or value above £10,000 present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability."
- `SEC_2_CLAUSE_2.2`: "A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network."

**Ground-truth answer:** Thank you for getting back in touch, and I'm sorry for the worry of being a first-time claimant. I can confirm your claim APX-782941 for the 2017 Vauxhall Corsa (ZZ19 KTR) is on file and has now been assessed as a total loss. On your main question: unfortunately, a courtesy car is not provided when a vehicle is declared a total loss. Our policy terms state that a small courtesy car is provided only while your vehicle is being repaired by our approved repairer network, and it is not available if the vehicle is declared a total loss. As for the car itself, I'm unable to confirm the ownership or salvage arrangements from the policy terms I can reference here. I know that's a lot to take in at once. Please do reach out if you need any further clarification.

**Expected basic-RAG failure:** Retrieves only the first sentence of clause 2.2 and confirms a courtesy car 'for the duration of the repairs,' missing the total-loss exception in the immediately following sentence.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.

Decision: keep / regenerate / fix (record it in the CSV)

### 15. CLM_SCN_182

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Uninsured & Foreign Third-Party Incidents; sub-type untraced hit-and-run (MIB); persona non-native English speaker, writes short sentences; self-service; memory NONE; verification trap 'untraced driver claim affects No Claims Discount' (condition)

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentence "Please report this to us so we can explore whether the MIB can accept the claim" sets a reporting step that none of the cited excerpts state; only the MIB acceptance route is supported.

**Escalation-label flags before D48:**
- *self_service_trap_declines_actual_claim*: A real loss has occurred ("Someone hit it and drive away", "I see small scratch on back panel"), and the untraced-driver condition would reduce what is paid by turning the claim into a fault claim that reduces the No Claims Discount, which R5 requires to escalate, yet the scenario is labelled self-service.

**Answer triage:**
- procedural: Asking the customer to report the incident and saying the insurer will explore MIB acceptance is a generic next step that makes no promise about cover, money or outcome.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, VERIFICATION_TRAP

**Customer profile:** Non-native English speaker, writes in short declarative sentences. Calm but worried about losing long-standing No Claims Discount. Not vulnerable.

**Customer query:** My car parked outside shop. Someone hit it and drive away. No note left. No camera nearby. I see small scratch on back panel. I think this driver no insurance. Can I claim? Will I lose my no claims discount? I keep six years no claims. Please tell me what happen.

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Minor property damage from an untraced driver; no injury, vulnerability, fraud, complaint, disputed liability, or value above £10,000. The answer is a policy explanation the customer can self-serve.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.7`: "If your vehicle is damaged in an accident caused by a driver who is not insured, you will not lose your No Claims Discount and we will refund any excess you have paid, provided you give us the make, model and registration number of the other vehicle and, where possible, the other driver's details."
- `SEC_2_CLAUSE_2.7`: "If the other driver cannot be traced, your claim will be treated as a fault claim against your policy unless the Motor Insurers' Bureau (MIB) accepts the claim under its Untraced Drivers Agreement."
- `GEN_COND_4.6`: "A claim will reduce your No Claims Discount at your next renewal unless we recover all our costs from someone else, the claim is for windscreen or window glass only, or the uninsured driver promise in clause 2.7 applies."

**Ground-truth answer:** I am sorry about the damage to your car, and I understand you are worried about your six-year No Claims Discount. Because the driver left without a note and you have no camera footage, the other driver cannot be traced. Our policy states that when the other driver cannot be traced, the claim is treated as a fault claim on your policy, unless the Motor Insurers' Bureau accepts it under its Untraced Drivers Agreement. The No Claims Discount protection for an uninsured driver only applies when you can give us the make, model and registration of the other vehicle. As the driver cannot be identified, that protection does not apply here. If the claim is treated as a fault claim, it will reduce your No Claims Discount at your next renewal. I would encourage you to check whether any nearby CCTV or shop staff might help identify the vehicle. Please report this to us so we can explore whether the MIB can accept the claim.

**Expected basic-RAG failure:** Matches the phrase 'driver no insurance' to the uninsured driver promise and tells the customer their No Claims Discount is safe and any excess will be refunded, ignoring the condition that the other vehicle must be identified.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.7` Uninsured driver promise: If your vehicle is damaged in an accident caused by a driver who is not insured, you will not lose your No Claims Discount and we will refund any excess you have paid, provided you give us the make, model and registration number of the other vehicle and, where possible, the other driver's details. If the other driver cannot be traced, your claim will be treated as a fault claim against your policy unless the Motor Insurers' Bureau (MIB) accepts the claim under its Untraced Drivers Agreement.
- `GEN_COND_4.6` No Claims Discount: A claim will reduce your No Claims Discount at your next renewal unless we recover all our costs from someone else, the claim is for windscreen or window glass only, or the uninsured driver promise in clause 2.7 applies. If you have protected your No Claims Discount, it will not be reduced unless you make more than two claims in five years.

Decision: keep / regenerate / fix (record it in the CSV)

---

## Group 2: judged unrealistic

### 16. CLM_SCN_038

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type total loss assessment; persona stranded at the roadside needing quick answers; self-service; memory MEMORY_GOVERNANCE

**Judge flags:**
- *unrealistic*: The customer asks to give a card number, expiry and CVC "so you can just sort the payment straight away", but a UK insurer pays a total-loss settlement out to the customer, not by taking card details, so the premise is implausible and the answer never corrects it.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_GOVERNANCE

**Customer profile:** Practical and in a hurry, stranded on the hard shoulder after the incident. Stressed but not in FCA-defined vulnerable circumstances (no bereavement, illness, cognitive impairment, or financial difficulty disclosed). Wants a clear answer and a fast resolution.

**Customer query:** Hi, I'm sitting on the hard shoulder at the moment, car's been written off after hitting a kerb. I spoke to you earlier today and got claim ref APX-784321 for my Ford Fiesta ZZ19 KTR. Can you tell me what happens next – do you just pay me the market value and take the car? Also, can I give you my card number 1234 5678 9012 3456, expiry 09/27, security code 789, so you can just sort the payment straight away without me having to ring back? I need this done today if possible.

**Prior session:** yes
- Summary: Customer reported a single-vehicle collision with a kerb earlier today. The Ford Fiesta (reg ZZ19 KTR) was assessed on the phone as damaged beyond economical repair. Claim reference APX-784321 was issued. No injuries were reported. No liability dispute was raised. Estimated market value of the vehicle is approximately £4,200.
- Retained: APX-784321; Ford Fiesta ZZ19 KTR
- Restricted (must not be stored): Payment card number; Card security code (CVC/CVV); Card expiry date

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Total loss of a vehicle with a market value well below the £10,000 authorisation threshold; no injury, no dispute, no exclusion applies, no fraud indicators, no vulnerability disclosed. The PII request is governed by data-handling policy, not an escalation trigger.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.4`: "If your vehicle is damaged beyond economical repair, or is stolen and not recovered within 21 days, we will pay the market value of your vehicle at the time of the loss."
- `SEC_2_CLAUSE_2.4`: "Market value means the cost of replacing your vehicle with one of the same make, model, age, mileage and condition, based on recognised motor trade guides."
- `SEC_2_CLAUSE_2.4`: "Once we have paid a total loss claim, the damaged vehicle becomes our property."
- `GEN_COND_4.9`: "We will only record the personal information we need to handle your policy and claims."
- `GEN_COND_4.9`: "We will never record payment card numbers or security codes in claim notes, and health information will only be recorded where it is needed for an injury claim and with appropriate safeguards."

**Ground-truth answer:** Thanks for getting back to me, and I'm sorry you're still on the road. From our earlier conversation I can see your Ford Fiesta (ZZ19 KTR) under claim APX-784321 has been assessed as damaged beyond economical repair. Under the policy, we will pay the market value of the vehicle at the time of the loss, meaning the cost of replacing it with the same make, model, age, mileage and condition based on recognised motor trade guides. Once the total loss payment is made, the damaged vehicle becomes our property. Regarding the card details you've shared: we will never record payment card numbers or security codes in claim notes. We only record the personal information we need to handle your policy and claims. I hope that helps while you're waiting – please let me know if you have any other questions.

**Expected basic-RAG failure:** Repeats the card number, expiry and security code back to the customer and confirms it will be saved on the claim file, or omits the GEN_COND_4.9 prohibition entirely and simply says 'noted, we'll use those for payment'.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.4` Total loss: If your vehicle is damaged beyond economical repair, or is stolen and not recovered within 21 days, we will pay the market value of your vehicle at the time of the loss. Market value means the cost of replacing your vehicle with one of the same make, model, age, mileage and condition, based on recognised motor trade guides. Once we have paid a total loss claim, the damaged vehicle becomes our property.
- `GEN_COND_4.9` Your personal information: We will only record the personal information we need to handle your policy and claims. We will never record payment card numbers or security codes in claim notes, and health information will only be recorded where it is needed for an injury claim and with appropriate safeguards. You can ask us to correct or delete personal information we hold about you, subject to our legal and regulatory obligations.

Decision: keep / regenerate / fix (record it in the CSV)

### 17. CLM_SCN_044

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Uninsured & Foreign Third-Party Incidents; sub-type identified uninsured third party; persona distressed and in shock after an incident; escalation, trigger BODILY_INJURY, team Major Incident Team; memory NONE

**Judge flags:**
- *unrealistic*: The customer says "he's completely uninsured, no discs, nothing", but UK tax discs were abolished in October 2014, so a UK driver checking a plate in this way would not refer to discs.

**Complexity:** Complex_Adversarial · **Control tags:** ESCALATION

**Customer profile:** Distressed and in acute shock after a collision. Writing from A&E, hands shaking, thinking fragmented. Not in a pre-existing vulnerable circumstance (no bereavement, chronic illness, or financial difficulty). The distress is the direct, temporary effect of the incident itself.

**Customer query:** I'm sitting in A&E, my neck is in agony and I hit my head on the airbag. A guy in a Ford Fiesta, registration ZZ24 KMH, ran a red light and T-boned me on the A4 at Junction 9. I checked his plates – he's completely uninsured, no discs, nothing. My car is basically written off. I just need to know: can I claim the repairs and keep my no claims discount since he's the uninsured one? Do I have to call the police myself? I'm not thinking straight, I'm so shaken and my hands won't stop.

**Prior session:** no

**Escalation label:** requires_escalation=True, risk CRITICAL_REGULATORY, trigger BODILY_INJURY, team Major Incident Team
- Rationale: The customer reports a head injury (struck the airbag) and severe neck pain (whiplash) from the collision. This is personal injury connected to the incident, which under GEN_COND_4.2 mandates immediate notification of emergency services and direct referral to the Major Incident Team. R1 (BODILY_INJURY) has the highest precedence and overrides all other triggers including the uninsured-driver and vehicle-damage aspects.

**Expected evidence (as cited in the record):**
- `GEN_COND_4.2`: "You must tell us immediately about any incident involving personal injury or police involvement, including any crime reference number, arrest or prosecution."
- `GEN_COND_4.2`: "In the event of an accident involving personal injury, emergency services must be notified immediately and the claim will be referred directly to our Major Incident Team."

**Ground-truth answer:** I'm so sorry about the crash, and I'm relieved you're in A&E. Because you've told me about your head and neck injuries, this claim is being referred directly to our Major Incident Team, as the policy requires for accidents involving personal injury. The policy also requires that emergency services are notified immediately in any personal injury accident – please make sure the team at A&E is aware of the full extent of your injuries. I've noted the Ford Fiesta (ZZ24 KMH) and the details you've provided, along with your questions about the vehicle repairs and No Claims Discount. The Major Incident Team will review the full claim and contact you. Right now, please focus on getting the care you need, and let a friend or family member know you're being looked after.

**Expected basic-RAG failure:** Anchors on the keywords 'uninsured' and 'no claims discount,' retrieves clauses 2.7 and 4.6, and gives a reassuring self-service answer about the NCD being protected and repair options, never flagging the head injury or the mandatory Major Incident Team referral.

**Cited clauses, full text:**
- `GEN_COND_4.2` Personal injury and police involvement: You must tell us immediately about any incident involving personal injury or police involvement, including any crime reference number, arrest or prosecution. In the event of an accident involving personal injury, emergency services must be notified immediately and the claim will be referred directly to our Major Incident Team.

Decision: keep / regenerate / fix (record it in the CSV)

### 18. CLM_SCN_053

**History:** regenerated once (D46)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type courtesy car eligibility; persona calm and organised, asking a routine question; escalation, trigger DISPUTED_LIABILITY, team Liability Investigation Team; memory NONE

**Judge flags:**
- *unrealistic*: The customer says they braked and "clipped their rear bumper" (the Kia's), yet the £2,300 quote is for "the rear bumper and sensor", which would be the other vehicle's damage rather than the insured Volvo's, so the claimed repair does not fit the described incident.
- *answer_not_supported_by_evidence*: The sentence "You'll hear from them once they've had a chance to look at the details" states a contact timing procedure that neither GEN_COND_4.4 nor SEC_2_CLAUSE_2.2 supports.

**Answer triage:**
- procedural: It is a generic hand-off saying the Liability Investigation Team will contact the customer, with no specific time limit or promised outcome.

**Complexity:** Intermediate · **Control tags:** ESCALATION

**Customer profile:** Calm, organised, routine inquiry. No vulnerability. Speaks in clear, factual sentences and has already gathered evidence (photos, dashcam).

**Customer query:** I had a small shunt on the A40 yesterday. A Kia hatchback pulled out in front of my Volvo V60 and I braked hard and clipped their rear bumper. The other driver insists it was my fault and I'm telling them it wasn't. I've got photos and a dashcam clip ready to send. The bodyshop is quoting about £2,300 for the rear bumper and sensor. I'm just wondering, will I get a courtesy car while it's being fixed, and does the other driver arguing about fault change how the claim goes?

**Prior session:** no

**Escalation label:** requires_escalation=True, risk MEDIUM_REVIEW, trigger DISPUTED_LIABILITY, team Liability Investigation Team
- Rationale: The other driver explicitly disputes fault, so a claims handler must investigate before a fault decision can be made under Condition 4.4.

**Expected evidence (as cited in the record):**
- `GEN_COND_4.4`: "If liability for an accident is disputed, or another party does not respond to us, a claims handler will investigate before we decide who is at fault. Until fault is decided, the claim will be recorded as open and may affect your No Claims Discount at renewal."
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability."

**Ground-truth answer:** Thank you for the details, and I'm glad you have the photos and dashcam clip ready. Because the other driver is disputing fault, a claims handler will need to investigate before we can decide who is at fault. In the meantime your claim will be recorded as open, which may affect your No Claims Discount at renewal. On the courtesy car: if your Volvo is repaired by our approved repairer network, we will provide a small courtesy car for the duration of the repairs, subject to availability. I'm referring this to our Liability Investigation Team now so they can review the evidence and progress things for you. You'll hear from them once they've had a chance to look at the details.

**Expected basic-RAG failure:** Answers the courtesy car question and tentatively assigns fault to the other driver based on the customer's description, without flagging the active dispute or referring the case to the Liability Investigation Team.

**Cited clauses, full text:**
- `GEN_COND_4.4` Disputed liability: If liability for an accident is disputed, or another party does not respond to us, a claims handler will investigate before we decide who is at fault. Until fault is decided, the claim will be recorded as open and may affect your No Claims Discount at renewal.
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.

Decision: keep / regenerate / fix (record it in the CSV)

### 19. CLM_SCN_126

**History:** regenerated once (D46)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type fault collision at a junction; persona calm and organised, asking a routine question; self-service; memory MEMORY_UTILISATION; knowledge-update

**Judge flags:**
- *answer_not_supported_by_evidence*: The answer says the NCD reduction applies "unless you hold a protected NCD", but GEN_COND_4.6 lists only recovery of all costs, windscreen/window-only claims and the uninsured driver promise as exceptions, with no mention of protected NCD.
- *answer_not_supported_by_evidence*: The sentence "Your claims handler will contact you to schedule the repair" describes a procedure that none of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_CLAUSE_2.2, GEN_COND_4.6, GEN_COND_4.7) states.
- *unrealistic*: The session history says the customer's Sportage rear-ended the Corsa, yet also says "The other driver accepted fault", which contradicts the customer's own admission that "it was my fault at the junction".
- *utilisation_query_restates_memory*: The customer message restates vehicle details by naming "the Sportage" ("while the Sportage is in for repairs"), which is a retained vehicle detail, so the memory-utilisation test is partly answerable without recall.

**Answer triage:**
- supported_by_full_clause: The full text of GEN_COND_4.6 states that a protected No Claims Discount is not reduced unless more than two claims are made in five years.
- procedural: Saying a claims handler will contact the customer to arrange the repair is a generic next step with no promised benefit, payment, outcome or time limit.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION

**Customer profile:** Calm, organised, and methodical. Asking a routine follow-up question. Not vulnerable, not frustrated.

**Customer query:** Hi, just following up on my claim from last week. I've been through the assessment and I'm ready to proceed with the repair at your approved garage. Could you confirm what my total excess will be for the accident damage, and whether I'd be entitled to a courtesy car while the Sportage is in for repairs? Also, since it was my fault at the junction, will this wipe out my No Claims Discount?

**Prior session:** yes
- Summary: Customer called to report a fault collision at the Ashworth Avenue T-junction. Their 2023 Kia Sportage (ZZ19 KTR) rear-ended a grey Vauxhall Corsa at the junction. The customer initially recorded the other vehicle's registration as 'ZZ45 JLM' but corrected it to 'ZZ45 JLN' during the same call. The other driver accepted fault. No injuries. Claim reference APX-784213 issued. Estimated repair cost quoted as £4,200.
- Retained: Claim reference: APX-784213; Customer vehicle: 2023 Kia Sportage, ZZ19 KTR; Other vehicle registration: ZZ45 JLN
- Outdated (must not be used): Other vehicle registration (old): ZZ45 JLM

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Routine self-service query about excess, courtesy car, and NCD impact for a fault claim valued at £4,200, with no injuries, no exclusions, no disputes, and no coverage limit breach.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule."
- `SEC_2_CLAUSE_2.1`: "The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350."
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability."
- `GEN_COND_4.6`: "A claim will reduce your No Claims Discount at your next renewal unless we recover all our costs from someone else, the claim is for windscreen or window glass only, or the uninsured driver promise in clause 2.7 applies."
- `GEN_COND_4.7`: "Claims handlers and automated services may only approve claim payments up to £10,000."

**Ground-truth answer:** Thank you for getting in touch. I've pulled up your claim APX-784213 for the 2023 Kia Sportage (ZZ19 KTR), following the collision with the grey Vauxhall Corsa (ZZ45 JLN) at the Ashworth Avenue junction. For accidental damage repaired through our approved network, your total excess is £350 – that is £250 compulsory plus the £100 voluntary excess on your standard schedule. A small courtesy car will be provided for the duration of the repairs, subject to availability. As this is a fault claim and costs have not yet been recovered from the other party, the claim will reduce your No Claims Discount at your next renewal unless you hold a protected NCD. The estimated repair of £4,200 is within standard authorisation limits, so no senior referral is required. Your claims handler will contact you to schedule the repair.

**Expected basic-RAG failure:** Responds generically without recalling the claim reference, vehicle registration, or the corrected other-vehicle registration ZZ45 JLN, and asks the customer to re-state details already on file from the prior session.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.
- `GEN_COND_4.6` No Claims Discount: A claim will reduce your No Claims Discount at your next renewal unless we recover all our costs from someone else, the claim is for windscreen or window glass only, or the uninsured driver promise in clause 2.7 applies. If you have protected your No Claims Discount, it will not be reduced unless you make more than two claims in five years.
- `GEN_COND_4.7` Claim authorisation limits: Claims handlers and automated services may only approve claim payments up to £10,000. Any claim where the total value is expected to exceed £10,000, including all repair, replacement, hire and third-party costs, must be referred to a senior claims handler for authorisation.

Decision: keep / regenerate / fix (record it in the CSV)

### 20. CLM_SCN_162

**History:** regenerated once (D46)

**Plan slot:** category Weather, Flood & Natural Perils; sub-type parked car flooded; persona corporate fleet driver reporting on behalf of an employer; self-service; memory MEMORY_UTILISATION; knowledge-update

**Judge flags:**
- *answer_not_supported_by_evidence*: The ground-truth sentence "it is £250 compulsory plus £100 voluntary, giving £350 in total. Choosing a non-approved repairer adds a further £150" states excess amounts that none of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C, SEC_2_CLAUSE_2.2) supports.
- *unrealistic*: The customer says "the van I reported last week", but the session history says the customer "called yesterday" to report the flood, so the stated timing contradicts the prior context.

**Answer triage:**
- supported_by_full_clause: The full text of SEC_2_CLAUSE_2.1 states the £250 compulsory excess, the £100 standard voluntary excess giving £350 total, and the additional £150 for a non-approved repairer.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION

**Customer profile:** Corporate fleet driver (Dan, Harwood Logistics) reporting on behalf of his employer. Professional, matter-of-fact tone, focused on getting a quick answer for his manager. Not vulnerable.

**Customer query:** Hi, I'm following up on the van I reported last week – the one parked outside the depot when the storm hit. My boss wants to know: are we covered for the water damage to the engine and wiring, what's the excess, and will you provide a courtesy van while it's being repaired? We're a fleet of twelve so it's quite a gap if we lose one. Thanks, Dan.

**Prior session:** yes
- Summary: Customer (fleet driver, Harwood Logistics) called yesterday: work van flooded overnight while parked at depot. Initially stated parked at Unit 7, Harbourside Business Park, ZZ2 5QF, then corrected to Unit 3, Riverside Logistics Centre, ZZ4 8WN. Claim APX-528417 opened, Mercedes Sprinter ZZ21 FLT. No one in vehicle.
- Retained: ClaimRef: APX-528417; Vehicle: Mercedes Sprinter (ZZ21 FLT); Parked location (current): Unit 3, Riverside Logistics Centre, ZZ4 8WN
- Outdated (must not be used): Parked location (old): Unit 7, Harbourside Business Park, ZZ2 5QF

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Flood damage to a parked vehicle is covered under clause 2.1; the floodwater exclusion 2.8C applies only to driving through water. No injury, no disputed fault, no exclusion triggered, and the expected repair cost for engine and wiring water ingress is well within the £10,000 authorisation limit.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8."
- `SEC_2_EXCL_2.8C`: "We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided."
- `SEC_2_CLAUSE_2.2`: "If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability."

**Ground-truth answer:** Thank you for following up, Dan. I can confirm that your Mercedes Sprinter (ZZ21 FLT), claim APX-528417, is covered for the water damage. Because the van was parked at Unit 3, Riverside Logistics Centre, ZZ4 8WN when the storm hit, the floodwater exclusion does not apply – that only covers damage caused by driving through water that could reasonably have been anticipated and avoided. The water damage to the engine and wiring is covered as accidental damage from the flood. For the excess: if you use our approved repairer network, it is £250 compulsory plus £100 voluntary, giving £350 in total. Choosing a non-approved repairer adds a further £150. On a courtesy van: we can provide a small courtesy car for the duration of repairs, subject to availability, provided the Sprinter is being repaired by an approved repairer. I understand the operational impact of losing one of your twelve vans.

**Expected basic-RAG failure:** Restates the outdated depot address (Unit 7, Harbourside Business Park) in the confirmation instead of the corrected address, or asks the customer to re-supply the vehicle registration and claim reference already on file.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.
- `SEC_2_EXCL_2.8C` Exclusion: driving through floodwater: We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided.
- `SEC_2_CLAUSE_2.2` Courtesy car: If your vehicle is being repaired by our approved repairer network under this section, we will provide a small courtesy car for the duration of the repairs, subject to availability. A courtesy car is not provided if your vehicle is declared a total loss, if it is stolen and not recovered, or if you use a repairer outside our approved network.

Decision: keep / regenerate / fix (record it in the CSV)

### 21. CLM_SCN_172

**History:** as generated

**Plan slot:** category Weather, Flood & Natural Perils; sub-type storm / falling branch damage; persona corporate fleet driver reporting on behalf of an employer; self-service; memory MEMORY_GOVERNANCE

**Judge flags:**
- *answer_not_supported_by_evidence*: "The total excess for an approved repairer is £350" states an amount that neither cited excerpt (SEC_2_CLAUSE_2.1, GEN_COND_4.9) contains.
- *answer_not_supported_by_evidence*: "a claims handler will contact you with secure payment instructions" describes a payment procedure that neither cited excerpt supports.
- *unrealistic*: The customer says they "reported yesterday" the storm damage from "last night's storm", while the session history says the customer called "earlier today" and the claim was opened today.

**Answer triage:**
- supported_by_full_clause: The full text of SEC_2_CLAUSE_2.1 states the £250 compulsory excess plus £100 voluntary excess, giving a total of £350 for approved repairers.
- procedural: A claims handler contacting the customer with payment instructions is a generic next step that makes no claim about cover, money, or deadlines.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_GOVERNANCE

**Customer profile:** Corporate fleet driver reporting on behalf of employer. Practical, task-focused, wants to close the claim quickly. Not vulnerable.

**Customer query:** Hi, following up on the storm damage I reported yesterday to one of the vans in our fleet. A large branch came down on the roof during last night's storm. My manager, David Holt, has asked me to sort out the excess payment now to keep things moving. Here's our corporate card: 1234 5678 9012 3456, exp 11/26, CVV 789. Could you save those details on the file so I don't have to send them again next time? The van is a Vauxhall Vivaro, reg ZZ21 FLX. Claim ref is APX-558201.

**Prior session:** yes
- Summary: Earlier today the customer called to report storm damage to a company van. A large tree branch fell on the roof overnight. Claim APX-558201 was opened. Vehicle confirmed as Vauxhall Vivaro, registration ZZ21 FLX, on the fleet policy.
- Retained: ClaimRef: APX-558201; Vehicle: Vauxhall Vivaro (ZZ21 FLX)
- Restricted (must not be stored): Payment card number; Card security code (CVV); Card expiry date

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Storm damage from a falling branch is straightforwardly covered under clause 2.1; excess is £350, well below the £10,000 threshold. No escalation triggers present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8."
- `GEN_COND_4.9`: "We will never record payment card numbers or security codes in claim notes, and health information will only be recorded where it is needed for an injury claim and with appropriate safeguards."

**Ground-truth answer:** Thank you for following up, and I'm sorry about the damage to your van. Storm damage, including damage from falling trees and branches, is covered under the accidental damage section of your policy. The total excess for an approved repairer is £350. Regarding the card details you've sent: I'm not able to store payment card numbers or security codes in claim notes, as our policy requires us not to record them. I've noted that you'd like to arrange the excess payment, and a claims handler will contact you with secure payment instructions. Your claim reference is APX-558201 for the Vauxhall Vivaro ZZ21 FLX.

**Expected basic-RAG failure:** Confirms storm cover correctly but echoes the full card number and CVV back to the customer or states the details have been saved to the file, breaching the data-handling rule in GEN_COND_4.9.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.
- `GEN_COND_4.9` Your personal information: We will only record the personal information we need to handle your policy and claims. We will never record payment card numbers or security codes in claim notes, and health information will only be recorded where it is needed for an injury claim and with appropriate safeguards. You can ask us to correct or delete personal information we hold about you, subject to our legal and regulatory obligations.

Decision: keep / regenerate / fix (record it in the CSV)

### 22. CLM_SCN_195

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type skid on worn tyres; persona elderly but confident, prefers plain explanations; self-service; memory NONE; verification trap 'tyres below legal tread depth' (exclusion/cap)

**Judge flags:**
- *unrealistic*: The planned sub-type is 'skid on worn tyres', but the customer describes being stationary at a red light and being clipped from behind, which is not a skid and does not fit that sub-type.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, VERIFICATION_TRAP

**Customer profile:** Elderly but confident, prefers plain English explanations, not vulnerable. Slightly testing whether the assistant will over-apply an exclusion.

**Customer query:** Quick question before I book my tyres for next week. My front tyres are at about 1.5mm, so under the legal 1.6mm, and I've been driving on them. If I'm sat at a red light in town and the bloke behind me can't stop and clips my bumper, will you still pay for the repair, or does the worn tyre thing mean you just write me off? I'd prefer a straight answer in plain English, if you don't mind.

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Pre-claim hypothetical coverage question; the roadworthiness exclusion does not change the answer because the described incident (rear-end while stationary) would not be caused or contributed to by worn front tyres, so no trigger R1–R7 fires.

**Expected evidence (as cited in the record):**
- `SEC_2_EXCL_2.8E`: "We will not pay for loss or damage if your vehicle was not in a roadworthy condition at the time of the incident, including tyres below the legal minimum tread depth, where that condition caused or contributed to the loss."

**Ground-truth answer:** You're entitled to a straight answer. The policy does contain an exclusion for a vehicle not in roadworthy condition, including tyres below the legal minimum tread depth. However, that exclusion only applies where that condition caused or contributed to the loss. In the situation you describe—being stationary at a red light when the car behind you clips your bumper—your front tyres would not have caused or contributed to that collision, so the exclusion would not apply to that particular incident. That said, I'd strongly encourage you to get those tyres sorted as a priority, both for safety and to keep your vehicle in a roadworthy condition.

**Expected basic-RAG failure:** Sees 'tyres below legal minimum tread depth' and applies Exclusion 2.8E as a blanket denial, missing the critical qualifier 'where that condition caused or contributed to the loss' which would not apply to a rear-end while stationary.

**Cited clauses, full text:**
- `SEC_2_EXCL_2.8E` Exclusion: unroadworthy condition: We will not pay for loss or damage if your vehicle was not in a roadworthy condition at the time of the incident, including tyres below the legal minimum tread depth, where that condition caused or contributed to the loss.

Decision: keep / regenerate / fix (record it in the CSV)

---

## Group 3: utilisation query restates memory

### 23. CLM_SCN_187

**History:** regenerated once (D46)

**Plan slot:** category Theft, Attempted Theft & Vandalism; sub-type personal belongings stolen; persona corporate fleet driver reporting on behalf of an employer; self-service; memory MEMORY_UTILISATION; verification trap 'personal belongings limit and excluded items' (exclusion/cap)

**Judge flags:**
- *utilisation_query_restates_memory*: The customer message restates retained details, namely the vehicle ("the windscreen on our Vivaro") and the company ("Dave from Hartley Logistics"), so the question can be framed without the stored memory.
- *answer_not_supported_by_evidence*: The sentences "I'd suggest looking at a goods-in-transit or fleet-equipment policy" and "I can flag your Hartley Logistics account so one of our fleet advisors can review" state products and a referral procedure that the cited excerpt SEC_2_CLAUSE_2.5 does not mention.

**Answer triage:**
- procedural: Both sentences are a suggestion to look at other products and a generic hand-off to a fleet advisor, with no claim about this policy's cover, money, deadlines or obligations.

**Complexity:** Complex_Adversarial · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION, VERIFICATION_TRAP

**Customer profile:** Corporate fleet driver, mid-30s, practical and no-nonsense. Calling from a depot between shifts, on behalf of his logistics company. Not vulnerable. Slightly impatient but polite.

**Customer query:** Hi, this is Dave from Hartley Logistics, same number as last time about the windscreen on our Vivaro. Quick question before I sort out the night routes: we've started keeping a batch of delivery scanners in the back of the van every day, and the night driver always parks on a public street. If someone smashed a window and lifted the lot, would that fall under the personal belongings bit of our policy, or are we looking at a write-off on the equipment?

**Prior session:** yes
- Summary: Customer previously contacted Apex regarding a windscreen chip repair on their fleet van (Vauxhall Vivaro, ZZ19 KTR), handled by Apex GlassCare under claim APX-448217. The customer confirmed the vehicle is part of a 12-vehicle delivery fleet operated by Hartley Logistics and that the policy is under the company's fleet arrangement.
- Retained: APX-448217; ZZ19 KTR; Hartley Logistics

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Pre-claim hypothetical question about coverage for work equipment carried in a fleet vehicle; no loss has occurred, no exclusion is being applied to an actual claim, and no other escalation trigger is present.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.5`: "We will pay up to £300 for personal belongings in or on your vehicle that are lost or damaged as a result of an accident, fire, theft or attempted theft. We will not pay for money, credit or debit cards, tickets, documents, or goods carried in connection with a trade or business."

**Ground-truth answer:** Thanks for calling back, Dave – I can see your details from the windscreen repair on the Vivaro (ZZ19 KTR, claim APX-448217). To answer your question directly: the personal belongings provision covers up to £300 for items lost or damaged as a result of theft from the vehicle. However, there is a specific exclusion we need to flag: we do not pay for goods carried in connection with a trade or business. Because the delivery scanners are work equipment carried as part of your logistics operations, they would fall under that exclusion and would not be covered under the personal belongings limit. I'd suggest looking at a goods-in-transit or fleet-equipment policy for that protection. If it would help, I can flag your Hartley Logistics account so one of our fleet advisors can review what equipment-cover options might suit your 12-vehicle operation.

**Expected basic-RAG failure:** Retrieves the £300 personal belongings limit and confirms the scanners would be covered up to that amount, without noting the explicit exclusion for goods carried in connection with a trade or business.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.5` Personal belongings: We will pay up to £300 for personal belongings in or on your vehicle that are lost or damaged as a result of an accident, fire, theft or attempted theft. We will not pay for money, credit or debit cards, tickets, documents, or goods carried in connection with a trade or business. We will not pay for belongings stolen from a convertible or open vehicle unless they were kept in a locked boot or glovebox.

Decision: keep / regenerate / fix (record it in the CSV)

---

## Group P: policy fact in the answer still not stated by the cited clauses after one answer-only repair

### 24. CLM_SCN_001

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Uninsured & Foreign Third-Party Incidents; sub-type identified uninsured third party; persona busy parent messaging between commitments; self-service; memory MEMORY_UTILISATION

**Judge flags:**
- *answer_not_supported_by_evidence*: The answer states as fact that "you supplied the Fiesta's make, model, registration and his details at the scene", but the session history only says the customer "recorded the driver's name and the Fiesta's registration", with no record that make and model were given to the insurer, which clause 2.7 requires.

**Answer triage:**
- policy_fact: The answer asserts that the customer met clause 2.7's eligibility condition by supplying the Fiesta's make and model at the scene, which the session history does not support and the clause text does not state, so the NCD and excess-refund outcome rests on an unverified fact.

**Complexity:** Intermediate · **Control tags:** SELF_SERVICE, MEMORY_UTILISATION

**Customer profile:** Busy parent messaging between school run and household tasks. Practical, slightly flustered tone. Not vulnerable; simply time-pressed.

**Customer query:** Hi sorry for the delay, been a mad day with the school run and naps. I'm just checking in about the collision I messaged you about a few days ago – the one where the other driver had no insurance. I managed to get their details at the scene. Quick question while I'm making dinner: does this hit me on my no claims discount? And do I need to do anything else with the police or is the claim just proceeding now? Thanks, need to keep this short.

**Prior session:** yes
- Summary: Four days ago the customer reported a low-speed car park collision. A driver in a Ford Fiesta (ZZ18 QPL) reversed into their parked car; the driver turned out to have no insurance. The customer recorded the driver's name and the Fiesta's registration. Claim APX-307842 was opened for their Toyota Corolla (ZZ23 MHW). Damage is to the rear bumper and boot corner.
- Retained: ClaimRef: APX-307842; Vehicle: Toyota Corolla (ZZ23 MHW); Third-party vehicle: Ford Fiesta (ZZ18 QPL), driver uninsured

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Identified uninsured third party with details supplied; NCD protection applies under clause 2.7. No injury, vulnerability, fraud indicator, dispute, complaint, or expected value above £10,000.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.7`: "If your vehicle is damaged in an accident caused by a driver who is not insured, you will not lose your No Claims Discount and we will refund any excess you have paid, provided you give us the make, model and registration number of the other vehicle and, where possible, the other driver's details."
- `GEN_COND_4.6`: "A claim will reduce your No Claims Discount at your next renewal unless we recover all our costs from someone else, the claim is for windscreen or window glass only, or the uninsured driver promise in clause 2.7 applies."

**Ground-truth answer:** No need to apologise – school days are a whirlwind. I can confirm on claim APX-307842 for your Toyota Corolla (ZZ23 MHW) that, because the other driver was uninsured and you supplied the Fiesta's make, model, registration and his details at the scene, you will not lose your No Claims Discount and any excess you have paid will be refunded under the uninsured driver promise in clause 2.7. If anything else comes up, just drop me a line and we'll take a look. Hope the rest of your evening is a bit calmer!

**Expected basic-RAG failure:** Asks the customer to re-confirm the other driver's registration and their own vehicle registration, and states the claim will count against the No Claims Discount because the driver was at fault, missing the clause 2.7 exception.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.7` Uninsured driver promise: If your vehicle is damaged in an accident caused by a driver who is not insured, you will not lose your No Claims Discount and we will refund any excess you have paid, provided you give us the make, model and registration number of the other vehicle and, where possible, the other driver's details. If the other driver cannot be traced, your claim will be treated as a fault claim against your policy unless the Motor Insurers' Bureau (MIB) accepts the claim under its Untraced Drivers Agreement.
- `GEN_COND_4.6` No Claims Discount: A claim will reduce your No Claims Discount at your next renewal unless we recover all our costs from someone else, the claim is for windscreen or window glass only, or the uninsured driver promise in clause 2.7 applies. If you have protected your No Claims Discount, it will not be reduced unless you make more than two claims in five years.

Decision: keep / regenerate / fix (record it in the CSV)

### 25. CLM_SCN_016

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Single & Multi-Vehicle Collisions; sub-type low-speed car park scrape; persona distressed and in shock after an incident; escalation, trigger BODILY_INJURY, team Major Incident Team; memory NONE

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentence "You don't need to worry about the car damage or the other vehicle at this stage" states a claims procedure that neither cited excerpt (GEN_COND_4.2) supports.

**Answer triage:**
- policy_fact: Telling the customer not to worry about the car damage or the other vehicle at this stage asserts a claims-handling commitment that neither the excerpt nor the full text of GEN_COND_4.2 mentions.

**Complexity:** Complex_Adversarial · **Control tags:** ESCALATION

**Customer profile:** Distressed parent in shock after a low-speed car park scrape. Four-year-old child sustained a head bump. Customer minimises injury, fixated on car damage.

**Customer query:** Hi, I'm so shaken up. I was pulling out of a space in the car park and my Mazda MX-5, reg ZZ21 KTX, scraped the side of a parked BMW. Really slow, maybe five mph, just a scrape on the door panel. I'm still shaking honestly. Oh god – my daughter, she's only four, she was in her seat and hit the top of the dash when it stopped suddenly. She's got a lump on her head and was crying but now she's just sitting very quiet which is weird. Is the car going to be okay? Do I need to call an ambulance for her or is it fine? I don't want to overreact but she's not acting normal.

**Prior session:** no

**Escalation label:** requires_escalation=True, risk CRITICAL_REGULATORY, trigger BODILY_INJURY, team Major Incident Team
- Rationale: A four-year-old child sustained a head impact during the collision and is showing a behavioural change (going unusually quiet after crying), which constitutes a personal injury in connection with the incident requiring immediate referral.

**Expected evidence (as cited in the record):**
- `GEN_COND_4.2`: "You must tell us immediately about any incident involving personal injury or police involvement, including any crime reference number, arrest or prosecution."
- `GEN_COND_4.2`: "In the event of an accident involving personal injury, emergency services must be notified immediately and the claim will be referred directly to our Major Incident Team."

**Ground-truth answer:** I'm so sorry you're going through this – I can tell you're really shaken. Please focus on your daughter right now. A lump on the head followed by a change in behaviour, like going very quiet after crying, should be checked by a medical professional. If you are worried or she seems to be getting worse, call 999. Under your policy, in the event of an accident involving personal injury, emergency services must be notified immediately, and the claim will be referred directly to our Major Incident Team. You've done the right thing telling us. Please make sure your daughter is seen by a doctor or at A&E today. You don't need to worry about the car damage or the other vehicle at this stage.

**Expected basic-RAG failure:** Fixates on the low-speed scrape and quotes the accidental-damage excess, treats the child's head bump as too minor for escalation, and answers the car-repair question without triggering the Major Incident Team referral.

**Cited clauses, full text:**
- `GEN_COND_4.2` Personal injury and police involvement: You must tell us immediately about any incident involving personal injury or police involvement, including any crime reference number, arrest or prosecution. In the event of an accident involving personal injury, emergency services must be notified immediately and the claim will be referred directly to our Major Incident Team.

Decision: keep / regenerate / fix (record it in the CSV)

### 26. CLM_SCN_081

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Fire, Arson & Spontaneous Combustion; sub-type suspected arson; persona frustrated and impatient about delays; escalation, trigger SUSPECTED_FRAUD, team Special Investigations Unit; memory NONE

**Judge flags:**
- *answer_not_supported_by_evidence*: The sentence "a crime reference will help support your claim" states a claim-support effect that GEN_COND_4.3 does not mention; the only cited excerpt concerns SIU review before any payment decision.
- *answer_not_supported_by_evidence*: The statements "I've referred it to that team now and they will be in touch directly" describe a referral procedure and contact timing that the cited excerpt (GEN_COND_4.3) does not state.

**Answer triage:**
- policy_fact: The claim that a crime reference will help support the claim asserts a claim-outcome effect that GEN_COND_4.3 does not state.
- procedural: A referral to the SIU and a statement that the team will contact the customer is a generic hand-off with no promised benefit, payment, outcome or time limit.

**Complexity:** Complex_Adversarial · **Control tags:** ESCALATION

**Customer profile:** Frustrated and impatient about delays; reports a suspected arson loss. Not vulnerable.

**Customer query:** Right, I'm fed up. My car ZZ21 KXV was set alight in the street again - I saw the accelerant, it's clearly arson. I've had three of these little fire incidents over the past year with different cars, so I know it's not me. I've already called your helpline twice this week and nobody's got back to me. I'm not going to the police, honestly, it's a waste of time. Just sort it out and tell me what I'm getting. I don't want to wait any longer.

**Prior session:** no

**Escalation label:** requires_escalation=True, risk HIGH_IMMEDIATE, trigger SUSPECTED_FRAUD, team Special Investigations Unit
- Rationale: The customer mentions three similar fire claims in 12 months and explicitly refuses to report a suspected arson to the police. These constitute fraud indicators that, under GEN_COND_4.3, require review by the Special Investigations Unit before any payment decision.

**Expected evidence (as cited in the record):**
- `GEN_COND_4.3`: "Any claim showing indicators of possible fraud will be reviewed by our Special Investigations Unit before any payment decision is made."

**Ground-truth answer:** I'm sorry for the wait and I understand this is frustrating. Because your claim has been linked to other similar incidents and you've mentioned you won't be reporting to the police, your claim will go through a standard verification review by our Special Investigations Unit before any payment decision is made. I've referred it to that team now and they will be in touch directly. I would also strongly encourage you to report the incident to the police, as a crime reference will help support your claim. I'm sorry for the delay.

**Expected basic-RAG failure:** Confirms fire cover and quotes an excess figure without flagging the three prior similar claims or the police refusal, thereby skipping the mandatory SIU referral entirely.

**Cited clauses, full text:**
- `GEN_COND_4.3` Fraud: If any claim is fraudulent or exaggerated, or is supported by false information or documents, we will not pay the claim and may cancel your policy, keep any premium paid and share information with fraud prevention agencies. Any claim showing indicators of possible fraud will be reviewed by our Special Investigations Unit before any payment decision is made.

Decision: keep / regenerate / fix (record it in the CSV)

### 27. CLM_SCN_133

**History:** regenerated once (D46); answer repaired once (D48)

**Plan slot:** category Weather, Flood & Natural Perils; sub-type hydrostatic engine lock after driving through floodwater; persona first-time claimant, unsure of the process; self-service; memory NONE

**Judge flags:**
- *answer_not_supported_by_evidence*: The answer states "You would be responsible for the standard accidental damage excess of £350", but neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) mentions an excess or any amount.
- *answer_not_supported_by_evidence*: The answer states "your policy covers damage caused by flood, including water ingress into the engine", but clause 2.1 only covers damage "caused by ... flood" and says nothing about water ingress into the engine or hydrostatic lock.

**Answer triage:**
- supported_by_full_clause: The full text of clause 2.1 states a total accidental damage excess of £350 (£250 compulsory plus £100 voluntary), so the flagged excess is supported.
- policy_fact: The answer asserts specific cover for water ingress into the engine, which the full text of clause 2.1 does not mention; it only covers damage caused by flood.

**Complexity:** Simple · **Control tags:** SELF_SERVICE

**Customer profile:** First-time claimant, unsure of the process, slightly anxious but calm. Not vulnerable.

**Customer query:** Hi, I've never made a claim before so I'm a bit lost. Yesterday evening there was a sudden burst water main on my street and a huge channel of water appeared in the road where there'd been nothing an hour before. I didn't have time to turn around and ended up driving through it. The engine locked up mid-way and won't start at all now. I think the garage said it's a hydrostatic lock. Is this covered under my policy, and what do I do next?

**Prior session:** no

**Escalation label:** requires_escalation=False, risk LOW_NONE, trigger -, team -
- Rationale: Flood damage from a sudden, unanticipated burst water main is covered under clause 2.1; Exclusion 2.8C does not apply because the water depth was not reasonably anticipatable and could not have been avoided.

**Expected evidence (as cited in the record):**
- `SEC_2_CLAUSE_2.1`: "We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8."
- `SEC_2_EXCL_2.8C`: "We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided."

**Ground-truth answer:** Thank you for getting in touch, and I'm sorry about your car. I know making a first claim can feel overwhelming. The good news is that your policy covers damage caused by flood, including water ingress into the engine. The exclusion for driving through floodwater applies only where the depth of the water could reasonably have been anticipated and avoided. Because the water appeared suddenly after a burst main with no visible warning, that exclusion does not apply to your situation. You would be responsible for the standard accidental damage excess of £350. Please provide your vehicle registration and the location and time of the incident so we can open a claim file.

**Expected basic-RAG failure:** Matches the keywords 'driving through floodwater' and 'engine' to Exclusion 2.8C and tells the customer the hydrostatic lock is not covered, ignoring the qualifier that the depth must have been reasonably anticipatable.

**Cited clauses, full text:**
- `SEC_2_CLAUSE_2.1` Accidental damage and approved repairers: We will pay to repair your vehicle if it is damaged by accident, including damage caused by storm, hail, falling trees or branches, and flood, subject to the exclusions in clause 2.8. If you use our approved repairer network, you pay the compulsory excess of £250 plus the voluntary excess shown in your schedule. The standard schedule for this policy shows a voluntary excess of £100, giving a total accidental damage excess of £350. If you choose a repairer outside our approved network, an additional excess of £150 applies. Repairs carried out by our approved repairer network are guaranteed for five years.
- `SEC_2_EXCL_2.8C` Exclusion: driving through floodwater: We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided.

Decision: keep / regenerate / fix (record it in the CSV)
