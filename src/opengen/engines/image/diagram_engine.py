"""
Editorial Branded Diagram Engine (diagram-design pattern).
Renders crisp, brand-bound SVG diagrams (flowchart, timeline, comparison)
on pure CPU in <5ms with zero diffusion or LLM token cost.
"""
from __future__ import annotations

import html
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from opengen.engines.ui.design_worlds import get_design_world


class DiagramEngine:
    """Generates brand-styled multi-tier standalone SVG diagrams from compact node specs."""

    @staticmethod
    def _arrow_svg(x1: int, y1: int, x2: int, y2: int, color: str) -> List[str]:
        if x1 == x2:
            d = 1 if y2 >= y1 else -1
            return [
                f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2.5"/>',
                f'<polygon points="{x2},{y2} {x2 - 5},{y2 - 8 * d} {x2 + 5},{y2 - 8 * d}" fill="{color}"/>',
            ]
        return [
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2.5"/>',
            f'<polygon points="{x2},{y2} {x2 - 8},{y2 - 5} {x2 - 8},{y2 + 5}" fill="{color}"/>',
        ]

    @classmethod
    def _layout_nodes(cls, items: List[Dict[str, str]], diagram_type: str) -> Tuple[List[Tuple[int, int, int, int]], int, int]:
        pad_x, top_y = 48, 86
        if diagram_type in {"vertical_tree", "layered", "architecture"}:
            bw, bh, gap_y = 480, 92, 42
            coords = [(pad_x, top_y + i * (bh + gap_y), bw, bh) for i in range(len(items))]
            return coords, max(580, bw + pad_x * 2), top_y + len(items) * (bh + gap_y) + 28
        cols = 2 if diagram_type == "comparison" else min(4, max(1, len(items)))
        bw, bh, gx, gy = 250, 102, 52, 46
        coords = [(pad_x + (i % cols) * (bw + gx), top_y + (i // cols) * (bh + gy), bw, bh) for i in range(len(items))]
        rows = max(1, (len(items) + cols - 1) // cols)
        return coords, max(600, pad_x * 2 + cols * bw + (cols - 1) * gx), top_y + rows * bh + (rows - 1) * gy + 44

    @classmethod
    def _try_compile_d2(
        cls,
        items: List[Dict[str, str]],
        diagram_type: str,
        title: str,
        output_svg_path: Optional[str],
    ) -> Optional[str]:
        """Optional Terrastruct D2 compiler path when `d2` CLI binary is installed."""
        import subprocess
        import tempfile
        from opengen.hardware.bootstrap import ToolchainBootstrapper

        d2_bin = ToolchainBootstrapper.resolve_binary("d2")
        if not d2_bin:
            return None
        lines = [f"direction: {'down' if diagram_type == 'roadmap' else 'right'}", f'title: "{title}"']
        for idx, item in enumerate(items):
            lbl = str(item.get("label", f"Step {idx + 1}")).replace('"', "'")
            sub = str(item.get("sub", "")).replace('"', "'")[:60]
            text = f"{lbl}\\n{sub}" if sub else lbl
            lines.append(f'n{idx}: "{text}"')
        if diagram_type != "comparison":
            for idx in range(len(items) - 1):
                lines.append(f"n{idx} -> n{idx + 1}")
        try:
            with tempfile.TemporaryDirectory(prefix="opengen_d2_") as tmp_dir:
                in_path = Path(tmp_dir) / "diagram.d2"
                out_path = Path(output_svg_path).resolve() if output_svg_path else (Path(tmp_dir) / "diagram.svg")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                in_path.write_text("\n".join(lines), encoding="utf-8")
                res = subprocess.run([d2_bin, str(in_path), str(out_path)], capture_output=True, text=True, timeout=15)
                if res.returncode == 0 and out_path.exists():
                    return out_path.read_text(encoding="utf-8")
        except Exception:
            return None
        return None

    @classmethod
    def render_svg(
        cls,
        nodes: List[Dict[str, str]],
        diagram_type: str = "flowchart",
        title: str = "System Architecture",
        design_world: str = "obsidian_fintech",
        output_svg_path: Optional[str] = None,
    ) -> str:
        items = nodes or [{"label": "Input", "sub": "Raw Data"}, {"label": "Process", "sub": "Compiler"}, {"label": "Output", "sub": "Artifact"}]
        d2_svg = cls._try_compile_d2(items, diagram_type, title, output_svg_path)
        if d2_svg:
            return d2_svg
        pal = get_design_world(design_world)
        coords, width, height = cls._layout_nodes(items, diagram_type)
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            f'<rect width="{width}" height="{height}" rx="16" fill="{pal["bg"]}"/>',
            f'<text x="48" y="46" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="22" font-weight="700">{html.escape(title)}</text>',
        ]

        for idx, (item, (x, y, bw, bh)) in enumerate(zip(items, coords)):
            lbl = html.escape(str(item.get("label", f"Step {idx + 1}"))[:40])
            sub_lines = textwrap.wrap(str(item.get("sub", "")), width=54 if bw > 300 else 32)[:2]
            stroke = pal["primary"] if idx == 0 else (pal["accent"] if idx == len(items) - 1 else pal["border"])
            parts.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="12" fill="{pal["surface"]}" stroke="{stroke}" stroke-width="2"/>')
            parts.append(f'<text x="{x + 18}" y="{y + 34}" fill="{pal["text"]}" font-family="{pal["heading_font"]}, sans-serif" font-size="16" font-weight="700">{lbl}</text>')
            for l_i, line in enumerate(sub_lines):
                parts.append(f'<text x="{x + 18}" y="{y + 58 + l_i * 18}" fill="{pal["muted"]}" font-family="{pal["body_font"]}, sans-serif" font-size="13">{html.escape(line)}</text>')
            if idx < len(items) - 1 and diagram_type != "comparison":
                nx, ny, nw, _ = coords[idx + 1]
                if ny == y:
                    parts.extend(cls._arrow_svg(x + bw + 6, y + bh // 2, nx - 6, y + bh // 2, pal["primary"]))
                else:
                    parts.extend(cls._arrow_svg(x + bw // 2, y + bh + 6, nx + nw // 2, ny - 6, pal["primary"]))

        parts.append("</svg>")
        svg = "\n".join(parts)
        if output_svg_path:
            out = Path(output_svg_path).resolve()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(svg, encoding="utf-8")
        return svg
