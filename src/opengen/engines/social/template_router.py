"""
Universal Multi-Format Template Router for Engine 6.
Analyzes input data streams (video footage, code files, CSV/metrics, text briefs, tweet cards)
and deterministically routes to one of the 7 Visual Format Archetypes:
1. HUMAN_EDUCATIONAL: Talking-head creator reels with safe-zone overlays & kinetic pills
2. CODE_VELOCITY: Monospace terminal, code diffs, and developer velocity
3. METRIC_EXPLAINER: Numerical odometers, growth curves, and KPI popouts
4. SAAS_FEATURE_BLITZ: Software screen recordings, pans, and isometric popouts
5. DOCUMENTARY_BROLL: Multi-layer collage, paper tears, and archive footage
6. SPLIT_COMPARISON: 50/50 reaction or versus demonstration
7. TWEET_AURA: 3-tier Twitter/X glassmorphism card with verified badge
"""
from pathlib import Path
from typing import Dict, Any, Optional, Union, List
import re
import os
import logging

from opengen.engines.social.models import VisualFormatType

logger = logging.getLogger(__name__)


class TemplateRouter:
    """Zero-token heuristic prober routing diverse inputs to optimal visual formats."""

    @classmethod
    def probe_video_for_face(cls, video_path: str, sample_frames: int = 3) -> bool:
        """Determines if a human speaker face is prominent in the footage."""
        if not os.path.exists(video_path):
            return False
        try:
            import cv2
            if not hasattr(cv2, 'data') or not hasattr(cv2.data, 'haarcascades'):
                return False
            xml_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            if not os.path.exists(xml_path):
                return False
            cascade = cv2.CascadeClassifier(xml_path)

            cap = cv2.VideoCapture(video_path)
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total <= 0:
                cap.release()
                return False

            step = max(1, total // (sample_frames + 1))
            found_faces = 0

            for i in range(1, sample_frames + 1):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i * step)
                ret, frame = cap.read()
                if not ret:
                    continue
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=4, minSize=(60, 60))
                if len(faces) > 0:
                    found_faces += 1

            cap.release()
            return found_faces >= 1
        except Exception:
            return False

    @classmethod
    def route_format(
        cls,
        brief_or_text: Optional[str] = None,
        source_video: Optional[str] = None,
        data_payload: Optional[Dict[str, Any]] = None,
        explicit_format: Optional[Union[str, VisualFormatType]] = None
    ) -> Dict[str, Any]:
        """
        Determines the optimal visual format archetype with priority hierarchy:
        1. Explicit user override
        2. Media / dataset saliency inspection
        3. Text keyword & syntactic heuristics
        4. Safe default
        """
        # Tier 1: Explicit Override
        if explicit_format:
            fmt_str = explicit_format.value if isinstance(explicit_format, VisualFormatType) else str(explicit_format)
            for f in VisualFormatType:
                if f.value == fmt_str or f.name.lower() == fmt_str.lower():
                    return {
                        "format_type": f,
                        "confidence": 1.0,
                        "inferred_by": "explicit_user_override"
                    }

        text = (brief_or_text or "").lower()
        payload = data_payload or {}

        # Tier 2: Media Inspection (Face Detection)
        if source_video and Path(source_video).exists():
            has_face = cls.probe_video_for_face(str(source_video))
            if has_face:
                return {
                    "format_type": VisualFormatType.HUMAN_EDUCATIONAL,
                    "confidence": 0.94,
                    "inferred_by": "face_saliency_detection"
                }

        # Tier 3: Data Payload Indicators
        if "tweet_meta" in payload or "handle" in payload or ("display_name" in payload and "@" in str(payload.get("handle", ""))):
            return {
                "format_type": VisualFormatType.TWEET_AURA,
                "confidence": 0.96,
                "inferred_by": "tweet_metadata_structure"
            }

        if "metrics" in payload or "kpis" in payload or "chart_data" in payload:
            return {
                "format_type": VisualFormatType.METRIC_EXPLAINER,
                "confidence": 0.92,
                "inferred_by": "structured_metric_data"
            }

        # Tier 4: Text Pattern Heuristics
        # Code Velocity detection
        code_keywords = ["git ", "def ", "class ", "import ", "npm ", "function", "docker", "pip install", "bash", "rust", "typst"]
        if any(kw in text for kw in code_keywords) or re.search(r"```[a-z]*\n", text):
            return {
                "format_type": VisualFormatType.CODE_VELOCITY,
                "confidence": 0.88,
                "inferred_by": "code_syntax_heuristics"
            }

        # Metric & Finance detection
        metric_keywords = ["arr", "mrr", "revenue", "conversion", "kpi", "growth", "$", "%", "quarterly", "roi", "valuation"]
        if sum(1 for kw in metric_keywords if kw in text) >= 2 or re.search(r"\$\d+[\d,]*", text):
            return {
                "format_type": VisualFormatType.METRIC_EXPLAINER,
                "confidence": 0.86,
                "inferred_by": "financial_metric_heuristics"
            }

        # Split comparison detection
        if " vs " in text or "versus" in text or "before and after" in text or "old way" in text:
            return {
                "format_type": VisualFormatType.SPLIT_COMPARISON,
                "confidence": 0.85,
                "inferred_by": "versus_comparison_heuristics"
            }

        # SaaS Feature Blitz detection
        saas_keywords = ["feature", "walkthrough", "product launch", "dashboard", "onboarding", "ui", "app demo"]
        if any(kw in text for kw in saas_keywords):
            return {
                "format_type": VisualFormatType.SAAS_FEATURE_BLITZ,
                "confidence": 0.82,
                "inferred_by": "product_feature_heuristics"
            }

        # Documentary B-Roll detection
        doc_keywords = ["story of", "history", "documentary", "archive", "the secret behind", "investigation"]
        if any(kw in text for kw in doc_keywords):
            return {
                "format_type": VisualFormatType.DOCUMENTARY_BROLL,
                "confidence": 0.80,
                "inferred_by": "narrative_documentary_heuristics"
            }

        # Default fallback: If video provided -> Human Educational; else Tweet Aura
        if source_video:
            return {
                "format_type": VisualFormatType.HUMAN_EDUCATIONAL,
                "confidence": 0.70,
                "inferred_by": "source_video_fallback"
            }

        return {
            "format_type": VisualFormatType.TWEET_AURA,
            "confidence": 0.70,
            "inferred_by": "default_social_fallback"
        }
