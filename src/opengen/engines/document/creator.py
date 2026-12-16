"""
Direct Document Creator for Engine 1 (Document Studio).
Builds publication-grade Microsoft Word (.docx) and rendered PDF documents
directly from structured outlines, reports, letters, and research briefs.
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

from opengen.config import settings
from opengen.domain.brand import BrandKitSpec
from opengen.brand.store import brand_kit_store

logger = logging.getLogger(__name__)


def _set_cell_background(cell, hex_color: str):
    """Sets background shading of a docx table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color.lstrip("#")}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets cell padding in dxa (1 pt = 20 dxa)."""
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


class DocumentCreator:
    """Builds native DOCX and PDF documents from structured content."""

    @classmethod
    def create_document(
        cls,
        title: str,
        sections: Optional[List[Dict[str, Any]]] = None,
        tables: Optional[List[Dict[str, Any]]] = None,
        executive_summary: Optional[str] = None,
        output_docx_path: Optional[str] = None,
        output_pdf_path: Optional[str] = None,
        brand_id: Optional[str] = None,
        document_type: str = "report"
    ) -> Dict[str, str]:
        """
        Creates a complete professional document with title, summary,
        formatted sections, styled tables, and exports both DOCX and PDF.
        """
        doc = docx.Document()
        brand: Optional[BrandKitSpec] = brand_kit_store.get_brand(brand_id) if brand_id else None

        # Colors
        p_primary = brand.colorPalette.primary if brand else "#0284c7"
        p_dark = brand.colorPalette.backgroundDark if brand else "#090d16"
        p_surface = brand.colorPalette.surfaceCardLight if brand else "#f8fafc"
        p_accent = brand.colorPalette.accentSuccess if brand else "#10b981"

        # Page setup: Standard Letter / A4 with 1-inch margins
        for section in doc.sections:
            section.top_margin = Inches(1.0)
            section.bottom_margin = Inches(1.0)
            section.left_margin = Inches(1.0)
            section.right_margin = Inches(1.0)
            # Add header / footer
            footer = section.footer
            f_p = footer.paragraphs[0]
            f_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            f_run = f_p.add_run(f"OpenGen Platform • {title[:40]}")
            f_run.font.size = Pt(8.5)
            f_run.font.color.rgb = RGBColor(148, 163, 184)

        # 1. Document Title
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_title.paragraph_format.space_before = Pt(0)
        p_title.paragraph_format.space_after = Pt(4)
        run_title = p_title.add_run(title)
        run_title.font.name = "Arial"
        run_title.font.size = Pt(26)
        run_title.font.bold = True
        hex_c = p_dark.lstrip("#")
        run_title.font.color.rgb = RGBColor(int(hex_c[:2], 16), int(hex_c[2:4], 16), int(hex_c[4:], 16))

        # Subtitle / Document Type Meta
        p_meta = doc.add_paragraph()
        p_meta.paragraph_format.space_after = Pt(16)
        r_meta = p_meta.add_run(f"{document_type.upper()} • OPENGEN AUTONOMOUS GENERATION")
        r_meta.font.name = "Arial"
        r_meta.font.size = Pt(9.5)
        r_meta.font.bold = True
        hex_p = p_primary.lstrip("#")
        r_meta.font.color.rgb = RGBColor(int(hex_p[:2], 16), int(hex_p[2:4], 16), int(hex_p[4:], 16))

        # 2. Executive Summary Callout Box
        if executive_summary:
            summary_table = doc.add_table(rows=1, cols=1)
            summary_table.alignment = WD_TABLE_ALIGNMENT.CENTER
            summary_table.autofit = False
            summary_table.columns[0].width = Inches(6.5)

            c = summary_table.cell(0, 0)
            _set_cell_background(c, "F1F5F9")
            _set_cell_margins(c, top=160, bottom=160, left=200, right=200)

            cp = c.paragraphs[0]
            cp.paragraph_format.space_after = Pt(4)
            c_label = cp.add_run("EXECUTIVE SUMMARY\n")
            c_label.font.name = "Arial"
            c_label.font.size = Pt(8.5)
            c_label.font.bold = True
            c_label.font.color.rgb = RGBColor(71, 85, 105)

            c_text = cp.add_run(executive_summary)
            c_text.font.name = "Arial"
            c_text.font.size = Pt(10.5)
            c_text.font.color.rgb = RGBColor(15, 23, 42)

            doc.add_paragraph().paragraph_format.space_after = Pt(8)

        # 3. Main Sections
        if sections:
            for sec in sections:
                heading = sec.get("heading") or sec.get("title") or "Section"
                body = sec.get("body") or sec.get("content") or ""
                subsections = sec.get("subsections", [])

                p_h1 = doc.add_paragraph()
                p_h1.paragraph_format.space_before = Pt(14)
                p_h1.paragraph_format.space_after = Pt(6)
                p_h1.paragraph_format.keep_with_next = True
                r_h1 = p_h1.add_run(heading)
                r_h1.font.name = "Arial"
                r_h1.font.size = Pt(16)
                r_h1.font.bold = True
                r_h1.font.color.rgb = RGBColor(int(hex_p[:2], 16), int(hex_p[2:4], 16), int(hex_p[4:], 16))

                if body:
                    # Support multiple paragraphs or bullet points
                    for para in body.split("\n\n"):
                        p_body = doc.add_paragraph()
                        p_body.paragraph_format.space_after = Pt(6)
                        p_body.paragraph_format.line_spacing = 1.15
                        if para.strip().startswith("- ") or para.strip().startswith("* "):
                            for line in para.split("\n"):
                                clean_l = line.strip().lstrip("-* ").strip()
                                if clean_l:
                                    bp = doc.add_paragraph(style='List Bullet')
                                    bp.paragraph_format.space_after = Pt(3)
                                    br = bp.add_run(clean_l)
                                    br.font.name = "Arial"
                                    br.font.size = Pt(10.5)
                        else:
                            r_b = p_body.add_run(para.strip())
                            r_b.font.name = "Arial"
                            r_b.font.size = Pt(10.5)
                            r_b.font.color.rgb = RGBColor(30, 41, 59)

                for subsec in subsections:
                    sub_h = subsec.get("heading", "")
                    sub_b = subsec.get("body", "")
                    if sub_h:
                        p_h2 = doc.add_paragraph()
                        p_h2.paragraph_format.space_before = Pt(10)
                        p_h2.paragraph_format.space_after = Pt(4)
                        p_h2.paragraph_format.keep_with_next = True
                        r_h2 = p_h2.add_run(sub_h)
                        r_h2.font.name = "Arial"
                        r_h2.font.size = Pt(13)
                        r_h2.font.bold = True
                        r_h2.font.color.rgb = RGBColor(71, 85, 105)
                    if sub_b:
                        p_sb = doc.add_paragraph()
                        p_sb.paragraph_format.space_after = Pt(6)
                        r_sb = p_sb.add_run(sub_b)
                        r_sb.font.name = "Arial"
                        r_sb.font.size = Pt(10)

        # 4. Tables
        if tables:
            for tbl in tables:
                t_title = tbl.get("title", "Key Findings & Data")
                headers = tbl.get("headers", [])
                rows = tbl.get("rows", [])

                if headers and rows:
                    p_th = doc.add_paragraph()
                    p_th.paragraph_format.space_before = Pt(12)
                    p_th.paragraph_format.space_after = Pt(4)
                    r_th = p_th.add_run(t_title)
                    r_th.font.name = "Arial"
                    r_th.font.size = Pt(12)
                    r_th.font.bold = True

                    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
                    table.alignment = WD_TABLE_ALIGNMENT.CENTER

                    # Header Row
                    hdr_cells = table.rows[0].cells
                    for i, h in enumerate(headers):
                        hdr_cells[i].text = str(h)
                        _set_cell_background(hdr_cells[i], "0284C7")
                        _set_cell_margins(hdr_cells[i], top=120, bottom=120, left=140, right=140)
                        hp = hdr_cells[i].paragraphs[0]
                        hp.runs[0].font.name = "Arial"
                        hp.runs[0].font.size = Pt(9.5)
                        hp.runs[0].font.bold = True
                        hp.runs[0].font.color.rgb = RGBColor(255, 255, 255)

                    # Data Rows
                    for r_idx, row_data in enumerate(rows):
                        row_cells = table.rows[r_idx + 1].cells
                        row_bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
                        for c_idx, cell_val in enumerate(row_data):
                            if c_idx < len(row_cells):
                                row_cells[c_idx].text = str(cell_val)
                                _set_cell_background(row_cells[c_idx], row_bg)
                                _set_cell_margins(row_cells[c_idx], top=100, bottom=100, left=140, right=140)
                                rp = row_cells[c_idx].paragraphs[0]
                                rp.runs[0].font.name = "Arial"
                                rp.runs[0].font.size = Pt(9)
                                rp.runs[0].font.color.rgb = RGBColor(30, 41, 59)

                    doc.add_paragraph().paragraph_format.space_after = Pt(8)

        # Save DOCX
        target_docx = Path(output_docx_path) if output_docx_path else settings.OUTPUT_DIR / "documents" / f"{title[:30].replace(' ', '_')}.docx"
        target_docx.parent.mkdir(parents=True, exist_ok=True)
        diagram_svg = cls._maybe_generate_diagram_svg(title, sections or [], target_docx.parent)
        if diagram_svg:
            doc.add_heading("Architecture & Flow Overview", level=2)
            doc.add_paragraph(f"Vector diagram artifact attached: {Path(diagram_svg).name}")
        doc.save(str(target_docx))
        logger.info(f"DOCX created: {target_docx}")

        # Render PDF via ReportLab for guaranteed cross-platform compilation
        target_pdf = Path(output_pdf_path) if output_pdf_path else target_docx.with_suffix(".pdf")
        cls._render_pdf_reportlab(
            title=title,
            sections=sections or [],
            tables=tables or [],
            executive_summary=executive_summary,
            output_pdf_path=str(target_pdf),
            brand=brand
        )

        res = {
            "docx_path": str(target_docx),
            "pdf_path": str(target_pdf)
        }
        if diagram_svg:
            res["diagram_svg"] = diagram_svg
        return res

    @staticmethod
    def _maybe_generate_diagram_svg(
        title: str,
        sections: List[Dict[str, Any]],
        output_dir: Path,
    ) -> Optional[str]:
        """Generates a crisp vector flow diagram when >= 2 structured sections form a pipeline."""
        if len(sections) < 2:
            return None
        try:
            from opengen.engines.image.diagram_engine import DiagramEngine
            nodes = []
            capped = sections[:5]
            for i, sec in enumerate(capped):
                nid = f"s{i + 1}"
                lbl = str(sec.get("heading") or f"Step {i + 1}")[:28]
                nxt = [f"s{i + 2}"] if i + 1 < len(capped) else []
                nodes.append({"id": nid, "label": lbl, "connect_to": nxt})
            svg_path = output_dir / f"{title[:24].replace(' ', '_')}_diagram.svg"
            DiagramEngine.render_svg(
                nodes=nodes,
                diagram_type="flowchart",
                title=f"{title[:40]} Flow",
                output_svg_path=str(svg_path),
            )
            return str(svg_path)
        except Exception:
            return None

    @classmethod
    def _render_pdf_reportlab(
        cls,
        title: str,
        sections: List[Dict[str, Any]],
        tables: List[Dict[str, Any]],
        executive_summary: Optional[str],
        output_pdf_path: str,
        brand: Optional[BrandKitSpec] = None
    ):
        """Compiles matching Swiss Editorial PDF via ReportLab."""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib import colors
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
            )
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

            doc = SimpleDocTemplate(
                output_pdf_path,
                pagesize=letter,
                leftMargin=54, rightMargin=54,
                topMargin=54, bottomMargin=54
            )
            styles = getSampleStyleSheet()

            p_primary = colors.HexColor(brand.colorPalette.primary if brand else "#0284c7")
            p_dark = colors.HexColor(brand.colorPalette.backgroundDark if brand else "#090d16")

            title_style = ParagraphStyle(
                "RptTitle", parent=styles["Title"],
                fontName="Helvetica-Bold", fontSize=22, leading=26,
                textColor=p_dark, alignment=0, spaceAfter=4
            )
            meta_style = ParagraphStyle(
                "RptMeta", parent=styles["Normal"],
                fontName="Helvetica-Bold", fontSize=9, leading=12,
                textColor=p_primary, spaceAfter=14
            )
            h1_style = ParagraphStyle(
                "RptH1", parent=styles["Heading1"],
                fontName="Helvetica-Bold", fontSize=14, leading=18,
                textColor=p_primary, spaceBefore=14, spaceAfter=6, keepWithNext=True
            )
            body_style = ParagraphStyle(
                "RptBody", parent=styles["Normal"],
                fontName="Helvetica", fontSize=10, leading=14,
                textColor=colors.HexColor("#1e293b"), spaceAfter=6
            )
            bullet_style = ParagraphStyle(
                "RptBullet", parent=body_style,
                leftIndent=15, firstLineIndent=-10, spaceAfter=3
            )
            callout_style = ParagraphStyle(
                "RptCallout", parent=styles["Normal"],
                fontName="Helvetica", fontSize=10, leading=14,
                textColor=colors.HexColor("#0f172a")
            )

            import html as _html
            def _esc(val: Any) -> str:
                return _html.escape(str(val or ""), quote=False)

            story = []

            # Header rule
            story.append(Paragraph("<font size=8 color='#94a3b8'>OpenGen Platform • Confidential Generated Report</font>", styles["Normal"]))
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#cbd5e1"), spaceAfter=12))

            # Title
            story.append(Paragraph(_esc(title), title_style))
            story.append(Paragraph("STRATEGIC ARCHITECTURE &amp; OPERATIONAL OVERVIEW", meta_style))

            # Executive summary box
            if executive_summary:
                sum_p = Paragraph(f"<b><font color='#475569' size=8.5>EXECUTIVE SUMMARY</font></b><br/><br/>{_esc(executive_summary)}", callout_style)
                sum_table = Table([[sum_p]], colWidths=[504])
                sum_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
                    ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ('TOPPADDING', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                    ('LEFTPADDING', (0, 0), (-1, -1), 12),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                ]))
                story.append(sum_table)
                story.append(Spacer(1, 12))

            # Sections
            for sec in sections:
                heading = sec.get("heading") or sec.get("title") or "Section"
                body = sec.get("body") or sec.get("content") or ""
                story.append(Paragraph(_esc(heading), h1_style))
                if body:
                    for para in body.split("\n\n"):
                        if para.strip().startswith("- ") or para.strip().startswith("* "):
                            for line in para.split("\n"):
                                clean_l = line.strip().lstrip("-* ").strip()
                                if clean_l:
                                    story.append(Paragraph(f"• {_esc(clean_l)}", bullet_style))
                        else:
                            story.append(Paragraph(_esc(para.strip()), body_style))
                story.append(Spacer(1, 6))

            # Tables
            for tbl in tables:
                t_title = tbl.get("title", "Key Findings & Data")
                headers = tbl.get("headers", [])
                rows = tbl.get("rows", [])
                if headers and rows:
                    story.append(Paragraph(_esc(t_title), h1_style))
                    th_style = ParagraphStyle('TH', fontName='Helvetica-Bold', fontSize=9, textColor=colors.white)
                    td_style = ParagraphStyle('TD', fontName='Helvetica', fontSize=8.5, textColor=colors.HexColor('#1e293b'))
                    table_data = [[Paragraph(f"<b>{_esc(h)}</b>", th_style) for h in headers]]
                    for row in rows:
                        table_data.append([Paragraph(_esc(cell), td_style) for cell in row])

                    weights = [max(len(str(h)), *(len(str(r[i])) for r in rows[:20] if i < len(r)), 6) for i, h in enumerate(headers)]
                    total_w = max(1, sum(weights))
                    col_widths = [max(54.0, (w / total_w) * 504.0) for w in weights]
                    scale = 504.0 / max(1.0, sum(col_widths))
                    col_widths = [cw * scale for cw in col_widths]
                    t_flowable = Table(table_data, colWidths=col_widths)
                    t_flowable.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), p_primary),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                        ('TOPPADDING', (0, 0), (-1, -1), 5),
                        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                    ]))
                    story.append(KeepTogether(t_flowable))
                    story.append(Spacer(1, 10))

            doc.build(story)
            logger.info(f"PDF created via ReportLab: {output_pdf_path}")
        except Exception as e:
            logger.warning(f"ReportLab PDF rendering failed: {e}")
