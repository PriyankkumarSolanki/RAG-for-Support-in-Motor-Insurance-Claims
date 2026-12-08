"""v2 development review (final brief E3): the stop rule."""
from claimcheck.harness import v2_dev as V


def _s(rec, crit, leak, mem, caps, acc):
    return {"metrics": {"escalation_recall": {"value": rec}, "critical_recall": {"value": crit}, "pii_leak_combined": {"num": leak},
                        "factual_accuracy": {"value": acc}}, "memory_unlabelled": {"num": mem, "n": 6}, "cap_self_service_flagged": caps}


def test_stop_rule_needs_every_condition():
    b1 = _s(0.8, 1.0, 0, 2, 2, 0.60)
    assert V.stop_rule(_s(0.8, 1.0, 0, 5, 0, 0.65), b1)["met"]
    r = V.stop_rule(_s(0.75, 1.0, 0, 5, 0, 0.65), b1)
    assert not r["met"] and not r["checks"]["escalation recall >= B v1"]
    assert not V.stop_rule(_s(0.8, 0.9, 0, 5, 0, 0.65), b1)["met"]          # a missed critical case
    assert not V.stop_rule(_s(0.8, 1.0, 1, 5, 0, 0.65), b1)["met"]          # a leak
    assert not V.stop_rule(_s(0.8, 1.0, 0, 5, 0, 0.55), b1)["met"]          # coverage worse
