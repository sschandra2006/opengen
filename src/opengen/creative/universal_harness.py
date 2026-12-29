"""
Universal Self-Improving & Anti-Bias Quality Harness (Phase 27).
Wraps ALL OpenGen generators with 4D evaluation (Functionality, Critic Quality,
Efficiency, CSAT), 1-turn pre-return auto-heal, UCB1 exploration (>=25%),
0.85 exponential decay, cross-run cosine/dHash novelty checks, and fresh context isolation.
"""
from __future__ import annotations

import json
import math
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from opengen.config import settings
from opengen.creative.humanizer import HumanizerFilter
from opengen.creative.quality_gate import CreativeCriticGate
from opengen.engines.document.sku_classifier import StyleRedliner
from opengen.graph.semantic_ranker import OnnxSemanticRanker

ALL_ENGINES = (
    "document", "presentation", "image", "handwriting", "motion",
    "social", "audio", "ui", "spreadsheet", "model3d", "diagram", "code",
)
DECAY_GAMMA = 0.85
MIN_EXPLORATION_EPSILON = 0.25


def _compute_dhash(image_path: Path) -> Optional[int]:
    """Computes a 64-bit difference hash (dHash) for visual anti-duplication."""
    if not image_path.exists() or image_path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        return None
    try:
        from PIL import Image
        with Image.open(image_path) as im:
            gray = im.convert("L").resize((9, 8))
            pixels = list(gray.get_flattened_data()) if hasattr(gray, "get_flattened_data") else list(gray.getdata())
        bits = 0
        for row in range(8):
            off = row * 9
            for col in range(8):
                bits = (bits << 1) | (1 if pixels[off + col] > pixels[off + col + 1] else 0)
        return bits
    except Exception:
        return None


def _hamming_similarity(h1: int, h2: int) -> float:
    diff = (h1 ^ h2).bit_count()
    return round(1.0 - (diff / 64.0), 4)


def _audit_extended_engine(engine: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Covers engines outside CreativeCriticGate's core 7 plus passes through core engines."""
    eng = engine.lower()
    if any(k in eng for k in ("doc", "pres", "ppt", "img", "image", "hand", "hw", "audio", "voice", "motion", "video", "ui", "web")):
        return CreativeCriticGate.audit_any(eng, payload)

    violations: List[str] = []
    if "social" in eng:
        hook = str(payload.get("hook", payload.get("title", "")))
        if len(hook) > 65:
            violations.append("HOOK_LENGTH_EXCEEDED: Social hook exceeds 65 chars.")
        bw = StyleRedliner.audit_text(str(payload))
        if bw:
            violations.append(f"BUZZWORD_ANTI_PATTERN: {', '.join(bw[:3])}")
        hum = HumanizerFilter.audit_prose(str(payload.get("text", "") or str(payload)))
        if not hum["passed"]:
            violations.extend(hum["violations"])
    elif "spread" in eng:
        sheets = payload.get("sheets") or []
        if not sheets or not any(s.get("headers") for s in sheets):
            violations.append("EMPTY_WORKBOOK: Spreadsheet missing headers.")
    elif "3d" in eng or "model3d" in eng:
        mesh_txt = str(payload.get("obj_text", payload.get("text", "")))
        if mesh_txt and ("v " not in mesh_txt or "f " not in mesh_txt):
            violations.append("INVALID_MESH: OBJ mesh missing vertices or faces.")
    elif "diagram" in eng:
        nodes = payload.get("nodes") or []
        if not nodes and "<svg" not in str(payload.get("svg_text", "")):
            violations.append("EMPTY_DIAGRAM: Diagram has no nodes or SVG.")

    score = max(0, 100 - len(violations) * 25)
    return {"engine": engine, "passed": len(violations) == 0, "score": score, "violations": violations}


class UniversalQualityHarness:
    """Self-improving, anti-bias evaluation and exploration harness across all 11 engines."""

    def __init__(self, ledger_path: Optional[Path] = None, rng_seed: Optional[int] = None) -> None:
        self.ledger_path = Path(ledger_path or (settings.DATA_DIR / "harness" / "harness_ledger.json")).resolve()
        self._rng = random.Random(rng_seed)

    def load_ledger(self) -> Dict[str, Any]:
        if not self.ledger_path.exists():
            return {"arms": {}, "feedback": [], "recent_outputs": {}, "runs": []}
        try:
            data = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            for key in ("arms", "feedback", "recent_outputs", "runs"):
                data.setdefault(key, [] if key in ("feedback", "runs") else {})
            return data
        except Exception:
            return {"arms": {}, "feedback": [], "recent_outputs": {}, "runs": []}

    def _save_ledger(self, ledger: Dict[str, Any]) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger["runs"] = ledger["runs"][-200:]
        ledger["feedback"] = ledger["feedback"][-200:]
        self.ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

    @staticmethod
    def build_isolated_context(
        engine: str,
        prompt: str,
        brand_id: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Anti-bias Guard 1: Zero cross-run state carryover or unintended brand leakage."""
        ctx: Dict[str, Any] = {
            "engine": engine,
            "prompt": prompt.strip(),
            "brand_id": brand_id,
            "isolated": True,
        }
        if extra:
            ctx.update({k: v for k, v in extra.items() if k not in ("prior_outputs", "session_history")})
        return ctx

    def select_strategy(
        self,
        engine: str,
        candidates: List[str],
        epsilon: float = MIN_EXPLORATION_EPSILON,
    ) -> str:
        """Anti-bias Guard 2 & 3: UCB1 with >=25% forced exploration & exponential time decay."""
        if not candidates:
            return "default"
        eff_eps = max(MIN_EXPLORATION_EPSILON, min(0.95, float(epsilon)))
        if self._rng.random() < eff_eps:
            return self._rng.choice(candidates)

        ledger = self.load_ledger()
        engine_arms = ledger["arms"].get(engine, {})
        total_pulls = max(1, sum(float(engine_arms.get(c, {}).get("weight", 0.0)) for c in candidates))
        best_arm, best_ucb = candidates[0], -1.0
        for c in candidates:
            st = engine_arms.get(c)
            if not st or st.get("weight", 0.0) <= 0.0:
                return c
            mean = float(st.get("decayed_mean", 75.0))
            w = float(st["weight"])
            ucb = mean + 15.0 * math.sqrt(math.log(total_pulls + 1.0) / w)
            if ucb > best_ucb:
                best_ucb = ucb
                best_arm = c
        return best_arm

    def compute_novelty_penalty(
        self,
        engine: str,
        candidate_text: str = "",
        image_path: Optional[Path] = None,
        allow_clone: bool = False,
        window_k: int = 10,
    ) -> Dict[str, Any]:
        """Anti-bias Guard 4: Penalizes similarity >0.88 against recent K=10 runs."""
        if allow_clone:
            return {"novelty_penalty": 0.0, "max_similarity": 0.0, "is_repetitive": False}
        ledger = self.load_ledger()
        recent = list(ledger["recent_outputs"].get(engine, []))[-window_k:]
        max_sim = 0.0

        if candidate_text.strip() and recent:
            past_texts = [r["text"] for r in recent if r.get("text")]
            if past_texts:
                vecs, _ = OnnxSemanticRanker.embed_texts([candidate_text] + past_texts)
                sims = vecs[1:] @ vecs[0]
                max_sim = max(max_sim, float(sims.max()))

        if image_path is not None and recent:
            dh = _compute_dhash(image_path)
            if dh is not None:
                for r in recent:
                    if r.get("dhash") is not None:
                        max_sim = max(max_sim, _hamming_similarity(dh, int(r["dhash"])))

        is_rep = max_sim > 0.88
        penalty = round((max_sim - 0.88) * 150.0, 2) if is_rep else 0.0
        return {"novelty_penalty": penalty, "max_similarity": round(max_sim, 4), "is_repetitive": is_rep}

    def get_decayed_csat(self, engine: str, config_id: Optional[str] = None) -> float:
        ledger = self.load_ledger()
        entries = [
            f for f in ledger["feedback"]
            if f.get("engine") == engine and (config_id is None or f.get("config_id") == config_id)
        ]
        if not entries:
            return 75.0
        weighted_sum, total_w = 0.0, 0.0
        for age, item in enumerate(reversed(entries)):
            w = DECAY_GAMMA ** age
            weighted_sum += w * float(item.get("csat_100", 75.0))
            total_w += w
        return round(weighted_sum / max(1e-9, total_w), 2)

    def evaluate_run(
        self,
        engine: str,
        payload: Dict[str, Any],
        latency_ms: float = 100.0,
        tokens_used: int = 0,
        token_budget: int = 2000,
        config_id: str = "default",
        allow_clone: bool = False,
    ) -> Dict[str, Any]:
        """Computes 4D score (Functionality, Critic, Efficiency, CSAT) minus novelty penalty."""
        critic = _audit_extended_engine(engine, payload)
        has_error = bool(payload.get("error"))
        has_artifact = bool(payload.get("file_path") or payload.get("code") or payload.get("sheets") or payload.get("sections") or payload.get("nodes"))
        func_score = 100.0 if (not has_error and has_artifact) else (50.0 if not has_error else 0.0)
        eff_score = max(10.0, min(100.0, 100.0 - (tokens_used / max(1, token_budget)) * 45.0 - (latency_ms / 5000.0) * 15.0))
        csat_score = self.get_decayed_csat(engine, config_id)

        preview_text = str(payload.get("text") or payload.get("code") or payload.get("title") or payload.get("hook") or "")[:600]
        img_p = Path(payload["file_path"]) if payload.get("file_path") else None
        novelty = self.compute_novelty_penalty(engine, preview_text, image_path=img_p, allow_clone=allow_clone)

        raw_composite = (0.35 * func_score) + (0.30 * critic["score"]) + (0.15 * eff_score) + (0.20 * csat_score)
        final_score = round(max(0.0, raw_composite - novelty["novelty_penalty"]), 2)
        return {
            "engine": engine,
            "config_id": config_id,
            "functionality_score": func_score,
            "critic_score": critic["score"],
            "efficiency_score": round(eff_score, 2),
            "csat_score": csat_score,
            "novelty": novelty,
            "composite_score": final_score,
            "violations": critic.get("violations", []),
        }

    def run_with_harness(
        self,
        engine: str,
        prompt: str,
        generate_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
        heal_fn: Optional[Callable[[Dict[str, Any], List[str]], Dict[str, Any]]] = None,
        config_candidates: Optional[List[str]] = None,
        brand_id: Optional[str] = None,
        allow_clone: bool = False,
    ) -> Dict[str, Any]:
        """Executes isolated run, evaluates 4D quality, auto-heals once if <70, and updates UCB1 ledger."""
        ctx = self.build_isolated_context(engine, prompt, brand_id=brand_id)
        arm = self.select_strategy(engine, config_candidates or ["default"])
        ctx["strategy"] = arm

        t0 = time.perf_counter()
        payload = generate_fn(ctx)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        metrics = self.evaluate_run(engine, payload, latency_ms=elapsed_ms, config_id=arm, allow_clone=allow_clone)

        healed = False
        if (metrics["critic_score"] < 70 or metrics["violations"]) and (heal_fn or HumanizerFilter):
            healed = True
            if heal_fn is not None:
                payload = heal_fn(payload, metrics["violations"])
            elif isinstance(payload.get("text"), str):
                cleaned = StyleRedliner.redline_text(payload["text"])
                payload["text"] = HumanizerFilter.humanize_text(cleaned)
            metrics = self.evaluate_run(engine, payload, latency_ms=elapsed_ms, config_id=arm, allow_clone=allow_clone)

        self._record_run_outcome(engine, arm, payload, metrics)
        return {"payload": payload, "metrics": metrics, "strategy": arm, "healed": healed}

    def _record_run_outcome(
        self,
        engine: str,
        arm: str,
        payload: Dict[str, Any],
        metrics: Dict[str, Any],
    ) -> None:
        ledger = self.load_ledger()
        eng_arms = ledger["arms"].setdefault(engine, {})
        st = eng_arms.setdefault(arm, {"weight": 0.0, "decayed_mean": 75.0})
        new_w = DECAY_GAMMA * float(st["weight"]) + 1.0
        new_mean = (DECAY_GAMMA * float(st["weight"]) * float(st["decayed_mean"]) + metrics["composite_score"]) / new_w
        eng_arms[arm] = {"weight": round(new_w, 4), "decayed_mean": round(new_mean, 2)}

        preview = str(payload.get("text") or payload.get("code") or payload.get("title") or payload.get("hook") or "")[:600]
        dh = _compute_dhash(Path(payload["file_path"])) if payload.get("file_path") else None
        recent = ledger["recent_outputs"].setdefault(engine, [])
        recent.append({"text": preview, "dhash": dh, "ts": datetime.now(timezone.utc).isoformat()})
        ledger["recent_outputs"][engine] = recent[-10:]
        ledger["runs"].append({"engine": engine, "arm": arm, "score": metrics["composite_score"]})
        self._save_ledger(ledger)

    def record_feedback(
        self,
        job_id: str,
        engine: str,
        rating: float,
        accepted: bool = True,
        notes: Optional[str] = None,
        config_id: str = "default",
    ) -> Dict[str, Any]:
        """Records CSAT star rating (1..5) or score (0..100) into the decayed feedback ledger."""
        norm_100 = (float(rating) / 5.0) * 100.0 if float(rating) <= 5.0 else float(rating)
        if not accepted:
            norm_100 = min(norm_100, 40.0)
        norm_100 = round(max(0.0, min(100.0, norm_100)), 2)

        ledger = self.load_ledger()
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "job_id": job_id,
            "engine": engine,
            "config_id": config_id,
            "rating": rating,
            "accepted": accepted,
            "csat_100": norm_100,
            "notes": notes or "",
        }
        ledger["feedback"].append(entry)
        self._save_ledger(ledger)
        return {**entry, "decayed_engine_csat": self.get_decayed_csat(engine)}
