"""Top-k dense retrieval over the booklet index, shared by every system (fairness rule R4)."""
from __future__ import annotations

from claimcheck.rag.ingest import PolicyIndex


class Retriever:
    def __init__(self, index: PolicyIndex | None = None, k: int | None = None):
        self.index = index or PolicyIndex()
        self.k = k or self.index.cfg["rag"]["top_k"]

    def retrieve(self, query: str, k: int | None = None) -> list:
        """[{rank, chunk_id, clause_id, title, text, distance, score}], best first; score = 1 - cosine distance."""
        return self.retrieve_many([query], k)[0]

    def retrieve_many(self, queries: list, k: int | None = None) -> list:
        """One result list per query; all query embeddings are computed in a single request."""
        if not queries:
            return []
        k = k or self.k
        r = self.index.collection.query(query_embeddings=self.index.embedder.embed_queries(queries), n_results=k,
                                        include=["documents", "metadatas", "distances"])
        results = []
        for qi in range(len(queries)):
            out = []
            for rank, (cid, doc, meta, dist) in enumerate(zip(r["ids"][qi], r["documents"][qi], r["metadatas"][qi], r["distances"][qi]), 1):
                out.append({"rank": rank, "chunk_id": cid, "clause_id": meta["clause_id"], "title": meta["title"], "text": doc,
                            "distance": round(float(dist), 6), "score": round(1 - float(dist), 6)})
            results.append(out)
        return results


def format_chunks(chunks: list) -> str:
    """Retrieved chunks as they appear in prompts: each already starts with its [CLAUSE_ID | title] header."""
    return "\n\n".join(c["text"] for c in chunks)
