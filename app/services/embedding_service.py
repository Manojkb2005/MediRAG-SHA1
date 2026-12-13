import hashlib
import math
from typing import Iterable


class EmbeddingService:
    """Lazy MiniLM embedder with a lightweight deterministic fallback."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = None
        self.provider = "UNAVAILABLE"

    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            self.provider = "LOCAL_HASH_FALLBACK"
            return
        self._model = SentenceTransformer(self.model_name)
        self.provider = self.model_name

    def embed(self, texts: Iterable[str]) -> list[list[float]]:
        values = list(texts)
        self._load()
        if self._model is not None:
            vectors = self._model.encode(values, normalize_embeddings=True)
            return [vector.tolist() for vector in vectors]

        embeddings: list[list[float]] = []
        for text in values:
            vector = [0.0] * 384
            for token in text.lower().split():
                digest = hashlib.sha256(token.encode("utf-8")).digest()
                index = int.from_bytes(digest[:4], "little") % 384
                vector[index] += 1.0
            norm = math.sqrt(sum(value * value for value in vector))
            if norm:
                vector = [value / norm for value in vector]
            embeddings.append(vector)
        return embeddings
