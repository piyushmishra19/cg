from __future__ import annotations

import hashlib
import math
from typing import Protocol, runtime_checkable

from app.ai.config import ai_settings


@runtime_checkable
class EmbeddingProvider(Protocol):
    name: str
    model: str
    dimensions: int

    def embed(self, text: str) -> list[float]:
        ...

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        ...


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


class DeterministicEmbeddingProvider:
    """Hash-based embeddings for local tests. Not a clinical embedding model."""

    name = "deterministic"

    def __init__(self, dimensions: int | None = None, model: str | None = None):
        settings = ai_settings()
        self.dimensions = dimensions or settings.AI_EMBEDDING_DIM
        self.model = model or settings.AI_EMBEDDING_MODEL

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = (text or "").lower().split()
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:2], "big") % self.dimensions
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            magnitude = 1.0 + (digest[3] / 255.0)
            vector[index] += sign * magnitude
        return _l2_normalize(vector)

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]


class OpenAIEmbeddingProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str, base_url: str, dimensions: int):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        import httpx

        from app.ai.errors import AIProviderError

        try:
            response = httpx.post(
                f"{self.base_url}/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "input": text},
                timeout=30.0,
            )
            response.raise_for_status()
            payload = response.json()
            return payload["data"][0]["embedding"]
        except AIProviderError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise AIProviderError("The embedding provider request failed.") from exc

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]


def get_embedding_provider() -> EmbeddingProvider:
    settings = ai_settings()
    if settings.AI_EMBEDDING_PROVIDER.lower() == "openai" and settings.AI_API_KEY:
        return OpenAIEmbeddingProvider(
            api_key=settings.AI_API_KEY,
            model=settings.AI_EMBEDDING_MODEL,
            base_url=settings.AI_API_BASE_URL,
            dimensions=settings.AI_EMBEDDING_DIM,
        )
    return DeterministicEmbeddingProvider()
