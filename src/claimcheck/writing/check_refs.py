"""Citation check (final brief H): every in-text citation has a reference entry, and every entry is cited.

  uv run python -m claimcheck.writing.check_refs draft.docx [--refs docs/dissertation/references.md]

In-text citations recognised (Harvard style, as Coventry University uses):
- "(Lewis et al., 2020)" or "(Lewis et al. 2020; Asai et al., 2024)";
- "Lewis et al. (2020)";
- "(Barnett, 2024, p. 3)".

**The reference list** comes from the draft's References section, or from --refs. Each entry starting with a surname
and holding a year in brackets, such as "Lewis, P., ... (2020)", is keyed by (first surname, year, letter suffix).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from claimcheck.writing.draft_text import read_blocks

NAME = r"[A-Z][A-Za-z'’\-]+(?:\s(?:and|&)\s[A-Z][A-Za-z'’\-]+)?(?:\set\sal\.?)?"
PAREN = re.compile(r"\(([^()]*?\b(?:19|20)\d{2}[a-z]?[^()]*)\)")
ONE = re.compile(rf"({NAME}),?\s+((?:19|20)\d{{2}}[a-z]?)")
NARR = re.compile(rf"({NAME})\s+\(((?:19|20)\d{{2}}[a-z]?)\)")
ENTRY = re.compile(r"^\s*(?:[-*]\s*|\d+\.\s*)?([A-Z][A-Za-z'’\-]+)(?:,|\s).*?\(((?:19|20)\d{2}[a-z]?)\)")


def key(name: str, year: str) -> tuple:
    return (re.split(r"\s|,", name.strip())[0].lower(), year.lower())


def citations(text: str) -> set:
    out = set()
    for m in PAREN.finditer(text):
        for part in m.group(1).split(";"):
            for n, y in ONE.findall(part):
                out.add(key(n, y))
    for n, y in NARR.findall(text):
        out.add(key(n, y))
    return out


def split_draft(path) -> tuple:
    body, refs, in_refs = [], [], False
    for level, text in read_blocks(path):
        if level and re.search(r"\b(references|bibliography)\b", text.lower()):
            in_refs = True
            continue
        if level == 1 and in_refs and re.search(r"\bappendi", text.lower()):
            in_refs = False
        (refs if in_refs else body).append(text)
    return "\n".join(body), refs


def check(draft, refs_file=None) -> dict:
    body, refs = split_draft(draft)
    if refs_file:
        refs = Path(refs_file).read_text(encoding="utf-8").splitlines()
    entries = {}
    for line in refs:
        m = ENTRY.match(line)
        if m:
            entries[key(m.group(1), m.group(2))] = line.strip()
    cited = citations(body)
    return {"cited": sorted(cited), "entries": len(entries), "missing_entry": sorted(cited - set(entries)),
            "never_cited": sorted(set(entries) - cited)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--refs")
    a = ap.parse_args()
    r = check(a.draft, a.refs)
    print(f"{len(r['cited'])} distinct citations; {r['entries']} reference entries")
    print("Cited but no reference entry:", ", ".join(f"{n} {y}" for n, y in r["missing_entry"]) or "none")
    print("In the reference list but never cited:", ", ".join(f"{n} {y}" for n, y in r["never_cited"]) or "none")


if __name__ == "__main__":
    main()
