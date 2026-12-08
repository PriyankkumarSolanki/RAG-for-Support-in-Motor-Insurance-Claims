"""Run identifiers and provenance: git commit, dataset hash, library versions (R10)."""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import platform
import subprocess
import time
from pathlib import Path

from claimcheck.paths import ROOT

LIBRARIES = ["pydantic", "openai", "anthropic", "google-genai", "chromadb", "langchain-text-splitters", "numpy", "tiktoken"]


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def git_commit(short: bool = False) -> str:
    return _git("rev-parse", "--short" if short else "--verify", "HEAD") or "nogit"


def git_dirty() -> bool:
    return bool(_git("status", "--porcelain", "--untracked-files=no"))


def git_tag_exists(tag: str) -> bool:
    return bool(_git("tag", "-l", tag))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_run_id(dataset_sha: str) -> str:
    return f"{time.strftime('%Y%m%d-%H%M')}_{git_commit(short=True)}_{dataset_sha[:8]}"


def library_versions() -> dict:
    out = {"python": platform.python_version()}
    for lib in LIBRARIES:
        try:
            out[lib] = md.version(lib)
        except md.PackageNotFoundError:
            out[lib] = None
    return out
