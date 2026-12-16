"""
DM Conversion Funnel Generator (Ported from content-ai).
Synthesizes synchronized spoken CTAs, safe-zone visual pill overlays, caption copy,
and ManyChat/Zapier webhook JSON triggers for creator reels.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class DMFunnelPackage:
    """Complete conversion funnel payload mapped to an automated DM trigger."""

    keyword: str
    asset_name: str
    spoken_cta: str
    pill_text: str
    pill_overlay_box: Dict[str, Any]
    caption_first_line: str
    caption_full: str
    manychat_trigger: Dict[str, Any]


class DMFunnelGenerator:
    """Builds synchronized spoken, visual, caption, and webhook DM funnel assets."""

    KEYWORD_MAPPINGS: Dict[str, tuple[str, str]] = {
        "ai": ("PROMPT", "AI Systems & Workflow Vault"),
        "workflow": ("WORKFLOW", "Automated Workflow Blueprint"),
        "saas": ("SAAS", "SaaS Scaling Checklist"),
        "code": ("CODE", "Full Source Code & Boilerplate"),
        "template": ("TEMPLATE", "Editable Production Template Pack"),
        "growth": ("GROWTH", "Organic Reach Breakdown"),
        "hook": ("HOOKS", "Viral Hook Pattern Library"),
        "guide": ("GUIDE", "Step-by-Step Field Guide"),
    }

    def generate(
        self,
        topic: str,
        custom_keyword: Optional[str] = None,
        custom_asset: Optional[str] = None,
        free_delivery: bool = True,
        resource_base_url: str = "https://opengen.local/resources",
    ) -> DMFunnelPackage:
        chosen_keyword = (custom_keyword or "GUIDE").upper().strip()
        chosen_asset = custom_asset or "Complete Step-by-Step Guide"

        if not custom_keyword:
            low = topic.lower()
            for key, (kw, asset) in self.KEYWORD_MAPPINGS.items():
                if key in low:
                    chosen_keyword = kw
                    chosen_asset = custom_asset or asset
                    break

        free_suffix = ", completely free." if free_delivery else "."
        spoken_cta = f"Comment '{chosen_keyword}' and I'll send you the {chosen_asset}{free_suffix}"
        pill_text = f'Comment "{chosen_keyword}" for the {chosen_asset}'
        pill_overlay_box = {
            "x1": 140,
            "y1": 1330,
            "x2": 940,
            "y2": 1430,
            "bg_color_hex": "#FFE600",
            "text_color_hex": "#111111",
            "corner_radius": 24,
        }
        caption_first_line = f"Comment {chosen_keyword} and I'll DM you the {chosen_asset}."
        caption_full = (
            f"{caption_first_line}\n\n"
            f"What's inside:\n"
            f"- Full breakdown and reproducible assets\n"
            f"- Ready-to-run workflow configuration\n"
            f"- Editable source files included\n\n"
            f"Drop '{chosen_keyword}' in the comments so the workflow triggers automatically.\n"
            f"#workflow #automation #builder"
        )
        manychat_trigger = {
            "trigger_type": "COMMENT_KEYWORD",
            "match_rule": "CONTAINS_ANY_CASE",
            "trigger_keywords": [chosen_keyword, chosen_keyword.lower()],
            "dm_response_message": f"Here is the {chosen_asset} you requested: {resource_base_url.rstrip('/')}/{chosen_keyword.lower()}",
            "auto_reply_public_comments": [
                f"Sent the {chosen_asset} to your inbox.",
                f"Just DM'd you the {chosen_asset} link.",
            ],
        }
        return DMFunnelPackage(
            keyword=chosen_keyword,
            asset_name=chosen_asset,
            spoken_cta=spoken_cta,
            pill_text=pill_text,
            pill_overlay_box=pill_overlay_box,
            caption_first_line=caption_first_line,
            caption_full=caption_full,
            manychat_trigger=manychat_trigger,
        )
