"""Clause-aware chunking and the persistent Chroma index (decisions D7, D14).

The booklet is split per clause, then each clause body into chunks of at most `chunk_size` characters
with `chunk_overlap` characters of overlap (RecursiveCharacterTextSplitter, character length). Each chunk is
prefixed `[CLAUSE_ID | title] `; the prefix is not counted in the 500 characters. Embeddings come from
claimcheck.common.embeddings and are passed to Chroma explicitly (no Chroma default model).

  uv run python -m claimcheck.rag.ingest     # build (idempotent) and print chunk statistics
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict

from langchain_text_splitters import RecursiveCharacterTextSplitter

from claimcheck.common.config import load_config
from claimcheck.common.embeddings import Embedder
from claimcheck.dataset.corpus import POLICY_PATH, load_corpus
from claimcheck.paths import ROOT


@dataclass
class Chunk:
    chunk_id: str
    clause_id: str
    title: str
    section_name: str
    chunk_index: int
    text: str          # prefixed text that is embedded and shown to the model
    body_chars: int    # length of the clause text in this chunk, excluding the prefix


def booklet_sha256(path=POLICY_PATH) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_chunks(cfg: dict | None = None, corpus: dict | None = None) -> list:
    cfg = cfg or load_config()
    rag = cfg["rag"]
    if rag.get("chunk_unit") != "characters" or rag.get("chunking") != "clause_aware":
        raise ValueError("this ingester implements clause-aware character chunking only (D7, D14)")
    splitter = RecursiveCharacterTextSplitter(chunk_size=rag["chunk_size"], chunk_overlap=rag["chunk_overlap"], length_function=len)
    chunks = []
    for cid, clause in (corpus or load_corpus()).items():
        for i, piece in enumerate(splitter.split_text(clause.text)):
            chunks.append(Chunk(f"{cid}::{i}", cid, clause.title, clause.section_name, i, f"[{cid} | {clause.title}] {piece}", len(piece)))
    return chunks


def collection_name(cfg: dict, embedder: Embedder) -> str:
    rag = cfg["rag"]
    emb = hashlib.sha256(embedder.id.encode()).hexdigest()[:8]
    return f"apex_{booklet_sha256()[:8]}_c{rag['chunk_size']}o{rag['chunk_overlap']}_{emb}"


class PolicyIndex:
    """Persistent Chroma collection of booklet chunks, named by booklet hash, chunk settings and embedding model."""

    def __init__(self, cfg: dict | None = None, embedder: Embedder | None = None, path=None):
        import chromadb
        self.cfg = cfg or load_config()
        self.embedder = embedder or Embedder(self.cfg)
        self.path = path or (ROOT / self.cfg["runtime"].get("index_path", "data/chroma"))
        self.client = chromadb.PersistentClient(path=str(self.path))
        self.name = collection_name(self.cfg, self.embedder)
        self.collection = self.client.get_or_create_collection(
            self.name, configuration={"hnsw": {"space": self.cfg["rag"].get("distance", "cosine")}}, embedding_function=None,
            metadata={"embedder": self.embedder.id, "booklet_sha256": booklet_sha256()})

    def build(self) -> dict:
        """Idempotent: re-embeds only when the collection is missing chunks."""
        chunks = make_chunks(self.cfg)
        if self.collection.count() != len(chunks):
            vecs = self.embedder.embed_documents([c.text for c in chunks])
            self.collection.upsert(ids=[c.chunk_id for c in chunks], embeddings=vecs, documents=[c.text for c in chunks],
                                   metadatas=[{"clause_id": c.clause_id, "title": c.title, "section_name": c.section_name,
                                               "chunk_index": c.chunk_index, "body_chars": c.body_chars} for c in chunks])
        lengths = [c.body_chars for c in chunks]
        return {"collection": self.name, "embedder": self.embedder.id, "chunks": len(chunks), "clauses": len({c.clause_id for c in chunks}),
                "mean_chars": round(sum(lengths) / len(lengths), 1), "max_chars": max(lengths), "min_chars": min(lengths),
                "clauses_split": sorted({c.clause_id for c in chunks if c.chunk_index > 0})}


if __name__ == "__main__":
    print(json.dumps(PolicyIndex().build(), indent=1))
