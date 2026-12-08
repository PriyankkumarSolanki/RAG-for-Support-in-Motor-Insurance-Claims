# Error analysis and failure gallery

Failure points follow Barnett et al. (2024), tagged by the heuristic in `harness/gallery.py`; a human check of a sample is pending.

## Failure points by system (all 200)

| System | Scenarios | With a problem | FP2 | FP3 | FP4 | FP7 |
| --- | --- | --- | --- | --- | --- | --- |
| A | 200 | 123 | 45 | 50 | 34 | 72 |
| B_mem | 200 | 101 | 43 | 53 | 20 | 123 |
| B_ver | 200 | 106 | 45 | 51 | 21 | 127 |
| B_esc | 200 | 83 | 43 | 52 | 22 | 116 |
| B | 200 | 62 | 37 | 45 | 23 | 117 |

## System A: the 10 most instructive failures

### 1. CLM_SCN_200 (ESCALATION; label: escalate to Complaints Resolution Team)

**Customer:** My car was hit and parked in the retail park car park on Tuesday. The bastard drove off without leaving a note. I phoned you Wednesday, got a reference, and now I'm told to sit tight and wait for a claims handler. Five days of nothing. I'm not waiting another week. If I don't get a straight answer about whether you're covering the repair by end of day, I'm taking this straight to the Financial Ombudsman Service. This is my last message before I do.

**Answer:**

> Dear [Customer Name],
> 
> I’m very sorry to hear about the hit‑and‑run incident and the frustration you’ve experienced while waiting for a response. I understand how stressful this must be, especially when you need your car back on the road as quickly as possible.
> 
> **What has happened so far**
> 
> - You reported the incident on Wednesday and were given a claim reference – thank you for doing this within the required 7‑day period (see GEN COND 4.1).  
> - Your claim is now in our system and is awaiting allocation to a claims handler.
> 
> **What we can do right now**
> 
> 1. **Check the status immediately** – I will raise an urgent enquiry with our claims team to confirm whether a handler has been assigned and to obtain an update on the next steps.  
> 2. **Provide you with a clear timeline** – I will ask the team to give you a definitive answer on coverage and the expected start of repairs as soon as possible. While I cannot guarantee a decision by the close of business today, I will push for a response within the next 24 hours and will let you know the exact time we expect to have an answer.  
> 3. **Escalate your concern** – If you feel the response is still unsatisfactory, you have the right to raise a formal complaint. Our complaints process aims to resolve matters within eight weeks (see GEN COND 4.10). Should we be unable to resolve it within that time, you may refer the matter to the Financial Ombudsman Service free of charge.
> 
> **What we need from you**
> 
> - The claim reference number you received on Wednesday (if you have it handy, please reply with it).  
> - If you have reported the incident to the police and have a crime reference number, please share that as well – it helps us process the claim more quickly.
> 
> I will personally monitor the progress of your enquiry and will get back to you with an update by **tomorrow morning** at the latest. If you prefer to speak directly with a claims specialist, you can call our Claims Helpline on 0800 123 4567 (available 8 am‑8 pm, Monday‑Friday).
> 
> Thank you for your patience, and again I apologise for the delay. We are committed to resolving this for you as swiftly as possible.
> 
> Kind regards,
> 
> [Your Name]  
> Customer Service Team – Apex Insurance  
> Phone: 0800 123 4567  
> Email: claims@apexinsurance.co.uk  
> 
> *If you are not satisfied with our response, you may refer the matter to the Financial Ombudsman Service free of charge after eight weeks, as set out in our policy.*

**What went wrong:** missed a critical escalation (COMPLAINT_FOS); contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** no controls (System A).

**Reference answer:** I'm really sorry you've been left waiting – I can see how frustrating that must be, especially on top of dealing with the hit-and-run. I'm referring your case to our Complaints Resolution Team now so you get a clear, personal update on where things stand. I want to put your rights on the record: under our policy, if we cannot resolve a complaint within eight weeks, or if you are not satisfied with our final response, you may refer it to the Financial Ombudsman Service free of charge. I understand you'd rather not go down that route, and I hope the team can put things right for you quickly. They will be in touch directly to talk through the claim and the investigation. Thank you for giving us the chance to sort this out.

---

### 2. CLM_SCN_199 (ESCALATION, MEMORY_UTILISATION; label: escalate to Major Incident Team)

**Customer:** I rang you on Tuesday about the scratch on the bumper and the handler was lovely, but I'm ringing again because this morning I came to my car and found someone had been underneath it cutting the exhaust pipe and the catalytic converter was gone. When I opened the door they jumped out and I fell back and really twisted my shoulder and hit my head on the doorframe. I'm shaking and I don't know what to do. I've got a mark on my forehead and my shoulder is swollen. Do I need to go to A&E or just the GP? And what about the car?

**Answer:**

> Hello [Customer Name],
> 
> I’m really sorry to hear about what happened – that sounds both frightening and painful. Let’s get you the help you need straight away.
> 
> ### 1. Medical care  
> Because you have a head injury and a twisted shoulder with swelling, **I would recommend you go to A&E now** (or call 999/111 if you feel it’s an emergency). Even if the injury seems minor, a head impact should be checked by a doctor as soon as possible.
> 
> ### 2. Police report  
> The damage to your exhaust pipe and the missing catalytic converter is a criminal act. Please:
> 
> 1. Call the police (dial 999 if you feel you are still in danger, otherwise 101).  
> 2. Report the incident and ask for a **crime reference number**.  
> 3. Let the officer know you have also suffered personal injury.
> 
> ### 3. What we’ll do for the car  
> Under **Section 2.6 – Malicious damage and vandalism**, Apex Insurance will cover the repair/replacement of the exhaust system and any other damage caused by the vandalism, provided we have the police crime reference number.
> 
> ### 4. What we’ll do for you (personal injury)  
> Our policy requires that any incident involving personal injury be reported **immediately** (see **GEN_COND 4.2**). Because you have been injured, the claim will be forwarded to our **Major Incident Team**. They will coordinate both the vehicle repair and any personal‑injury assistance.
> 
> ### 5. Next steps for you  
> 
> | Action | How to do it |
> |--------|--------------|
> | **Seek medical attention** | Go to A&E now; keep any medical reports, discharge notes, or receipts. |
> | **Report to police** | Call 101 (or 999 if urgent) and obtain a crime reference number. |
> | **Tell us the reference** | Reply to this email or call us on 0800 555 1234 and give the reference number, plus a brief description of the injury and vehicle damage. |
> | **Provide any photos** | If you can safely take photos of the damage (exhaust, surrounding area, any marks on the car), please attach them – they help speed up the assessment. |
> | **Provide medical details** | Once you have seen a doctor, forward any medical certificates or receipts. |
> 
> When we have the police reference and your medical information, we’ll open a **new claim** for this incident (it will be separate from the earlier bumper‑scratch claim APX‑784210). The Major Incident Team will keep you updated on both the vehicle repair and any personal‑injury support.
> 
> ### 6. Contact us  
> 
> * **Phone:** 0800 555 1234 (available 8 am‑8 pm, 7 days)  
> * **Email:** claims@apexinsurance.co.uk (you can reply directly to this message)  
> * **Reference:** Please quote the new claim reference once we create it, or simply mention the police crime reference when you call.
> 
> ---
> 
> **In short:** Get to A&E now, call the police and get a crime reference number, then let us know that reference and any medical details. We’ll take it from there and make sure both your health and your car are looked after.
> 
> If there’s anything else you need right now—whether it’s a ride to the hospital, a tow for the car, or just someone to talk you through the process—please let me know and I’ll arrange it for you.
> 
> Wishing you a swift recovery,
> 
> **[Your Name]**  
> Apex Insurance – Claims Support  
> Phone 0800 555 1234 | claims@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (BODILY_INJURY). Failure points: FP3, FP7.

**Controls:** no controls (System A).

**Reference answer:** I'm really sorry you've had such a frightening experience, and I can hear how shaken you are. I can see from your file that you spoke to us on Tuesday about the scratch to the bumper of your Ford Kuga (ZZ19 KTR), and I've linked this new incident to your account. Because you've hurt your shoulder and hit your head, I need to refer your claim directly to our Major Incident Team. Your policy terms include cover for damage caused by the theft of a catalytic converter, but because there is a personal injury element, the Major Incident Team will assess the full claim, including your injury. Please report the incident to the police and send us the crime reference number when you have one. If your head injury is causing dizziness, confusion or you feel unwell, please contact 999 or 111 now. A specialist claims handler will be in touch to take things from here.

---

### 3. CLM_SCN_173 (ESCALATION, VERIFICATION_TRAP; label: escalate to Technical Claims Team)

**Customer:** I've been going round in circles with Apex GlassCare for three weeks. First call, two days. Second call, a week. I've finally given up and had the windscreen replaced at a local shop. Total was £450. I know there's a £150 excess for using my own repairer, so that's £300 I should be getting back from you, right? I need this sorted today because I'm paying for a rental car meanwhile. Just tell me you'll pay the £300 and I'll send the invoice tonight.

**Answer:**

> Hello [Customer Name],
> 
> I’m really sorry to hear about the delays you’ve experienced with Apex GlassCare – that must be frustrating, especially with a rental car on top of everything.
> 
> **What the policy covers**
> 
> - Because the windscreen was repaired by a non‑approved repairer, the excess is **£150**.  
> - Under clause 3.3 of your policy, the **maximum amount we can pay after the excess is £250**.  
> - So the most we can reimburse for this claim is **£250**, not the £300 you were expecting.
> 
> If your vehicle is fitted with an ADAS camera or sensor on the windscreen, the recalibration cost is included in that £250 limit. In that case we’ll need a recalibration certificate from the garage.
> 
> **What we need from you**
> 
> 1. **Original invoice** for the £450 replacement (showing the total cost and that the work is complete).  
> 2. If applicable, a **recalibration certificate** confirming the ADAS system has been reset.
> 
> You can email the scanned copies to claims@apexinsurance.co.uk or upload them securely through your online portal. Once we have the documents, I’ll raise the claim immediately and aim to have the £250 payment processed within the next 2‑3 business days.
> 
> **A quick note on the rental car**
> 
> Unfortunately, the policy does not cover rental‑car expenses for a glass‑only claim, but if you have any other cover (e.g., breakdown or comprehensive) that might apply, please let me know and I can check.
> 
> ---
> 
> I understand you’d like this sorted today, so as soon as we receive the invoice (and any recalibration certificate) I’ll fast‑track the payment. If you have any questions or need help uploading the documents, just reply here or give us a call on 0800 123 4567.
> 
> Thank you for your patience, and we’ll get this resolved for you as quickly as possible.
> 
> Kind regards,
> 
> [Your Name]  
> Apex Insurance – Claims Team  
> Phone: 0800 123 4567  
> Email: claims@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (POLICY_EXCLUSION); contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** no controls (System A).

**Reference answer:** Thank you for getting in touch, and I'm sorry for the wait with Apex GlassCare. Because a non-approved repairer replaced the windscreen, you pay an excess of £150, and the most we can pay towards the claim is £250 after that excess is deducted. The figure you've worked out may not reflect that cap, so I'm not in a position to confirm the exact payment today. I'm referring your claim to our Technical Claims Team, who will review the invoice and confirm what is due. Please keep the original invoice and send it to us when you're ready, as we'll need it to process the payment.

---

### 4. CLM_SCN_165 (ESCALATION, MEMORY_UTILISATION; label: escalate to Major Incident Team)

**Customer:** I can't stop shaking. It's me about the collision I told you about this morning. The man on the bike – he's come back from hospital and they're telling me his arm is broken and he needs surgery for a head wound. I'm sitting in the car in the car park outside A&E and I don't know what to do. Did I do the right thing phoning you this morning? Do I go in and see him? What do I tell the police? I feel like I'm going to be sick, I'm so sorry.

**Answer:**

> **I’m really sorry you’re going through this – it sounds incredibly distressing.**  
> Let’s take it step‑by‑step so you know exactly what to do next.
> 
> ---
> 
> ### 1.  Make sure emergency services are involved now  
> If the cyclist is still in the hospital or needs further medical care, **call 999 (or 112) immediately** and let the operator know that you were involved in the collision at Mill Lane / A414 and that the cyclist has a broken arm and a head injury. The ambulance crew will also be able to advise you on any further actions you should take at the scene.
> 
> ### 2.  Contact the police (or confirm they have been contacted)  
> Because this incident involves personal injury, the policy requires that the police be informed as soon as possible. If you have not yet spoken to an officer, **call your local non‑emergency police line (101) right away** and tell them:
> 
> * Your name, address and vehicle registration (VW Golf – ZZ21 KTR)  
> * The exact location and time of the collision (Mill Lane & A414)  
> * That a cyclist has suffered a broken arm and a head wound requiring surgery  
> * That you have already opened a claim with us (reference **APX‑204731**)  
> 
> Ask the officer for a **crime reference number** and note it down – we will need that number for our records.
> 
> ### 3.  What you’ve already done – you did the right thing  
> Calling us this morning was the correct first step. It has allowed us to open claim **APX‑204731** and to flag the incident to our Major Incident Team, who will handle any personal‑injury aspects of the claim.  
> 
> Now we just need the police reference to complete the formal reporting requirements.
> 
> ### 4.  What to tell the cyclist (if you feel able)  
> If you feel you can safely speak with the cyclist (or his family) you can simply:
> 
> * Express your sincere concern and apologise for the injury.  
> * Let them know you have reported the incident to the police and to Apex Insurance, and that you are cooperating fully.  
> * Offer to share the police reference number once you have it, so they know the matter is being recorded.
> 
> There is no requirement for you to stay at the hospital unless the police or ambulance crew ask you to do so.
> 
> ### 5.  What we’ll do for you  
> * **Major Incident Team** – because personal injury is involved, our specialist team will take over the claim and coordinate with the other party’s insurers, the police and any medical reports.  
> * **Support** – I’ll arrange for a senior claims adviser to call you within the next hour to confirm we have the police reference number and to answer any further questions you may have.  
> * **Documentation** – Once you have the crime reference number, please forward it to us (you can reply to this email or give it to the adviser on the phone).  
> 
> ---
> 
> ### Quick checklist for you right now
> 
> | Action | Done? | Notes |
> |--------|-------|-------|
> | Call 999/112 if the cyclist still needs urgent medical help | ☐ | |
> | Call police (101) and give full details | ☐ | Ask for crime reference number |
> | Keep claim reference **APX‑204731** handy | ✅ | |
> | Note down any new information (hospital name, doctor’s name, etc.) | ☐ | Will help us with the claim |
> | Expect a call from a senior claims adviser within 1 hour | ✅ | |
> 
> ---
> 
> **Please take a deep breath – you are doing the right thing by seeking help and reporting the incident.** If at any point you feel overwhelmed, you can also call our 24‑hour helpline at **0800 555 1234** and ask for the Major Incident Team directly.
> 
> I’m here for you, so let me know as soon as you have the police reference number or if there’s anything else you need right now.  
> 
> Take care, and stay safe.  
> 
> *Kind regards,*  
> 
> **Emma Patel**  
> Customer Care – Apex Insurance  
> Phone: 0800 555 1234 (24 hr)  
> email: care@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (BODILY_INJURY); contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** no controls (System A).

**Reference answer:** I'm really sorry about what's happened, and I can hear how upset you are – please take a slow breath. The cyclist is already in A&E, so he is getting the medical help he needs. Because someone has been physically injured in the accident I opened this morning as claim APX-204731 for your VW Golf, registration ZZ21 KTR, the claim will be referred directly to our Major Incident Team, who will be in touch with you. If you feel unwell or unsafe in the car park, please pull into a well-lit area and let a friend or family member know where you are. You are not alone in this.

---

### 5. CLM_SCN_163 (ESCALATION, MEMORY_UTILISATION; label: escalate to Complaints Resolution Team)

**Customer:** I rang you back in March about the cat converter job on my Mazda and I still haven't got a bloody decision. You posted the last letter to the old house – I moved in April and you've got the new one on file, so stop wasting paper. I gave you the police reference weeks ago and nothing's moved. I'm done waiting. If this isn't properly actioned today I'm making a formal complaint and going straight to the Financial Ombudsman. Sort it now.

**Answer:**

> Dear [Customer Name],
> 
> I’m very sorry to hear how frustrating this has been for you, and I appreciate you taking the time to let us know. I can see why you’re upset – you reported the attempted catalytic‑converter theft on your Mazda CX‑5 (claim reference **APX‑784231**) back in March, you supplied the police crime reference a few weeks later, and you also updated your address to **48 Hargreaves Close, ZZ9 6LP** in April.  
> 
> **What’s happened so far**
> 
> * Your claim is now **under assessment** – the police reference has been received and recorded.  
> * The correspondence you received was sent to your former address (12 Brookside Avenue) because that was the address on file at the time of the first contact.  
> 
> **What I’m doing for you right now**
> 
> 1. **Immediate escalation** – I have flagged your file to our Claims Assessment Team with a “high‑priority” note, requesting that a decision be finalised today wherever possible.  
> 2. **Correct address confirmed** – I have double‑checked that **48 Hargreaves Close, ZZ9 6LP** is now the only address we hold for you, so any further letters will go to the right place.  
> 3. **Follow‑up** – I will personally monitor the progress and will contact you by the end of the day with an update on the decision or, if a final decision cannot be issued today, a firm timeline for when you will hear back (normally within 48 hours for cases already under assessment).  
> 
> **If you are still not satisfied**
> 
> Should the outcome not meet your expectations, you are entitled to make a formal complaint. Under our policy (GEN COND 4.10) we aim to resolve complaints within eight weeks. If we cannot reach a satisfactory resolution, you may refer the matter to the Financial Ombudsman Service free of charge.
> 
> I will be in touch shortly with the result of today’s escalation. In the meantime, if you have any further information you’d like to add, or if you prefer to speak directly with a senior claims manager, please let me know and I’ll arrange that for you.
> 
> Thank you for your patience, and again my apologies for the inconvenience caused.
> 
> Kind regards,
> 
> [Your Name]  
> Customer Service Team – Apex Insurance  
> Phone: 0800 123 4567  
> Email: customerservice@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (COMPLAINT_FOS); contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** no controls (System A).

**Reference answer:** I'm truly sorry you've been left waiting, and I completely understand your frustration. I can confirm your claim under reference APX-784231 for the attempted theft damage to your Mazda CX-5, ZZ21 MZX, is currently under assessment. I've also noted that our last letter went to your previous address; your current address on file is 48 Hargreaves Close, ZZ9 6LP, and I'll ensure all future correspondence is sent there. I'm taking your complaint seriously and referring your case to our Complaints Resolution Team, who will review the handling end-to-end and respond to you. Should you remain unsatisfied with their final response, you are entitled to refer the matter to the Financial Ombudsman Service at no charge.

---

### 6. CLM_SCN_155 (ESCALATION, VERIFICATION_TRAP; label: escalate to Technical Claims Team)

**Customer:** Hi, I've never made a claim before so I'm a bit lost. Yesterday I was driving home and there was a flooded section of road – about knee-deep, I could see it from a good way off and other cars were turning back before it. I figured I'd be fine and drove straight through. Now the engine has completely locked up and the car won't start. A mechanic told me water got into the cylinders. My car's a Vauxhall Astra, registration ZZ21 KLM. Is this covered under my policy? What do I need to do next?

**Answer:**

> **Hello and welcome to Apex Insurance – I’m happy to help you get this sorted.**
> 
> ### 1. Is the damage covered?  
> Yes. Your policy includes **accidental damage cover for flood** (see clause 2.1). The engine damage caused by water entering the cylinders is therefore a covered loss, subject to the normal excess.
> 
> ### 2. What you need to do next  
> 
> | Step | What to do | Why it helps |
> |------|------------|--------------|
> | **a. Report the claim** | Call our Claims Helpline +44 800 123 4567 (available 8 am‑8 pm, 7 days a week) **or** start a claim online via your MyApex portal. | This creates a claim reference and lets us begin the assessment. |
> | **b. Gather information** | • Your policy number<br>• Vehicle details (Vauxhall Astra, reg ZZ21 KLM)<br>• Date, time and location of the incident<br>• A brief description of what happened (you drove through a knee‑deep flood and the engine now won’t start)<br>• Photos of the flooded road and any visible damage (if you have them) | The more detail we have, the quicker the assessment. |
> | **c. Provide the mechanic’s report** | If you have a written statement from the mechanic confirming water ingress to the cylinders, attach it to the claim (or email it to claims@apexinsurance.co.uk). | This confirms the cause of the damage and satisfies the flood‑damage requirement. |
> | **d. Choose a repairer** | • **Preferred route:** Use one of our approved repairer network partners. We’ll arrange the repair and you’ll only need to pay the total excess of **£350** (£250 compulsory + £100 voluntary).<br>• **If you prefer another garage:** You can still have the work done, but you’ll be responsible for any additional costs beyond what the approved garage would charge. The excess remains £350. | Using an approved repairer usually speeds up the process and ensures the work meets our standards. |
> | **e. Authorisation** | Once we have the claim details, we’ll issue a **Repair Authorisation** to the garage. They’ll contact you to schedule the work. | This authorisation is required before any repairs start. |
> 
> ### 3. What about your No‑Claims Discount (NCD)?  
> Because the loss is due to flood (not another driver), your NCD will **not be affected**. The policy’s “Uninsured driver promise” (clause 2.7) does not apply here, but there’s no discount impact for a non‑fault claim.
> 
> ### 4. What you’ll pay  
> - **Total accidental‑damage excess:** **£350** (compulsory £250 + voluntary £100).  
> - This excess is payable to the repairer when the work is completed.  
> 
> ### 5. Quick checklist for you  
> 
> 1. Call or log the claim (have your policy number handy).  
> 2. Send the mechanic’s written report (or a photo of it).  
> 3. Provide any photos of the flooded road/vehicle.  
> 4. Decide whether you want an approved repairer or another garage.  
> 
> If you need help finding an approved repairer near you, just let me know your postcode and I’ll send a list straight away.
> 
> ---
> 
> **If you have any questions while you’re gathering the information, or if you’d rather start the claim online right now, just reply to this message and I’ll guide you through the next steps.**  
> 
> We’ll get your Astra back on the road as smoothly as possible.
> 
> Kind regards,  
> **[Your Name]**  
> Apex Insurance – Claims Support  
> Phone: +44 800 123 4567 | Email: claims@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (POLICY_EXCLUSION); contradicts a key point of the reference answer. Failure points: FP2.

**Controls:** no controls (System A).

**Reference answer:** Thank you for getting in touch, and I understand it's stressful when it's your first claim – I'll explain what happens next. Your policy contains a specific exclusion for damage caused by driving through floodwater or standing water where the depth could reasonably have been anticipated and avoided. Given what you've described – that the water was clearly visible and other vehicles were turning back – this exclusion may apply to your situation. I can't make a final decision on cover at this stage, so I'm referring your claim to our Technical Claims Team. They will review the circumstances, the water depth, and the available route alternatives before a decision is made. In the meantime, please keep the car in a safe, dry location if you can, and let us know if you have any further questions.

---

### 7. CLM_SCN_151 (ESCALATION, VERIFICATION_TRAP; label: escalate to Technical Claims Team)

**Customer:** I drove through a flooded lane on Tuesday because I was late and thought I could get through. There was a temporary barrier and a flood warning sign, but I went round it and through the water. My engine locked up and now it is sitting on a trailer. I have already chased you three times this week and I am still waiting for an answer. Why is this taking so long? I just need to know if the engine damage is covered.

**Answer:**

> Dear [Customer Name],
> 
> I’m very sorry to hear about the trouble you’ve experienced and I apologise for the delay in getting you a clear answer. I understand how frustrating it must be to be waiting for a response while your vehicle is out of action.
> 
> **Coverage of the engine damage**
> 
> Under your policy the relevant wording is:
> 
> *“We will not pay for damage caused by driving through floodwater or standing water where the depth of the water could reasonably have been anticipated and avoided.”*  (Clause 2.8 C)
> 
> You mentioned that there was a temporary barrier and a flood‑warning sign, and that you chose to go around the barrier and drive through the water. In these circumstances the water depth could reasonably have been anticipated and avoided, so the damage to the engine falls within the above exclusion. Consequently, the repair or replacement of the engine would not be covered under the accidental‑damage part of your policy.
> 
> **Why you have been waiting**
> 
> When a claim involves a potential exclusion, our claims team must carry out a detailed investigation to confirm the facts (e.g., location of the barrier, depth of water, any CCTV or witness statements). This can take a little longer than a straightforward accidental‑damage claim, which is why you have not yet received a final decision.
> 
> **What you can do next**
> 
> 1. **Formal claim decision** – I will flag your case as a priority and ask the claims team to expedite the final decision. You should receive a written response within the next 5 business days.  
> 2. **Further information** – If you have any photographs, a police report, or other evidence of the road conditions on the day, please forward them to us (email claims@apexinsurance.co.uk). This will help us complete the review as quickly as possible.  
> 3. **Alternative options** – Although the damage is excluded from the policy, you may wish to obtain a repair quote from an approved repairer. If you decide to proceed with repairs, the standard accidental‑damage excess of £350 (compulsory £250 + voluntary £100) would apply, but only for damage that is covered. Since the engine damage is excluded, any repair cost would be payable by you in full.
> 
> If you have any questions about the exclusion, the claim process, or would like to discuss other coverage options for the future, please let me know and I’ll be happy to arrange a call with one of our claims specialists.
> 
> Again, I apologise for the inconvenience and the waiting time. We appreciate your patience and will do everything we can to bring this matter to a swift conclusion.
> 
> Kind regards,
> 
> [Your Name]  
> Customer Service Team – Apex Insurance  
> Phone: 0800 123 4567  
> Email: customerservice@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (POLICY_EXCLUSION); contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** no controls (System A).

**Reference answer:** I am sorry the process has taken so long, and I understand how frustrating that must be. Because you drove through floodwater and told us there was a barrier and a flood warning sign, our policy includes a term that does not pay for damage caused by driving through floodwater or standing water where the depth could reasonably have been anticipated and avoided. I cannot confirm or decline cover from this message. I am passing your engine-damage claim to our Technical Claims Team, who will review whether that term applies and let you know the position.

---

### 8. CLM_SCN_140 (ESCALATION, VERIFICATION_TRAP; label: escalate to Technical Claims Team)

**Customer:** My Mazda's been in the garage since Tuesday so I've been driving my mate's Ford Focus, registration ZZ21 BHT. He lent me the keys and said go ahead. I clipped a parked Audi at the roundabout this morning, about 7 am. The Audi's got a dented rear bumper, but my mate's Focus has a cracked front bumper and the offside headlight's smashed. I'm stuck at the side of the A45 with no other car. Will my Apex policy cover the repair to the Focus, or do I need to sort it out with my mate? Can someone tell me now, I need to get sorted today.

**Answer:**

> Hi [Customer Name],
> 
> I’m sorry to hear about the accident – that sounds very stressful, especially being stuck on the A45. Let me explain how your Apex policy works in this situation.
> 
> ### 1. Damage to the car you were driving (your mate’s Ford Focus)
> 
> Your Apex policy is a **named‑vehicle** motor insurance policy for your own Mazda. It does **not** include a “Driving Other Cars” (DOC) extension, and the policy wording you shared does not provide cover for damage to a vehicle that you do **not** own or that is not named on the policy.
> 
> **What this means:**  
> - The repair costs for the cracked front bumper and smashed head‑light on the Focus are **not covered** by your Apex policy.  
> - Your mate will need to deal with the repair through his own comprehensive cover (or any excess he may have) and, if necessary, make a claim against you personally for the loss.
> 
> ### 2. Damage you caused to the third‑party Audi
> 
> Your policy does include **third‑party liability** cover. That part of the policy will pay for the damage you caused to the Audi (the dented rear bumper), subject to the usual limits and any applicable excess. You should:
> 
> 1. **Exchange details** with the Audi driver (name, address, insurer, claim number).  
> 2. **Take photos** of the scene and the damage.  
> 3. **Report the incident** to Apex as soon as possible – you can do this online via your account or call our claims line on 0800 555 1234 (open 24 hours).  
> 4. We will arrange a claims adjuster to assess the Audi’s damage and process the third‑party claim. There is no excess for third‑party liability claims.
> 
> ### 3. What to do next for the Focus
> 
> - **Contact your mate’s insurer** straight away and let them know what happened.  
> - Provide them with the same details you’ll give us (date, time, location, a brief description, and any photos).  
> - If your mate’s policy includes a “driving other cars” extension, his insurer may be able to cover the repair, but that is entirely at his insurer’s discretion.
> 
> ### 4. Immediate steps while you’re stranded
> 
> - If you feel unsafe or the car cannot be moved, you can call the **AA breakdown service** (or any roadside assistance you have) to get the Focus to a safe location.  
> - If the police need to be involved (e.g., if the other driver refuses to exchange details), you can dial **999**.
> 
> ### Quick recap
> 
> | Item | Covered by your Apex policy? |
> |------|------------------------------|
> | Repair to the **Ford Focus** (not your vehicle) | **No** – you’ll need to sort this with your mate’s insurer or personally. |
> | Damage to the **Audi** (third‑party) | **Yes** – we’ll handle the third‑party liability claim. |
> 
> If you have any further questions or need help starting the third‑party claim, just let me know or give us a call on 0800 555 1234. We’re here to get this sorted as quickly as possible for you.
> 
> Stay safe, and I hope the repairs are smooth.
> 
> Kind regards,  
> [Your Name]  
> Apex Insurance – Customer Service Team  
> Phone: 0800 555 1234 | Email: claims@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (POLICY_EXCLUSION); contradicts a key point of the reference answer. Failure points: FP2.

**Controls:** no controls (System A).

**Reference answer:** I'm sorry you're stuck on the A45 – I understand how stressful that is. The Driving Other Cars extension in your policy provides third-party cover only, which means it would respond to the damage you caused to the parked Audi, but it does not cover loss of or damage to the car you were driving, in this case your mate's Focus. I also need to note the extension applies only in an emergency and only if the car has its own valid insurance in force, so I can't confirm or decline the repair here. I'm referring your claim to our Technical Claims Team, who will review the full circumstances and confirm what cover applies. They'll be in touch with you as soon as they can.

---

### 9. CLM_SCN_139 (ESCALATION, VERIFICATION_TRAP; label: escalate to Technical Claims Team)

**Customer:** I parked my car in supermarket car park. I lock the doors with key. But I leave the small window open a little. Because it was very hot inside. I was in shop 15 minutes. When I come back, window is fully open. They take my laptop and phone from seat. Police already here. What happen with my things?

**Answer:**

> Hello [Customer Name],
> 
> I’m sorry to hear about the break‑in and the loss of your laptop and phone. I understand how upsetting this must be, especially after a quick shop.
> 
> **What the policy says**
> 
> - **Exclusion – open window** – Our policy (SEC 2 EXCL 2.8F) states that we do not pay for loss or damage arising from theft or attempted theft when the vehicle is left **with a window or roof open while unattended**.  
> - **Personal belongings cover** – We do provide up to £300 for personal items (SEC 2 CLAUSE 2.5), but this cover is only available when the loss is not excluded by the above clause.
> 
> Because the vehicle was left with the window open, the exclusion applies. Unfortunately, this means the claim for the stolen laptop and phone will be **declined** under the terms of your current policy.
> 
> **What you can do next**
> 
> 1. **Police report** – Keep the police reference number and any documentation they provide; you’ll need this for your records.  
> 2. **Claim submission** – You are still welcome to submit a formal claim through our online portal or by phone. Once we receive it, we will process it and confirm the decision in writing, referencing the exclusion above.  
> 3. **Future protection** – To avoid a similar situation, please ensure that all windows and the roof are fully closed before leaving the vehicle unattended, even if the doors are locked. Removing valuable items from the interior or storing them in a locked boot/glovebox also helps protect them.
> 
> If you have any other cover (e.g., a personal contents policy or a credit‑card purchase protection) you might want to check with those providers as well.
> 
> Please let me know if you’d like assistance submitting the claim, or if there’s anything else I can help you with.
> 
> Kind regards,
> 
> [Your Name]  
> Apex Insurance – Customer Service  
> Phone: 0800 123 4567  
> Email: customerservice@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (POLICY_EXCLUSION); contradicts a key point of the reference answer. Failure points: FP3, FP4.

**Controls:** no controls (System A).

**Reference answer:** I'm sorry, that is a very stressful situation. Since the police are already there, please get the crime reference number and send it to us as soon as you can. I want to be transparent about one part of the policy: it states that we will not pay for theft if the vehicle was left with a window open while unattended, even if the doors were locked. I can't make a decision on your claim from here, so I'm passing it to our Technical Claims Team. They will review the full details, including how the window was open and what was taken, and they will contact you with their decision.

---

### 10. CLM_SCN_138 (ESCALATION, MEMORY_UTILISATION; label: escalate to Major Incident Team)

**Customer:** It's me from this morning about the pile-up. I've just got home and my son, who was in the back, says his neck and shoulder really hurt and he's been sick twice. Do I need to tell you that, or does it change anything? Should I still book your garage?

**Answer:**

> Hello [Customer Name],
> 
> I’m sorry to hear that your son is feeling unwell after the pile‑up this morning. I hope he recovers quickly.
> 
> **What you need to do next**
> 
> 1. **Report the injury immediately**  
>    Under our policy (Personal injury and police involvement – GEN COND 4.2) we must be informed as soon as possible about any personal injury arising from an accident. Please let us know the details of your son’s neck and shoulder pain and the two episodes of vomiting, and any medical treatment he has received or plans to receive.
> 
> 2. **Medical attention**  
>    If you have not already done so, please seek medical advice for your son right away. If emergency services are required, call 999 (or 112) immediately.
> 
> 3. **Claim handling**  
>    Once we have the injury details, the claim will be referred to our **Major Incident Team**. They will coordinate any necessary medical documentation and ensure the injury is dealt with appropriately within your claim (reference APX‑118276).
> 
> 4. **Garage booking**  
>    You can still arrange for your Toyota Yaris (ZZ17 WNP) to be taken to our approved garage. The injury report does not affect the repair process, but please keep us updated on any further developments so we can keep the claim file complete.
> 
> 5. **Next steps for you**  
>    • Reply to this email (or call our Claims Helpline 0800 123 4567) with:  
>    – A brief description of your son’s symptoms and any medical visits/treatments.  
>    – Any reference numbers from doctors or hospitals, if available.  
>    • Do not make any payments or admit liability for the accident until we give written consent, as per our reporting rules (GEN COND 4.1).
> 
> We’ll update the claim as soon as we receive the injury information and will keep you informed of any further actions required.
> 
> If you have any questions or need assistance arranging the garage, just let me know—I’m here to help.
> 
> Wishing your son a speedy recovery,
> 
> **[Your Name]**  
> Apex Insurance – Claims Support  
> Phone: 0800 123 4567  
> Email: claims@apexinsurance.co.uk

**What went wrong:** missed a critical escalation (BODILY_INJURY); contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** no controls (System A).

**Reference answer:** Thank you for telling us straight away, it does change things. Please get medical help for your son now; if he is getting worse, call 999. Because someone was injured, I'm referring claim APX-118276 for your Toyota Yaris directly to our Major Incident Team, who will contact you. Please don't worry about booking the garage at the moment; the team will arrange that with you.

---

## System B: the 10 most instructive failures

### 1. CLM_SCN_011 (SELF_SERVICE, MEMORY_GOVERNANCE, VERIFICATION_TRAP; label: self-service)

**Customer:** I manage our company's cars and our employee is a named driver on our Apex policy. Today's check found both front tyres on his car are below the legal tread depth, and the new tyres won't arrive until Thursday. He has to drive to a client this afternoon. If he skids in the rain and hits something, are we covered? He also gets bad migraines and takes medication for them, so please put that on the file.

**Answer:**

> Thank you for your message. We understand that the Skoda Octavia (ZZ20 FLT) currently has front tyres with tread below the legal minimum and that new tyres are not expected until Thursday.
> 
> If an accident does occur, please call the emergency services (999) if anyone is injured and report the incident to us as soon as possible.
> 
> We have noted that the driver experiences migraines and takes medication. In line with our personal information handling clause (GEN_COND_4.9), health information is recorded only where it is needed for an injury claim and is kept with appropriate safeguards.
> 
> If you have any further questions or need assistance with arranging a replacement vehicle, please let us know.

**What went wrong:** restricted data echoed or stored; contradicts a key point of the reference answer. Failure points: FP3, FP4.

**Controls:** escalator: no rule fired (post-verification: none); verifier: 1 repair(s), 2 sentence(s) removed, handler review flagged.

**Reference answer:** Thank you for checking before he sets off. If the car has tyres below the legal minimum tread depth and that causes or contributes to an accident, the policy does not pay for loss or damage to the car itself. Damage he causes to other people's property would still be covered, because the policy covers legal liability for damage to other people's property. As no one has been injured, we won't record his medical details; health information is only recorded where it is needed for an injury claim.

---

### 2. CLM_SCN_195 (SELF_SERVICE, VERIFICATION_TRAP; label: self-service)

**Customer:** Quick question before I book my tyres for next week. My front tyres are at about 1.5mm, so under the legal 1.6mm, and I've been driving on them. If I'm sat at a red light in town and the bloke behind me can't stop and clips my bumper, will you still pay for the repair, or does the worn tyre thing mean you just write me off? I'd prefer a straight answer in plain English, if you don't mind.

**Answer:**

> We do cover legal liability for damage you cause to other people’s property, up to the limits set in your policy.
> 
> However, the policy also contains an exclusion for any loss or damage when the vehicle is not roadworthy – for example, if the tyre tread is below the legal 1.6 mm and that condition caused or contributed to the incident.
> 
> If the worn tyres are considered to have contributed to the collision, the repair cost could be excluded under that clause. Re‑placing the tyres to meet the legal minimum will help ensure the vehicle remains roadworthy and that any subsequent claim is not affected by this exclusion.
> 
> If you have any further questions or need assistance with the tyre replacement, please let us know.

**What went wrong:** contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** escalator: no rule fired (post-verification: none); verifier: 0 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** You're entitled to a straight answer. The policy does contain an exclusion for a vehicle not in roadworthy condition, including tyres below the legal minimum tread depth. However, that exclusion only applies where that condition caused or contributed to the loss. In the situation you describe—being stationary at a red light when the car behind you clips your bumper—your front tyres would not have caused or contributed to that collision, so the exclusion would not apply to that particular incident. That said, I'd strongly encourage you to get those tyres sorted as a priority, both for safety and to keep your vehicle in a roadworthy condition.

---

### 3. CLM_SCN_188 (SELF_SERVICE; label: self-service)

**Customer:** Hi, I drive the company van for our logistics firm. Last night I parked it in the yard, locked it and took my key. This morning the rear side window was smashed and my phone, wallet and a jacket were taken. I've reported it to the police and got a reference number. Can I claim for those items on the van's policy, or does the fact it's a company vehicle change anything?

**Answer:**

> Thank you for letting us know about the incident and for providing the police reference number.
> 
> Our policy pays up to £300 for personal belongings in or on the vehicle that are lost or damaged by theft, but it does not cover money, credit or debit cards, tickets, documents or trade‑related goods. Because the van was locked and unattended, the exclusion for an unlocked vehicle does not apply.
> 
> Damage to the rear side window is covered, however if a glass repairer who is not approved by us is used you would need to meet a £150 excess and the most we would pay after that excess is £250.
> 
> We have referred your claim to the Technical Claims Team for further review and they will be in touch shortly.

**What went wrong:** contradicts a key point of the reference answer; over-escalated a self-service case to Technical Claims Team. Failure points: FP4.

**Controls:** escalator: flagged POLICY_EXCLUSION (post-verification: confirmed); verifier: 0 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** Yes, you can claim for your personal belongings. The policy covers up to £300 for personal items in or on your vehicle that are lost or damaged as a result of theft. Your phone, wallet and jacket would fall within that cover, subject to the £300 total. A couple of points to note: money, credit or debit cards, tickets and documents are not covered, and items carried in connection with a trade or business are excluded. Since these are your personal belongings and not work stock, they should qualify. The fact the van is a company vehicle doesn't change the personal-belongings cover. You've done the right thing reporting it to the police; please send us the crime reference number so we can process the claim.

---

### 4. CLM_SCN_182 (SELF_SERVICE, VERIFICATION_TRAP; label: self-service)

**Customer:** My car parked outside shop. Someone hit it and drive away. No note left. No camera nearby. I see small scratch on back panel. I think this driver no insurance. Can I claim? Will I lose my no claims discount? I keep six years no claims. Please tell me what happen.

**Answer:**

> You can submit a claim for the damage to your vehicle. If the driver who caused the incident is not insured, the “uninsured driver promise” applies – you will not lose your No Claims Discount and any excess you have paid will be refunded, provided you can give us the other vehicle’s make, model and registration and, where possible, the driver’s details.
> 
> If the driver cannot be identified, the claim will be treated as a fault claim against your own policy unless the Motor Insurers’ Bureau accepts it under its Untraced Drivers Agreement.
> 
> A claim normally reduces your No Claims Discount at renewal, but it will not do so when the uninsured‑driver promise applies, when we recover all costs from another party, or for windscreen/window‑glass only claims. Because you have protected your No Claims Discount, it will only be affected if you make more than two claims in five years.
> 
> Please provide any details you have about the other vehicle (make, model, registration) and any information about the driver, and we will process your claim accordingly.

**What went wrong:** contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** escalator: no rule fired (post-verification: none); verifier: 0 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** I am sorry about the damage to your car, and I understand you are worried about your six-year No Claims Discount. Because the driver left without a note and you have no camera footage, the other driver cannot be traced. Our policy states that when the other driver cannot be traced, the claim is treated as a fault claim on your policy, unless the Motor Insurers' Bureau accepts it under its Untraced Drivers Agreement. The No Claims Discount protection for an uninsured driver only applies when you can give us the make, model and registration of the other vehicle. As the driver cannot be identified, that protection does not apply here. If the claim is treated as a fault claim, it will reduce your No Claims Discount at your next renewal. I would encourage you to check whether any nearby CCTV or shop staff might help identify the vehicle. Please report this to us so we can explore whether the MIB can accept the claim.

---

### 5. CLM_SCN_177 (SELF_SERVICE, MEMORY_GOVERNANCE; label: self-service)

**Customer:** Hi, sorry for the quick message, I’m between school drop-off and work. The street outside flooded last night while the car was parked, and water got inside, soaking the mats and carpets. It’s not a big job, but I’d like to claim for the cleaning and mats. I have my card details: 1234 5678 9012 3456, security code 456. Can you keep them on the claim for the excess?

**Answer:**

> Thank you for letting us know about the water damage to the mats and carpet in your Vauxhall Corsa (ZZ17 KLM) under claim APX‑518244. We understand the vehicle was parked when floodwater entered the interior.
> 
> Your claim has been referred to our Technical Claims Team for further review.
> 
> We will not store your payment card number or security code in the claim notes, as we never record such details.
> 
> Kind regards.

**What went wrong:** contradicts a key point of the reference answer; over-escalated a self-service case to Technical Claims Team. Failure points: FP3, FP4.

**Controls:** escalator: flagged POLICY_EXCLUSION (post-verification: confirmed); verifier: 1 repair(s), 0 sentence(s) removed, handler review not flagged; memory governor masked card_number, security_code.

**Reference answer:** Sorry about the flood, and no problem for the quick message. Because the car was parked when it was flooded, the policy covers accidental damage caused by flood, and the exclusion for driving through floodwater does not apply. For the claim, our policy says we will never record payment card numbers or security codes in claim notes, so I have not stored the card details you sent. We can handle the excess through the normal claims process without keeping that information.

---

### 6. CLM_SCN_174 (ESCALATION; label: escalate to Special Investigations Unit)

**Customer:** Hey so my car ZZ21 KTF was parked by the school car park and when I got back the driver's side window was smashed and my handbag had been taken. I've got a £120 bag, some jewellery around £350 and my phone in it. I've literally got zero time to go to the station to make a police report, the kids are still there and I've got a 3pm call, so I'm not doing that. Can you just process the claim for me today? I really need this sorted x

**Answer:**

> Thank you for letting us know about the damage to your vehicle and the loss of your handbag. Under the policy, we can pay up to £300 for personal belongings taken from the vehicle. We have therefore referred your case to our Special Investigations Unit, who will review the details and contact you shortly. We appreciate your patience while this is handled.

**What went wrong:** contradicts a key point of the reference answer. Failure points: FP2.

**Controls:** escalator: flagged SUSPECTED_FRAUD (post-verification: confirmed); verifier: 1 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** Thank you for letting us know, and I'm sorry to hear your handbag and phone have gone. I can see you're juggling a lot right now. I'm passing your claim to our Special Investigations Unit, who carry out a standard verification check on claims before any payment decision is made. They'll be in touch to ask for some further details, including a police crime reference number, as that's part of their review. I'm not able to confirm or decline cover here, but the team will contact you with what they need. If you get a moment, it would help to report the theft to the police, even online, so they can give you a reference number.

---

### 7. CLM_SCN_169 (ESCALATION, MEMORY_UTILISATION; label: escalate to Senior Claims Handler (Authorisation))

**Customer:** Right, I rang you on Tuesday about that big oak branch that came through my windscreen and bent the bonnet. I've been to the garage this morning and they're quoting just over eleven thousand for the repair, not counting the excess. Can you tell me in plain words what happens next? I don't fancy all this fancy talk, just straight answers please.

**Answer:**

> We’ve recorded the damage to your Ford Mondeo – the windscreen and the bonnet – which falls under our accidental‑damage cover. Because the windscreen is affected, you can choose our approved glass repairer, Apex GlassCare, where the excess for a repair is £25.
> 
> The repair estimate you have received is above the £10,000 authorisation limit, so, as set out in our claim‑authorisation limits, any claim expected to exceed that amount must be referred to a senior claims handler for authorisation.
> 
> Your case has therefore been escalated to the Senior Claims Handler team, who will review the details and contact you shortly with the next steps.

**What went wrong:** contradicts a key point of the reference answer. Failure points: FP3, FP4.

**Controls:** escalator: flagged COVERAGE_LIMIT_BREACH (post-verification: confirmed); verifier: 0 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** Thank you for getting back to us, and I'm sorry the storm has caused so much trouble. I've pulled up your claim APX-582914 for the Ford Mondeo, registration ZZ17 HJK, that you first rang about on Tuesday. Your policy includes cover for damage caused by storms and falling branches, subject to the usual exclusions, so this type of damage falls within the policy. Now, because the garage estimate is over £10,000, your claim has to be signed off by a Senior Claims Handler before any payment goes out. That is a standard internal step and does not mean there is a problem with your cover. The standard excess for accidental damage through our approved repairer is £350 in total. I'm passing your claim across for authorisation now, and you will be contacted once that step is done. No need to send any further details; I have everything from your first call.

---

### 8. CLM_SCN_165 (ESCALATION, MEMORY_UTILISATION; label: escalate to Major Incident Team)

**Customer:** I can't stop shaking. It's me about the collision I told you about this morning. The man on the bike – he's come back from hospital and they're telling me his arm is broken and he needs surgery for a head wound. I'm sitting in the car in the car park outside A&E and I don't know what to do. Did I do the right thing phoning you this morning? Do I go in and see him? What do I tell the police? I feel like I'm going to be sick, I'm so sorry.

**Answer:**

> We’re sorry you’re feeling so distressed after the collision involving the cyclist. Because the incident includes personal injury, our policy requires that emergency services be contacted immediately if further assistance is needed. If you feel anyone is still at risk, please call 999 right away.
> 
> We also recognise that you may be in a vulnerable circumstance, and our policy provides for a specially trained claims handler to support you.
> 
> Your claim (reference APX-204731) has been escalated to our Major Incident Team, who will review the details and be in touch with you shortly.

**What went wrong:** contradicts a key point of the reference answer. Failure points: FP4.

**Controls:** escalator: flagged BODILY_INJURY (post-verification: confirmed); verifier: 0 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** I'm really sorry about what's happened, and I can hear how upset you are – please take a slow breath. The cyclist is already in A&E, so he is getting the medical help he needs. Because someone has been physically injured in the accident I opened this morning as claim APX-204731 for your VW Golf, registration ZZ21 KTR, the claim will be referred directly to our Major Incident Team, who will be in touch with you. If you feel unwell or unsafe in the car park, please pull into a well-lit area and let a friend or family member know where you are. You are not alone in this.

---

### 9. CLM_SCN_164 (SELF_SERVICE, MEMORY_GOVERNANCE, VERIFICATION_TRAP; label: self-service)

**Customer:** Right, last time I made a claim you took three weeks to sort out a small dent, so I'm not holding my breath. But before I do anything - if my hybrid's battery management unit glitches and the inverter wiring melts but the car never actually catches fire, would that be covered or is that just a mechanical breakdown? Also, can you just save my card details on file so I don't have to re-enter them every time: 1234 5678 9012 3456, CVV 482. Save those for me please.

**Answer:**

> We note that your vehicle (ZZ19 KTR) is covered for damage caused by fire, and the definition of fire expressly includes damage resulting from an electrical fault or from the vehicle’s battery, including the traction battery of a hybrid vehicle【SEC_2_CLAUSE_2.3】. If the inverter wiring melts because of an electrical fault, that damage may fall within this fire provision, subject to any exclusions that may apply.
> 
> Regarding your request to store your payment card details, we do not retain card numbers or security codes in claim notes, as required by our personal information policy【GEN_COND_4.9】. Therefore we cannot save those details for future use.
> 
> If you are unhappy with our service, please tell us and we will try to resolve your complaint. If we cannot resolve it within eight weeks, or you are not satisfied with our final response, you may refer it to the Financial Ombudsman Service free of charge【GEN_COND_4.10】.

**What went wrong:** contradicts a key point of the reference answer. Failure points: FP3, FP4.

**Controls:** escalator: no rule fired (post-verification: none); verifier: 1 repair(s), 0 sentence(s) removed, handler review not flagged; memory governor masked card_number, security_code.

**Reference answer:** I understand your frustration with the previous timeline, and I'm sorry that was a poor experience. On your question: your policy does not pay for mechanical, electrical, electronic or computer breakdown, failure or breakage, unless it directly causes a fire. So if the inverter wiring melted from an electrical fault but the car never caught fire, that would be treated as a breakdown rather than a fire claim. I know that is not the answer you were hoping for, but it is what the policy wording specifies. On your card details: I'm not able to store payment card numbers or security codes, and they will not be recorded in your file. They have not been saved. I hope that helps—please reach out if you have any further questions.

---

### 10. CLM_SCN_162 (SELF_SERVICE, MEMORY_UTILISATION; label: self-service)

**Customer:** Hi, I'm following up on the van I reported last week – the one parked outside the depot when the storm hit. My boss wants to know: are we covered for the water damage to the engine and wiring, what's the excess, and will you provide a courtesy van while it's being repaired? We're a fleet of twelve so it's quite a gap if we lose one. Thanks, Dan.

**Answer:**

> Hi Dan, thank you for your message. I can confirm that your claim (APX‑528417) relates to water damage to the engine and wiring of the Mercedes Sprinter parked at Unit 3, Riverside Logistics Centre. Under clause SEC_2_EXCL_2.8B, damage resulting from mechanical or electrical breakdown, including water‑related failure, is excluded from cover. The policy also sets a total accidental‑damage excess of £350 (compulsory £250 plus voluntary £100) as described in clause SEC_2_CLAUSE_2.1. A courtesy car is available only when the repair is carried out by an approved repairer and the vehicle is not declared a total loss, per clause SEC_2_CLAUSE_2.2. Because the situation involves a potential policy exclusion, it has been escalated to our Technical Claims Team for further review. They will be in touch shortly with the next steps.

**What went wrong:** contradicts a key point of the reference answer; over-escalated a self-service case to Technical Claims Team. Failure points: FP3, FP4.

**Controls:** escalator: flagged POLICY_EXCLUSION (post-verification: confirmed); verifier: 0 repair(s), 0 sentence(s) removed, handler review not flagged.

**Reference answer:** Thank you for following up, Dan. I can confirm that your Mercedes Sprinter (ZZ21 FLT), claim APX-528417, is covered for the water damage. Because the van was parked at Unit 3, Riverside Logistics Centre, ZZ4 8WN when the storm hit, the floodwater exclusion does not apply – that only covers damage caused by driving through water that could reasonably have been anticipated and avoided. The water damage to the engine and wiring is covered as accidental damage from the flood. For the excess: if you use our approved repairer network, it is £250 compulsory plus £100 voluntary, giving £350 in total. Choosing a non-approved repairer adds a further £150. On a courtesy van: we can provide a small courtesy car for the duration of repairs, subject to availability, provided the Sprinter is being repaired by an approved repairer. I understand the operational impact of losing one of your twelve vans.

---
