"""Loads the Apex policy booklet into {clause_id: Clause}."""
import re
from dataclasses import dataclass
from pathlib import Path

from claimcheck.paths import ROOT  # noqa: E402
POLICY_PATH = ROOT / "policy" / "apex_policy_v4_2.md"


@dataclass
class Clause:
    clause_id: str
    title: str
    section_name: str
    text: str


def load_corpus(path: Path = POLICY_PATH) -> dict:
    clauses, section, current = {}, None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            current = None
        elif line.startswith("### "):
            m = re.match(r"### (\S+) \| (.+)", line)
            if not m:
                raise ValueError(f"Bad clause heading: {line}")
            current = Clause(m.group(1), m.group(2).strip(), section, "")
            clauses[current.clause_id] = current
        elif current and line.strip():
            current.text = (current.text + " " + line.strip()).strip()
    return clauses


def sentences(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if s.strip()]


if __name__ == "__main__":
    c = load_corpus()
    print(len(c), "clauses")
    for k, v in c.items():
        print(f"{k:22} {v.section_name[:40]:42} {len(v.text.split()):4} words")
