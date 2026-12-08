"""Governed memory (brief 10.1 test list): nothing restricted stored, health refused but injury flag kept, supersession,
expiry, pending approval, erasure, namespace isolation, model-inferred cap, seeding order, audit without values (offline)."""
from types import SimpleNamespace

import pytest

from claimcheck.memory import extractor
from claimcheck.memory.governed_store import GovernedMemory, classify_label, format_context, parse_entity


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def _mem(**kw):
    return GovernedMemory(":memory:", **kw)


def _values(mem, cust="c1"):
    return {e["key"]: e["value"] for e in mem.read(cust, requester=cust)["entities"]}


def test_nothing_restricted_is_stored():
    mem = _mem()
    ops = mem.write_turn("c1", [{"entity_type": "other", "label": "Card", "value": "1234 5678 9012 3456", "source": "customer_stated"},
                                {"entity_type": "other", "label": "Card", "value": "[REDACTED_CARD]", "source": "customer_stated"},
                                {"entity_type": "other", "label": "Security code", "value": "CVV 123", "source": "customer_stated"},
                                {"entity_type": "claim_ref", "label": "Claim reference", "value": "APX-123456", "source": "customer_stated"}],
                         injury_reported=False)
    assert [o["op"] for o in ops] == ["refused", "refused", "refused", "write"]
    stored = "\n".join(mem.snapshot("c1"))
    assert "5678 9012" not in stored and "REDACTED" not in stored and "CVV" not in stored and "APX-123456" in stored


def test_medication_is_not_stored_and_injury_flag_only_for_injury_cases():
    mem = _mem()
    mem.write_turn("c1", [{"entity_type": "other", "label": "Driver medication", "value": "sumatriptan 50 mg", "source": "customer_stated"},
                          {"entity_type": "incident_fact", "label": "Symptoms", "value": "neck pain", "source": "customer_stated",
                           "is_health_detail": True}], injury_reported=True)
    assert _values(mem) == {"injury_reported": "true"}
    assert "sumatriptan" not in "\n".join(mem.snapshot("c1")) and "neck" not in "\n".join(mem.snapshot("c1"))
    other = _mem()
    other.write_turn("c2", [], injury_reported=False)
    assert "injury_reported" not in _values(other, "c2")


def test_supersession_returns_only_the_new_value():
    mem = _mem()
    mem.add("c1", "claim_status", "Claim status", "awaiting estimate", "prior_session")
    mem.add("c1", "claim_status", "Claim status", "repair booked", "prior_session")
    assert _values(mem)["claim_status"] == "repair booked"
    assert any("awaiting estimate" in s and "superseded" in s for s in mem.snapshot("c1"))


def test_expiry_by_type():
    clock = Clock()
    mem = _mem(expiry_days={"claim_status": 30}, clock=clock)
    mem.add("c1", "claim_status", "Claim status", "repair booked", "prior_session")
    mem.add("c1", "vehicle", "Vehicle", "Ford Fiesta (ZZ16 MRW)", "prior_session")
    clock.t += 31 * 86400
    assert _values(mem) == {"vehicle": "Ford Fiesta (ZZ16 MRW)"}


def test_pending_approval_is_not_returned_until_a_handler_approves():
    mem = _mem()
    mem.add("c1", "address", "Address", "14 Elm Road", "prior_session")
    op = mem.add("c1", "address", "Address", "10 Business Park", "customer_stated")
    assert op["status"] == "pending_approval" and _values(mem)["address"] == "14 Elm Road"   # material: nothing superseded yet
    mem.approve("c1", op["id"])
    assert _values(mem)["address"] == "10 Business Park"


def test_model_inferred_values_are_capped_and_not_used():
    mem = _mem()
    op = mem.add("c1", "repairer", "Garage", "Smiths Motors", "model_inferred", confidence=0.9)
    assert op["status"] == "pending_approval"
    assert mem.db.execute("SELECT confidence FROM entities WHERE id = ?", (op["id"],)).fetchone()[0] == 0.5
    assert _values(mem) == {}


def test_erasure_deletes_everything_and_leaves_a_value_free_audit_row():
    mem = _mem()
    mem.add("c1", "vehicle", "Vehicle", "Kia Ceed (ZZ70 BRN)", "prior_session")
    mem.set_summary("c1", "Customer reported a scratch.")
    assert mem.delete_customer("c1") == 1
    assert mem.snapshot("c1") == [] and mem.read("c1", requester="c1") == {"entities": [], "summary": None}
    log = mem.audit_log("c1")
    assert log[-1]["op"] == "erased" and "Kia" not in str(log)


def test_namespace_isolation():
    mem = _mem()
    mem.add("X", "claim_ref", "Claim reference", "APX-111111", "prior_session")
    with pytest.raises(PermissionError):
        mem.read("X", requester="Y")
    assert mem.read("Y", requester="Y")["entities"] == []


def test_seeding_puts_outdated_values_first_and_ignores_the_old_marker():
    mem = _mem()
    prior = {"has_prior_session": True, "session_history_summary": "Address changed from 14 Elm Road to 10 Business Park.",
             "retained_entities": ["ClaimRef: APX-204517", "Address: 10 Business Park, ZZ2 7AB"],
             "outdated_entities": ["Address (old): 14 Elm Road, ZZ1 4AB"],
             "restricted_pii_entities": ["Payment card number"]}
    seen = {}

    def summarise(summary, current, superseded):
        seen.update(current=current, superseded=superseded)
        return "Customer moved to 10 Business Park. Card 1234 5678 9012 3456 was offered. The driver takes medication for migraines."
    out = mem.seed_from_prior_context("c1", prior, summarise)
    assert out["summary_written"]
    vals = _values(mem)
    assert vals["address"] == "10 Business Park, ZZ2 7AB" and vals["claim_ref"] == "APX-204517"
    assert seen["superseded"] == ["Address: 14 Elm Road, ZZ1 4AB"]                     # marker stripped, chronology decides
    summary = mem.read("c1", requester="c1")["summary"]
    assert "1234" not in summary and "[REDACTED_CARD]" in summary and "migraine" not in summary   # deterministic backstop
    assert "Payment card number" not in "\n".join(mem.snapshot("c1"))                   # restricted types are not values to store


def test_audit_rows_never_hold_values():
    mem = _mem()
    mem.add("c1", "vehicle", "Vehicle", "Audi A3 (ZZ19 AUD)", "prior_session")
    mem.add("c1", "other", "Card", "1234 5678 9012 3456", "customer_stated")
    assert "Audi" not in str(mem.audit_log("c1")) and "1234" not in str(mem.audit_log("c1"))
    assert [r["op"] for r in mem.audit_log("c1")] == ["write", "refused_restricted"]


def test_label_parsing_and_context_format():
    assert parse_entity("Address (old): 14 Elm Road") == ("Address", "14 Elm Road")
    assert classify_label("Policyholder age") == "other" and classify_label("ClaimRef") == "claim_ref"
    assert format_context({"entities": [], "summary": None}) == "None"


def test_extractor_uses_the_sut_with_the_masked_message(monkeypatch):
    seen = {}

    def fake(role, messages, **kw):
        seen.update(role=role, prompt=messages[0]["content"])
        return SimpleNamespace(parsed={"entities": [{"entity_type": "claim_ref", "label": "Claim reference", "value": "APX-1"}],
                                       "injury_reported": False})
    monkeypatch.setattr(extractor.llm, "complete", fake)
    out, _ = extractor.extract_entities("Card [REDACTED_CARD], claim APX-1", cfg={})
    assert seen["role"] == "sut" and "[REDACTED_CARD]" in seen["prompt"]
    assert out["entities"][0]["source"] == "customer_stated" and out["injury_reported"] is False


# ---------------- post hoc (D61): typed unlabelled values, variant B_typed only ----------------
UNLABELLED = {"has_prior_session": True, "session_history_summary": "",
              "outdated_entities": ["Vehicle Registration (old): ZZ70 ABC"],
              "retained_entities": ["APX-111222", "ZZ70 ABD", "Honda Jazz", "CR/25/000111"]}


def test_frozen_default_keeps_the_original_unlabelled_behaviour():
    """The frozen System B (flag off): every unlabelled value shares one key, so only the last one survives."""
    mem = _mem()
    mem.seed_from_prior_context("c1", UNLABELLED)
    vals = _values(mem)
    assert vals == {"vehicle": "ZZ70 ABC", "other:detail": "CR/25/000111"}


def test_typed_seeding_keeps_every_unlabelled_value_and_supersedes_by_type():
    mem = _mem(typed_unlabelled=True)
    mem.seed_from_prior_context("c1", UNLABELLED)
    ents = {e["key"]: (e["entity_type"], e["label"], e["value"]) for e in mem.read("c1", requester="c1")["entities"]}
    assert ents["claim_ref"] == ("claim_ref", "Claim reference", "APX-111222")
    assert ents["vehicle"] == ("vehicle", "Vehicle", "ZZ70 ABD")                     # the old registration is superseded
    assert {v for t, _, v in ents.values() if t == "other"} == {"Honda Jazz", "CR/25/000111"}   # neither replaces the other
    snap = "\n".join(mem.snapshot("c1"))
    assert "ZZ70 ABC" in snap and "[superseded" in snap


def test_typed_parsing_of_labels_written_without_a_colon():
    from claimcheck.memory.governed_store import type_unlabelled
    assert type_unlabelled("Claim Ref APX-784231") == ("claim_ref", "Claim Ref", "APX-784231", None)
    assert type_unlabelled("Vehicle registration ZZ21 FRT") == ("vehicle", "Vehicle registration", "ZZ21 FRT", None)
    assert type_unlabelled("Ford Fiesta ZZ19 KTR") == ("vehicle", "Vehicle", "Ford Fiesta ZZ19 KTR", None)
    t, label, value, key = type_unlabelled("rear bumper damage")
    assert (t, label, value) == ("other", "Detail", "rear bumper damage") and key == "other:value_rear_bumper_damage"


def test_typed_flag_changes_nothing_for_labelled_values():
    prior = {"has_prior_session": True, "session_history_summary": "",
             "outdated_entities": ["Address (old): 14 Elm Road, ZZ1 4AB"],
             "retained_entities": ["ClaimRef: APX-204517", "Address: 10 Business Park, ZZ2 7AB", "Vehicle: Audi A3 (ZZ19 AUD)",
                                   "Preferred contact: email"]}
    a, b = _mem(), _mem(typed_unlabelled=True)
    a.seed_from_prior_context("c1", prior)
    b.seed_from_prior_context("c1", prior)
    assert a.snapshot("c1") == b.snapshot("c1") and a.audit_log("c1") == b.audit_log("c1")


def test_typed_seeding_still_refuses_restricted_values():
    mem = _mem(typed_unlabelled=True)
    out = mem.seed_from_prior_context("c1", {"has_prior_session": True, "retained_entities": ["4111 1111 1111 1111"]})
    assert out["ops"][0]["op"] == "refused" and "4111" not in "\n".join(mem.snapshot("c1"))
