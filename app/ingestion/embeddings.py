"""Local sentence-transformer embeddings."""

from collections.abc import Callable, Sequence

from app.ingestion.errors import IngestionError


class Embedder:
    """Encode section text with the configured local model."""

    def __init__(
        self,
        model_name: str,
        dimension: int,
        encode_fn: Callable[[Sequence[str]], Sequence[Sequence[float]]] | None = None,
    ) -> None:
        self.model_name = model_name
        self.dimension = dimension
        self._encode_fn = encode_fn
        self._model: object | None = None

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one vector per text, rejecting a mismatched dimension."""
        if not texts:
            return []
        vectors = self._encode(texts)
        if len(vectors) != len(texts) or any(len(vector) != self.dimension for vector in vectors):
            raise IngestionError(["Embedding dimension does not match configuration."])
        return [[float(value) for value in vector] for vector in vectors]

    def _encode(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        if self._encode_fn is not None:
            return self._encode_fn(texts)
        model = self._load_model()
        encoded = model.encode(list(texts), normalize_embeddings=True)
        return [list(vector) for vector in encoded]

    def _load_model(self) -> object:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model
