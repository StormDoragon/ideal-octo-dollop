"""ChromaDB-backed memory store implementation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection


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

    def store(self, task: str, result: Any, feedback: str) -> None:
        """Store one memory record for a task/result/feedback tuple."""

        payload = {
            "task": task,
            "result": result,
            "feedback": feedback,
        }

        # Stable, deterministic id for upsert behavior for repeated tasks.
        memory_id = hashlib.sha256(task.encode("utf-8")).hexdigest()

        self.collection.upsert(
            documents=[json.dumps(payload, default=str)],
            ids=[memory_id],
            metadatas=[{"task": task}],
        )

    def query(self, text: str, n_results: int = 5) -> list[str]:
        """Retrieve top matching memory documents for a query string."""

        results = self.collection.query(query_texts=[text], n_results=n_results)
        documents = results.get("documents", [[]])
        if not documents or not documents[0]:
            return []

        return [str(doc) for doc in documents[0]]
