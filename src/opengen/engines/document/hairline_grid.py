"""
Hairline Vector Layout & Swiss Micro-Grid Builder for Engine 1 (Document Studio).
Replaces heavy black borders with 0.5pt / 0.35pt hairline precision in Typst and DOCX,
implementing Swiss typography rules and dot-leader index tables.
"""
from typing import List, Dict, Any, Optional
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls


class HairlineGridBuilder:
    """Utilities for constructing Swiss publication-grade hairline grids and tables."""

    @staticmethod
    def render_typst_table(
        columns: List[str],
        rows: List[List[str]],
        alignments: Optional[List[str]] = None,
        header_color: str = "#222222",
        divider_color: str = "#dddddd"
    ) -> str:
        """
        Emits Typst table syntax with Swiss 0.35pt muted hairline dividers
        and high-contrast header separation.
        """
        col_spec = ", ".join(["1fr"] * len(columns))
        align_spec = ""
        if alignments:
            align_rules = ", ".join([f"{idx}: {a}" for idx, a in enumerate(alignments)])
            align_spec = f"  align: (col, row) => if row == 0 {{ center }} else {{ ({align_rules}).at(col, default: left) }},\n"

        typst = (
            f"#table(\n"
            f"  columns: ({col_spec}),\n"
            f"  stroke: (x, y) => if y == 0 {{ (bottom: 0.8pt + rgb(\"{header_color}\")) }} else {{ (bottom: 0.35pt + rgb(\"{divider_color}\")) }},\n"
            f"  fill: (col, row) => if row == 0 {{ rgb(\"#f8fafc\") }} else {{ none }},\n"
            f"  inset: (x: 8pt, y: 7pt),\n"
            f"{align_spec}"
        )

        for col in columns:
            typst += f"  [#text(9pt, weight: \"bold\", fill: rgb(\"#475569\"))[{col}]],\n"

        for row in rows:
            for cell in row:
                typst += f"  [#text(9.5pt)[{cell}]],\n"

        typst += ")\n"
        return typst

    @staticmethod
    def render_dot_leader_table(items: List[Dict[str, str]]) -> str:
        """Emits Typst SKU or Financial dot-leader list with hairline horizontal lines."""
        typst = "#block(width: 100%)[\n"
        for item in items:
            name = item.get("name", "")
            val = item.get("value", "")
            typst += f"  #grid(columns: (auto, 1fr, auto), gutter: 6pt, [{name}], [#line(length: 100%, stroke: (paint: rgb(\"#cbd5e1\"), thickness: 0.35pt, dash: \"dotted\"))], [*{val}*])\n"
        typst += "]\n"
        return typst

    @classmethod
    def apply_docx_hairline_borders(cls, table, border_color: str = "CBD5E1", sz: str = "2"):
        """
        Applies ultra-fine 0.25pt/0.5pt Word OpenXML borders (sz='2' is 0.25pt, '4' is 0.5pt).
        Removes vertical borders and adds clean horizontal dividers.
        """
        tblPr = table._tbl.tblPr
        # Remove existing borders if present
        for child in list(tblPr):
            if child.tag.endswith("tblBorders"):
                tblPr.remove(child)

        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{border_color}"/>'
            f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{border_color}"/>'
            f'  <w:left w:val="none"/>'
            f'  <w:right w:val="none"/>'
            f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{border_color}"/>'
            f'  <w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
        tblPr.append(borders)
