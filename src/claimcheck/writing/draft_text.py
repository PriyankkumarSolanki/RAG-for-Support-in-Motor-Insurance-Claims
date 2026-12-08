"""Read a dissertation draft (.md, .txt or .docx) as a list of (heading_level, text) blocks. A .docx file is read
from its XML directly (word/document.xml), so no extra dependency is needed. Heading levels come from the paragraph
style (Heading 1, Heading 2, ...) or from Markdown '#' marks; body text has level 0."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

_P = re.compile(r"<w:p[ >].*?</w:p>", re.S)
_T = re.compile(r"<w:t[^>]*>(.*?)</w:t>", re.S)
_STYLE = re.compile(r'<w:pStyle w:val="(?:Heading|heading)\s?(\d)"')


def _unescape(s: str) -> str:
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


def read_blocks(path: str | Path) -> list:
    path = Path(path)
    if path.suffix.lower() == ".docx":
        xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
        out = []
        for p in _P.findall(xml):
            text = _unescape("".join(_T.findall(p))).strip()
            if text:
                m = _STYLE.search(p)
                out.append((int(m.group(1)) if m else 0, text))
        return out
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        out.append((len(m.group(1)), m.group(2).strip()) if m else (0, line))
    return out


def plain_text(path: str | Path) -> str:
    return "\n".join(t for _, t in read_blocks(path))
