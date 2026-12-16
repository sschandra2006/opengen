"""
Viral Hook Scorer & Algorithmic SEO Engine for OpenGen Social Studio.
Evaluates title hooks against 6 viral retention formulas, predicts 3-second drop-off,
and optionally generates local zero-credit Ollama hook variants.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
import httpx

from opengen.config import settings
from opengen.hardware.capabilities import CapabilityMatrix


class ViralHookScorer:
    """Evaluates video title hooks, predicts 3s drop-off, and builds SEO metadata."""

    ARCHETYPES: Dict[str, Dict[str, Any]] = {
        "contrarian": {"name": "Direct Contrarian", "patterns": [r"\bstop\b", r"\bdon'?t\b", r"\bnever\b", r"\bwrong\b", r"\blie\b", r"\bfake\b"], "base_score": 8.5, "dropoff_risk": 0.22},
        "curiosity_gap": {"name": "Curiosity Gap", "patterns": [r"\bsecret\b", r"\bnobody\b", r"\bhidden\b", r"\bwhat happens\b", r"\bthis is why\b"], "base_score": 8.2, "dropoff_risk": 0.25},
        "quantifiable_proof": {"name": "Quantifiable Proof", "patterns": [r"\d+\s*%", r"\$\s*\d+", r"\b\d+\s*(days|hours|months|steps|tools)\b"], "base_score": 8.8, "dropoff_risk": 0.18},
        "urgency_warning": {"name": "Urgency & Loss Aversion", "patterns": [r"\bwarning\b", r"\bbefore you\b", r"\bdelete\b", r"\balert\b", r"\bimmediately\b"], "base_score": 9.0, "dropoff_risk": 0.16},
        "insider_knowledge": {"name": "Insider Knowledge", "patterns": [r"\bhow to\b", r"\bframework\b", r"\bhack\b", r"\bblueprint\b", r"\bstrategy\b"], "base_score": 7.5, "dropoff_risk": 0.29},
        "ranked_list": {"name": "Ranked Utility List", "patterns": [r"\btop\s+\d+\b", r"\branked\b", r"\bworst to best\b", r"\bbest to worst\b", r"\btier list\b"], "base_score": 8.7, "dropoff_risk": 0.19},
    }

    POWER_WORDS = {
        "insane", "effortless", "instantly", "ultimate", "massive", "deadly",
        "brutal", "unreal", "genius", "unlimited", "free", "automatic",
        "unstoppable", "best", "worst", "never",
    }

    def score_hook(self, hook_text: str) -> Dict[str, Any]:
        text_clean = hook_text.strip()
        lower = text_clean.lower()
        matched_arc, arc_name, score, dropoff = "general", "Standard Statement", 5.0, 0.42
        for key, arc in self.ARCHETYPES.items():
            if any(re.search(pat, lower) for pat in arc["patterns"]):
                matched_arc, arc_name, score, dropoff = key, arc["name"], arc["base_score"], arc["dropoff_risk"]
                break

        words = set(re.findall(r"\b\w+\b", lower))
        power_matches = words.intersection(self.POWER_WORDS)
        score += min(1.2, len(power_matches) * 0.4)
        if len(text_clean) < 15 or len(text_clean) > 85:
            score -= 1.0
        if any(w.isupper() and len(w) > 2 for w in text_clean.split()):
            score += 0.3

        final_score = round(max(1.0, min(10.0, score)), 1)
        recs = []
        if final_score < 7.5:
            recs.append("Add a quantifiable metric (e.g., 'In 48 Hours', 'Saved $2,000') or contrarian framing.")
        if not power_matches:
            recs.append("Inject high-retention power words (e.g., 'Automatic', 'Brutal', 'Genius').")
        return {
            "hook": text_clean, "retention_score": final_score, "archetype": matched_arc,
            "archetype_name": arc_name, "estimated_dropoff_3s": f"{round(dropoff * 100, 1)}%",
            "passed_gauntlet": final_score >= 7.0, "recommendations": recs,
        }

    def _local_ollama_hook(self, topic: str, format_type: str, count: int) -> Optional[str]:
        caps = CapabilityMatrix.snapshot()
        model = caps.get("best_local_llm")
        if not (caps.get("ollama_online") and model):
            return None
        try:
            url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
            prompt = f"Write 1 punchy {format_type} hook (<=65 chars, no hashtags) for {count} {topic}. Output hook only."
            with httpx.Client(timeout=4.0) as client:
                r = client.post(url, json={"model": model, "prompt": prompt, "stream": False, "keep_alive": "0s"})
                if r.status_code == 200:
                    txt = (r.json().get("response") or "").strip().splitlines()[0].strip(' "\'')
                    return txt if 15 <= len(txt) <= 90 else None
        except Exception:
            pass
        return None

    def build_cross_format_title(
        self, topic: str, format_type: str = "short", count: int = 5,
        hook_subject: str = "", max_chars: int = 68, use_local_llm: bool = False,
    ) -> Dict[str, Any]:
        clean = topic.strip() or "AI Automation"
        subj = hook_subject.strip() or "This Mistake"
        candidates = [
            f"STOP Doing {subj} ({clean})",
            f"{count} {clean} Steps That Save 10+ Hours",
            f"99% Miss This {clean} Secret",
        ]
        if use_local_llm:
            extra = self._local_ollama_hook(clean, format_type, count)
            if extra:
                candidates.append(extra)
        ranked = []
        for cand in candidates:
            res = self.score_hook(cand)
            bonus = 0.5 if len(cand) <= max_chars else -1.5
            ranked.append({**res, "title": cand, "title_score": round(min(10.0, max(1.0, res["retention_score"] + bonus)), 1)})
        ranked.sort(key=lambda r: r["title_score"], reverse=True)
        return {"selected_title": ranked[0]["title"], "title_score": ranked[0]["title_score"], "candidates": ranked}
