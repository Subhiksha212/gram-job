"""Optional, modular multilingual semantic similarity encoder for GramJob.

Supports two interchangeable backends:
1. `tfidf`: Lightweight Scikit-learn TF-IDF cosine similarity (zero extra weights, offline-first).
2. `sentence_transformer`: Multilingual `paraphrase-multilingual-MiniLM-L12-v2` (Apache-2.0,
   ~118M params, 384-dim embeddings covering 50+ languages including Tamil, Hindi, Telugu,
   Kannada, Malayalam, Bengali, Marathi, Gujarati, and English). Falls back cleanly to `tfidf`
   if local weights are unavailable.

Memory & CPU optimizations:
- Process-wide singleton cache (`_ST_MODEL_CACHE`) loads MiniLM weights only once per process.
- Bounded in-memory embedding cache (`_EMBEDDING_CACHE`) prevents redundant re-encoding of
  repeated vacancy descriptions and candidate profiles.
"""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DEFAULT_ST_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MAX_EMBEDDING_CACHE_SIZE = 10_000

_CACHE_LOCK = Lock()
_ST_MODEL_CACHE: dict[str, Any] = {}
_EMBEDDING_CACHE: OrderedDict[tuple[str, str], np.ndarray] = OrderedDict()

SEMANTIC_MODEL_CARD: dict[str, Any] = {
    "model_id": DEFAULT_ST_MODEL_NAME,
    "license": "Apache-2.0",
    "commercial_use_allowed": True,
    "approx_parameters": "118M",
    "embedding_dim": 384,
    "languages": "50+ including Hindi, Tamil, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, English",
    "paid_api_required": False,
}


def get_default_local_model_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "models" / "paraphrase-multilingual-MiniLM-L12-v2"


def get_semantic_cache_stats() -> dict[str, int]:
    """Return current singleton model count and cached embedding vector count."""
    with _CACHE_LOCK:
        return {
            "loaded_models": len(_ST_MODEL_CACHE),
            "cached_embeddings": len(_EMBEDDING_CACHE),
        }


def clear_semantic_caches() -> None:
    """Clear embedding cache (useful for isolated memory benchmarks)."""
    with _CACHE_LOCK:
        _EMBEDDING_CACHE.clear()


class SemanticSimilarityEncoder:
    """Modular semantic similarity scorer with TF-IDF and optional Sentence Transformer backends."""

    def __init__(
        self,
        backend: str = "tfidf",
        model_path_or_name: str | Path | None = None,
        allow_fallback_to_tfidf: bool = True,
    ) -> None:
        self.requested_backend = backend
        self.allow_fallback_to_tfidf = allow_fallback_to_tfidf
        self._st_model: Any = None
        self._model_cache_key: str = ""
        self.active_backend = "tfidf"

        if backend == "sentence_transformer":
            target = Path(model_path_or_name) if model_path_or_name else get_default_local_model_dir()
            if (target / "model.safetensors").exists() or (target / "pytorch_model.bin").exists():
                self._load_sentence_transformer(str(target), local_files_only=True)
            elif isinstance(model_path_or_name, str) and "/" in model_path_or_name:
                from huggingface_hub import try_to_load_from_cache

                cached = try_to_load_from_cache(model_path_or_name, "config.json")
                if isinstance(cached, str):
                    self._load_sentence_transformer(model_path_or_name, local_files_only=True)
                elif not allow_fallback_to_tfidf:
                    raise FileNotFoundError(f"Cached Sentence Transformer '{model_path_or_name}' not found.")
            elif not allow_fallback_to_tfidf:
                raise FileNotFoundError(f"Sentence Transformer weights not found at {target}")

    def _load_sentence_transformer(self, source: str, local_files_only: bool = True) -> None:
        cache_key = str(Path(source).resolve()) if Path(source).exists() else source
        with _CACHE_LOCK:
            if cache_key in _ST_MODEL_CACHE:
                self._st_model = _ST_MODEL_CACHE[cache_key]
                self._model_cache_key = cache_key
                self.active_backend = "sentence_transformer"
                return

        try:
            from sentence_transformers import SentenceTransformer

            loaded = SentenceTransformer(source, local_files_only=local_files_only, device="cpu")
            with _CACHE_LOCK:
                _ST_MODEL_CACHE.setdefault(cache_key, loaded)
                self._st_model = _ST_MODEL_CACHE[cache_key]
                self._model_cache_key = cache_key
            self.active_backend = "sentence_transformer"
        except Exception as exc:
            if not self.allow_fallback_to_tfidf:
                raise RuntimeError(f"Failed to load SentenceTransformer '{source}': {exc}") from exc
            self._st_model = None
            self.active_backend = "tfidf"

    def encode_texts(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Encode texts into L2-normalized dense vectors using bounded in-memory caching."""
        if self._st_model is None:
            raise RuntimeError("Dense encode_texts requires active `sentence_transformer` backend.")
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)

        safe_texts = [t if t and t.strip() else "empty" for t in texts]
        results: list[np.ndarray | None] = [None] * len(safe_texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []
        seen_missing: dict[str, int] = {}

        with _CACHE_LOCK:
            for idx, txt in enumerate(safe_texts):
                key = (self._model_cache_key, txt)
                cached_vec = _EMBEDDING_CACHE.get(key)
                if cached_vec is not None:
                    _EMBEDDING_CACHE.move_to_end(key)
                    results[idx] = cached_vec
                elif txt not in seen_missing:
                    seen_missing[txt] = len(missing_texts)
                    missing_texts.append(txt)
                    missing_indices.append(idx)
                else:
                    missing_indices.append(idx)

        if missing_texts:
            encoded = np.asarray(
                self._st_model.encode(
                    missing_texts,
                    batch_size=batch_size,
                    normalize_embeddings=True,
                    show_progress_bar=False,
                ),
                dtype=np.float32,
            )
            with _CACHE_LOCK:
                for txt, vec in zip(missing_texts, encoded):
                    key = (self._model_cache_key, txt)
                    _EMBEDDING_CACHE[key] = vec
                    _EMBEDDING_CACHE.move_to_end(key)
                    if len(_EMBEDDING_CACHE) > MAX_EMBEDDING_CACHE_SIZE:
                        _EMBEDDING_CACHE.popitem(last=False)

                for idx in missing_indices:
                    results[idx] = _EMBEDDING_CACHE[(self._model_cache_key, safe_texts[idx])]

        return np.vstack([v for v in results if v is not None]).astype(np.float32)

    def similarity_one_to_many(self, query_text: str, candidate_texts: list[str]) -> list[float]:
        """Compute cosine similarity in [0, 1] between one query text and many candidate texts."""
        if not query_text.strip() or not candidate_texts:
            return [0.0 for _ in candidate_texts]

        if self.active_backend == "sentence_transformer" and self._st_model is not None:
            vecs = self.encode_texts([query_text, *candidate_texts])
            sims = np.dot(vecs[0:1], vecs[1:].T).flatten()
            return [float(max(0.0, min(1.0, s))) for s in sims]

        corpus = [query_text, *candidate_texts]
        if all(not d.strip() for d in corpus):
            return [0.0 for _ in candidate_texts]
        vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b\w+\b",
        )
        try:
            matrix = vectorizer.fit_transform(corpus)
            sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
            return [float(max(0.0, min(1.0, s))) for s in sims]
        except ValueError:
            return [0.0 for _ in candidate_texts]

    def similarity_pairs_batch(self, left_texts: list[str], right_texts: list[str]) -> list[float]:
        """Compute pairwise cosine similarities for aligned `(left_texts[i], right_texts[i])` pairs."""
        if len(left_texts) != len(right_texts):
            raise ValueError("left_texts and right_texts must have equal length.")
        if not left_texts:
            return []

        if self.active_backend == "sentence_transformer" and self._st_model is not None:
            unique_texts = list(dict.fromkeys([t if t.strip() else "empty" for t in [*left_texts, *right_texts]]))
            vecs = self.encode_texts(unique_texts)
            idx_map = {t: i for i, t in enumerate(unique_texts)}
            sims: list[float] = []
            for l_txt, r_txt in zip(left_texts, right_texts):
                if not l_txt.strip() or not r_txt.strip():
                    sims.append(0.0)
                    continue
                l_vec = vecs[idx_map[l_txt]]
                r_vec = vecs[idx_map[r_txt]]
                sims.append(float(max(0.0, min(1.0, float(np.dot(l_vec, r_vec))))))
            return sims

        unique_corpus = list(dict.fromkeys([t for t in [*left_texts, *right_texts] if t and t.strip()]))
        if not unique_corpus:
            return [0.0 for _ in left_texts]
        vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b\w+\b",
        )
        try:
            matrix = vectorizer.fit_transform(unique_corpus)
        except ValueError:
            return [0.0 for _ in left_texts]

        idx_map = {t: i for i, t in enumerate(unique_corpus)}
        sims = []
        for l_txt, r_txt in zip(left_texts, right_texts):
            if not l_txt.strip() or not r_txt.strip():
                sims.append(0.0)
                continue
            sim = cosine_similarity(matrix[idx_map[l_txt]], matrix[idx_map[r_txt]])[0, 0]
            sims.append(float(max(0.0, min(1.0, sim))))
        return sims
