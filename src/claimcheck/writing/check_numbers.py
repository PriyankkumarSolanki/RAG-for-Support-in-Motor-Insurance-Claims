"""Number check (final brief H): every number and percentage in a draft, with its context, matched against the fact
sheet and the computed metrics files.

  uv run python -m claimcheck.writing.check_numbers draft.docx [--out reports/number_check.md] [--source FILE ...]

**Known values** come from these sources (default: the fact sheet, every results table CSV, analysis and post-hoc
JSON files, and the confirmation reports):
- every number in them;
- for a value with successes and n, the fraction "num/n" and the percentage.

**Matching:**
- A draft number matches when a known value, rounded to the number of decimal places the draft uses, is equal.
- A percentage also matches a known share (0.875 -> 87.5%).
- A fraction must match a known num/n exactly.
- A number one rounding step from a known value is reported as **mismatched**, with the nearest known value; anything
  else is **unmatched**.

**Not checked:** years, small counts (0-10) written without a % sign, and numbers labelling a section, chapter, figure,
table, clause, rule (R1-R18), hypothesis (H1-H8), decision (D1-D65), question or research question.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
from pathlib import Path

from claimcheck.paths import ROOT
from claimcheck.writing.draft_text import plain_text

TOKEN = re.compile(r"(?<![\w./])(?:£|USD\s?)?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(%?)(?:\s?/\s?(\d+))?(?![\w/])")
# labels written as words ("Table 3"); labels glued to a letter ("R5", "H3", "D61", "RQ1") never match TOKEN at all
LABEL_BEFORE = re.compile(r"\b(?:Section|Chapter|Figure|Fig\.|Table|clause|Appendix|Step|Phase|Rule|version|page|p\.)\s?$", re.I)
DEFAULT_SOURCES = ["docs/dissertation/fact_sheet.md", "results/*/tables/*.csv", "results/*/analysis.json", "results/*/posthoc_comparison.json",
                   "results/*/confirm_analysis.json", "reports/*_v1.json", "reports/judge_validation.json"]


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def known_values(sources: list) -> tuple:
    """(set of floats, set of (num, n) fractions) from the sources."""
    vals, fracs = set(), set()

    def walk(x):
        if isinstance(x, bool) or x is None:
            return
        if isinstance(x, (int, float)):
            vals.add(float(x))
        elif isinstance(x, dict):
            if isinstance(x.get("num"), (int, float)) and isinstance(x.get("n"), (int, float)):
                fracs.add((int(x["num"]), int(x["n"])))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for pattern in sources:
        for f in sorted(glob.glob(str(ROOT / pattern)) if not Path(pattern).is_absolute() else glob.glob(pattern)):
            p = Path(f)
            if p.suffix == ".json":
                walk(json.loads(p.read_text(encoding="utf-8")))
            elif p.suffix == ".csv":
                for row in csv.DictReader(p.open(encoding="utf-8")):
                    for v in row.values():
                        try:
                            vals.add(_num(v))
                        except (TypeError, ValueError):
                            pass
                    if row.get("num") not in (None, "") and row.get("n") not in (None, ""):
                        try:
                            fracs.add((int(_num(row["num"])), int(_num(row["n"]))))
                        except ValueError:
                            pass
            else:
                for m in TOKEN.finditer(p.read_text(encoding="utf-8")):
                    vals.add(_num(m.group(1)))
                    if m.group(3):
                        fracs.add((int(_num(m.group(1))), int(m.group(3))))
    return vals, fracs


def _decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def classify(raw: str, pct: bool, vals: set, frac: tuple | None, fracs: set) -> tuple:
    if frac:
        return ("matched", None) if frac in fracs else ("unmatched", None)
    x, d = _num(raw), _decimals(raw)
    cands = set(vals) | ({v * 100 for v in vals if abs(v) <= 1.0} if pct else set())
    if any(round(c, d) == x for c in cands):
        return "matched", None
    step = 10 ** -d
    near = sorted(cands, key=lambda c: abs(c - x))
    if near and abs(round(near[0], d) - x) <= step + 1e-12:
        return "mismatched", near[0]
    return "unmatched", None


def check(draft, sources=None) -> list:
    vals, fracs = known_values(sources or DEFAULT_SOURCES)
    text = plain_text(draft)
    out = []
    for m in TOKEN.finditer(text):
        raw, pct, den = m.group(1), m.group(2) == "%", m.group(3)
        before = text[max(0, m.start() - 12):m.start()]
        x = _num(raw)
        if LABEL_BEFORE.search(before.rstrip("( ")):
            continue
        if not pct and not den and "." not in raw and (1900 <= x <= 2100 or x <= 10):
            continue
        status, nearest = classify(raw, pct, vals, (int(x), int(den)) if den else None, fracs)
        ctx = re.sub(r"\s+", " ", text[max(0, m.start() - 50):m.end() + 50]).strip()
        out.append({"number": m.group(0).strip(), "status": status, "nearest_known": nearest, "context": ctx})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--source", action="append", help="extra or replacement sources (globs, relative to the repository)")
    ap.add_argument("--out", default=str(ROOT / "reports" / "number_check.md"))
    a = ap.parse_args()
    rows = check(a.draft, a.source)
    lines = ["# Number check", "", f"Draft: `{a.draft}`. {len(rows)} numbers checked: "
             f"{sum(r['status'] == 'matched' for r in rows)} matched, {sum(r['status'] == 'mismatched' for r in rows)} mismatched, "
             f"{sum(r['status'] == 'unmatched' for r in rows)} unmatched.", "", "| Number | Status | Nearest known value | Context |", "| --- | --- | --- | --- |"]
    lines += [f"| {r['number']} | {r['status']} | {'' if r['nearest_known'] is None else r['nearest_known']} | {r['context'].replace('|', '/')} |"
              for r in rows if r["status"] != "matched"]
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:3]))
    print(f"report (unmatched and mismatched only): {a.out}")


if __name__ == "__main__":
    main()
