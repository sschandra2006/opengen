"""
Local CPU Semantic Ranker & Near-Duplicate Filter via ONNX Runtime or 3-gram hashing.
Prunes KnowledgeGraph entities and social/carousel duplicates in <10ms on CPU
with zero frontier LLM calls.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from opengen.config import settings


def _trigram_embed(texts: List[str], dim: int = 256) -> np.ndarray:
    """Fast deterministic character 3-gram projection normalized to unit length."""
    vecs = np.zeros((len(texts), dim), dtype=np.float32)
    for row_idx, txt in enumerate(texts):
        low = f" {txt.lower().strip()} "
        if len(low) < 3:
            vecs[row_idx, 0] = 1.0
            continue
        for i in range(len(low) - 2):
            gram = low[i : i + 3]
            bucket = (ord(gram[0]) * 131 + ord(gram[1]) * 17 + ord(gram[2])) % dim
            vecs[row_idx, bucket] += 1.0
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms


class OnnxSemanticRanker:
    """Ranks & deduplicates texts using a local ONNX embedding model or trigram fallback."""

    _session_cache: Dict[str, Any] = {}

    @classmethod
    def resolve_onnx_paths(cls) -> Tuple[Optional[Path], Optional[Path]]:
        env_m = os.getenv("OPENGEN_EMBED_MODEL", "").strip()
        if env_m and Path(env_m).exists():
            mp = Path(env_m)
            return mp, (mp.parent / "tokenizer.json" if (mp.parent / "tokenizer.json").exists() else None)
        base = settings.DATA_DIR / "models" / "embed"
        m = base / "model.onnx"
        t = base / "tokenizer.json"
        if m.exists():
            return m, (t if t.exists() else None)
        return None, None

    @classmethod
    def embed_texts(cls, texts: List[str]) -> Tuple[np.ndarray, bool]:
        """Returns (unit_embeddings, is_fallback)."""
        if not texts:
            return np.zeros((0, 256), dtype=np.float32), True
        model_p, tok_p = cls.resolve_onnx_paths()
        if model_p and tok_p:
            try:
                import onnxruntime as ort
                from tokenizers import Tokenizer

                sess = cls._session_cache.get(str(model_p))
                if sess is None:
                    sess = ort.InferenceSession(str(model_p), providers=["CPUExecutionProvider"])
                    cls._session_cache[str(model_p)] = sess
                tok = Tokenizer.from_file(str(tok_p))
                tok.enable_padding(length=128)
                tok.enable_truncation(max_length=128)
                encs = [tok.encode(t) for t in texts]
                ids = np.array([e.ids for e in encs], dtype=np.int64)
                mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
                feeds = {"input_ids": ids, "attention_mask": mask}
                if any(i.name == "token_type_ids" for i in sess.get_inputs()):
                    feeds["token_type_ids"] = np.zeros_like(ids)
                out = sess.run(None, feeds)[0]
                pooled = out.mean(axis=1) if out.ndim == 3 else out
                norms = np.linalg.norm(pooled, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                return (pooled / norms).astype(np.float32), False
            except Exception:
                pass
        return _trigram_embed(texts), True

    @classmethod
    def rank_candidates(cls, query: str, candidates: List[str], top_k: int = 5) -> List[Dict[str, Any]]:
        if not candidates:
            return []
        vecs, is_fb = cls.embed_texts([query] + candidates)
        q_vec, c_vecs = vecs[0], vecs[1:]
        scores = c_vecs @ q_vec
        ranked = sorted(
            [{"text": candidates[i], "score": round(float(scores[i]), 4), "is_fallback": is_fb} for i in range(len(candidates))],
            key=lambda x: x["score"],
            reverse=True,
        )
        return ranked[:top_k]

    @classmethod
    def deduplicate_texts(cls, texts: List[str], threshold: float = 0.86) -> List[str]:
        if len(texts) <= 1:
            return list(texts)
        vecs, _ = cls.embed_texts(texts)
        kept_idx: List[int] = []
        for idx in range(len(texts)):
            if any(float(vecs[idx] @ vecs[k]) >= threshold for k in kept_idx):
                continue
            kept_idx.append(idx)
        return [texts[i] for i in kept_idx]
