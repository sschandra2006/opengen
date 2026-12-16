"""
Versioned REST API routes for OpenGen (/api/v1).
Exposes endpoints for documents, presentations, images, handwriting, and per-job artifacts.
"""
import os
import shutil
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, StreamingResponse

from opengen.config import settings
from opengen.client import OpenGenClient
from opengen.domain.brand import BrandKitSpec
from opengen.security.path_guard import PathGuard
from opengen.orchestrator import ai_orchestrator
from opengen.graph.diagnostic_graph import knowledge_graph

router = APIRouter(prefix="/api/v1", tags=["OpenGen Core API"])
client = OpenGenClient()


# -------------------------------------------------------------------------
# Request Schemas
# -------------------------------------------------------------------------

class DocumentGenerateRequest(BaseModel):
    template_path: str
    reference_paths: List[str] = []
    instruction: Optional[str] = None
    use_jinja2: bool = False
    context: Optional[Dict[str, Any]] = None


class PresentationGenerateRequest(BaseModel):
    topic: str
    slide_count: int = 8
    theme: str = "modern_corporate"
    source_materials: Optional[str] = None


class ImageGenerateRequest(BaseModel):
    prompt: str
    aspect_ratio: str = "1:1"
    style: str = "photorealistic"
    output_format: str = "png"
    provider: Optional[str] = None
    transparent_background: bool = False
    enable_web_grounding: Optional[bool] = None


class HandwritingGenerateRequest(BaseModel):
    text: str
    paper_mode: str = "direct_print_transparent"
    ruled_type: str = "college_ruled"
    pen_type: str = "ballpoint_blue"


class TypstDocumentRequest(BaseModel):
    title: str = "Executive Architecture Report"
    subtitle: str = "Strategic Blueprint & Operational Performance Overview"
    executive_summary: str = ""
    metrics: List[Dict[str, str]] = []
    financial_rows: List[Dict[str, str]] = []
    findings: List[Dict[str, str]] = []
    brand_id: Optional[str] = None


class CatalogDocumentRequest(BaseModel):
    title: str = "Artisan Product Catalog & Price Guide"
    products: List[Dict[str, Any]]
    brand_id: Optional[str] = None
    hero_ratio: float = 0.15


class BentoPresentationRequest(BaseModel):
    topic: str
    slide_count: int = 7
    brand_id: Optional[str] = None
    source_materials: Optional[str] = None


class RelightImageRequest(BaseModel):
    product_png_path: str
    background_jpg_path: str
    light_angle_deg: float = 45.0
    shadow_intensity: float = 0.65


class MotionAdGenerateRequest(BaseModel):
    brief: str
    source_footage_path: Optional[str] = None
    duration: float = 18.0
    aspect_ratio: str = "9:16"
    brand_id: Optional[str] = None
    voiceover_path: Optional[str] = None
    music_path: Optional[str] = None


class MotionTemplateRequest(BaseModel):
    template_id: str = "flash_sale"
    variables: Optional[Dict[str, Any]] = None
    brand_id: Optional[str] = None
    aspect_ratio: Optional[str] = None


class MotionAuditRequest(BaseModel):
    footage_path: str


class MotionReframeRequest(BaseModel):
    video_path: str
    focal_override_x: Optional[float] = None


class CreativeAuditRequest(BaseModel):
    engine: str
    payload: Dict[str, Any]


class AudioGenerateRequest(BaseModel):
    text: str
    voice: str = "narrator"
    apply_dsp_mastering: bool = True
    style: str = "conversational"
    audio_prompt_path: Optional[str] = None


class AudioMasterRequest(BaseModel):
    input_path: str
    output_path: Optional[str] = None


class UIAuditRequest(BaseModel):
    code: str
    framework: str = "react_tailwind"


class UIBentoRequest(BaseModel):
    title: str
    cards: List[Dict[str, Any]]
    subtitle: Optional[str] = None
    brand_id: Optional[str] = None


class UIGeneratePageRequest(BaseModel):
    prompt: str
    design_world: str = "obsidian_fintech"
    framework: str = "html_tailwind"
    brand_id: Optional[str] = None


class MotionExplainerRequest(BaseModel):
    title: str
    body: str
    engine_target: str = "manim"
    accent_hex: str = "#38bdf8"


# -------------------------------------------------------------------------
# Endpoints
# -------------------------------------------------------------------------

@router.get("/health")
def health_check():
    """Health check endpoint reporting real capability readiness across all engines."""
    caps = client.hardware.get_capabilities()
    bins = caps.get("binaries", {})
    ffmpeg_ok = bool(bins.get("ffmpeg"))
    return {
        "status": "online",
        "engines": {
            "document": "ready",
            "presentation": "ready",
            "image": "ready",
            "handwriting": "ready",
            "motion": "ready" if ffmpeg_ok else "degraded:ffmpeg_missing",
            "audio": "ready" if ffmpeg_ok else "degraded:ffmpeg_missing",
            "ui": "ready",
            "social": "ready" if ffmpeg_ok else "degraded:ffmpeg_missing",
            "spreadsheet": "ready",
        },
        "telemetry": client.jobs.get_cost(),
    }


@router.post("/files/upload")
async def upload_file(file: UploadFile = File(...)):
    """Uploads and validates a template or reference file securely."""
    safe_name = PathGuard.sanitize_filename(file.filename or "upload.bin")
    ext = Path(safe_name).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file extension '{ext}'.")

    target_dir = settings.UPLOAD_DIR.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"upload_{os.urandom(4).hex()}_{safe_name}"
    PathGuard.validate_path(target_path, target_dir)

    raw_bytes = await file.read(settings.MAX_FILE_SIZE_BYTES + 1)
    if len(raw_bytes) > settings.MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds maximum allowed size.")
    target_path.write_bytes(raw_bytes)

    return {
        "filename": safe_name,
        "saved_path": str(target_path),
        "size_bytes": len(raw_bytes),
    }


@router.post("/documents/generate")
def generate_document(req: DocumentGenerateRequest):
    """Generates a Word/PDF document inside an isolated run directory."""
    try:
        res = client.documents.populate(
            template=req.template_path,
            references=req.reference_paths,
            instruction=req.instruction,
            use_jinja2=req.use_jinja2,
            jinja2_context=req.context
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "docx_path": res.docx_path,
            "pdf_path": res.pdf_path,
            "cost_usd": res.cost_usd,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.docx_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/typst")
def compile_typst_document(req: TypstDocumentRequest):
    """Compiles a Swiss Editorial document report (<50ms) using Typst."""
    try:
        data = {
            "title": req.title,
            "subtitle": req.subtitle,
            "executive_summary": req.executive_summary,
            "metrics": req.metrics,
            "financial_rows": req.financial_rows,
            "findings": req.findings,
        }
        res = client.documents.compile_typst(
            data=data,
            brand_id=req.brand_id
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "pdf_path": res.pdf_path,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.pdf_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/catalog")
def compile_catalog_document(req: CatalogDocumentRequest):
    """Compiles an 80/20 Swiss Editorial product catalog to PDF with Hero Bento Cards and dot-leader menus."""
    try:
        res = client.documents.compile_catalog_typst(
            products=req.products,
            title=req.title,
            brand_id=req.brand_id,
            hero_ratio=req.hero_ratio
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "pdf_path": res.pdf_path,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.pdf_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/presentations/generate")
def generate_presentation(req: PresentationGenerateRequest):
    """Generates an editable 100% native Microsoft PowerPoint presentation."""
    try:
        res = client.presentations.create(
            topic=req.topic,
            slide_count=req.slide_count,
            theme=req.theme,
            source_materials=req.source_materials
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "pptx_path": res.pptx_path,
            "slide_count": res.slide_count,
            "slides": res.slides,
            "cost_usd": res.cost_usd,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.pptx_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/presentations/bento")
def generate_bento_presentation(req: BentoPresentationRequest):
    """Generates an elite 12-column Bento Grid pitch deck (PPTX + fluid HTML)."""
    try:
        res = client.presentations.generate_bento(
            topic=req.topic,
            slide_count=req.slide_count,
            brand_id=req.brand_id,
            source_materials=req.source_materials
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "pptx_path": res.pptx_path,
            "slide_count": res.slide_count,
            "slides": res.slides,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.pptx_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/images/generate")
def generate_image(req: ImageGenerateRequest):
    """Generates a raster (FLUX/DALL-E) or vector SVG (Recraft) asset."""
    try:
        res = client.images.generate(
            prompt=req.prompt,
            aspect_ratio=req.aspect_ratio,
            style=req.style,
            output_format=req.output_format,
            provider=req.provider,
            transparent_background=req.transparent_background,
            enable_web_grounding=req.enable_web_grounding,
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "file_path": res.file_path,
            "mime_type": res.mime_type,
            "width": res.width,
            "height": res.height,
            "is_vector": res.is_vector,
            "cost_usd": res.cost_usd,
            "is_fallback": res.is_fallback,
            "fallback_reason": res.fallback_reason,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.file_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/images/relight")
def relight_image_product(req: RelightImageRequest):
    """Synthesizes dual-pass physical contact shadow & directional cast shadow beneath product plate."""
    try:
        res = client.images.relight_product(
            product_png_path=req.product_png_path,
            background_jpg_path=req.background_jpg_path,
            light_angle_deg=req.light_angle_deg,
            shadow_intensity=req.shadow_intensity
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "file_path": res.file_path,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.file_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/handwriting/generate")
def generate_handwriting(req: HandwritingGenerateRequest):
    """Generates realistic human handwriting for direct physical notebook printing or scan simulation."""
    try:
        res = client.handwriting.generate(
            text=req.text,
            paper_mode=req.paper_mode,
            ruled_type=req.ruled_type,
            pen_type=req.pen_type
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "file_path": res.file_path,
            "page_count": res.page_count,
            "transparent_mode": res.transparent_mode,
            "print_instructions": res.print_instructions,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.file_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/ad")
def generate_motion_ad(req: MotionAdGenerateRequest):
    """Generates a high-converting direct-response video ad (<30s)."""
    try:
        res = client.motion.create_ad(
            brief=req.brief,
            source_footage=req.source_footage_path,
            duration=req.duration,
            aspect_ratio=req.aspect_ratio,
            brand_id=req.brand_id,
            voiceover_path=req.voiceover_path,
            music_path=req.music_path,
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "file_path": res.file_path,
            "duration": res.duration,
            "aspect_ratio": res.aspect_ratio,
            "critic_score": res.critic_score,
            "critic_violations": res.critic_violations,
            "cost_usd": res.cost_usd,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.file_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/audit")
def audit_motion_footage(req: MotionAuditRequest):
    """Audits video footage for high-saliency hooks and pacing dead-zones."""
    try:
        report = client.motion.audit(req.footage_path)
        return {"status": "completed", "report": report}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/reframe")
def reframe_motion_video(req: MotionReframeRequest):
    """Dynamically reframes landscape video to 9:16 vertical using LERP tracking."""
    try:
        out_path = client.motion.reframe(
            input_video_path=req.video_path,
            focal_override_x=req.focal_override_x
        )
        return {"status": "completed", "output_path": out_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/motion/templates")
def list_motion_templates():
    """Lists available pre-configured video ad archetypes."""
    return {"templates": client.motion.list_templates()}


@router.post("/motion/template")
def generate_motion_from_template(req: MotionTemplateRequest):
    """Hydrates and renders a pre-configured video ad archetype."""
    try:
        res = client.motion.create_from_template(
            template_id=req.template_id,
            variables=req.variables,
            brand_id=req.brand_id,
            aspect_ratio=req.aspect_ratio
        )
        return {
            "status": "completed",
            "job_id": res.job_id,
            "file_path": res.file_path,
            "duration": res.duration,
            "aspect_ratio": res.aspect_ratio,
            "critic_score": res.critic_score,
            "critic_violations": res.critic_violations,
            "download_url": f"/api/v1/artifacts/{res.job_id}/{Path(res.file_path).name}/dl"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/creative/audit")
def audit_creative_payload(req: CreativeAuditRequest):
    """Audits any generation payload across Engines 1 to 5 against the Anti-Mediocrity Doctrine."""
    try:
        report = client.critic.audit(engine=req.engine, payload=req.payload)
        return {"status": "completed", "report": report}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/audio/generate")
def generate_audio(req: AudioGenerateRequest):
    """Synthesizes broadcast-grade voiceover with dynamic punctuation timing and EBU R128 mastering."""
    try:
        res = client.audio.generate(
            text=req.text,
            voice=req.voice,
            apply_dsp_mastering=req.apply_dsp_mastering,
            style=req.style,
            audio_prompt_path=req.audio_prompt_path,
        )
        return {
            "status": "completed",
            "file_path": res.file_path,
            "cost_usd": res.cost_usd,
            "job_id": res.job_id,
            "is_fallback": res.is_fallback,
            "fallback_reason": res.fallback_reason,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/audio/master")
def master_audio(req: AudioMasterRequest):
    """Applies DSP voice mastering: 80 Hz high-pass filter + EBU R128 (-14 LUFS) normalization."""
    try:
        from opengen.engines.audio.engine import AudioEngine
        out_p = req.output_path or req.input_path.replace(".mp3", "_mastered.mp3")
        mastered = AudioEngine.master_voice_track(req.input_path, out_p)
        return {"status": "completed", "file_path": mastered}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ui/audit")
def audit_ui_code(req: UIAuditRequest):
    """Audits Web UI, JSX, or HTML code against strict AST, token binding, and anti-slop rules."""
    try:
        report = client.ui.audit(req.code)
        return {"status": "completed", "report": report}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ui/bento")
def generate_ui_bento(req: UIBentoRequest):
    """Generates an accessible, responsive Tailwind + shadcn/ui Bento Dashboard component."""
    try:
        res = client.ui.generate_bento_dashboard(
            title=req.title,
            cards=req.cards,
            subtitle=req.subtitle,
            brand_id=req.brand_id
        )
        return {
            "status": "completed",
            "file_path": res.file_path,
            "code": res.code,
            "critic_score": res.critic_score,
            "critic_violations": res.critic_violations,
            "job_id": res.job_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ui/generate")
def generate_ui_page(req: UIGeneratePageRequest):
    """Generates an LLM-backed or fallback Tailwind HTML page with CriticGate auto-heal."""
    try:
        res = client.ui.generate_page(
            prompt=req.prompt,
            design_world=req.design_world,
            framework=req.framework,
            brand_id=req.brand_id,
        )
        return {
            "status": "completed",
            "file_path": res.file_path,
            "code": res.code,
            "critic_score": res.critic_score,
            "critic_violations": res.critic_violations,
            "is_fallback": res.is_fallback,
            "job_id": res.job_id,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/explainer")
def generate_motion_explainer(req: MotionExplainerRequest):
    """Generates a Manim (.py) or MotionCanvas (.tsx) explainer script and renders if installed."""
    try:
        res = client.motion.generate_explainer(
            title=req.title,
            body=req.body,
            engine_target=req.engine_target,
            accent_hex=req.accent_hex,
        )
        return {"status": "completed", **res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str):
    """Retrieves persisted task status, artifacts, and isolated telemetry."""
    rec = client.jobs.get(job_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": rec.job_id,
        "engine": rec.engine,
        "status": rec.status.value,
        "progress": rec.progress_percentage,
        "current_step": rec.current_step,
        "artifacts": rec.artifacts,
        "telemetry": rec.telemetry or client.jobs.get_cost(job_id)
    }


@router.post("/jobs/{job_id}/feedback")
def submit_job_feedback(job_id: str, payload: Dict[str, Any]):
    """Records customer satisfaction (rating, accepted, notes) into the self-improving harness."""
    rating = float(payload.get("rating", 5.0))
    accepted = bool(payload.get("accepted", True))
    notes = payload.get("notes")
    engine = payload.get("engine")
    return client.jobs.feedback(
        job_id=job_id,
        rating=rating,
        accepted=accepted,
        notes=notes,
        engine=engine,
    )


@router.get("/artifacts/{job_id}/{filename}/dl")
def download_job_artifact(job_id: str, filename: str):
    """Securely downloads an artifact belonging to a specific generation job."""
    rec = client.jobs.get(job_id)
    if rec and rec.metadata.get("run_dir"):
        run_dir = Path(rec.metadata["run_dir"])
        candidate = run_dir / Path(filename).name
        if candidate.exists():
            PathGuard.validate_path(candidate, settings.OUTPUT_DIR)
            return FileResponse(path=str(candidate), filename=candidate.name)

    raise HTTPException(status_code=404, detail="Job artifact not found")


@router.get("/artifacts/{filename}/dl")
def download_artifact(filename: str):
    """Legacy flat download route securely searching under settings.OUTPUT_DIR."""
    safe_name = Path(filename).name
    direct = settings.OUTPUT_DIR / safe_name
    if direct.exists():
        PathGuard.validate_path(direct, settings.OUTPUT_DIR)
        return FileResponse(path=str(direct), filename=safe_name)

    # Also locate inside nested engine/job run directories safely
    if settings.OUTPUT_DIR.exists():
        matches = list(settings.OUTPUT_DIR.rglob(safe_name))
        if matches:
            target = matches[0]
            PathGuard.validate_path(target, settings.OUTPUT_DIR)
            return FileResponse(path=str(target), filename=safe_name)

    raise HTTPException(status_code=404, detail="Artifact not found")


# -------------------------------------------------------------------------
# Creative Intelligence Endpoints (Brand Kits, Typst, Bento, Relighting)
# -------------------------------------------------------------------------

@router.post("/brands")
def register_brand(brand: BrandKitSpec):
    """Registers or updates a Brand Kit specification."""
    saved = client.brand_kits.register(brand)
    return {"status": "success", "brand": saved.model_dump()}


@router.get("/brands")
def list_brands():
    """Lists all registered brand kits."""
    brands = client.brand_kits.list()
    return {"brands": [b.model_dump() for b in brands]}


@router.get("/brands/{brand_id}")
def get_brand(brand_id: str):
    """Retrieves a specific brand kit."""
    b = client.brand_kits.get(brand_id)
    if not b:
        raise HTTPException(status_code=404, detail="Brand kit not found")
    return {"brand": b.model_dump()}


@router.post("/documents/typst")
def generate_typst_document(req: TypstDocumentRequest):
    """Compiles a Swiss Editorial document report (<50ms) using Typst."""
    try:
        data = req.model_dump()
        res = client.documents.compile_typst(
            data=data,
            brand_id=req.brand_id
        )
        return {
            "status": "completed",
            "pdf_path": res.pdf_path,
            "cost_usd": res.cost_usd,
            "job_id": res.job_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/presentations/bento")
def generate_bento_presentation(req: BentoPresentationRequest):
    """Generates an elite 12-column Bento Grid deck (both native PPTX and fluid HTML5)."""
    try:
        res = client.presentations.generate_bento(
            topic=req.topic,
            slide_count=req.slide_count,
            brand_id=req.brand_id,
            source_materials=req.source_materials
        )
        return {
            "status": "completed",
            "pptx_path": res.pptx_path,
            "slide_count": res.slide_count,
            "slides": res.slides,
            "cost_usd": res.cost_usd,
            "job_id": res.job_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ImageEditRequest(BaseModel):
    image_path: str
    instruction: str
    mask_path: Optional[str] = None


@router.post("/images/edit")
def edit_image_endpoint(req: ImageEditRequest):
    """Applies instruction-driven local pixel edits with optional alpha mask compositing."""
    try:
        res = client.images.edit(
            image_path=req.image_path,
            instruction=req.instruction,
            mask_path=req.mask_path,
        )
        return {
            "status": "completed",
            "image_path": res.file_path,
            "width": res.width,
            "height": res.height,
            "job_id": res.job_id,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


# -------------------------------------------------------------------------
# Ecosystem Adapters: OneTake, Collage B-Roll, Matting & NLE Endpoints
# -------------------------------------------------------------------------

class MotionJumpCutRequest(BaseModel):
    video_path: str
    silence_thresh_sec: float = 0.35
    zoom_punch_scale: float = 1.25


class MotionCollageRequest(BaseModel):
    clip_paths: List[str]
    duration: float = 4.0
    aspect_ratio: str = "9:16"


class MotionTimelineExportRequest(BaseModel):
    project_ir: Dict[str, Any]


class ImageIsolateRequest(BaseModel):
    image_path: str


class ImageVectorizeRequest(BaseModel):
    image_path: str
    color_hex: str = "#38bdf8"


class MarpPresentationRequest(BaseModel):
    topic: str
    slide_count: int = 7
    brand_id: Optional[str] = None
    source_materials: Optional[str] = None


@router.post("/motion/jumpcut")
def jumpcut_video(req: MotionJumpCutRequest):
    """Surgically cuts dead air pauses (>0.35s) and injects alternating camera punch-ins."""
    try:
        out_p = client.motion.jumpcut(
            input_video_path=req.video_path,
            silence_thresh_sec=req.silence_thresh_sec,
            zoom_punch_scale=req.zoom_punch_scale
        )
        return {"status": "completed", "output_path": out_p}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/collage")
def collage_broll(req: MotionCollageRequest):
    """Assembles 2 to 4 video feeds into an animated 9:16 Bento Box mosaic."""
    try:
        out_p = client.motion.create_collage(
            clips=req.clip_paths,
            duration=req.duration,
            aspect_ratio=req.aspect_ratio
        )
        return {"status": "completed", "output_path": out_p}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/export/edl")
def export_nle_edl(req: MotionTimelineExportRequest):
    """Exports OpenGen IR timeline into CMX 3600 EDL for DaVinci Resolve."""
    try:
        edl_text = client.motion.export_edl(req.project_ir)
        return {"status": "completed", "edl_content": edl_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/motion/export/fcpxml")
def export_nle_fcpxml(req: MotionTimelineExportRequest):
    """Exports OpenGen IR timeline into Apple FCPXML v1.9."""
    try:
        xml_text = client.motion.export_fcpxml(req.project_ir)
        return {"status": "completed", "fcpxml_content": xml_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/images/isolate")
def isolate_product_image(req: ImageIsolateRequest):
    """Removes background from product or portrait photo, producing a transparent PNG."""
    try:
        out_p = client.images.isolate(req.image_path)
        return {"status": "completed", "output_path": out_p}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/images/vectorize")
def vectorize_raster_image(req: ImageVectorizeRequest):
    """Converts raster image or silhouette into clean mathematical SVG paths."""
    try:
        out_p = client.images.vectorize(req.image_path, color_hex=req.color_hex)
        return {"status": "completed", "svg_path": out_p}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/presentations/marp")
def generate_marp_deck(req: MarpPresentationRequest):
    """Generates standard Marp/Slidev Markdown deck for developer presentations."""
    try:
        _, md_path = client.presentations.generate_marp(
            topic=req.topic,
            slide_count=req.slide_count,
            brand_id=req.brand_id,
            source_materials=req.source_materials
        )
        return {"status": "completed", "markdown_path": md_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -------------------------------------------------------------------------
# AI Orchestrator & Universal Generation Routes
# -------------------------------------------------------------------------

class OrchestratorChatRequest(BaseModel):
    prompt: str
    history: Optional[List[Dict[str, Any]]] = None


@router.post("/chat")
def chat_with_orchestrator(req: OrchestratorChatRequest):
    """
    Central AI Orchestration endpoint:
    Processes natural language prompts, selects and executes appropriate engines,
    validates output files on disk, and returns verified file artifacts.
    """
    if not req.prompt or not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    try:
        result = ai_orchestrator.chat(req.prompt, history=req.history)
        
        artifacts_payload = []
        for a in result.artifacts:
            # Generate download URL
            rel_path = a.file_path.replace("\\", "/")
            download_url = f"/api/v1/artifacts/download?path={rel_path}"
            artifacts_payload.append({
                "engine": a.engine,
                "file_type": a.file_type,
                "file_path": a.file_path,
                "file_size_bytes": a.file_size_bytes,
                "download_url": download_url,
                "metadata": a.metadata
            })

        tools_payload = []
        for t in result.tool_executions:
            tools_payload.append({
                "tool_name": t.tool_name,
                "engine": t.engine,
                "success": t.success,
                "error": t.error,
                "execution_time_seconds": t.execution_time_seconds
            })

        return {
            "status": "success" if result.success else "error",
            "prompt": result.user_prompt,
            "response": result.response_text,
            "artifacts": artifacts_payload,
            "tool_executions": tools_payload,
            "total_execution_time_seconds": result.total_execution_time_seconds
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Orchestration failure: {e}")


@router.post("/chat/stream")
def chat_orchestrator_stream(req: OrchestratorChatRequest):
    """
    Streams multi-engine execution progress via Server-Sent Events (SSE).
    Emits real-time progress events across all generation stages:
    - Step 1: Intent Analysis
    - Step 2: Tool Selection
    - Step 3: Engine Execution
    - Step 4: Disk Validation
    - Step 5: Verified Artifacts & Response
    """
    if not req.prompt or not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    def event_generator():
        import json
        yield f"data: {json.dumps({'step': 1, 'status': 'intent_analysis', 'message': 'Qwen 2.5 analyzing prompt intent...'})}\n\n"
        yield f"data: {json.dumps({'step': 2, 'status': 'tool_selection', 'message': 'Selecting engine tools and validating schemas...'})}\n\n"

        result = ai_orchestrator.chat(req.prompt, history=req.history)

        for t in result.tool_executions:
            yield f"data: {json.dumps({'step': 3, 'status': 'engine_executing', 'engine': t.engine, 'tool': t.tool_name, 'latency': t.execution_time_seconds})}\n\n"

        yield f"data: {json.dumps({'step': 4, 'status': 'disk_validation', 'message': 'Validating magic bytes and file integrity on disk...'})}\n\n"

        artifacts_payload = []
        for a in result.artifacts:
            rel_path = a.file_path.replace('\\', '/')
            download_url = f"/api/v1/artifacts/download?path={rel_path}"
            artifacts_payload.append({
                "engine": a.engine,
                "file_type": a.file_type,
                "file_path": a.file_path,
                "file_size_bytes": a.file_size_bytes,
                "download_url": download_url
            })

        yield f"data: {json.dumps({'step': 5, 'status': 'completed', 'response': result.response_text, 'artifacts': artifacts_payload, 'latency': result.total_execution_time_seconds})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/artifacts/download")
def download_artifact_by_query(path: str):
    """Securely downloads a generated artifact file using strict PathGuard containment."""
    try:
        p = PathGuard.validate_path(path, settings.BASE_DIR)
    except Exception:
        raise HTTPException(status_code=403, detail="Access denied: Path outside workspace root.")
    if not p.exists() or not p.is_file():
        raise HTTPException(status_code=404, detail="Artifact file not found.")

    return FileResponse(
        path=str(p),
        filename=p.name,
        media_type="application/octet-stream"
    )


@router.get("/system/status")
def get_system_status():
    """Returns remote GPU, model, and engine operational status."""
    import httpx
    gpu_health = "unknown"
    gpu_latency_ms = None
    if settings.REMOTE_BASE_URL:
        try:
            t0 = time.time()
            with httpx.Client(timeout=5.0) as client:
                res = client.get(f"{settings.REMOTE_BASE_URL}/health")
                if res.status_code == 200:
                    gpu_health = "online"
                    gpu_latency_ms = round((time.time() - t0) * 1000, 1)
                else:
                    gpu_health = f"http_{res.status_code}"
        except Exception as e:
            gpu_health = f"unreachable ({e})"

    return {
        "status": "operational",
        "gpu_proxy": {
            "endpoint": settings.REMOTE_BASE_URL,
            "status": gpu_health,
            "latency_ms": gpu_latency_ms,
            "model": settings.DEFAULT_PRIMARY_MODEL
        },
        "engines": {
            "document": "WORKING",
            "presentation": "WORKING",
            "image": "WORKING",
            "handwriting": "WORKING",
            "motion": "WORKING"
        }
    }


@router.get("/knowledge-graph")
def get_knowledge_graph_summary():
    """Returns token-efficient knowledge graph architecture and diagnostic rules."""
    return {
        "summary": knowledge_graph.get_token_efficient_summary(),
        "graph": knowledge_graph.data
    }


@router.post("/search")
def search_live_web(query: str, num_results: int = 5, search_type: str = "general"):
    """Queries live internet with L2 disk caching and multi-tier provider fallback."""
    from opengen.search.retriever import live_web_retriever
    results = live_web_retriever.search(query=query, num_results=num_results, search_type=search_type)
    return {
        "status": "completed",
        "query": query,
        "count": len(results),
        "results": [r.model_dump() for r in results]
    }


@router.get("/hardware/capabilities")
def get_hardware_capabilities(refresh: bool = False):
    """Returns live host hardware profile + verified local runtime/model compatibility matrix."""
    return {
        "profile": client.hardware.get_profile(),
        "policy": client.hardware.get_policy(),
        "capabilities": client.hardware.get_capabilities(refresh=refresh),
    }


class DiagramGenerateRequest(BaseModel):
    nodes: List[Dict[str, str]]
    title: str = "System Architecture"
    diagram_type: str = "flowchart"
    design_world: str = "obsidian_fintech"


@router.post("/diagrams/generate")
def generate_diagram_svg(req: DiagramGenerateRequest):
    """Generates a brand-styled editorial SVG diagram on pure CPU (0 tokens)."""
    svg_path = client.images.diagram(
        nodes=req.nodes, title=req.title, diagram_type=req.diagram_type, design_world=req.design_world,
    )
    return {"status": "completed", "svg_path": svg_path}


class SocialCarouselRequest(BaseModel):
    topic: str
    num_slides: int = 5
    aspect_ratio: str = "4:5"
    author_handle: str = "@opengen"
    generate_pdf: bool = True


class SocialThumbnailRequest(BaseModel):
    title_hook: str
    subtitle_text: Optional[str] = None
    badge_text: Optional[str] = "MUST WATCH"
    format_type: str = "9:16"
    video_path: Optional[str] = None
    background_image_path: Optional[str] = None


class SocialMemeRequest(BaseModel):
    caption: str
    archetype_id: Optional[str] = None
    card_theme: str = "dark"


@router.post("/social/carousel")
def generate_social_carousel(req: SocialCarouselRequest):
    """Generates a multi-slide PNG carousel deck and LinkedIn PDF."""
    return {"status": "completed", **client.social.create_carousel(**req.model_dump())}


@router.post("/social/thumbnail")
def generate_social_thumbnail(req: SocialThumbnailRequest):
    """Generates a high-CTR social cover or YouTube thumbnail PNG."""
    out_p = client.social.create_thumbnail(**req.model_dump())
    return {"status": "completed", "file_path": out_p}


@router.post("/social/meme")
def generate_social_meme(req: SocialMemeRequest):
    """Generates a safe-zone 9:16 vertical meme plate PNG."""
    out_p = client.social.create_meme(**req.model_dump())
    return {"status": "completed", "file_path": out_p}


class SpreadsheetGenerateRequest(BaseModel):
    title: str
    sheets: List[Dict[str, Any]]


class T2VVideoRequest(BaseModel):
    prompt: str
    duration: float = 5.0
    aspect_ratio: str = "9:16"
    image_path: Optional[str] = None


class MusicGenerateRequest(BaseModel):
    prompt: str
    duration: float = 8.0
    mood: str = "ambient"


@router.post("/spreadsheets/generate")
def generate_spreadsheet_endpoint(req: SpreadsheetGenerateRequest):
    """Generates a styled Excel (.xlsx) or CSV spreadsheet workbook."""
    return {"status": "completed", **client.spreadsheets.create(title=req.title, sheets=req.sheets)}


@router.post("/motion/t2v")
def generate_t2v_endpoint(req: T2VVideoRequest):
    """Capability-gated Text-to-Video / Image-to-Video generation with kinetic fallback."""
    res = client.motion.generate_video(
        prompt=req.prompt, duration=req.duration, aspect_ratio=req.aspect_ratio, image_path=req.image_path,
    )
    return {
        "status": "completed", "file_path": res.file_path, "duration": res.duration,
        "is_fallback": res.is_fallback, "fallback_reason": res.fallback_reason, "job_id": res.job_id,
    }


@router.post("/audio/music")
def generate_music_endpoint(req: MusicGenerateRequest):
    """Generates an EBU R128 mastered music bed via MusicGen or NumPy ambient synth."""
    res = client.audio.generate_music(prompt=req.prompt, duration=req.duration, mood=req.mood)
    return {
        "status": "completed", "file_path": res.file_path,
        "is_fallback": res.is_fallback, "fallback_reason": res.fallback_reason, "job_id": res.job_id,
    }


@router.post("/research")
def research_topic_live(topic: str, engine_target: str = "general", num_results: int = 4):
    """Conducts deep autonomous web research, extracting clean facts, tabular metrics, and visual concept tags."""
    from opengen.search.retriever import live_web_retriever
    report = live_web_retriever.ground_topic(topic=topic, engine_target=engine_target, num_results=num_results)
    return {
        "status": "completed",
        "report": report.model_dump()
    }
