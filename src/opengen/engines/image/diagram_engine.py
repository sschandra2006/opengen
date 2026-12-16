"""
Editorial Branded Diagram Engine (diagram-design pattern).
Renders crisp, brand-bound SVG diagrams (flowchart, timeline, comparison)
on pure CPU in <5ms with zero diffusion or LLM token cost.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any, Dict, List, Optional

from opengen.engines.ui.design_worlds import get_design_world


class DiagramEngine:
    """Generates brand-styled standalone SVG diagrams from compact node specs."""

    @classmethod
    def render_svg(
        cls,
        nodes: List[Dict[str, str]],
        diagram_type: str = "flowchart",
        title: str = "System Architecture",
        design_world: str = "obsidian_fintech",
        output_svg_path: Optional[str] = None,
    ) -> str:
        pal = get_design_world(design_world)
        items = nodes or [{"label": "Input", "sub": "Raw Data"}, {"label": "Process", "sub": "Compiler"}, {"label": "Output", "sub": "Artifact"}]
        box_w, box_h, gap = 220, 88, 56
        pad_x, top_y = 48, 86
        width = max(560, pad_x * 2 + len(items) * box_w + max(0, len(items) - 1) * gap)
        height = 250 if diagram_type != "comparison" else 280

        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            f'<rect width="{width}" height="{height}" rx="16" fill="{pal["bg"]}"/>',
            f'<text x="{pad_x}" y="46" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="22" font-weight="700">{html.escape(title)}</text>',
        ]

        for idx, item in enumerate(items):
            x = pad_x + idx * (box_w + gap)
            lbl = html.escape(str(item.get("label", f"Step {idx + 1}"))[:26])
            sub = html.escape(str(item.get("sub", ""))[:32])
            stroke = pal["primary"] if idx == 0 else (pal["accent"] if idx == len(items) - 1 else pal["border"])
            parts.append(
                f'<rect x="{x}" y="{top_y}" width="{box_w}" height="{box_h}" rx="12" '
                f'fill="{pal["surface"]}" stroke="{stroke}" stroke-width="2"/>'
            )
            parts.append(f'<text x="{x + 18}" y="{top_y + 36}" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="16" font-weight="700">{lbl}</text>')
            if sub:
                parts.append(f'<text x="{x + 18}" y="{top_y + 62}" fill="{pal["muted"]}" font-family="{pal["body_font"]}, sans-serif" font-size="13">{sub}</text>')
            if idx < len(items) - 1 and diagram_type in {"flowchart", "timeline"}:
                ax1, ax2, ay = x + box_w + 8, x + box_w + gap - 8, top_y + box_h // 2
                parts.append(f'<line x1="{ax1}" y1="{ay}" x2="{ax2}" y2="{ay}" stroke="{pal["primary"]}" stroke-width="2.5"/>')
                parts.append(f'<polygon points="{ax2},{ay} {ax2 - 8},{ay - 5} {ax2 - 8},{ay + 5}" fill="{pal["primary"]}"/>')

        parts.append("</svg>")
        svg = "\n".join(parts)
        if output_svg_path:
            out = Path(output_svg_path).resolve()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(svg, encoding="utf-8")
        return svg
