"""Dissertation checking tools (final brief H): number check, word count, citation check, .docx reading."""
import json
import zipfile

from claimcheck.writing import check_numbers as CN
from claimcheck.writing import check_refs as CR
from claimcheck.writing import wordcount as WC
from claimcheck.writing.draft_text import read_blocks

DRAFT = """# 1 Introduction
B escalated 70/80 cases (87.5%) against A's 0/80. Recall was 87.4% in one place by mistake, and 61.3% is made up.
In 2024 Lewis et al. (2020) proposed RAG; see also (Asai et al., 2024; Barnett, 2024). Table 3 and R5 are labels.
| a | b |
| 1 | 2 |
Figure 1: a caption with five words.
# References
Lewis, P. et al. (2020) Retrieval-augmented generation.
Asai, A. et al. (2024) Self-RAG.
Ji, Z. et al. (2023) Survey of hallucination.
# Appendix A
Lots of appendix words here that do not count.
"""


def test_number_check_matches_mismatches_and_skips_labels(tmp_path):
    d, src = tmp_path / "draft.md", tmp_path / "facts.json"
    d.write_text(DRAFT)
    src.write_text(json.dumps({"escalation_recall": {"value": 0.875, "num": 70, "n": 80}, "a": {"num": 0, "n": 80}}))
    rows = {r["number"]: r["status"] for r in CN.check(d, [str(src)])}
    assert rows["70/80"] == "matched" and rows["87.5%"] == "matched" and rows["0/80"] == "matched"
    assert rows["87.4%"] == "mismatched" and rows["61.3%"] == "unmatched"
    assert "2024" not in rows and "3" not in rows and "5" not in rows


def test_wordcount_excludes_references_appendices_tables_and_captions(tmp_path):
    d = tmp_path / "draft.md"
    d.write_text(DRAFT)
    r = WC.count(d)
    assert r["chapters"]["References"]["excluded"] and r["chapters"]["Appendix A"]["excluded"]
    assert r["total"] == r["chapters"]["1 Introduction"]["words"] and 30 < r["total"] < 60


def test_citation_check_finds_missing_and_uncited(tmp_path):
    d = tmp_path / "draft.md"
    d.write_text(DRAFT)
    r = CR.check(d)
    assert ("barnett", "2024") in r["missing_entry"] and ("ji", "2023") in r["never_cited"]
    assert ("lewis", "2020") in r["cited"] and ("asai", "2024") in r["cited"]


def test_docx_is_read_with_heading_levels(tmp_path):
    p = tmp_path / "d.docx"
    xml = ('<w:document xmlns:w="w"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Intro</w:t></w:r></w:p>'
           '<w:p><w:r><w:t>Recall was 87.5% &amp; fine.</w:t></w:r></w:p></w:body></w:document>')
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", xml)
    assert read_blocks(p) == [(1, "Intro"), (0, "Recall was 87.5% & fine.")]
