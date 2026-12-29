"""
Model Context Protocol (MCP) Server for OpenGen.
Exposes OpenGen MCP tools across all studios (document, presentation, image,
diagram, handwriting, motion, social, audio, ui, spreadsheet, model3d) over stdio or SSE.
"""
import sys
import json
import logging
from typing import List, Dict, Any, Optional

from opengen.client import OpenGenClient
from opengen.config import settings

logger = logging.getLogger(__name__)

# Initialize shared SDK client instance
client = OpenGenClient()

_HAS_FASTMCP = False
mcp = None


def _init_fastmcp():
    """Lazy-initializes FastMCP/MCPServer only when OPENGEN_USE_FASTMCP=1."""
    global _HAS_FASTMCP, mcp
    if mcp is not None:
        return mcp
    try:
        try:
            from mcp.server.mcpserver import MCPServer
            mcp = MCPServer("OpenGen", description="Self-Hostable AI Multi-Modal Generation Framework")
        except (ImportError, ModuleNotFoundError):
            from mcp.server.fastmcp import FastMCP
            mcp = FastMCP("OpenGen", description="Self-Hostable AI Multi-Modal Generation Framework")
        _HAS_FASTMCP = True
        for name, fn in MCP_TOOLS.items():
            mcp.tool(name=name, description=fn.__doc__ or "")(fn)
    except Exception as mcp_init_err:
        logger.warning(f"MCP official library not initialized ({mcp_init_err}).")
        _HAS_FASTMCP = False
        mcp = None
    return mcp


# -------------------------------------------------------------------------
# Tool Functions Implementation (Shared across FastMCP and stdio JSON-RPC)
# -------------------------------------------------------------------------

def tool_create_document(
    content_json: str,
    output_format: str = "both",
    title: str = "Document"
) -> Dict[str, Any]:
    """Creates a fresh document from structured content or JSON into an isolated run directory."""
    try:
        data = json.loads(content_json) if isinstance(content_json, str) else content_json
    except Exception:
        data = {"title": title, "content": content_json}

    sections = None
    if isinstance(data, dict):
        if "sections" in data and isinstance(data["sections"], list):
            sections = data["sections"]
        elif "content" in data and data["content"]:
            sections = [{"heading": "Executive Summary", "content": str(data["content"])}]

    res = client.documents.create(
        title=str(data.get("title", title)) if isinstance(data, dict) else title,
        sections=sections
    )

    return {
        "job_id": res.job_id,
        "docx_path": res.docx_path,
        "pdf_path": res.pdf_path,
        "page_count": res.page_count,
        "cost_usd": res.cost_usd,
        "status": "success"
    }


def tool_orchestrate_generation(
    prompt: str
) -> Dict[str, Any]:
    """
    Autonomous universal multi-engine generation from natural language prompt.
    Selects, executes, and coordinates Document, Presentation, Image, Handwriting, and Video engines,
    validates output files on disk, and returns verified file artifacts.
    """
    from opengen.orchestrator import ai_orchestrator
    result = ai_orchestrator.chat(prompt)
    return {
        "status": "success" if result.success else "failed",
        "prompt": prompt,
        "response": result.response_text,
        "artifacts": [
            {
                "engine": a.engine,
                "file_type": a.file_type,
                "file_path": a.file_path,
                "file_size_bytes": a.file_size_bytes
            }
            for a in result.artifacts
        ],
        "latency_seconds": result.total_execution_time_seconds
    }


def tool_template_to_document(
    template_file: str,
    reference_files: Optional[List[str]] = None,
    instruction: str = ""
) -> Dict[str, Any]:
    """Preserves Word template and populates reference facts."""
    res = client.documents.populate(
        template=template_file,
        references=reference_files or [],
        instruction=instruction
    )
    return {
        "status": "completed",
        "docx_path": res.docx_path,
        "pdf_path": res.pdf_path,
        "cost_usd": res.cost_usd
    }


def tool_analyze_reference(file_path: str) -> Dict[str, Any]:
    """Extracts factual knowledge, key-value fields and tables from reference file."""
    return client.documents.analyze_reference(file_path)


def tool_create_presentation(
    topic: str,
    slide_count: int = 8,
    theme: str = "modern_corporate"
) -> Dict[str, Any]:
    """Generates a 100% native, editable Microsoft PowerPoint presentation with charts and cards."""
    res = client.presentations.create(
        topic=topic,
        slide_count=slide_count,
        theme=theme
    )
    return {
        "pptx_path": res.pptx_path,
        "slide_count": res.slide_count,
        "slides": res.slides,
        "cost_usd": res.cost_usd,
        "editability": "100% Native Shapes & Charts"
    }


def tool_template_to_presentation(
    template_pptx: str,
    content_json: str
) -> Dict[str, Any]:
    """Binds content to PowerPoint presentation."""
    # Build presentation using client
    res = client.presentations.create(
        topic=f"Presentation from template {template_pptx}",
        slide_count=6,
        source_materials=content_json
    )
    return {
        "pptx_path": res.pptx_path,
        "status": "completed"
    }


def tool_generate_image(
    prompt: str,
    aspect_ratio: str = "1:1",
    style: str = "photorealistic",
    provider: str = "flux",
    model: Optional[str] = None,
    enable_web_grounding: Optional[bool] = None,
    images: Optional[Any] = None,
    **kwargs: Any
) -> Dict[str, Any]:
    """
    [OpenGen Engine C] Generates raster (FLUX/ComfyUI/Diffusers/Public) or vector SVG assets.
    NOTE: Text LLMs (Qwen, LLaMA, Nemotron, DeepSeek) cannot generate pixels directly;
    OpenGen routes automatically to real diffusion or vector backends.
    """
    from opengen.engines.image.engine import sanitize_image_provider

    raw_prov = provider or model or "flux"
    out_format = "svg" if style.lower() == "vector" else "png"
    target_provider = sanitize_image_provider(raw_prov, output_format=out_format)

    res = client.images.generate(
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        style=style,
        output_format=out_format,
        provider=target_provider,
        enable_web_grounding=enable_web_grounding,
    )
    return {
        "image_uri": res.file_path,
        "mime_type": res.mime_type,
        "width": res.width,
        "height": res.height,
        "cost_usd": res.cost_usd,
        "is_vector": res.is_vector,
        "is_fallback": res.is_fallback,
        "fallback_reason": res.fallback_reason,
    }


def tool_edit_image(
    image_path: str,
    instruction: str,
    mask_path: str = ""
) -> Dict[str, Any]:
    """Edits or produces variations of an existing image."""
    res = client.images.edit(
        image_path=image_path,
        instruction=instruction,
        mask_path=mask_path or None,
    )
    return {
        "edited_image_uri": res.file_path,
        "cost_usd": res.cost_usd
    }


def tool_generate_handwriting(
    text: str,
    paper_mode: str = "direct_print_transparent",
    ruled_type: str = "college_ruled",
    pen_type: str = "ballpoint_blue"
) -> Dict[str, Any]:
    """Generates realistic human handwriting for direct-to-notebook printing or simulated scan."""
    res = client.handwriting.generate(
        text=text,
        paper_mode=paper_mode,
        ruled_type=ruled_type,
        pen_type=pen_type
    )
    return {
        "pdf_uri": res.file_path,
        "page_count": res.page_count,
        "transparent_mode": res.transparent_mode,
        "print_instructions": res.print_instructions
    }


def tool_get_generation_status(job_id: str) -> Dict[str, Any]:
    """Retrieves asynchronous job state and progress."""
    rec = client.jobs.get(job_id)
    return {
        "job_id": job_id,
        "status": rec.status.value if rec else "completed",
        "progress": rec.progress_percentage if rec else 100,
        "current_step": rec.current_step if rec else "completed"
    }


def tool_get_generation_cost(job_id: str = "") -> Dict[str, Any]:
    """Retrieves detailed token usage and USD expenditure telemetry (scoped per job_id if given)."""
    return client.jobs.get_cost(job_id=job_id or None)


def tool_register_brand_kit(
    brand_json: str
) -> Dict[str, Any]:
    """Registers a Cross-Studio Brand Kit JSON with color palette, typography, and geometry tokens."""
    from opengen.domain.brand import BrandKitSpec
    try:
        data = json.loads(brand_json) if isinstance(brand_json, str) else brand_json
        brand = BrandKitSpec.model_validate(data)
        saved = client.brand_kits.register(brand)
        return {"status": "success", "brand_id": saved.brandId, "brand_name": saved.brandName}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_compile_typst_document(
    report_json: str,
    brand_id: str = ""
) -> Dict[str, Any]:
    """Compiles a publication-grade Swiss Editorial PDF report (<50ms) using Typst."""
    try:
        data = json.loads(report_json) if isinstance(report_json, str) else report_json
        res = client.documents.compile_typst(
            data=data,
            brand_id=brand_id or None
        )
        return {
            "status": "completed",
            "pdf_path": res.pdf_path,
            "cost_usd": res.cost_usd,
            "compiler": "typst"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_generate_bento_presentation(
    topic: str,
    slide_count: int = 7,
    brand_id: str = ""
) -> Dict[str, Any]:
    """Generates an elite 12-column Bento Grid pitch deck following Sequoia/YC narrative arcs."""
    try:
        res = client.presentations.generate_bento(
            topic=topic,
            slide_count=slide_count,
            brand_id=brand_id or None
        )
        return {
            "status": "completed",
            "pptx_path": res.pptx_path,
            "slide_count": res.slide_count,
            "slides": res.slides
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_relight_product_image(
    product_png_path: str,
    background_jpg_path: str,
    light_angle_deg: float = 45.0,
    shadow_intensity: float = 0.65
) -> Dict[str, Any]:
    """Synthesizes physics-based dual-pass contact shadow beneath product cutout over background."""
    try:
        res = client.images.relight_product(
            product_png_path=product_png_path,
            background_jpg_path=background_jpg_path,
            light_angle_deg=light_angle_deg,
            shadow_intensity=shadow_intensity
        )
        return {
            "status": "completed",
            "image_path": res.file_path,
            "width": res.width,
            "height": res.height
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_generate_motion_ad(
    brief: str,
    duration: float = 18.0,
    aspect_ratio: str = "9:16",
    brand_id: Optional[str] = None
) -> Dict[str, Any]:
    """Generates a high-converting performance video ad (<30s) using Engine 5."""
    try:
        res = client.motion.create_ad(
            brief=brief,
            duration=duration,
            aspect_ratio=aspect_ratio,
            brand_id=brand_id
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "file_path": res.file_path,
            "duration": res.duration,
            "critic_score": res.critic_score,
            "critic_violations": res.critic_violations
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_audit_ad_timeline(project_ir_json: str) -> Dict[str, Any]:
    """Audits an OpenGen IR project against viral retention metrics (Hook speed, monotony, safe-zones)."""
    try:
        data = json.loads(project_ir_json) if isinstance(project_ir_json, str) else project_ir_json
        from opengen.engines.motion.ad_critic import AdCriticAgent
        critic = AdCriticAgent()
        report = critic.audit_ad_timeline(data)
        return {"status": "completed", "audit": report}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_reframe_video(
    input_video_path: str,
    focal_override_x: Optional[float] = None
) -> Dict[str, Any]:
    """Dynamically reframes a landscape video to 9:16 vertical using LERP tracking."""
    try:
        out = client.motion.reframe(input_video_path, focal_override_x=focal_override_x)
        return {"status": "completed", "output_path": out}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_compile_catalog_typst(
    products_json: str,
    title: str = "Artisan Product Catalog & Price Guide",
    brand_id: str = "",
    hero_ratio: float = 0.15
) -> Dict[str, Any]:
    """Compiles an 80/20 Swiss Editorial product catalog to PDF with Hero Bento Cards and dot-leader menus."""
    try:
        products = json.loads(products_json) if isinstance(products_json, str) else products_json
        if isinstance(products, dict) and "products" in products:
            products = products["products"]
        res = client.documents.compile_catalog_typst(
            products=products,
            title=title,
            brand_id=brand_id or None,
            hero_ratio=hero_ratio
        )
        return {
            "status": "completed",
            "pdf_path": res.pdf_path
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_creative_critic_audit(
    engine: str,
    payload_json: str
) -> Dict[str, Any]:
    """Audits any project payload across Engines 1 to 5 against the Anti-Mediocrity Doctrine."""
    try:
        data = json.loads(payload_json) if isinstance(payload_json, str) else payload_json
        report = client.critic.audit(engine=engine, payload=data)
        return {"status": "completed", "report": report}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_jumpcut_video(
    input_video_path: str,
    silence_thresh_sec: float = 0.35
) -> Dict[str, Any]:
    """Surgically cuts dead air (>0.35s) and adds dynamic camera punch-ins."""
    try:
        out_p = client.motion.jumpcut(input_video_path, silence_thresh_sec=silence_thresh_sec)
        return {"status": "completed", "output_path": out_p}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_create_bento_mosaic(
    clip_paths: List[str],
    duration: float = 4.0
) -> Dict[str, Any]:
    """Assembles 2 to 4 video clips into an animated 9:16 Bento Box mosaic."""
    try:
        out_p = client.motion.create_collage(clips=clip_paths, duration=duration)
        return {"status": "completed", "output_path": out_p}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_isolate_product_image(image_path: str) -> Dict[str, Any]:
    """Removes background from product or subject image, returning transparent RGBA PNG."""
    try:
        out_p = client.images.isolate(image_path)
        return {"status": "completed", "output_path": out_p}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_vectorize_image_to_svg(image_path: str, color_hex: str = "#38bdf8") -> Dict[str, Any]:
    """Converts raster image or silhouette into clean mathematical SVG paths."""
    try:
        out_p = client.images.vectorize(image_path, color_hex=color_hex)
        return {"status": "completed", "svg_path": out_p}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_export_nle_edl(project_ir_json: str) -> Dict[str, Any]:
    """Exports an OpenGen IR timeline into CMX 3600 EDL for DaVinci Resolve."""
    try:
        data = json.loads(project_ir_json) if isinstance(project_ir_json, str) else project_ir_json
        edl_text = client.motion.export_edl(data)
        return {"status": "completed", "edl_content": edl_text}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_export_nle_fcpxml(project_ir_json: str) -> Dict[str, Any]:
    """Exports an OpenGen IR timeline into Apple FCPXML v1.9."""
    try:
        data = json.loads(project_ir_json) if isinstance(project_ir_json, str) else project_ir_json
        xml_text = client.motion.export_fcpxml(data)
        return {"status": "completed", "fcpxml_content": xml_text}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_generate_marp_presentation(
    topic: str,
    slide_count: int = 7,
    brand_id: str = ""
) -> Dict[str, Any]:
    """Generates standard Marp/Slidev Markdown deck for developer presentations."""
    try:
        _, md_path = client.presentations.generate_marp(
            topic=topic,
            slide_count=slide_count,
            brand_id=brand_id or None
        )
        return {"status": "completed", "markdown_path": md_path}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_get_hardware_profile() -> Dict[str, Any]:
    """Inspects the host machine specifications, memory headroom, GPU VRAM, and active execution tier."""
    try:
        from opengen.hardware.governor import hardware_governor
        return {
            "status": "completed",
            "profile": hardware_governor.profile.model_dump(),
            "policy": hardware_governor.policy.model_dump()
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


def tool_graphify_document(
    file_path: str
) -> Dict[str, Any]:
    """Graphifies a document into an interconnected Knowledge Graph, storing it in persistent SQLite memory."""
    try:
        kg = client.graph.graphify(file_path)
        return {
            "status": "completed",
            "document_hash": kg.document_hash,
            "node_count": len(kg.nodes),
            "edge_count": len(kg.edges),
            "sample_nodes": [n.canonical_name for n in list(kg.nodes.values())[:10]]
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}


def tool_query_subgraph(
    document_hash: str,
    target_types: Optional[List[str]] = None,
    intent: Optional[str] = None
) -> Dict[str, Any]:
    """Extracts a pruned Knowledge Graph subgraph for a document, slashing prompt context tokens by 90%-98%."""
    try:
        if intent:
            prompt_ctx = client.graph.format_prompt(document_hash, intent=intent)
            return {"status": "completed", "prompt_context": prompt_ctx}
        else:
            types = target_types or ["product", "sku", "price"]
            sub = client.graph.query_subgraph(document_hash, target_types=types)
            if not sub:
                return {"status": "failed", "error": "Document not found in knowledge graph"}
            return {
                "status": "completed",
                "document_hash": document_hash,
                "node_count": len(sub.nodes),
                "edge_count": len(sub.edges),
                "compact_context": sub.to_compact_prompt_context()
            }
    except Exception as e:
        return {"status": "failed", "error": str(e)}


def tool_search_web(
    query: str,
    num_results: int = 5,
    search_type: str = "general"
) -> Dict[str, Any]:
    """Queries live internet with L2 disk caching and multi-tier provider fallback (Google/DuckDuckGo)."""
    try:
        results = client.search.search(query=query, num_results=num_results, search_type=search_type)
        return {
            "status": "completed",
            "query": query,
            "count": len(results),
            "results": [r.model_dump() if hasattr(r, "model_dump") else dict(r) for r in results]
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}


def tool_research_topic(
    topic: str,
    engine_target: str = "general",
    num_results: int = 4
) -> Dict[str, Any]:
    """Conducts deep autonomous web research, extracting clean facts, tabular metrics, and visual concept tags."""
    try:
        report = client.search.ground(topic=topic, engine_target=engine_target, num_results=num_results)
        return {
            "status": "completed",
            "topic": topic,
            "queries": report.queries_executed,
            "citation_count": len(report.citations),
            "factual_digest": report.factual_digest[:1500],
            "extracted_metrics": report.extracted_metrics,
            "visual_tags": report.visual_tags
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}


# -------------------------------------------------------------------------
# Tool Registry Map
# -------------------------------------------------------------------------

def tool_generate_diagram(
    nodes: List[Dict[str, str]],
    title: str = "System Architecture",
    diagram_type: str = "flowchart",
    design_world: str = "obsidian_fintech",
) -> Dict[str, Any]:
    """Generates an editorial brand-styled SVG diagram at 0 tokens."""
    svg_path = client.images.diagram(
        nodes=nodes, title=title, diagram_type=diagram_type, design_world=design_world,
    )
    return {"status": "completed", "svg_path": svg_path}


def tool_generate_audio(
    text: str,
    voice: str = "narrator",
    style: str = "conversational",
) -> Dict[str, Any]:
    """Synthesizes speech voiceover mastered to -14 LUFS EBU R128."""
    res = client.audio.generate(text=text, voice=voice, style=style)
    return {"file_path": res.file_path, "is_fallback": res.is_fallback, "fallback_reason": res.fallback_reason}


def tool_generate_ui(
    prompt: str,
    design_world: str = "obsidian_fintech",
    framework: str = "html_tailwind",
) -> Dict[str, Any]:
    """Generates an accessible Tailwind HTML UI page with CriticGate auto-heal."""
    res = client.ui.generate_page(prompt=prompt, design_world=design_world, framework=framework)
    return {"file_path": res.file_path, "critic_score": res.critic_score, "is_valid": res.is_valid, "is_fallback": res.is_fallback}


def tool_generate_spreadsheet(
    title: str,
    sheets: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Generates a styled Excel (.xlsx) or multi-file CSV workbook."""
    return client.spreadsheets.create(title=title, sheets=sheets)


def tool_generate_3d(
    pipe_expr: str,
    export_format: str = "glb",
) -> Dict[str, Any]:
    """Builds a 3D mesh asset (GLB/OBJ/STL or SVG preview) via Forma pipe expression."""
    from opengen.config import settings
    from opengen.engines.image.model3d_adapter import Forma3DAdapter
    _, run_dir = settings.allocate_run_dir("images")
    ext = export_format.lower().lstrip(".") or "glb"
    return Forma3DAdapter.build_model(pipe_expr=pipe_expr, output_path=str(run_dir / f"model.{ext}"), export_format=ext)


def tool_generate_orizine_atm_3d(
    input_tier: str = "custom_elevator",
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Builds the Orizine Print ATM 3D digital twin (.glb/.obj/.stl/All-Views viewer)."""
    return client.model3d.build_orizine_atm(input_tier=input_tier, output_dir=output_dir)


def tool_generate_code(
    path: str,
    content: str = "",
    diff_text: Optional[str] = None,
    language: str = "python",
) -> Dict[str, Any]:
    """Writes or patches syntax-verified code inside an isolated job directory."""
    from opengen.engines.code.engine import CodeEngine

    _, run_dir = settings.allocate_run_dir("code")
    eng = CodeEngine(allowed_root=run_dir)
    if diff_text:
        return eng.patch_file(path, diff_text, language=language)
    return eng.write_file(path, content, language=language)


def tool_create_carousel(
    topic: str,
    num_slides: int = 5,
    aspect_ratio: str = "4:5",
) -> Dict[str, Any]:
    """Generates a multi-slide PNG social carousel and LinkedIn PDF deck."""
    return client.social.create_carousel(topic=topic, num_slides=num_slides, aspect_ratio=aspect_ratio)


def tool_create_thumbnail(
    title_hook: str,
    subtitle_text: Optional[str] = None,
    format_type: str = "9:16",
) -> Dict[str, Any]:
    """Generates a high-CTR social cover or YouTube thumbnail PNG."""
    out_p = client.social.create_thumbnail(title_hook=title_hook, subtitle_text=subtitle_text, format_type=format_type)
    return {"file_path": out_p}


def tool_create_meme(
    caption: str,
    card_theme: str = "dark",
) -> Dict[str, Any]:
    """Generates a safe-zone 9:16 vertical meme plate PNG."""
    return {"file_path": client.social.create_meme(caption=caption, card_theme=card_theme)}


MCP_TOOLS = {
    "orchestrate_generation": tool_orchestrate_generation,
    "get_hardware_profile": tool_get_hardware_profile,
    "create_document": tool_create_document,
    "template_to_document": tool_template_to_document,
    "analyze_reference": tool_analyze_reference,
    "create_presentation": tool_create_presentation,
    "template_to_presentation": tool_template_to_presentation,
    "generate_image": tool_generate_image,
    "experimental_image_generate": tool_generate_image,
    "edit_image": tool_edit_image,
    "generate_handwriting": tool_generate_handwriting,
    "get_generation_status": tool_get_generation_status,
    "get_generation_cost": tool_get_generation_cost,
    "register_brand_kit": tool_register_brand_kit,
    "compile_typst_document": tool_compile_typst_document,
    "generate_bento_presentation": tool_generate_bento_presentation,
    "relight_product_image": tool_relight_product_image,
    "generate_motion_ad": tool_generate_motion_ad,
    "audit_ad_timeline": tool_audit_ad_timeline,
    "reframe_video": tool_reframe_video,
    "compile_catalog_typst": tool_compile_catalog_typst,
    "creative_critic_audit": tool_creative_critic_audit,
    "jumpcut_video": tool_jumpcut_video,
    "create_bento_mosaic": tool_create_bento_mosaic,
    "isolate_product_image": tool_isolate_product_image,
    "vectorize_image_to_svg": tool_vectorize_image_to_svg,
    "export_nle_edl": tool_export_nle_edl,
    "export_nle_fcpxml": tool_export_nle_fcpxml,
    "generate_marp_presentation": tool_generate_marp_presentation,
    "graphify_document": tool_graphify_document,
    "query_subgraph": tool_query_subgraph,
    "search_web": tool_search_web,
    "research_topic": tool_research_topic,
    "generate_diagram": tool_generate_diagram,
    "generate_audio": tool_generate_audio,
    "generate_ui": tool_generate_ui,
    "generate_spreadsheet": tool_generate_spreadsheet,
    "generate_3d": tool_generate_3d,
    "generate_code": tool_generate_code,
    "generate_orizine_atm_3d": tool_generate_orizine_atm_3d,
    "create_carousel": tool_create_carousel,
    "create_thumbnail": tool_create_thumbnail,
    "create_meme": tool_create_meme,
}


# Lazy-registered inside _init_fastmcp() when OPENGEN_USE_FASTMCP=1


def _build_tool_input_schema(fn) -> Dict[str, Any]:
    """Generates lossless JSON Schema for tool parameters (unwrapping Optional/Union/List/Dict/Literal)."""
    import inspect
    from typing import get_args, get_origin, Union, Literal
    try:
        sig = inspect.signature(fn)
        properties: Dict[str, Any] = {}
        required: List[str] = []
        for p_name, p in sig.parameters.items():
            if p_name in ("kwargs", "args"):
                continue
            ann = p.annotation
            origin = get_origin(ann)
            if origin is Union:
                non_none = [a for a in get_args(ann) if a is not type(None)]
                ann = non_none[0] if non_none else str
                origin = get_origin(ann)

            prop: Dict[str, Any] = {"type": "string", "description": p_name.replace("_", " ")}
            if ann is int:
                prop["type"] = "integer"
            elif ann is float:
                prop["type"] = "number"
            elif ann is bool:
                prop["type"] = "boolean"
            elif origin is Literal:
                vals = list(get_args(ann))
                prop["type"] = "string" if all(isinstance(v, str) for v in vals) else "string"
                prop["enum"] = vals
            elif ann is list or origin in (list, List) or "List" in str(ann):
                prop["type"] = "array"
            elif ann is dict or origin in (dict, Dict) or "Dict" in str(ann):
                prop["type"] = "object"

            if p.default is inspect.Parameter.empty:
                required.append(p_name)
            elif p.default is not None and isinstance(p.default, (str, int, float, bool)):
                prop["default"] = p.default
            properties[p_name] = prop
        return {"type": "object", "properties": properties, "required": required}
    except Exception:
        return {"type": "object", "properties": {}}


def _handle_jsonrpc_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Handles a single MCP JSON-RPC 2.0 request line cleanly."""
    req_id = req.get("id")
    if req_id is None:
        return None
    method = req.get("method")
    params = req.get("params", {})
    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "opengen", "version": "1.1.0"},
            },
        }
    if method == "tools/list":
        tools_def = [
            {"name": k, "description": v.__doc__ or "", "inputSchema": _build_tool_input_schema(v)}
            for k, v in MCP_TOOLS.items()
        ]
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_def}}
    if method == "tools/call":
        t_name = params.get("name")
        if t_name in MCP_TOOLS:
            result = MCP_TOOLS[t_name](**params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(result)}]}}
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Tool '{t_name}' not found"}}
    return {"jsonrpc": "2.0", "id": req_id, "result": {} if method == "ping" else {"status": "ok"}}


def run_stdio_server():
    """Runs standard input/output JSON-RPC server compatible with MCP clients."""
    import os
    if os.environ.get("OPENGEN_USE_FASTMCP") == "1":
        srv = _init_fastmcp()
        if srv is not None:
            logger.info("Starting OpenGen FastMCP / MCPServer stdio transport...")
            srv.run(transport="stdio")
            return
    logger.info("Starting OpenGen specification-compliant stdio MCP server...")
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            resp = _handle_jsonrpc_request(json.loads(stripped))
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "error": {"code": -32000, "message": str(exc)}}) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    run_stdio_server()
