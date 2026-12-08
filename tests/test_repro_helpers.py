"""Offline reproduction helpers (final brief G1): JSON comparison tolerant of float noise and NaN."""
import json

from claimcheck import repro


def test_round_treats_nan_as_equal_and_ignores_float_noise(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"x": 0.1 + 0.2, "y": float("nan"), "z": [1, 2]}))
    b.write_text(json.dumps({"x": 0.3, "y": float("nan"), "z": [1, 2]}))
    assert repro.same(a, b)
    b.write_text(json.dumps({"x": 0.3, "y": 1.0, "z": [1, 2]}))
    assert not repro.same(a, b)
