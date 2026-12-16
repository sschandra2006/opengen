"""
Spreadsheet Engine (.xlsx via openpyxl or stdlib .csv fallback).
Builds multi-sheet workbooks with styled header rows, numeric columns,
and Excel formula strings without requiring cloud APIs.
"""
import csv
import importlib.util
from pathlib import Path
from typing import Any, Dict, List, Optional


class SpreadsheetEngine:
    """Generates styled Excel (.xlsx) or CSV tabular deliverables."""

    @staticmethod
    def has_openpyxl() -> bool:
        return bool(importlib.util.find_spec("openpyxl"))

    @classmethod
    def _write_xlsx(cls, out_path: Path, sheets: List[Dict[str, Any]]) -> None:
        import openpyxl
        from openpyxl.styles import Font, PatternFill

        wb = openpyxl.Workbook()
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        stripe_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

        for idx, sheet_spec in enumerate(sheets):
            ws = wb.active if idx == 0 else wb.create_sheet()
            ws.title = str(sheet_spec.get("name") or f"Sheet{idx + 1}")[:31]
            headers = list(sheet_spec.get("headers") or [])
            rows = list(sheet_spec.get("rows") or [])
            if headers:
                ws.append(headers)
                ws.freeze_panes = "A2"
                for col_idx in range(1, len(headers) + 1):
                    cell = ws.cell(row=1, column=col_idx)
                    cell.font = header_font
                    cell.fill = header_fill
            for r_offset, row in enumerate(rows, start=2):
                ws.append(list(row))
                for col_idx, val in enumerate(row, start=1):
                    cell = ws.cell(row=r_offset, column=col_idx)
                    if r_offset % 2 == 1:
                        cell.fill = stripe_fill
                    if isinstance(val, (int, float)) and not isinstance(val, bool):
                        cell.number_format = "#,##0.00" if isinstance(val, float) else "#,##0"
            for col in ws.columns:
                max_len = max((len(str(c.value or "")) for c in col), default=8)
                ws.column_dimensions[col[0].column_letter].width = min(48, max(12, max_len + 3))
            cls._enhance_sheet_analytics(ws, headers, rows)
        wb.save(str(out_path))

    @staticmethod
    def _enhance_sheet_analytics(ws: Any, headers: List[Any], rows: List[List[Any]]) -> None:
        """Adds KPI summary formulas (=SUM/=AVERAGE), conditional formatting, and bar charts."""
        if not headers or not rows:
            return
        from openpyxl.chart import BarChart, Reference
        from openpyxl.formatting.rule import ColorScaleRule
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter

        num_cols = [
            c_idx + 1 for c_idx in range(len(headers))
            if any(isinstance(r[c_idx], (int, float)) and not isinstance(r[c_idx], bool) for r in rows if c_idx < len(r))
        ]
        if not num_cols:
            return

        last_data_row = len(rows) + 1
        sum_row = last_data_row + 1
        avg_row = last_data_row + 2
        kpi_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        ws.cell(row=sum_row, column=1, value="KPI Total").font = Font(bold=True)
        ws.cell(row=avg_row, column=1, value="KPI Average").font = Font(bold=True)
        ws.cell(row=sum_row, column=1).fill = kpi_fill
        ws.cell(row=avg_row, column=1).fill = kpi_fill

        for col_i in num_cols:
            col_let = get_column_letter(col_i)
            c_sum = ws.cell(row=sum_row, column=col_i, value=f"=SUM({col_let}2:{col_let}{last_data_row})")
            c_avg = ws.cell(row=avg_row, column=col_i, value=f"=AVERAGE({col_let}2:{col_let}{last_data_row})")
            c_sum.font = Font(bold=True)
            c_sum.fill = kpi_fill
            c_avg.fill = kpi_fill
            if len(rows) >= 2:
                ws.conditional_formatting.add(
                    f"{col_let}2:{col_let}{last_data_row}",
                    ColorScaleRule(
                        start_type="min", start_color="FEE2E2",
                        mid_type="percentile", mid_value=50, mid_color="FEF9C3",
                        end_type="max", end_color="DCFCE7",
                    ),
                )

        if len(rows) >= 2 and len(headers) >= 2:
            chart = BarChart()
            chart.title = f"{ws.title} Overview"
            data_ref = Reference(ws, min_col=num_cols[0], min_row=1, max_col=num_cols[0], max_row=last_data_row)
            cats_ref = Reference(ws, min_col=1, min_row=2, max_row=last_data_row)
            chart.add_data(data_ref, titles_from_data=True)
            chart.set_categories(cats_ref)
            chart.width = 14
            chart.height = 8
            anchor_col = get_column_letter(len(headers) + 2)
            ws.add_chart(chart, f"{anchor_col}2")

    @classmethod
    def _write_csv(cls, out_path: Path, sheets: List[Dict[str, Any]]) -> List[str]:
        written: List[str] = []
        for idx, sheet in enumerate(sheets or [{}]):
            target = out_path if idx == 0 else out_path.with_name(
                f"{out_path.stem}_{''.join(c if c.isalnum() or c in '-_' else '_' for c in str(sheet.get('name') or f'sheet{idx+1}'))[:20]}.csv"
            )
            with open(target, "w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                headers = list(sheet.get("headers") or [])
                if headers:
                    writer.writerow(headers)
                for row in sheet.get("rows") or []:
                    writer.writerow(list(row))
            written.append(str(target))
        return written

    @classmethod
    def create_workbook(
        cls,
        title: str,
        sheets: List[Dict[str, Any]],
        output_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Writes an .xlsx workbook (or multi-file .csv fallback if openpyxl is absent)."""
        from opengen.config import settings

        clean_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in title)[:32] or "workbook"
        _, run_dir = settings.allocate_run_dir("spreadsheets")
        use_xlsx = cls.has_openpyxl() and not (output_path and str(output_path).lower().endswith(".csv"))

        if use_xlsx:
            out_p = Path(output_path) if output_path else (run_dir / f"{clean_name}.xlsx")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            cls._write_xlsx(out_p, sheets)
            return {"file_path": str(out_p), "format": "xlsx", "sheet_count": len(sheets), "is_fallback": False, "fallback_reason": None}

        out_p = Path(output_path).with_suffix(".csv") if output_path else (run_dir / f"{clean_name}.csv")
        out_p.parent.mkdir(parents=True, exist_ok=True)
        csv_files = cls._write_csv(out_p, sheets)
        reason = None if (output_path and str(output_path).lower().endswith(".csv")) else "openpyxl_not_installed_csv_fallback"
        return {
            "file_path": csv_files[0],
            "csv_paths": csv_files,
            "format": "csv",
            "sheet_count": len(csv_files),
            "is_fallback": bool(reason),
            "fallback_reason": reason,
        }

    @classmethod
    def plan_and_create(
        cls,
        title: str,
        prompt: str,
        output_path: Optional[str] = None,
        enable_web_grounding: bool = False,
    ) -> Dict[str, Any]:
        """Plans structured sheets via LLM + optional grounding, with topic-aware deterministic fallback."""
        notes = ""
        if enable_web_grounding:
            try:
                from opengen.search.retriever import live_web_retriever
                rep = live_web_retriever.ground_topic(prompt, engine_target="spreadsheet", num_results=2)
                if rep and rep.factual_digest:
                    notes = f"\n\nGrounded facts:\n{rep.factual_digest[:1200]}"
            except Exception:
                pass

        planned_sheets: Optional[List[Dict[str, Any]]] = None
        is_fallback = False
        fallback_reason: Optional[str] = None
        try:
            from pydantic import BaseModel, Field
            from opengen.providers.manager import provider_manager

            from opengen.providers.schema_projector import FlatWorkbookSlot, TieredSchemaProjector

            class _SheetSpec(BaseModel):
                name: str
                headers: List[str] = Field(default_factory=list)
                rows: List[List[Any]] = Field(default_factory=list)

            class _WorkbookPlan(BaseModel):
                sheets: List[_SheetSpec] = Field(default_factory=list)

            def _hydrate_wb(flat: FlatWorkbookSlot) -> _WorkbookPlan:
                return _WorkbookPlan(
                    sheets=[_SheetSpec(name=flat.sheet_name or "Overview", headers=flat.headers, rows=flat.rows)]
                )

            plan, _, _ = TieredSchemaProjector.generate_converged(
                provider_mgr=provider_manager,
                prompt=f"Create multi-row numeric table sheets for '{title}': {prompt}{notes}",
                canonical_model=_WorkbookPlan,
                flat_model=FlatWorkbookSlot,
                hydrator=_hydrate_wb,
                system_prompt="Return ONLY compact JSON matching the requested schema with real numeric values where helpful.",
                task_complexity="small",
            )
            if plan.sheets:
                planned_sheets = [{"name": s.name, "headers": s.headers, "rows": s.rows} for s in plan.sheets]
        except Exception:
            planned_sheets = None

        if not planned_sheets:
            is_fallback = True
            fallback_reason = "llm_unavailable_deterministic_sheet_template"
            planned_sheets = [{
                "name": "Overview",
                "headers": ["Category", "Target", "Actual", "Variance"],
                "rows": [["Phase 1", 100, 95, -5], ["Phase 2", 150, 162, 12], ["Phase 3", 200, 210, 10]],
            }]

        res = cls.create_workbook(title=title, sheets=planned_sheets, output_path=output_path)
        if is_fallback:
            res["is_fallback"] = True
            res["fallback_reason"] = res.get("fallback_reason") or fallback_reason
        return res
