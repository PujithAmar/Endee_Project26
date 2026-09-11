"""Ultra-lightweight embedding generator (fastembed ONNX ~40MB RAM with sentence-transformers fallback)."""
from __future__ import annotations
from typing import List, Optional
import logging
import threading

logger = logging.getLogger(__name__)


class EmbeddingService:
    _instance: Optional["EmbeddingService"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        self._model = None
        self._is_fastembed = False
        self.dimension = 384

    def _load(self):
        if self._model is None:
            try:
                from fastembed import TextEmbedding
                logger.info("Loading fastembed ONNX (~40MB RAM)...")
                self._model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
                self._is_fastembed = True
                logger.info("Fastembed ONNX model ready.")
            except Exception as e:
                logger.info("Fastembed not available (%s), falling back to sentence-transformers...", e)
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
                self._is_fastembed = False
                logger.info("SentenceTransformer model ready.")

    def encode(self, texts: List[str]) -> List[List[float]]:
        self._load()
        if not texts:
            return []
        if self._is_fastembed:
            embeddings_generator = self._model.embed(texts)
            return [v.tolist() for v in embeddings_generator]
        else:
            vecs = self._model.encode(texts, convert_to_tensor=False, show_progress_bar=False, normalize_embeddings=True)
            return [v.tolist() for v in vecs]

    def encode_one(self, text: str) -> List[float]:
        return self.encode([text])[0]


_singleton = EmbeddingService()


def get_embedder() -> EmbeddingService:
    _singleton._load()
    return _singleton
