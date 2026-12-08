"""System registry (brief 10.3): A, B and the three ablations B_mem, B_ver, B_esc share the index and retriever."""
from __future__ import annotations

from pathlib import Path

from claimcheck.common.embeddings import Embedder
from claimcheck.memory.naive_store import NaiveMemory
from claimcheck.rag.ingest import PolicyIndex
from claimcheck.rag.retriever import Retriever
from claimcheck.systems.system_a import SystemA
from claimcheck.systems.system_b import VARIANTS, SystemB

SYSTEMS = ("A", *VARIANTS, "B_v2")   # B_v2: ClaimCheck v2 (final brief E3), a separate module


def build_system(name: str, cfg: dict, run_dir: Path, embedder: Embedder | None = None, index_path: Path | None = None):
    embedder = embedder or Embedder(cfg)
    index = PolicyIndex(cfg, embedder, path=index_path)
    index.build()
    retriever = Retriever(index)
    if name == "A":
        return SystemA(retriever, NaiveMemory(run_dir / "naive_memory_A.sqlite", embedder), cfg)
    if name in VARIANTS:
        return SystemB(name, retriever, cfg, run_dir, embedder)
    if name == "B_v2":
        from claimcheck.systems.system_b_v2 import SystemBv2
        return SystemBv2(name, retriever, cfg, run_dir, embedder)
    raise ValueError(f"unknown system {name}")
