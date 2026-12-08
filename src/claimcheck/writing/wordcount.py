"""Word count per chapter (final brief H), with configurable exclusions.

  uv run python -m claimcheck.writing.wordcount draft.docx [--exclude references,appendices,tables,captions]

Chapters are level-1 headings. Excluded by default: the reference list, appendices, Markdown tables and figure or
table captions (lines starting "Figure n" or "Table n"). Check your module's word limit and what it counts.
"""
from __future__ import annotations

import argparse
import re

from claimcheck.writing.draft_text import read_blocks

WORD = re.compile(r"[A-Za-z0-9£$%][\w'’£$%.,-]*")


def count(path, exclude=("references", "appendices", "tables", "captions")) -> dict:
    chapters, current, skip = {}, "(before the first chapter)", False
    for level, text in read_blocks(path):
        if level == 1:
            current = text
            low = text.lower()
            skip = ("references" in exclude and re.search(r"\b(references|bibliography)\b", low) is not None) or \
                   ("appendices" in exclude and re.search(r"\bappendi(x|ces)\b", low) is not None)
            chapters.setdefault(current, {"words": 0, "excluded": skip})
            continue
        if skip:
            continue
        if "tables" in exclude and text.lstrip().startswith("|"):
            continue
        if "captions" in exclude and re.match(r"^\s*\**(Figure|Table|Fig\.)\s*\d", text):
            continue
        chapters.setdefault(current, {"words": 0, "excluded": False})
        chapters[current]["words"] += len(WORD.findall(text))
    total = sum(c["words"] for c in chapters.values() if not c["excluded"])
    return {"chapters": chapters, "total": total, "excluded_kinds": list(exclude)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--exclude", default="references,appendices,tables,captions")
    a = ap.parse_args()
    r = count(a.draft, tuple(x.strip() for x in a.exclude.split(",") if x.strip()))
    for name, c in r["chapters"].items():
        print(f"{c['words']:>7}  {name}{'  (excluded)' if c['excluded'] else ''}")
    print(f"{r['total']:>7}  TOTAL (excluding {', '.join(r['excluded_kinds'])})")


if __name__ == "__main__":
    main()
