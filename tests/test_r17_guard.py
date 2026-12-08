"""R17 (final brief): the confirmation set is refused until systems-frozen-v2 and prereg-v2 both exist."""
import json

import pytest

from claimcheck.common import ids as ids_mod
from claimcheck.dataset import splits
from claimcheck.harness import run_experiment as RE


def _tags(monkeypatch, present):
    monkeypatch.setattr(ids_mod, "git_tag_exists", lambda t: t in present)
    monkeypatch.setattr(RE, "git_tag_exists", lambda t: t in present)


def test_confirm_split_refused_without_both_tags(monkeypatch):
    for present in (set(), {"systems-frozen-v2"}, {"prereg-v2"}):
        _tags(monkeypatch, present | {"systems-frozen-v1"})
        with pytest.raises(SystemExit, match="R17"):
            RE.check_r2("confirm")
    _tags(monkeypatch, {"systems-frozen-v1", "systems-frozen-v2", "prereg-v2"})
    RE.check_r2("confirm")   # no exception once both exist


def test_confirm_records_refused_under_any_split_name(monkeypatch, tmp_path):
    _tags(monkeypatch, {"systems-frozen-v1"})
    ds = tmp_path / "confirm.json"
    ds.write_text(json.dumps([{"scenario_id": "CNF_SCN_001", "customer_query": "q"}]))
    with pytest.raises(SystemExit, match="R17"):
        RE.run("A", "all", dataset=ds, results_root=tmp_path, system=object())
    with pytest.raises(SystemExit, match="R17"):
        splits.require_confirm_open({"CLM_SCN_001", "CNF_SCN_002"})
    splits.require_confirm_open({"CLM_SCN_001"})   # v1 records are unaffected


def test_confirm_split_selects_only_confirmation_records():
    scen = [{"scenario_id": "CNF_SCN_001"}, {"scenario_id": "CLM_SCN_001"}]
    assert [s["scenario_id"] for s in splits.select(scen, "confirm", {"split": {"dev_ids": []}})] == ["CNF_SCN_001"]
