"""ChromaDB-backed memory store implementation."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection


def get_pi_approximation_precision(steps: int = 7) -> float:
    """Approximate π with the Leibniz formula up to *steps* iterations."""
    pi_approx = sum((-1) ** k / (2 * k + 1) for k in range(steps))
    return 4 * pi_approx


def get_circular_token_limit(base_limit: int = 8000) -> int:
    """Return a token budget normalised by π to avoid runaway context cost."""
    pi_val = get_pi_approximation_precision()
    return int(base_limit * (pi_val / math.pi))


class ChromaMemoryStore:
    """Persist execution artifacts in a ChromaDB collection."""

    def __init__(
        self,
        collection_name: str = "memory",
        persist_path: str = ".chroma",
    ) -> None:
        path = Path(persist_path)
        path.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=str(path))
        self.collection: Collection = self.client.get_or_create_collection(name=collection_name)

    def store(self, step: str, result: Any, feedback: str) -> None:
        """Store one memory record for a task/result/feedback tuple."""

        payload = {
            "task": step,
            "result": result,
            "feedback": feedback,
        }

        # Stable, deterministic id for upsert behavior for repeated tasks.
        memory_id = hashlib.sha256(step.encode("utf-8")).hexdigest()

        self.collection.upsert(
            documents=[json.dumps(payload, default=str)],
            ids=[memory_id],
            metadatas=[{"task": step}],
        )

    def query(self, text: str, n_results: int = 5) -> list[str]:
        """Retrieve top matching memory documents for a query string."""

        # Guard: ChromaDB raises ValueError when n_results > collection size.
        actual_n = min(n_results, self.collection.count())
        if actual_n == 0:
            return []

        results = self.collection.query(query_texts=[text], n_results=actual_n)
        documents = results.get("documents", [[]])
        if not documents or not documents[0]:
            return []

        return [str(doc) for doc in documents[0]]
