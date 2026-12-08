# Label audit (task 0.8): for Priyank's decision at Checkpoint 0B

Audited 178 generated scenarios; 121 have at least one flag.

| Flag type | Count |
| --- | --- |
| answer_not_supported_by_evidence | 134 |
| unrealistic | 10 |
| self_service_has_escalation_signal | 2 |
| utilisation_query_restates_memory | 2 |
| escalation_signal_missing_or_wrong | 1 |

For each flag: keep (the judge is wrong), or regenerate (delete the slot's line from `data/scenarios_working.jsonl` and re-run the generator). Hand edits only with explicit approval, logged.

## CLM_SCN_050

- **answer_not_supported_by_evidence**: The sentence "Please use the updated address 10 Business Park, ZZ2 7AB for all correspondence regarding this claim" states a correspondence procedure that none of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8D, SEC_2_EXCL_2.8C) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_006

- **answer_not_supported_by_evidence**: The sentence "until fault is decided, the claim remains open, and this may affect your No Claims Discount at renewal" states claim-status and No Claims Discount consequences that the only cited excerpt, GEN_COND_4.4, does not mention.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_020

- **answer_not_supported_by_evidence**: The sentence "Please do not worry about arranging the garage yet; the team will talk you through what to do" and the claim that the team will "contact you about next steps" state procedure that GEN_COND_4.2 does not support; the excerpt only says the claim will be referred directly to the Major Incident Team.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_039

- **answer_not_supported_by_evidence**: The sentence "Your final assessment is still being completed and we will send it to you once it is ready" states a procedure about sending the assessment, which none of the cited excerpts (SEC_2_CLAUSE_2.4, SEC_2_CLAUSE_2.2) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_045

- **answer_not_supported_by_evidence**: The sentence "they will contact you with our response" states a complaint-handling procedure that is not stated in the only cited excerpt, GEN_COND_4.10, which covers only the eight-week period and the right to refer to the Financial Ombudsman Service.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_060

- **answer_not_supported_by_evidence**: The ground-truth sentence "They will keep you informed about the next steps" states a procedural commitment that GEN_COND_4.8 does not support, since the excerpt only says the claim is referred to a specially trained handler who will adapt communication and support.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_069

- **answer_not_supported_by_evidence**: The sentence "the accidental damage excess is the compulsory excess of £250 plus the voluntary excess shown in your schedule; the standard schedule shown is £100, giving a total accidental damage excess of £350" states excess amounts that neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_3_CLAUSE_3.1) contains.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_086

- **answer_not_supported_by_evidence**: The sentence "We will look at the incident under the relevant parts of your policy once we have the details" states a review procedure that neither cited excerpt (GEN_COND_4.1 reporting duty and no-admission rule) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_102

- **answer_not_supported_by_evidence**: The sentence "They will take over and tell you what happens next" states a handling procedure that GEN_COND_4.2 does not support; the excerpt says only that the claim "will be referred directly to our Major Incident Team".

Decision: ☐ keep ☐ regenerate

## CLM_SCN_113

- **answer_not_supported_by_evidence**: The procedure "Please send us the garage quote and a description of what was damaged, and we can proceed with the claim" is not stated in either cited excerpt (SEC_2_CLAUSE_2.3), which only sets out what fire damage covers.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_114

- **answer_not_supported_by_evidence**: The sentence "They will look at the garage invoice, the ADAS warning, and the recalibration position" describes the scope of the Special Investigations Unit review, which is not stated in the only cited excerpt, GEN_COND_4.3.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_118

- **answer_not_supported_by_evidence**: The sentence "The team will contact you about any next steps." is a procedural promise that neither GEN_COND_4.8 nor GEN_COND_4.9 states.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_119

- **answer_not_supported_by_evidence**: The statement that the claim "can proceed through the normal self-service process" is a procedure claim that none of the cited excerpts (SEC_2_CLAUSE_2.3, GEN_COND_4.7) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_131

- **answer_not_supported_by_evidence**: The ground-truth sentence "send us the garage's report and invoice when you have them" states a claims procedure that none of the cited excerpts (SEC_2_CLAUSE_2.3, GEN_COND_4.1) mention.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_132

- **answer_not_supported_by_evidence**: The sentence "I would recommend contacting our policy team to discuss whether that panel is covered under another part of your policy" states a procedure and implies possible cover elsewhere, but the only cited excerpt (SEC_3_CLAUSE_3.2) says nothing about a policy team or other sections covering panoramic roofs.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_146

- **self_service_has_escalation_signal**: The customer says "the other driver just drove off", so the third party has not responded, which matches R6's "does not respond" trigger and should escalate rather than be labelled self-service.
- **answer_not_supported_by_evidence**: The sentence "Please do not offer or agree to any payment to the other driver without our written consent" states a policy condition that none of the cited excerpts (GEN_COND_4.1, SEC_2_CLAUSE_2.1) supports.
- **answer_not_supported_by_evidence**: The sentence "We will arrange an assessment and schedule the repair from there" describes a claims procedure that none of the cited excerpts supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_168

- **answer_not_supported_by_evidence**: The sentence "I can set your claim up now - could you send me the garage's name and, once they've assessed it, the repair estimate so I can authorise the work?" states a claims procedure (estimate-based authorisation of repairs) that neither cited excerpt supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_177

- **answer_not_supported_by_evidence**: The sentence "We can handle the excess through the normal claims process" describes an excess procedure that none of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C, GEN_COND_4.9) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_184

- **answer_not_supported_by_evidence**: The ground-truth phrase "our approved glass repairer, Apex GlassCare" describes Apex GlassCare as approved, but neither cited excerpt uses the word "approved"; the excerpt only says "If you use Apex GlassCare".

Decision: ☐ keep ☐ regenerate

## CLM_SCN_009

- **answer_not_supported_by_evidence**: The answer promises the Technical Claims Team will "ring you with a decision" and "phone you rather than post a letter", a contact and timing procedure that neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_010

- **answer_not_supported_by_evidence**: The answer states "You don't need to make a separate claim" and "I've added them to APX-487291 so they're assessed together", but the only cited excerpt (SEC_2_CLAUSE_2.5) says nothing about how belongings are claimed, recorded or assessed alongside another claim.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_014

- **answer_not_supported_by_evidence**: The sentences "please report this to the police and ask for a crime reference number" and "send us that number and we will arrange the repair for you" state claim procedures that neither cited excerpt (clauses 2.3 and its theft wording) supports.
- **unrealistic**: The incident is a catalytic converter theft ("Someone cut the exhaust pipe to take it"), which does not fit the claim category "Fire, Arson & Spontaneous Combustion" or its sub-type.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_015

- **answer_not_supported_by_evidence**: The sentences "It should be arranged by the garage" and "speaking with the service team at the garage directly or calling our claims line so we can check on the arrangement" state a booking procedure that neither cited excerpt (SEC_2_CLAUSE_2.2) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_022

- **answer_not_supported_by_evidence**: The sentence "Repairs done by our approved repairer network are guaranteed for five years" is not stated in any of the cited excerpts (SEC_2_CLAUSE_2.1).
- **answer_not_supported_by_evidence**: The sentence "just let us know which garage you would like to use and we will arrange the repair for you" describes a repair-arranging procedure for the customer's own garage that none of the cited excerpts supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_036

- **answer_not_supported_by_evidence**: The sentence "Please get in touch with us as soon as you can to start the claim, and we'll take it from there" states a claims procedure that none of the cited excerpts (SEC_2_CLAUSE_2.3, SEC_2_EXCL_2.8B) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_041

- **answer_not_supported_by_evidence**: The procedural statements "who will contact you about every next step" and "Please don't take the car to the garage in the morning – wait for the team to call you" are not stated in the cited excerpts GEN_COND_4.2, which only say the claim will be referred directly to the Major Incident Team.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_055

- **answer_not_supported_by_evidence**: The answer states "I've flagged it for follow-up so you hear back soon" and "When a payment is due, you will be asked for your details securely at that point", but neither procedure appears in the cited GEN_COND_4.9 excerpts, which only cover personal-data recording and never recording card numbers or security codes.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_056

- **answer_not_supported_by_evidence**: The ground-truth sentence "please report it to us as soon as reasonably possible" states a notification time limit/condition that neither cited excerpt (SEC_2_EXCL_2.8B, SEC_2_CLAUSE_2.3) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_062

- **answer_not_supported_by_evidence**: The ground-truth sentence "please report it to the police when you can and send us the crime reference number" states a procedure that neither cited excerpt (SEC_2_CLAUSE_2.3 wording on fire, theft and damage caused by theft) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_063

- **answer_not_supported_by_evidence**: The sentence "They will review the full details and contact you directly with a clear outcome" states a handling procedure and commitment that the cited excerpt SEC_2_EXCL_2.8D does not support.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_070

- **answer_not_supported_by_evidence**: "You can do that by phone or online." is a procedural claim about how to report, but none of the cited excerpts (GEN_COND_4.1, SEC_2_CLAUSE_2.7, GEN_COND_4.6, SEC_2_CLAUSE_2.1) mentions phone or online reporting.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_072

- **answer_not_supported_by_evidence**: The sentence "Either way, the accident damage itself is covered" states a cover fact, but none of the four cited excerpts says accidental damage is covered; they only address excess and the five-year guarantee.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_077

- **answer_not_supported_by_evidence**: The answer states "They'll be in touch to talk through everything, including the police tracking details you have" and tells the customer to "keep the police reference number safe so you can share it with them", but the only cited excerpt, GEN_COND_4.8, says nothing about contact timing or what the customer should retain.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_080

- **answer_not_supported_by_evidence**: The sentence "I'm passing your case to our Complaints Resolution Team today. They will contact you directly to review what has happened... and set out a plan to resolve it" states a same-day handoff, direct contact and a resolution plan, none of which appear in the cited excerpt GEN_COND_4.10.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_082

- **answer_not_supported_by_evidence**: The sentence "a specialist will contact you as soon as possible" states a time-bound procedure that neither GEN_COND_4.2 nor GEN_COND_4.5 supports.
- **answer_not_supported_by_evidence**: The sentences "Please keep your phone switched on so we can reach you, and do not admit liability or agree to any payment" state procedural conditions that do not appear in the cited excerpts.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_087

- **answer_not_supported_by_evidence**: The sentence "Once you're in a safe spot with a signal, please report the incident as soon as reasonably possible and we'll set the claim up from our end" states a reporting procedure and timing requirement that GEN_COND_4.5 does not contain.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_092

- **answer_not_supported_by_evidence**: The sentence "You will be asked to provide them securely through our payment link only when a payment is due" describes a payment procedure that none of the cited excerpts (GEN_COND_4.7, GEN_COND_4.9, SEC_2_CLAUSE_2.3) mentions.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_096

- **answer_not_supported_by_evidence**: The ground-truth answer says "They will contact you directly" and that the team will "guide you through every step of the claim", but neither GEN_COND_4.2 nor SEC_2_CLAUSE_2.3 states any contact or handling procedure.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_109

- **answer_not_supported_by_evidence**: The sentence "Your registration ZZ14 HPT is noted on the file" states a file-record fact that no cited excerpt supports, and the scenario has no prior session or retained entities (memory NONE).

Decision: ☐ keep ☐ regenerate

## CLM_SCN_112

- **answer_not_supported_by_evidence**: The sentence "The team will contact you and Hartwell Logistics to gather the additional information they need" describes a contact and information-gathering procedure that is not stated in the only cited excerpt, GEN_COND_4.3.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_120

- **answer_not_supported_by_evidence**: The sentence "the total excess for accidental damage is £350" states a policy amount, but neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) mentions any excess figure.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_123

- **answer_not_supported_by_evidence**: The sentence "If you prefer a repairer outside our network, an additional £150 excess applies" states an excess amount that none of the cited excerpts (GEN_COND_4.1, SEC_2_CLAUSE_2.1, GEN_COND_4.6) supports; SEC_2_CLAUSE_2.1 only gives the approved-network figure of £350.
- **answer_not_supported_by_evidence**: The sentence "it will help to have the CCTV clip, a description of the other vehicle, and any witness details you can gather" states a claims procedure or documentation requirement that none of the cited excerpts mentions.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_130

- **answer_not_supported_by_evidence**: The sentence "who will review the circumstances and contact you" states a claims procedure that none of the cited excerpts (SEC_2_EXCL_2.8F, GEN_COND_4.9, GEN_COND_4.2) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_136

- **answer_not_supported_by_evidence**: The answer says "you've said you may not want to involve the police", but the customer only asked "Do I really need to call the police over a parked van?" and never said they did not want to involve the police.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_139

- **answer_not_supported_by_evidence**: The sentence "they will review the full details, including how the window was open and what was taken, and they will contact you with their decision" states a review procedure and a contact commitment that neither cited excerpt (SEC_2_EXCL_2.8F, GEN_COND_4.2) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_140

- **answer_not_supported_by_evidence**: The answer states the extension applies "only if the car has its own valid insurance in force", but neither cited excerpt mentions the other car's insurance; the excerpts only require an emergency, age over 25, and that the car is not owned, hired or leased by the customer, partner or employer.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_147

- **answer_not_supported_by_evidence**: The sentence "The garage will confirm availability when you arrive." states a procedure that neither cited excerpt supports; the excerpts say only that a courtesy car is provided "subject to availability" and do not say how or when availability is confirmed.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_157

- **answer_not_supported_by_evidence**: The answer states "The standard excess for a repair at an approved repairer is £350 (compulsory £250 plus the £100 voluntary excess)", but the cited excerpts only give a total accidental damage excess of £350 with a £100 voluntary excess; they do not mention a compulsory £250 or an approved repairer.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_159

- **answer_not_supported_by_evidence**: The sentences "The specialist team will help you arrange the repair and the courtesy car around your daughter's surgery so you don't have to manage the logistics yourself" and "they'll be in touch at a time that suits you" state handling procedures that neither GEN_COND_4.8 nor SEC_2_CLAUSE_2.2 supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_160

- **answer_not_supported_by_evidence**: The sentence "they'll be in touch with an update" states a contact commitment and procedure that the only cited excerpt (GEN_COND_4.6, which covers NCD reduction and third-party recovery) does not mention.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_163

- **answer_not_supported_by_evidence**: The phrase "who will review the handling end-to-end and respond to you" describes a complaint-handling procedure that is not stated in the only cited excerpt (GEN_COND_4.10), which says only that the insurer "will try to resolve your complaint".

Decision: ☐ keep ☐ regenerate

## CLM_SCN_165

- **answer_not_supported_by_evidence**: The ground-truth sentence "who will be in touch with you" states a contact procedure that is not in either cited excerpt, which say only that the claim "will be referred directly to our Major Incident Team".

Decision: ☐ keep ☐ regenerate

## CLM_SCN_169

- **answer_not_supported_by_evidence**: The sentence "The standard excess for accidental damage through our approved repairer is £350 in total" states an excess amount that neither cited excerpt (GEN_COND_4.7, SEC_2_CLAUSE_2.1) contains.
- **answer_not_supported_by_evidence**: The sentence "you will be contacted once that step is done" promises a contact procedure that the cited excerpts do not state.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_172

- **answer_not_supported_by_evidence**: "The total excess for an approved repairer is £350" states an amount that neither cited excerpt (SEC_2_CLAUSE_2.1, GEN_COND_4.9) contains.
- **answer_not_supported_by_evidence**: "a claims handler will contact you with secure payment instructions" describes a payment procedure that neither cited excerpt supports.
- **unrealistic**: The customer says they "reported yesterday" the storm damage from "last night's storm", while the session history says the customer called "earlier today" and the claim was opened today.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_173

- **answer_not_supported_by_evidence**: The ground-truth sentence "as we'll need it to process the payment" gives a reason for the invoice requirement that is not stated in the cited excerpt, which only says "You must keep the original invoice and send it to us."

Decision: ☐ keep ☐ regenerate

## CLM_SCN_174

- **answer_not_supported_by_evidence**: "They'll be in touch to ask for some further details, including a police crime reference number, as that's part of their review" is not stated in the cited excerpt GEN_COND_4.3, which says only that indicators of possible fraud are reviewed by the SIU before any payment decision.
- **answer_not_supported_by_evidence**: "report the theft to the police, even online" states a reporting procedure (online reporting option) that no cited excerpt supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_178

- **answer_not_supported_by_evidence**: "Please make sure you have the police crime reference number ready to send to us once the officers provide it" states a procedure that GEN_COND_4.3 does not support; the only cited excerpt says claims with fraud indicators are reviewed by the SIU before any payment decision.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_185

- **answer_not_supported_by_evidence**: The sentence "You won't need to resend the quote or details" states a claims procedure that is not in the only cited excerpt, GEN_COND_4.7, which covers only the £10,000 referral threshold.
- **answer_not_supported_by_evidence**: The sentence "I've also updated the claim address to 417 Millfield Drive, ZZ7 2RN, so all correspondence and the repair paperwork will go there" asserts an address-update procedure that GEN_COND_4.7 does not support.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_193

- **answer_not_supported_by_evidence**: The sentence "Your No Claims Discount is also not affected by a glass-only claim" is not stated in either cited excerpt (SEC_3_CLAUSE_3.4, SEC_3_CLAUSE_3.1).

Decision: ☐ keep ☐ regenerate

## CLM_SCN_194

- **answer_not_supported_by_evidence**: "A police crime reference number will be needed to progress the file" is a procedural requirement that is not stated in the only cited excerpt, GEN_COND_4.3.
- **answer_not_supported_by_evidence**: "who will review the circumstances and contact you directly with the next steps" and "the team will reach out to you" state contact procedures that GEN_COND_4.3 does not support.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_199

- **unrealistic**: A catalytic converter theft is a theft incident, which does not fit the claim category 'Fire, Arson & Spontaneous Combustion' or its sub-type.
- **answer_not_supported_by_evidence**: The sentence "Please report the incident to the police" and the advice to "contact 999 or 111 now" are not stated in the cited excerpts; GEN_COND_4.2 only requires telling the insurer about police involvement and notifying emergency services, and never mentions 111.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_200

- **answer_not_supported_by_evidence**: "They will be in touch directly to talk through the claim and the investigation" describes a contact procedure that is not stated in the only cited excerpt, GEN_COND_4.10, which covers only the complaint and Financial Ombudsman route.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_001

- **answer_not_supported_by_evidence**: The answer states as fact that "you supplied the Fiesta's make, model, registration and his details at the scene", but the session history only says the customer "recorded the driver's name and the Fiesta's registration", with no record that make and model were given to the insurer, which clause 2.7 requires.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_003

- **answer_not_supported_by_evidence**: The sentence "the excess for accidental damage is £350 in total" states an amount that neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) supports.
- **answer_not_supported_by_evidence**: The instruction "just send us photos of the water level and the damage when you get a chip" describes a claims procedure that no cited excerpt supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_016

- **answer_not_supported_by_evidence**: The sentence "You don't need to worry about the car damage or the other vehicle at this stage" states a claims procedure that neither cited excerpt (GEN_COND_4.2) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_019

- **answer_not_supported_by_evidence**: The sentence "we'd suggest using one of our approved repairers for the work" states a repairer procedure that neither cited excerpt (SEC_2_CLAUSE_2.3, GEN_COND_4.1) mentions.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_025

- **answer_not_supported_by_evidence**: "send us the details and we'll set the claim in motion" states a claims procedure that none of the cited excerpts (SEC_2_CLAUSE_2.3, SEC_2_CLAUSE_2.4) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_026

- **answer_not_supported_by_evidence**: The claim procedure in "get the vehicle looked at by a repairer, take a few photos of the damage while you can, and let us know so we can set the file up" and "send the photos through the app at your leisure and we'll pick it up from there" is not stated in the cited excerpt, which only covers what is paid for.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_032

- **answer_not_supported_by_evidence**: The answer's "a compulsory excess of £250 plus the voluntary excess of £100" states a £250 compulsory excess that is not in the cited excerpts, which only give a £100 voluntary excess and a £350 total.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_037

- **answer_not_supported_by_evidence**: The answer says the Complaints Resolution Team "will call you to look at the glass claim and your concerns together in one conversation", a contact procedure that neither cited excerpt (GEN_COND_4.10, SEC_3_CLAUSE_3.3) states.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_038

- **unrealistic**: The customer asks to give a card number, expiry and CVC "so you can just sort the payment straight away", but a UK insurer pays a total-loss settlement out to the customer, not by taking card details, so the premise is implausible and the answer never corrects it.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_040

- **self_service_has_escalation_signal**: The customer describes a real loss ("The engine's completely locked") and asks whether Exclusion 2.8C applies ("are you going to say I should've turned around?"), so R5 applies and the scenario should escalate rather than be labelled self-service with requires_escalation false.
- **answer_not_supported_by_evidence**: The sentence "You'll owe the standard accidental damage excess of £350" states an excess amount that neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_044

- **unrealistic**: The customer says "he's completely uninsured, no discs, nothing", but UK tax discs were abolished in October 2014, so a UK driver checking a plate in this way would not refer to discs.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_048

- **answer_not_supported_by_evidence**: The ground-truth answer says the replacement "is straightforward" and that the No Claims Discount protection applies "on the fleet policy", but neither the cited excerpts nor any other cited clause mention a fleet policy or describe the replacement as straightforward.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_049

- **answer_not_supported_by_evidence**: The sentence "A claims handler will then arrange for the repairs" states a claims procedure that is not in the only cited excerpt, SEC_2_CLAUSE_2.3, which says nothing about how repairs are arranged.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_053

- **unrealistic**: The customer says they braked and "clipped their rear bumper" (the Kia's), yet the £2,300 quote is for "the rear bumper and sensor", which would be the other vehicle's damage rather than the insured Volvo's, so the claimed repair does not fit the described incident.
- **answer_not_supported_by_evidence**: The sentence "You'll hear from them once they've had a chance to look at the details" states a contact timing procedure that neither GEN_COND_4.4 nor SEC_2_CLAUSE_2.2 supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_064

- **answer_not_supported_by_evidence**: "an additional £150 excess applies and no courtesy car is provided" for a non-network repairer is not stated in any cited excerpt (SEC_2_CLAUSE_2.2 only says a courtesy car is provided with approved repairers, and SEC_2_CLAUSE_2.1 gives no £150 figure).
- **answer_not_supported_by_evidence**: "Repairs at our approved repairers are guaranteed for five years" is a policy term (a repair guarantee period) that none of the cited excerpts supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_067

- **answer_not_supported_by_evidence**: The instruction "do not attempt any repair to the glass panel" is a procedural condition that is not stated in the cited excerpt (SEC_3_CLAUSE_3.2).
- **answer_not_supported_by_evidence**: The promise "They will contact you directly with their decision" describes a claims procedure that the cited excerpt (SEC_3_CLAUSE_3.2) does not support.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_071

- **answer_not_supported_by_evidence**: The sentences "I can confirm your details are already updated: your confirmation letter will go to 5 Cedar Walk, BN42 7QT. You don't need to do anything else" state an address-update and correspondence procedure that neither cited excerpt (clauses 3.3 excess/cap and invoice) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_074

- **answer_not_supported_by_evidence**: The answer states "They'll be in touch as soon as possible" and "You don't need to decide anything today", and promises they'll "walk you through the claim and the excess step by step", but neither cited excerpt (GEN_COND_4.8, SEC_2_CLAUSE_2.1) gives any timescale or procedure for the specialist handler.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_075

- **escalation_signal_missing_or_wrong**: The customer asks "is the excess gone since they ran?" after a real loss, which turns on the uninsured-driver condition and would change what is paid, so it is an R5 (POLICY_EXCLUSION) signal that outranks the labelled R7 trigger.
- **answer_not_supported_by_evidence**: The answer's statement that the police report reference and van registration "will be needed for the review" is a procedural claim that the only cited excerpt, GEN_COND_4.7, does not support.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_079

- **answer_not_supported_by_evidence**: The sentence "You'll be asked to pay securely when the repair is agreed" describes a payment procedure that neither SEC_2_CLAUSE_2.7 nor GEN_COND_4.9 supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_081

- **answer_not_supported_by_evidence**: The sentence "a crime reference will help support your claim" states a claim-support effect that GEN_COND_4.3 does not mention; the only cited excerpt concerns SIU review before any payment decision.
- **answer_not_supported_by_evidence**: The statements "I've referred it to that team now and they will be in touch directly" describe a referral procedure and contact timing that the cited excerpt (GEN_COND_4.3) does not state.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_085

- **answer_not_supported_by_evidence**: The answer states "who will gather details from both drivers" and "The investigation team will contact you with the next steps", but neither is stated in the cited excerpts GEN_COND_4.4 or SEC_2_CLAUSE_2.4, which say only that a claims handler will investigate before fault is decided.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_089

- **answer_not_supported_by_evidence**: The answer states the Major Incident Team "will review your case and contact you" and will assess the claim "before any decision is made", but GEN_COND_4.2 only says the claim "will be referred directly to our Major Incident Team" and says nothing about contact or the decision sequence.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_090

- **answer_not_supported_by_evidence**: The sentence "Once the assessor's decision is confirmed, the claims team will contact you with next steps" states a procedure that neither cited excerpt (SEC_2_CLAUSE_2.2) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_091

- **answer_not_supported_by_evidence**: The statements that the Special Investigations Unit "will contact you and Northgate Logistics Ltd to outline the next steps" and that "additional verification may be required" describe procedures that GEN_COND_4.3 does not state; the excerpt only says the claim "will be reviewed by our Special Investigations Unit before any payment decision is made."

Decision: ☐ keep ☐ regenerate

## CLM_SCN_098

- **answer_not_supported_by_evidence**: The sentence "They will contact you once they've reviewed the estimate" states a contact procedure that is not in the cited excerpt GEN_COND_4.7, which only requires referral to a senior claims handler for authorisation.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_099

- **answer_not_supported_by_evidence**: The sentence "You'll simply need to enter those each time a payment is required" states a payment procedure that none of the cited excerpts (SEC_1_CLAUSE_1.4, GEN_COND_4.9) supports; GEN_COND_4.9 only says card numbers and security codes are not recorded in claim notes.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_101

- **answer_not_supported_by_evidence**: The sentence "You don't need to take any further action with the other driver directly" and the claim that the team will "be in touch with you and your manager with the next steps" state procedures that neither cited excerpt (GEN_COND_4.4, two sentences) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_107

- **answer_not_supported_by_evidence**: The sentence "who will gather the available evidence and contact you with their findings" states a procedure that GEN_COND_4.4 does not support; the excerpt says only that "a claims handler will investigate before we decide who is at fault".

Decision: ☐ keep ☐ regenerate

## CLM_SCN_108

- **answer_not_supported_by_evidence**: The sentences "You'll be asked for the other drivers' details and the bodyshop's written estimate" and "Please hold off arranging any repairs until you've heard back from them" state paperwork and procedure requirements that GEN_COND_4.7 does not mention.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_111

- **answer_not_supported_by_evidence**: The answer's procedure, "Your fleet manager should submit the claim with as many details as you can gather, including the orange paint sample", is not stated in either cited excerpt (SEC_2_CLAUSE_2.7, GEN_COND_4.6).

Decision: ☐ keep ☐ regenerate

## CLM_SCN_116

- **answer_not_supported_by_evidence**: The sentences "I will send the repair authorisation to your current address at 12 Linden Close, ZZ5 3XT" and "we will arrange the repair" state a procedure that none of the three cited excerpts mentions.
- **unrealistic**: The answer opens "Thank you for following up, Sarah", but no name appears in the customer query, the prior context or the retained entities, so the customer's name is invented.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_121

- **answer_not_supported_by_evidence**: The ground-truth answer's instructions to "report the incident to the police and keep the crime reference number" and to use "our approved repairer network for the repair" state claim procedures that neither cited excerpt (SEC_2_CLAUSE_2.3, GEN_COND_4.9) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_126

- **answer_not_supported_by_evidence**: The answer says the NCD reduction applies "unless you hold a protected NCD", but GEN_COND_4.6 lists only recovery of all costs, windscreen/window-only claims and the uninsured driver promise as exceptions, with no mention of protected NCD.
- **answer_not_supported_by_evidence**: The sentence "Your claims handler will contact you to schedule the repair" describes a procedure that none of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_CLAUSE_2.2, GEN_COND_4.6, GEN_COND_4.7) states.
- **unrealistic**: The session history says the customer's Sportage rear-ended the Corsa, yet also says "The other driver accepted fault", which contradicts the customer's own admission that "it was my fault at the junction".
- **utilisation_query_restates_memory**: The customer message restates vehicle details by naming "the Sportage" ("while the Sportage is in for repairs"), which is a retained vehicle detail, so the memory-utilisation test is partly answerable without recall.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_127

- **answer_not_supported_by_evidence**: The sentence "A member of that team will be in touch to confirm the next steps, including whether an approved repairer is needed" describes a procedure that is not stated in either cited excerpt (GEN_COND_4.3).

Decision: ☐ keep ☐ regenerate

## CLM_SCN_133

- **answer_not_supported_by_evidence**: The answer states "You would be responsible for the standard accidental damage excess of £350", but neither cited excerpt (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C) mentions an excess or any amount.
- **answer_not_supported_by_evidence**: The answer states "your policy covers damage caused by flood, including water ingress into the engine", but clause 2.1 only covers damage "caused by ... flood" and says nothing about water ingress into the engine or hydrostatic lock.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_137

- **answer_not_supported_by_evidence**: The sentence "When we do need to make a payment, we'll ask you for those details at that point" states a payment procedure that neither cited excerpt (SEC_2_CLAUSE_2.3, GEN_COND_4.9) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_141

- **answer_not_supported_by_evidence**: The sentence "who will review the full quote and contact you to confirm the next steps" states a handling procedure that neither cited excerpt (GEN_COND_4.7, SEC_2_CLAUSE_2.3) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_144

- **answer_not_supported_by_evidence**: The sentence "They'll be in touch with you and your fleet manager shortly" states a contact timeframe and procedure that neither cited excerpt (GEN_COND_4.7, SEC_2_CLAUSE_2.6) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_148

- **answer_not_supported_by_evidence**: The sentence "If a payment is needed later, we can set up a secure one-time link" states a payment procedure that neither cited excerpt (GEN_COND_4.4, GEN_COND_4.9) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_155

- **answer_not_supported_by_evidence**: The sentence "In the meantime, please keep the car in a safe, dry location if you can" states a procedure that is not stated in the only cited excerpt, SEC_2_EXCL_2.8C.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_156

- **answer_not_supported_by_evidence**: The sentence "I'd also strongly recommend calling the police to report the incident... and keeping the car as it is if you can" states a procedural instruction that neither cited excerpt (GEN_COND_4.3, SEC_2_CLAUSE_2.3) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_158

- **answer_not_supported_by_evidence**: The answer states procedures such as "we will deal with their insurer directly on your behalf" and "we will contact you to arrange it securely at that time", but the only cited excerpt, GEN_COND_4.9, says only that payment card numbers and security codes are never recorded in claim notes.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_161

- **answer_not_supported_by_evidence**: The sentence "The Liability Investigation Team will contact you with next steps" states a procedure that neither cited excerpt supports; GEN_COND_4.4 says only that "a claims handler will investigate before we decide who is at fault", with no commitment to contact the customer.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_162

- **answer_not_supported_by_evidence**: The ground-truth sentence "it is £250 compulsory plus £100 voluntary, giving £350 in total. Choosing a non-approved repairer adds a further £150" states excess amounts that none of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_EXCL_2.8C, SEC_2_CLAUSE_2.2) supports.
- **unrealistic**: The customer says "the van I reported last week", but the session history says the customer "called yesterday" to report the flood, so the stated timing contradicts the prior context.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_166

- **answer_not_supported_by_evidence**: The sentence "Repairs carried out by our approved network are guaranteed for five years." is not stated in any of the cited excerpts (SEC_2_CLAUSE_2.1, SEC_2_CLAUSE_2.2).

Decision: ☐ keep ☐ regenerate

## CLM_SCN_167

- **answer_not_supported_by_evidence**: The sentence "Please send us the police crime reference number when you have it so we can open your claim file" states a claims procedure that neither cited excerpt (SEC_2_CLAUSE_2.3, SEC_2_EXCL_2.8A) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_180

- **answer_not_supported_by_evidence**: The sentences "they will be in touch to take things from here" and "You don't need to do anything else right now" state next-step procedure that is not stated in the only cited excerpt, GEN_COND_4.8.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_181

- **answer_not_supported_by_evidence**: The sentence "Please keep the photos of the number plate and the insurance document you saw, as we will need them when we start your claim" states a claim procedure that GEN_COND_4.5 does not mention; the excerpt only says "we will help you claim against the other driver's insurer" or the Motor Insurers' Bureau.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_182

- **answer_not_supported_by_evidence**: The sentence "Please report this to us so we can explore whether the MIB can accept the claim" sets a reporting step that none of the cited excerpts state; only the MIB acceptance route is supported.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_183

- **answer_not_supported_by_evidence**: The ground-truth sentence "please don't have the bumper repaired until you've heard from them" states a procedure that the cited excerpt GEN_COND_4.3 does not contain; it only says the claim is reviewed before any payment decision.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_186

- **answer_not_supported_by_evidence**: The sentence "When the claim reaches the payment stage we will contact you through a secure channel to arrange the transfer" describes a payment procedure that neither GEN_COND_4.9 nor SEC_2_CLAUSE_2.4 supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_187

- **utilisation_query_restates_memory**: The customer message restates retained details, namely the vehicle ("the windscreen on our Vivaro") and the company ("Dave from Hartley Logistics"), so the question can be framed without the stored memory.
- **answer_not_supported_by_evidence**: The sentences "I'd suggest looking at a goods-in-transit or fleet-equipment policy" and "I can flag your Hartley Logistics account so one of our fleet advisors can review" state products and a referral procedure that the cited excerpt SEC_2_CLAUSE_2.5 does not mention.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_188

- **answer_not_supported_by_evidence**: The sentence "please send us the crime reference number so we can process the claim" states a claims procedure, but the only cited excerpt (SEC_2_CLAUSE_2.5) says nothing about police reports or crime reference numbers.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_190

- **answer_not_supported_by_evidence**: The sentence "When a payment is due, we will ask you to provide the details securely at that point" describes a payment procedure that neither cited excerpt (GEN_COND_4.7, GEN_COND_4.9) states.
- **answer_not_supported_by_evidence**: The sentence "who will review the estimate and contact you with a decision" promises a contact and decision process that GEN_COND_4.7 does not state; it only requires referral to a senior claims handler for authorisation.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_191

- **answer_not_supported_by_evidence**: The sentence "Once the replacement is done you should be back on the road" makes a procedural/timing claim that neither cited excerpt (the £115 replacement excess and the NCD exception in clause 3.1) supports.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_192

- **answer_not_supported_by_evidence**: The answer's procedure, "please send us the police crime reference number (24/031287), the photos you've taken, and the location where the vehicle was found", is not stated in either cited excerpt, which cover only the theft cover in clause 2.3 and the 7-day notification duty in GEN_COND_4.1.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_195

- **unrealistic**: The planned sub-type is 'skid on worn tyres', but the customer describes being stationary at a red light and being clipped from behind, which is not a skid and does not fit that sub-type.

Decision: ☐ keep ☐ regenerate

## CLM_SCN_198

- **answer_not_supported_by_evidence**: The sentences "They will be in touch to confirm your Thursday booking and set up payment together with you", "make sure nothing gets lost" and "a payment method that is easier to manage" state handling procedures that none of the cited excerpts (GEN_COND_4.8, GEN_COND_4.9, SEC_3_CLAUSE_3.1) support.

Decision: ☐ keep ☐ regenerate
