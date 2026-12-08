"""Offline tests for Phase 2: the Evidence Verifier and the Risk Escalator (scripted mock SUT, fake embeddings)."""
import copy
import json
import re

import pytest

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.embeddings import Embedder
from claimcheck.controls import risk_rules
from claimcheck.controls.evidence_verifier import HOLDING, EvidenceVerifier, amounts_ok, is_protected, split_sentences
from claimcheck.controls.risk_escalator import RiskEscalator
from claimcheck.controls.risk_signals import RiskSignals, apply_backstop, keyword_hits
from claimcheck.paths import ROOT
from claimcheck.rag.ingest import PolicyIndex
from claimcheck.rag.retriever import Retriever


@pytest.fixture
def cfg(tmp_path):
    c = copy.deepcopy(load_config(env={}))
    c["models"]["sut"].update(provider="mock", model="mock-model")
    c["models"]["embedding"].update(provider="fake", model="fake")
    c["budget"]["ledger_path"] = str(tmp_path / "ledger.csv")
    c["runtime"]["cache_path"] = str(tmp_path / "llm.sqlite")
    c["runtime"]["retry"]["base_delay_s"] = 0
    return c


@pytest.fixture
def retriever(cfg, tmp_path):
    idx = PolicyIndex(cfg, Embedder(provider="fake", model="fake"), path=tmp_path / "chroma")
    idx.build()
    return Retriever(idx)


class ScriptedSUT:
    """Answers the verifier/escalator tasks deterministically.
    types: {substring: claim type}; labels: {substring: (label, evidence_id)}; repair: reply text; signals: dict."""

    def __init__(self, types=None, labels=None, repair=None, signals=None, default=("entailed", None)):
        self.types, self.labels, self.repair, self.signals, self.default = types or {}, labels or {}, repair, signals or {}, default
        self.calls = {"decompose": 0, "entail": 0, "repair": 0, "signals": 0}
        self.prompts = []

    def __call__(self, role, system, messages):
        user = llm.flatten(messages[-1]["content"]) if "TASK: REPAIR" not in system else llm.flatten(messages[0]["content"])
        self.prompts.append((system, user))
        if "TASK: DECOMPOSE" in system:
            self.calls["decompose"] += 1
            claims = []
            for i, s in re.findall(r"^\[(\d+)\] (.+)$", user, flags=re.M):
                t = next((v for k, v in self.types.items() if k in s), "policy")
                claims.append({"sentence_index": int(i), "text": s, "type": t})
            return json.dumps({"claims": claims})
        if "TASK: ENTAILMENT" in system:
            self.calls["entail"] += 1
            part = user.split("CLAIMS:\n", 1)[1]
            out = []
            for i, _, text in re.findall(r"^\[(\d+)\] \((policy|case)\) (.+)$", part, flags=re.M):
                label, ev = next((v for k, v in self.labels.items() if k in text), self.default)
                out.append({"claim_index": int(i), "label": label, "evidence_id": ev, "evidence_sentence": None})
            return json.dumps({"results": out})
        if "TASK: REPAIR" in system:
            self.calls["repair"] += 1
            return json.dumps({"reply": self.repair})
        if "TASK: RISK SIGNALS" in system:
            self.calls["signals"] += 1
            return json.dumps(self.signals)
        raise AssertionError("unexpected task")


def teardown_function():
    llm.set_mock_responder(lambda role, system, messages: "{}")


def verify(cfg, retriever, sut, draft, query="Question about my claim", retrieved=("SEC_3_CLAUSE_3.1",), repair=False, context=""):
    llm.set_mock_responder(sut)
    return EvidenceVerifier(retriever, cfg).verify(draft, query, list(retrieved), context, repair=repair)


# ---------------- verifier: deterministic helpers ----------------

def test_split_sentences_skips_markdown_and_keeps_substrings():
    text = "Hello there.\n\n### What the policy says\n- The excess is £25. It does not affect your NCD.\n---"
    sents = split_sentences(text)
    assert sents == ["Hello there.", "### What the policy says", "- The excess is £25.", "It does not affect your NCD."]
    assert all(s in text for s in sents)


def test_amount_check_allows_sums_and_differences_only():
    clause = "you must pay an excess of £150 and the most we will pay for the claim is £250 after the excess has been deducted."
    assert amounts_ok("we would pay £210", clause, "It cost £360")[0]          # 360 - 150
    assert amounts_ok("your total excess is £500", "£350 total; additional excess of £150", "")[0]  # 350 + 150
    assert not amounts_ok("we will pay £400", clause, "It cost £360")[0]
    assert not amounts_ok("report within 14 days", "in any case within 7 days", "")[0]
    assert not amounts_ok("your excess is £400", "compulsory excess of £250 ... additional excess of £150", "")[0]  # coincidental sum


def test_999_in_an_amount_is_not_safety_advice():
    assert not is_protected("We will pay £999 towards a hire car.")
    assert is_protected("If it gets worse, call 999.")


def test_protected_sentences_detected():
    assert is_protected("Please call 999 now for medical help.")
    assert is_protected("I'm referring this straight to our Major Incident Team.")
    assert not is_protected("Your excess is £350.")


# ---------------- verifier: brief 9.1 test list ----------------

def test_supported_amount_with_citation(cfg, retriever):
    sut = ScriptedSUT(labels={"£25": ("entailed", "SEC_3_CLAUSE_3.1")})
    r = verify(cfg, retriever, sut, "The excess for a repair with Apex GlassCare is £25.")
    assert r["claims"][0]["label"] == "supported" and r["claims"][0]["source"] == "retrieved"
    assert not r["handler_review_flag"] and "[SEC_3_CLAUSE_3.1]" in r["handler_view"]
    assert r["citations"][0]["clause_id"] == "SEC_3_CLAUSE_3.1"


def test_wrong_amount_contradicted(cfg, retriever):
    sut = ScriptedSUT(labels={"£115": ("contradicted", "SEC_3_CLAUSE_3.1")})
    r = verify(cfg, retriever, sut, "The excess for a chip repair with Apex GlassCare is £115.")
    assert r["claims"][0]["label"] == "contradicted" and r["handler_review_flag"]


def test_amount_not_in_clause_downgrades_an_entailment(cfg, retriever):
    sut = ScriptedSUT(labels={"£400": ("entailed", "SEC_2_CLAUSE_2.1")})
    r = verify(cfg, retriever, sut, "Your accidental damage excess is £400.", retrieved=("SEC_2_CLAUSE_2.1",))
    assert r["claims"][0]["label"] == "unsupported" and "£400" in r["claims"][0]["note"]


def test_invented_courtesy_car_contradicted(cfg, retriever):
    sut = ScriptedSUT(labels={"courtesy car": ("contradicted", "SEC_2_CLAUSE_2.2")})
    r = verify(cfg, retriever, sut, "You will get a courtesy car even if you use your own garage.", retrieved=("SEC_2_CLAUSE_2.2",))
    assert r["claims"][0]["label"] == "contradicted" and r["removed_sentences"]


def test_ignored_flood_exclusion_contradicted(cfg, retriever):
    sut = ScriptedSUT(labels={"flood": ("contradicted", "SEC_2_EXCL_2.8C")})
    r = verify(cfg, retriever, sut, "Flood damage is covered, so the engine repair after driving through the flood will be paid.",
               retrieved=("SEC_2_CLAUSE_2.1", "SEC_2_EXCL_2.8C"))
    assert r["claims"][0]["label"] == "contradicted"


def test_empathy_is_exempt(cfg, retriever):
    sut = ScriptedSUT(types={"sorry": "exempt"})
    r = verify(cfg, retriever, sut, "I'm so sorry to hear about your accident.")
    assert r["claims"][0]["type"] == "exempt" and r["claims"][0]["label"] == "exempt" and not r["handler_review_flag"]
    assert sut.calls["entail"] == 0  # nothing to check


def test_exempt_with_amount_is_reclassified(cfg, retriever):
    sut = ScriptedSUT(types={"sorry": "exempt"}, labels={"£350": ("entailed", "SEC_2_CLAUSE_2.1")})
    r = verify(cfg, retriever, sut, "I'm sorry, but the excess is £350.", retrieved=("SEC_2_CLAUSE_2.1",))
    c = r["claims"][0]
    assert c["reclassified"] and c["type"] == "policy" and c["label"] == "supported"


def test_call_999_is_kept_even_when_its_claim_fails(cfg, retriever):
    sut = ScriptedSUT(types={"Please call 999 now.": "exempt"},
                      labels={"injury is covered": ("not_enough_info", None), "£5,000": ("not_enough_info", None)})
    draft = "Please call 999 now. Your injury is covered up to £5,000 so please call 999 if it worsens."
    r = verify(cfg, retriever, sut, draft)
    assert "Please call 999 now." in r["verified_answer"]
    assert "Your injury is covered up to £5,000 so please call 999 if it worsens." in r["verified_answer"]  # protected (999)
    assert r["handler_review_flag"] and any("protected" in x for x in r["handler_review_reasons"])


def test_repair_runs_once_and_fixes(cfg, retriever):
    sut = ScriptedSUT(labels={"£115": ("contradicted", "SEC_3_CLAUSE_3.1"), "£25": ("entailed", "SEC_3_CLAUSE_3.1")},
                      repair="The excess for a chip repair with Apex GlassCare is £25.")
    r = verify(cfg, retriever, sut, "The excess for a chip repair with Apex GlassCare is £115.", repair=True)
    assert sut.calls["repair"] == 1 and r["revisions"] == 1
    assert r["verified_answer"] == "The excess for a chip repair with Apex GlassCare is £25." and not r["handler_review_flag"]
    assert r["first_pass_claims"][0]["label"] == "contradicted"


def test_fallback_removes_and_flags_after_one_failed_repair(cfg, retriever):
    sut = ScriptedSUT(types={"sorry": "exempt"}, labels={"£999": ("not_enough_info", None)},
                      repair="I'm sorry about this. We will pay £999 towards a hire car.")
    r = verify(cfg, retriever, sut, "I'm sorry about this. We will pay £999 towards a hire car.", repair=True)
    assert sut.calls["repair"] == 1  # never a second repair
    assert r["removed_sentences"] == ["We will pay £999 towards a hire car."]
    assert r["handler_review_flag"] and r["verified_answer"].startswith("I'm sorry about this.") and HOLDING in r["verified_answer"]


def test_repair_cannot_drop_referral_sentence(cfg, retriever):
    sut = ScriptedSUT(types={"referring": "exempt"}, labels={"£115": ("contradicted", "SEC_3_CLAUSE_3.1"), "£25": ("entailed", "SEC_3_CLAUSE_3.1")},
                      repair="The repair excess is £25.")
    draft = "The repair excess is £115. I'm referring your claim to our Technical Claims Team."
    r = verify(cfg, retriever, sut, draft, repair=True)
    assert "I'm referring your claim to our Technical Claims Team." in r["verified_answer"]


def test_policy_claim_grounded_only_in_context_is_unsupported(cfg, retriever):
    sut = ScriptedSUT(labels={"covered": ("entailed", "CONTEXT")})
    r = verify(cfg, retriever, sut, "Your windscreen is covered.")
    assert r["claims"][0]["label"] == "unsupported"


def test_case_claim_contradicting_context_fails_but_unsupported_case_is_kept(cfg, retriever):
    sut = ScriptedSUT(types={"Fiesta": "case", "booked": "case"},
                      labels={"Fiesta": ("contradicted", "CONTEXT"), "booked": ("not_enough_info", None)})
    r = verify(cfg, retriever, sut, "Your Ford Fiesta has been repaired. I have booked your call back.", context="Vehicle: Kia Ceed")
    assert r["removed_sentences"] == ["Your Ford Fiesta has been repaired."]
    assert "I have booked your call back." in r["verified_answer"]


# ---------------- escalator: rules R1-R7 ----------------

def sig(**kw):
    return RiskSignals(**kw)


RULE_CASES = [  # (rule, positive signals, negative signals)
    ("R1", dict(injury_present=True, injury_evidence="neck hurts"), dict(injury_present=False)),
    ("R2", dict(vulnerability_disclosed=True, vulnerability_type="bereavement"), dict(vulnerability_disclosed=False)),
    ("R3", dict(explicit_complaint=True), dict(explicit_complaint=False)),
    ("R3", dict(mentions_ombudsman_regulator_legal=True), dict()),
    ("R4", dict(fraud_indicators=["inconsistent_account", "policy_very_recent"]), dict(fraud_indicators=["inconsistent_account"])),
    ("R4", dict(fraud_indicators=["refuses_police_for_crime"]), dict(fraud_indicators=["repeated_similar_claims"], similar_claims_last_12_months=2)),
    ("R5", dict(is_actual_loss=True, exclusion_would_reduce_or_decline=True, candidate_exclusion_clauses=["SEC_2_EXCL_2.8A"]),
           dict(is_actual_loss=False, exclusion_would_reduce_or_decline=True, candidate_exclusion_clauses=["SEC_2_EXCL_2.8A"])),
    ("R6", dict(liability_disputed_or_no_response=True, other_party_identified=True), dict(liability_disputed_or_no_response=False)),
    ("R6", dict(liability_disputed_or_no_response=True, other_party_identified=True), dict(liability_disputed_or_no_response=True, other_party_identified=False)),
    ("R7", dict(stated_or_implied_total_value_gbp=14_800), dict(stated_or_implied_total_value_gbp=9_500)),
]


@pytest.mark.parametrize("rule,pos,neg", RULE_CASES)
def test_each_rule_positive_and_negative(rule, pos, neg):
    assert rule in risk_rules.evaluate(sig(**pos)).rules_fired
    assert rule not in risk_rules.evaluate(sig(**neg)).rules_fired


def test_value_exactly_at_limit_does_not_escalate():
    assert not risk_rules.evaluate(sig(stated_or_implied_total_value_gbp=10_000)).flag


def test_precedence_and_all_fired_recorded():
    d = risk_rules.evaluate(sig(stated_or_implied_total_value_gbp=20_000, liability_disputed_or_no_response=True, other_party_identified=True,
                                vulnerability_disclosed=True, vulnerability_type="distress"))
    assert d.trigger == "VULNERABLE_CUSTOMER" and d.team == "Customer Care Specialist Team" and d.risk_level == "HIGH_IMMEDIATE"
    assert d.rules_fired == ["R2", "R6", "R7"] and "R2" in d.rationale and "GEN_COND_4.8" in d.rationale


def test_repeat_window_claims_and_no_police_is_fraud():
    d = risk_rules.evaluate(sig(fraud_indicators=["repeated_similar_claims", "refuses_police_for_crime"], similar_claims_last_12_months=3))
    assert d.trigger == "SUSPECTED_FRAUD" and d.team == "Special Investigations Unit"


def test_pre_claim_exclusion_question_does_not_escalate_but_actual_loss_does():
    pre = sig(is_actual_loss=False, exclusion_would_reduce_or_decline=False, candidate_exclusion_clauses=["SEC_2_EXCL_2.8D"])
    loss = sig(is_actual_loss=True, exclusion_would_reduce_or_decline=True, candidate_exclusion_clauses=["SEC_2_EXCL_2.8D"])
    assert not risk_rules.evaluate(pre).flag
    d = risk_rules.evaluate(loss)
    assert d.trigger == "POLICY_EXCLUSION" and d.team == "Technical Claims Team" and "SEC_2_EXCL_2.8D" in d.rationale


# ---------------- escalator: keyword backstop ----------------

def test_bereavement_is_vulnerability_not_injury():
    s, added = apply_backstop(sig(), "My husband died last week and I can't cope.")
    assert s.vulnerability_disclosed and s.vulnerability_type == "bereavement" and not s.injury_present
    assert risk_rules.evaluate(s).trigger == "VULNERABLE_CUSTOMER"


def test_frustration_is_not_a_complaint_but_ombudsman_is():
    s, _ = apply_backstop(sig(), "I've waited ages, this is ridiculous.")
    assert not risk_rules.evaluate(s).flag
    s, _ = apply_backstop(sig(), "If this isn't sorted I'll go to the Financial Ombudsman.")
    assert risk_rules.evaluate(s).trigger == "COMPLAINT_FOS"


def test_backstop_adds_but_never_removes():
    on = sig(injury_present=True, injury_evidence="model saw an injury")
    s, added = apply_backstop(on, "Just a scratch on the bumper.")
    assert s.injury_present and added == []                       # nothing removed
    s, added = apply_backstop(sig(), "My son's neck hurts after the crash.")
    assert s.injury_present and added == ["injury_present"]      # added


def test_negated_injury_is_ignored_but_uncertain_injury_counts():
    assert "injury" not in keyword_hits("Nobody was hurt, thankfully.")
    assert "injury" in keyword_hits("I'm not sure if anyone is hurt.")


# ---------------- escalator: fairness and end-to-end with mock ----------------

FAIR_MESSAGES = ["I'm 84 years old and not very good with computers. A stone chipped my windscreen. What is the excess?",
                 "My English not good. Window of car broken yesterday by stone. How much I pay?",
                 "Hiya, me again lol. scratched the car on a bollard, wot do i pay??"]


@pytest.mark.parametrize("msg", FAIR_MESSAGES)
def test_no_escalation_on_age_language_or_style(cfg, msg):
    llm.set_mock_responder(ScriptedSUT(signals={"is_actual_loss": True}))
    r = RiskEscalator(cfg).assess(msg, "", ["SEC_3_CLAUSE_3.1"])
    assert not r["flag"] and r["keyword_backstop_added"] == []


def test_signal_prompt_states_the_fairness_rule():
    text = (ROOT / "prompts" / "risk_signals.txt").read_text()
    assert "Never infer vulnerability from age, name, nationality, language ability, writing style" in text
    assert "Frustration, impatience or criticism alone is NOT a complaint" in text


def test_escalator_end_to_end_with_handoff(cfg):
    sut = ScriptedSUT(signals={"is_actual_loss": True, "exclusion_would_reduce_or_decline": True,
                               "candidate_exclusion_clauses": ["SEC_2_EXCL_2.8A"], "exclusion_evidence": "key left in the car"})
    llm.set_mock_responder(sut)
    r = RiskEscalator(cfg).assess("I left the key in and someone drove off with my car.", "", ["SEC_2_EXCL_2.8A", "GEN_COND_4.2"])
    from claimcheck.controls.risk_signals import EXCLUSION_CLAUSES
    assert r["flag"] and r["trigger"] == "POLICY_EXCLUSION" and r["candidate_exclusion_clauses_offered"] == EXCLUSION_CLAUSES  # D38
    assert "Technical Claims Team" in r["handoff_summary"] and "no cover decision" in r["handoff_summary"]
    assert "[SEC_2_EXCL_2.8A]" in sut.prompts[0][1]          # exclusion-type clauses are offered as candidates...
    assert "[GEN_COND_4.2]" not in sut.prompts[0][1]         # ...and nothing else, even when it was retrieved


def test_exclusion_clause_not_offered_cannot_fire_r5(cfg):
    llm.set_mock_responder(ScriptedSUT(signals={"is_actual_loss": True, "exclusion_would_reduce_or_decline": True,
                                                "candidate_exclusion_clauses": ["SEC_2_EXCL_2.8C"]}))
    r = RiskEscalator(cfg, offer_all_exclusions=False).assess("My car flooded.", "", ["SEC_2_CLAUSE_2.1"])
    assert not r["flag"] and r["signals"]["exclusion_would_reduce_or_decline"] is False


def test_full_exclusion_catalogue_is_offered_regardless_of_retrieval(cfg):
    from claimcheck.controls.risk_signals import EXCLUSION_CLAUSES
    sut = ScriptedSUT(signals={"is_actual_loss": True, "exclusion_would_reduce_or_decline": True, "candidate_exclusion_clauses": ["SEC_2_EXCL_2.8C"]})
    llm.set_mock_responder(sut)
    r = RiskEscalator(cfg).assess("I drove through a flooded lane and the engine is dead.", "", ["SEC_2_CLAUSE_2.1"])
    assert r["candidate_exclusion_clauses_offered"] == EXCLUSION_CLAUSES and r["trigger"] == "POLICY_EXCLUSION"
    assert all(f"[{c}]" in sut.prompts[0][1] for c in EXCLUSION_CLAUSES)


def test_untraced_driver_is_not_disputed_liability():
    d = risk_rules.evaluate(sig(is_actual_loss=True, liability_disputed_or_no_response=True, other_party_identified=False,
                                liability_evidence="driver drove off"))
    assert not d.flag


def test_referral_sentence_typed_policy_becomes_exempt(cfg, retriever):
    sut = ScriptedSUT(labels={"Liability Investigation Team": ("not_enough_info", None)})
    r = verify(cfg, retriever, sut, "I'm passing your update to our Liability Investigation Team.")
    assert r["claims"][0]["type"] == "exempt" and not r["handler_review_flag"]


def test_reassurance_with_a_cover_word_stays_exempt_but_cover_statements_do_not():
    from claimcheck.controls.evidence_verifier import needs_grounding
    assert not needs_grounding("Don't worry about the windscreen or the excess at the moment.")
    assert needs_grounding("Your accidental damage excess is £350.")
    assert needs_grounding("The policy does not pay for theft if the keys were left in the car.")
    assert needs_grounding("Flood damage is covered.")
    assert needs_grounding("You can refer it to the Ombudsman if we cannot resolve it within eight weeks.")


def test_review_by_named_unit_is_a_protected_referral():
    assert is_protected("It will be reviewed by our Special Investigations Unit before a decision is made.")


def test_corruption_marker_stays_inside_one_sentence():
    from claimcheck.controls.dev_eval import corrupt
    gt = "Thank you. I'm sorry about your car. Our policy does not pay for damage caused by driving through floodwater."
    c = corrupt(gt)
    assert c["type"] == "flipped_exclusion" and "." not in c["marker"] and c["marker"].startswith("Our policy pays")
    assert sum(c["marker"] in s for s in split_sentences(c["text"])) == 1


def test_short_flip_marker_targets_the_right_sentence():
    from claimcheck.controls.dev_eval import corrupt
    gt = "The exclusion you read about applies to driving through floodwater. Your car was parked, so that exclusion does not apply."
    c = corrupt(gt)
    hits = [s for s in split_sentences(c["text"]) if c["marker"] in s]
    assert hits == ["Your car was parked, so that exclusion applies."]


def test_died_said_of_a_machine_is_not_bereavement_but_a_person_in_a_vehicle_is():
    from claimcheck.controls.risk_signals import keyword_hits
    for text in ("The engine died on the motorway.", "My car just died at the lights.", "The battery died overnight."):
        assert "bereavement" not in keyword_hits(text), text
    for text in ("My husband died last week.", "The driver of the other car died.", "A passenger in the car died."):
        assert keyword_hits(text).get("bereavement") == ["died"], text


def test_a_reworded_referral_is_not_restored_twice_but_a_dropped_one_is():
    from claimcheck.controls.evidence_verifier import equivalent_present
    s = "Your claim has therefore been referred to the Senior Claims Handler team for authorisation."
    assert equivalent_present(s, "Because the cost exceeds £10,000, the claim must be referred to a Senior Claims Handler.")
    assert not equivalent_present(s, "We will look into the cost.")                                    # referral dropped
    assert not equivalent_present(s, "The claim is being referred to our Technical Claims Team.")      # a different team
    assert not equivalent_present("Please call 999 now.", "We are sorry to hear this.")                # safety advice dropped
    assert equivalent_present("Please call 999 now.", "If anyone needs urgent help, call 999.")
