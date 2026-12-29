"""
Engine Dispatcher.
Routes validated tool calls from the AI Orchestrator to the appropriate OpenGen engine,
executes generation, validates files on disk, and returns structured execution telemetry.
"""
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from opengen.client import OpenGenClient
from opengen.orchestrator.schemas import (
    DocumentToolArgs,
    PresentationToolArgs,
    ImageToolArgs,
    HandwritingToolArgs,
    MotionToolArgs,
    SocialToolArgs,
    AudioToolArgs,
    UIToolArgs,
    DiagramToolArgs,
    Model3DToolArgs,
    SpreadsheetToolArgs,
)
from opengen.orchestrator.validator import OutputValidator, ValidationResult

logger = logging.getLogger(__name__)


@dataclass
class ToolExecutionResult:
    tool_call_id: str
    tool_name: str
    success: bool
    engine: str
    files: List[Dict[str, Any]] = field(default_factory=list)
    message: str = ""
    error: Optional[str] = None
    execution_time_seconds: float = 0.0


class EngineDispatcher:
    """Dispatches tool calls to OpenGen engines with strict schema and disk validation."""

    def __init__(self, client: Optional[OpenGenClient] = None):
        self.client = client or OpenGenClient()

    def dispatch(self, tool_call_id: str, tool_name: str, arguments: Dict[str, Any]) -> ToolExecutionResult:
        logger.info(f"Dispatching tool '{tool_name}' (call_id: {tool_call_id}) with args: {arguments}")
        try:
            if tool_name == "generate_document":
                return self._execute_document(tool_call_id, arguments)
            elif tool_name == "generate_presentation":
                return self._execute_presentation(tool_call_id, arguments)
            elif tool_name == "generate_image":
                return self._execute_image(tool_call_id, arguments)
            elif tool_name == "generate_handwriting":
                return self._execute_handwriting(tool_call_id, arguments)
            elif tool_name == "generate_video":
                return self._execute_video(tool_call_id, arguments)
            elif tool_name in ["generate_reels", "generate_social_campaign"]:
                return self._execute_social(tool_call_id, arguments)
            elif tool_name == "generate_audio":
                return self._execute_audio(tool_call_id, arguments)
            elif tool_name == "generate_ui":
                return self._execute_ui(tool_call_id, arguments)
            elif tool_name == "generate_diagram":
                return self._execute_diagram(tool_call_id, arguments)
            elif tool_name == "generate_3d":
                return self._execute_3d(tool_call_id, arguments)
            elif tool_name == "generate_spreadsheet":
                return self._execute_spreadsheet(tool_call_id, arguments)
            elif tool_name == "generate_code":
                return self._execute_code(tool_call_id, arguments)
            else:
                return ToolExecutionResult(
                    tool_call_id=tool_call_id,
                    tool_name=tool_name,
                    success=False,
                    engine="unknown",
                    error=f"Unrecognized tool name: '{tool_name}'"
                )
        except Exception as e:
            logger.error(f"Execution failed for tool '{tool_name}': {e}", exc_info=True)
            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name=tool_name,
                success=False,
                engine=tool_name.replace("generate_", ""),
                error=str(e)
            )

    def _execute_document(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = DocumentToolArgs(**args)
        title = validated.title or f"Report on {validated.topic}"
        sections_data = [s.model_dump() for s in validated.sections] if validated.sections else None

        result = self.client.documents.create(
            title=title,
            sections=sections_data,
            document_type="report",
            enable_web_grounding=validated.enable_web_grounding,
        )

        files = []
        if result.docx_path:
            v_docx = OutputValidator.validate_file(result.docx_path)
            if v_docx.is_valid:
                files.append({"type": "docx", "path": result.docx_path, "size": v_docx.file_size_bytes})

        if result.pdf_path:
            v_pdf = OutputValidator.validate_file(result.pdf_path)
            if v_pdf.is_valid:
                files.append({"type": "pdf", "path": result.pdf_path, "size": v_pdf.file_size_bytes})

        if not files:
            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name="generate_document",
                success=False,
                engine="document",
                error="Document generation did not produce any valid files on disk."
            )

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name="generate_document",
            success=True,
            engine="document",
            files=files,
            message=f"Successfully generated document '{title}' with {len(files)} downloadable file(s)."
        )

    def _execute_presentation(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = PresentationToolArgs(**args)
        result = self.client.presentations.create(
            topic=validated.topic,
            slide_count=validated.slide_count,
            theme=validated.theme,
            source_materials=validated.source_materials,
            enable_web_grounding=validated.enable_web_grounding,
        )

        v_pptx = OutputValidator.validate_file(result.pptx_path)
        if not v_pptx.is_valid:
            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name="generate_presentation",
                success=False,
                engine="presentation",
                error=f"Presentation file validation failed: {v_pptx.error_message}"
            )

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name="generate_presentation",
            success=True,
            engine="presentation",
            files=[{"type": "pptx", "path": result.pptx_path, "size": v_pptx.file_size_bytes, "slides": result.slide_count}],
            message=f"Successfully generated {result.slide_count}-slide presentation on '{validated.topic}'."
        )

    def _execute_image(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = ImageToolArgs(**args)
        result = self.client.images.generate(
            prompt=validated.prompt,
            aspect_ratio=validated.aspect_ratio,
            style=validated.style,
            output_format=validated.output_format,
            provider=validated.provider,
            enable_web_grounding=validated.enable_web_grounding,
        )

        v_img = OutputValidator.validate_file(result.file_path)
        if not v_img.is_valid:
            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name="generate_image",
                success=False,
                engine="image",
                error=f"Image file validation failed: {v_img.error_message}"
            )

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name="generate_image",
            success=True,
            engine="image",
            files=[{"type": v_img.format_detected, "path": result.file_path, "size": v_img.file_size_bytes}],
            message=f"Successfully generated AI image ({result.width}x{result.height})."
        )

    def _execute_handwriting(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = HandwritingToolArgs(**args)
        result = self.client.handwriting.generate(
            text=validated.text,
            ruled_type=validated.ruled_type,
            pen_type=validated.pen_type,
            paper_mode=validated.paper_mode,
        )

        v_hw = OutputValidator.validate_file(result.file_path)
        if not v_hw.is_valid:
            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name="generate_handwriting",
                success=False,
                engine="handwriting",
                error=f"Handwriting file validation failed: {v_hw.error_message}"
            )

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name="generate_handwriting",
            success=True,
            engine="handwriting",
            files=[{"type": "pdf", "path": result.file_path, "size": v_hw.file_size_bytes, "pages": result.page_count}],
            message=f"Successfully rendered handwritten document ({result.page_count} page(s))."
        )

    def _execute_video(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = MotionToolArgs(**args)
        result = self.client.motion.create_ad(
            brief=validated.brief,
            duration=validated.duration,
            aspect_ratio=validated.aspect_ratio,
        )

        v_vid = OutputValidator.validate_file(result.file_path)
        if not v_vid.is_valid:
            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name="generate_video",
                success=False,
                engine="motion",
                error=f"Video file validation failed: {v_vid.error_message}"
            )

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name="generate_video",
            success=True,
            engine="motion",
            files=[{"type": "mp4", "path": result.file_path, "size": v_vid.file_size_bytes, "duration": result.duration}],
            message=f"Successfully rendered {result.duration}s video ({result.aspect_ratio})."
        )

    def _execute_social(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = SocialToolArgs(**args)
        res = self.client.social.generate_batch(
            content_dir=validated.content_dir,
            music_dir=validated.music_dir,
            count=validated.count,
            template=validated.template,
        )

        files = []
        for r in res.get("reels", []):
            v_path = r.get("video_path")
            if v_path and Path(v_path).exists():
                files.append({"type": "mp4", "path": v_path, "id": r.get("id"), "format": r.get("format_type")})

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name="generate_reels",
            success=True,
            engine="social",
            files=files,
            message=f"Successfully staged {len(files)} reels in {res.get('staging_dir')}."
        )

    def _execute_audio(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = AudioToolArgs(**args)
        result = self.client.audio.generate(
            text=validated.text,
            voice=validated.voice,
            apply_dsp_mastering=validated.apply_dsp_mastering,
            style=validated.style,
            audio_prompt_path=validated.audio_prompt_path,
        )
        v_aud = OutputValidator.validate_file(result.file_path)
        if not v_aud.is_valid:
            return ToolExecutionResult(
                tool_call_id=tool_call_id, tool_name="generate_audio",
                success=False, engine="audio", error=v_aud.error_message,
            )
        fb_note = f" (fallback: {result.fallback_reason})" if getattr(result, "is_fallback", False) else ""
        return ToolExecutionResult(
            tool_call_id=tool_call_id, tool_name="generate_audio", success=True, engine="audio",
            files=[{"type": Path(result.file_path).suffix.lstrip("."), "path": result.file_path, "size": v_aud.file_size_bytes, "is_fallback": getattr(result, "is_fallback", False)}],
            message=f"Synthesized voiceover audio{fb_note}.",
        )

    def _execute_ui(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = UIToolArgs(**args)
        cards = validated.cards or [{"title": "Status", "value": "Active", "description": validated.title}]
        result = self.client.ui.generate_bento_dashboard(
            title=validated.title, cards=cards, subtitle=validated.subtitle, brand_id=validated.brand_id,
        )
        v_ui = OutputValidator.validate_file(result.file_path) if result.file_path else None
        if not v_ui or not v_ui.is_valid:
            return ToolExecutionResult(
                tool_call_id=tool_call_id, tool_name="generate_ui",
                success=False, engine="ui", error="UI HTML generation failed validation.",
            )
        return ToolExecutionResult(
            tool_call_id=tool_call_id, tool_name="generate_ui", success=True, engine="ui",
            files=[{"type": "html", "path": result.file_path, "size": v_ui.file_size_bytes}],
            message=f"Successfully generated UI dashboard '{validated.title}'.",
        )

    def _execute_diagram(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = DiagramToolArgs(**args)
        from opengen.config import settings
        from opengen.engines.image.diagram_engine import DiagramEngine

        _, run_dir = settings.allocate_run_dir("image")
        out_svg = str(run_dir / "diagram.svg")
        nodes = list(validated.nodes or [])
        if len(nodes) <= 1 or all(n.get("label") in {"Input", "Processor", "Output"} for n in nodes):
            from opengen.search.enrichment import UniversalContextEnricher
            enriched = UniversalContextEnricher.enrich(validated.title, engine_target="diagram", enable_web_grounding=False)
            if enriched.diagram_nodes:
                nodes = enriched.diagram_nodes
        DiagramEngine.render_svg(
            nodes=nodes,
            diagram_type=validated.diagram_type,
            title=validated.title,
            design_world=validated.design_world,
            output_svg_path=out_svg,
        )
        v_diag = OutputValidator.validate_file(out_svg)
        return ToolExecutionResult(
            tool_call_id=tool_call_id, tool_name="generate_diagram",
            success=v_diag.is_valid, engine="image",
            files=[{"type": "svg", "path": out_svg, "size": v_diag.file_size_bytes}] if v_diag.is_valid else [],
            error=v_diag.error_message if not v_diag.is_valid else None,
            message=f"Rendered SVG diagram '{validated.title}'.",
        )

    def _execute_3d(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = Model3DToolArgs(**args)
        from opengen.config import settings
        from opengen.engines.image.model3d_adapter import Forma3DAdapter

        _, run_dir = settings.allocate_run_dir("image")
        ext = validated.export_format.lower().lstrip(".") or "glb"
        out_mesh = str(run_dir / f"model.{ext}")
        res = Forma3DAdapter.build_model(
            pipe_expr=validated.pipe_expr,
            output_path=out_mesh,
            export_format=ext,
        )
        mesh_path = res.get("file_path") or out_mesh
        actual_ext = Path(mesh_path).suffix.lstrip(".") or ext
        v_3d = OutputValidator.validate_file(mesh_path)
        return ToolExecutionResult(
            tool_call_id=tool_call_id, tool_name="generate_3d",
            success=v_3d.is_valid, engine="image",
            files=[{"type": actual_ext, "path": mesh_path, "size": v_3d.file_size_bytes}] if v_3d.is_valid else [],
            error=v_3d.error_message if not v_3d.is_valid else None,
            message=f"Generated 3D {actual_ext.upper()} asset via {res.get('backend', 'forma')}.",
        )

    def _execute_spreadsheet(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        validated = SpreadsheetToolArgs(**args)
        is_placeholder_rows = (
            not validated.sheets
            or (len(validated.sheets) == 1 and len(validated.sheets[0].get("rows") or []) <= 1 and any("Generated" in str(r) for r in (validated.sheets[0].get("rows") or [])))
        )
        if is_placeholder_rows:
            from opengen.engines.spreadsheet.engine import SpreadsheetEngine
            res = SpreadsheetEngine.plan_and_create(
                title=validated.title,
                prompt=validated.title,
                enable_web_grounding=validated.enable_web_grounding,
            )
        else:
            res = self.client.spreadsheets.create(title=validated.title, sheets=validated.sheets)
        v_ss = OutputValidator.validate_file(res["file_path"])
        return ToolExecutionResult(
            tool_call_id=tool_call_id, tool_name="generate_spreadsheet",
            success=v_ss.is_valid, engine="spreadsheet",
            files=[{"type": res["format"], "path": res["file_path"], "size": v_ss.file_size_bytes}] if v_ss.is_valid else [],
            error=v_ss.error_message if not v_ss.is_valid else None,
            message=f"Generated {res['format'].upper()} workbook '{validated.title}'.",
        )

    def _execute_code(self, tool_call_id: str, args: Dict[str, Any]) -> ToolExecutionResult:
        from opengen.config import settings
        from opengen.engines.code.engine import CodeEngine

        _, run_dir = settings.allocate_run_dir("code")
        engine = CodeEngine(allowed_root=run_dir)
        rel_path = str(args.get("path", "snippet.py"))
        lang = str(args.get("language", "python"))
        if args.get("diff_text"):
            res = engine.patch_file(rel_path, str(args["diff_text"]), language=lang)
        else:
            res = engine.write_file(rel_path, str(args.get("content", "")), language=lang)
        fp = res["file_path"]
        v_code = OutputValidator.validate_file(fp)
        return ToolExecutionResult(
            tool_call_id=tool_call_id, tool_name="generate_code",
            success=v_code.is_valid, engine="code",
            files=[{"type": lang, "path": fp, "size": v_code.file_size_bytes}] if v_code.is_valid else [],
            error=v_code.error_message if not v_code.is_valid else None,
            message=f"Wrote syntax-verified {lang} file '{rel_path}'.",
        )
