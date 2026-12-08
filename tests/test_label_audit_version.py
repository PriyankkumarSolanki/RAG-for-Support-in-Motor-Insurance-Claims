"""D48: an audit row is current only for the same record and, when asked, the same judge prompt and labelling rules (offline)."""
from claimcheck.dataset import label_audit as la


def test_version_check_is_optional_and_strict_when_given():
    rec = {"scenario_id": "S1", "body": "x"}
    row = {"scenario_id": "S1", "record_sha": la.record_sha(rec), "audit_version": "v1"}
    assert la.is_current(row, rec) and la.is_current(row, rec, "v1")
    assert not la.is_current(row, rec, "v2")
    assert not la.is_current({k: v for k, v in row.items() if k != "audit_version"}, rec, "v1")   # rows from before D48
    assert not la.is_current(row, {"scenario_id": "S1", "body": "changed"}, "v1")


def test_version_changes_when_the_rules_change(monkeypatch):
    before = la.audit_version()
    monkeypatch.setattr(la, "labelling_rules", lambda: "a different rule text")
    assert la.audit_version() != before
