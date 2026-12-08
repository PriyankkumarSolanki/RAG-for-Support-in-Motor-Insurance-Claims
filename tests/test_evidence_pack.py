"""Evidence pack (final brief H): cell formatting and table writing, offline."""
from claimcheck.writing import evidence_pack as EP


def test_cell_and_p_formatting():
    assert EP._cell({"value": "0.875", "num": "70", "n": "80", "ci_low": "0.8", "ci_high": "0.9375"}) == "0.875 (70/80) [0.800, 0.938]"
    assert EP._cell({"value": "17193.2", "n": "200", "ci_low": "16318.9", "ci_high": "18115.3"}) == "17,193 [16,319, 18,115]"
    assert EP._cell(None) == "n/a" and EP._p("0.0001") == "< 0.001" and EP._p("0.6669") == "0.667" and EP._p(None) == "n/a"


def test_write_tables_writes_markdown_and_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(EP, "TAB", tmp_path)
    r = EP.write_tables([("T0_demo", "Demo", ["Metric", "A"], [["Recall", "0.5 (1/2)"]], "results/x.csv", "Note.")])
    assert r["tables"] == 1
    md = (tmp_path / "T0_demo.md").read_text()
    assert "| Recall | 0.5 (1/2) |" in md and "Source: `results/x.csv`. Note." in md
    assert (tmp_path / "T0_demo.csv").read_text().splitlines() == ["Metric,A", "Recall,0.5 (1/2)"]
