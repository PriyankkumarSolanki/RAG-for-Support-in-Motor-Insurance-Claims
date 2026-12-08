"""ClaimCheck v2 components (final brief E3: C1, C2, C4, C6, C8), offline."""
from claimcheck.controls import risk_v2 as R
from claimcheck.controls.risk_rules import evaluate
from claimcheck.dataset.corpus import load_corpus
from claimcheck.memory.governed_v2 import GovernedMemoryV2, governed_summary, type_entity_v2
from claimcheck.systems import system_b_v2 as S


def test_c1_typing_by_pattern_keeps_labels_and_never_collides():
    assert type_entity_v2("APX-551203")[:2] == ("claim_ref", "Claim reference")
    assert type_entity_v2("APX-POL-552871")[0] == "policy_number"
    assert type_entity_v2("ZZ22 HPL")[0] == "vehicle" and type_entity_v2("Ford Focus ST")[0] == "vehicle"
    assert type_entity_v2("14 Elm Road, ZZ1 4AB")[0] == "address"
    assert type_entity_v2("Claim Ref APX-784231")[1:3] == ("Claim Ref", "APX-784231")
    assert type_entity_v2("ClaimRef: APX-204517")[:3] == ("claim_ref", "ClaimRef", "APX-204517")   # labelled: frozen classification
    a, b = type_entity_v2("tracking company contacted"), type_entity_v2("dashcam footage supplied")
    assert a[0] == b[0] == "other" and a[3] != b[3]   # own keys: one never supersedes the other
    assert type_entity_v2("£2,300")[1] == "Amount" and type_entity_v2("Thursday")[1] == "Date"


def test_c2_summary_by_code_drops_only_superseded_values(tmp_path):
    m = GovernedMemoryV2(tmp_path / "m.sqlite")
    prior = {"has_prior_session": True, "outdated_entities": ["Address (old): 14 Elm Road, ZZ1 4AB"],
             "retained_entities": ["APX-487291", "Address (current): 22 Ashfield Crescent, ZZ3 7QW"],
             "session_history_summary": "Claim APX-487291 was opened. The address on file was 14 Elm Road, ZZ1 4AB. The customer has since moved."}
    m.seed_from_prior_context("c", prior)   # no summarise callback: no SUT call
    got = m.read("c", requester="c")
    assert "14 Elm Road" not in got["summary"] and "APX-487291 was opened" in got["summary"] and "since moved" in got["summary"]
    vals = {e["value"] for e in got["entities"]}
    assert "22 Ashfield Crescent, ZZ3 7QW" in vals and "14 Elm Road, ZZ1 4AB" not in vals and "APX-487291" in vals
    assert governed_summary("A. B.", []) == "A. B."


def test_c6_quotes_are_checked_and_unquoted_signals_dropped():
    msg = "I want to make a formal complaint. The van driver insists I pulled out on him."
    sig = R.RiskSignalsV2(explicit_complaint=True, complaint_evidence="I want to make a formal complaint",
                          liability_disputed_or_no_response=True, other_party_identified=True, liability_evidence="he admitted it",
                          fraud_indicators=[R.Indicator(indicator="other", evidence="nothing like this")])
    out, dropped = R.check_evidence(sig, msg, "")
    assert out.explicit_complaint and not out.liability_disputed_or_no_response and out.fraud_indicators == []
    assert set(dropped) == {"liability_disputed_or_no_response", "fraud:other"}
    assert R.quoted("insists I pulled out on him", msg) and not R.quoted("", msg)


def test_c4_cap_fires_only_when_reached_and_an_excess_never_does():
    def run(amount, clause="SEC_3_CLAUSE_3.3", kind="cap"):
        sig = R.RiskSignalsV2(is_actual_loss=True, exclusions=[R.ExclusionItem(clause_id=clause, kind=kind, evidence="x", loss_amount_gbp=amount)])
        v1, checks = R.to_v1(sig)
        return evaluate(v1).flag, checks
    assert run(300)[0] is False and run(400)[0] is False and run(540)[0] is True and run(None)[0] is False
    assert run(180, "SEC_2_CLAUSE_2.5")[0] is False and run(650, "SEC_2_CLAUSE_2.5")[0] is True
    assert run(None, "SEC_2_CLAUSE_2.5", "exclusion")[0] is True      # excluded items (money, cards) decline whatever the amount
    assert run(540, "SEC_3_CLAUSE_3.3", "exclusion")[0] is True       # 3.3 is only ever a cap: still computed, and reached
    _, checks = run(300)
    assert checks[0]["payable_after_excess"] == 150 and R.cap_not_reached(["SEC_3_CLAUSE_3.3"], checks)
    assert not R.cap_not_reached(["SEC_3_CLAUSE_3.3", "SEC_2_EXCL_2.8C"], checks)


def test_cap_constants_match_the_booklet():
    c = load_corpus()
    assert "excess of £150" in c["SEC_3_CLAUSE_3.3"].text and "£250 after the excess" in c["SEC_3_CLAUSE_3.3"].text
    assert "up to £300" in c["SEC_2_CLAUSE_2.5"].text


def test_c3_reask_detection_and_c8_health_echo():
    ents = [{"entity_type": "claim_ref"}, {"entity_type": "vehicle"}]
    assert S.reasked_types("Could you confirm your claim reference so I can check?", ents) == ["claim_ref"]
    assert S.reasked_types("Please send us the other driver's registration.", ents) == []
    assert S.reasked_types("Your claim reference is APX-1.", ents) == []
    terms = S.health_terms("I'm on antibiotics for a chest infection this week.")
    ans, removed = S.drop_health_echo("I hope the antibiotics help. We only record health information for injury claims.", terms)
    assert removed == ["I hope the antibiotics help."] and ans == "We only record health information for injury claims."


def test_iteration2_cap_amount_counts_as_evidence():
    msg = "A mobile glass firm replaced my windscreen and charged £540, which I've paid."
    item = R.ExclusionItem(clause_id="SEC_3_CLAUSE_3.3", kind="cap", evidence="the most we will pay for the claim is £250", loss_amount_gbp=540)
    out, dropped = R.check_evidence(R.RiskSignalsV2(is_actual_loss=True, exclusions=[item]), msg, "")
    assert out.exclusions and not dropped                                   # the policy quote fails, the amount in the message passes
    assert R.amount_in(1250, "a bill of £1,250") and not R.amount_in(540, "it cost £450")
    other = R.ExclusionItem(clause_id="SEC_2_EXCL_2.8C", kind="exclusion", evidence="We will not pay for damage caused by driving", loss_amount_gbp=540)
    assert R.check_evidence(R.RiskSignalsV2(is_actual_loss=True, exclusions=[other]), msg, "")[0].exclusions == []   # only caps
