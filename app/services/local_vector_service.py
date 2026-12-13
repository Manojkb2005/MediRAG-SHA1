import json
import math
from pathlib import Path
from typing import Iterable


class LocalVectorIndex:
    """Temporary in-process JSON-backed cosine-similarity vector adapter.

    This adapter is for SQLite development. It does not provide pgvector
    functionality and must be replaced or superseded when pgvector is verified.
    """

    def __init__(self, storage_path: str | None = None) -> None:
        if storage_path is None:
            from app.core.config import get_settings
            storage_path = get_settings().local_vector_index_path
        self.storage_path = Path(storage_path)
        self._vectors: dict[str, dict[str, object]] = {}
        self.load()

    def load(self) -> None:
        if not self.storage_path.exists():
            return
        with self.storage_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            self._vectors = data

    def save(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with self.storage_path.open("w", encoding="utf-8") as handle:
            json.dump(self._vectors, handle)

    def upsert(self, chunk_id: str, embedding: Iterable[float], metadata: dict[str, object]) -> None:
        vector = [float(value) for value in embedding]
        if not vector:
            raise ValueError("Embedding cannot be empty")
        self._vectors[chunk_id] = {"embedding": vector, "metadata": metadata}
        self.save()

    def delete(self, chunk_id: str) -> None:
        if chunk_id in self._vectors:
            del self._vectors[chunk_id]
            self.save()

    @staticmethod
    def _cosine(left: list[float], right: list[float]) -> float:
        if len(left) != len(right):
            return -1.0
        left_norm = math.sqrt(sum(value * value for value in left))
        right_norm = math.sqrt(sum(value * value for value in right))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return sum(a * b for a, b in zip(left, right)) / (left_norm * right_norm)

    def search(
        self,
        query_embedding: Iterable[float],
        *,
        patient_id: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, object]]:
        query = [float(value) for value in query_embedding]
        matches: list[dict[str, object]] = []
        for chunk_id, item in self._vectors.items():
            metadata = item["metadata"]
            if not isinstance(metadata, dict):
                continue
            if patient_id is not None and metadata.get("patient_id") != patient_id:
                continue
            embedding = item["embedding"]
            if not isinstance(embedding, list):
                continue
            score = self._cosine(query, embedding)
            matches.append({"chunk_id": chunk_id, "score": score, "metadata": metadata})
        matches.sort(key=lambda match: float(match["score"]), reverse=True)
        return matches[:limit]
