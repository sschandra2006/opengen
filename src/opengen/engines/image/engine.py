"""
Unified Image Generation Engine (Image Studio Coordinator).
Coordinates 100% open-source local raster/vector providers (ComfyUI, Diffusers,
optional opt-in Public AI, and pure-CPU DiagramEngine SVG), L2 cache, and post-processing.
"""
import io
import logging
import shutil
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image

from opengen.config import settings
from opengen.domain.image import ImageRequest, ImageResponse
from opengen.engines.image.cache import ImageCache
from opengen.engines.image.compositor import ImageCompositor
from opengen.engines.image.optical_director import OpticalPromptDirector
from opengen.engines.image.shadow_synthesizer import StudioShadowSynthesizer
from opengen.engines.image.matting import StudioMattingEngine
from opengen.engines.image.vectorizer import RasterVectorizer
from opengen.engines.image.providers.local_diffusers import LocalDiffusersAdapter
from opengen.engines.image.providers.local_comfy import LocalComfyUIAdapter
from opengen.engines.image.providers.public_ai import PublicAIDiffusionAdapter
from opengen.hardware.governor import hardware_governor

logger = logging.getLogger(__name__)


KNOWN_LLM_INDICATORS = (
    "qwen", "llama", "deepseek", "mistral", "claude", "gpt-", "gemini",
    "nemotron", "phi", "gemma", "hermes", "dolphin", "o1-", "o3-", "o4-",
    "7b", "8b", "13b", "14b", "32b", "70b", "72b", "instruct", "chat", "abliterate",
)

_PRIVACY_EXCLUSION_WORDS = ("confidential", "secret", "private", "internal", "prototype", "proprietary")
_COMMON_OBJECT_WORDS = {
    "mug", "cup", "table", "chair", "tree", "mountain", "sunset", "sunrise", "car",
    "house", "dog", "cat", "sky", "ocean", "beach", "city", "building", "logo",
    "icon", "chart", "dashboard", "diagram", "coffee", "red", "blue", "green",
    "yellow", "wooden", "metal", "glass", "apple", "bottle", "shoe", "phone",
    "laptop", "flower", "forest", "river", "cloud", "book", "pen", "room",
    "street", "road", "bridge", "food", "pizza", "burger", "cake", "geometric",
    "abstract", "minimalist", "modern", "vintage", "landscape", "nature",
}


def sanitize_image_provider(provider: Optional[str], output_format: str = "png") -> str:
    """Normalizes provider preference and intercepts text LLM names passed as image engines."""
    default_prov = "recraft" if output_format == "svg" else "flux"
    if not provider:
        return default_prov
    low = str(provider).lower()
    is_llm_name = any(ind in low for ind in KNOWN_LLM_INDICATORS)
    if not is_llm_name:
        from opengen.providers.registry import MODEL_REGISTRY
        cap = MODEL_REGISTRY.get(str(provider))
        if cap is not None and cap.supports_structured_json:
            is_llm_name = True
    if not is_llm_name and low.startswith(("ollama/", "ollama_chat/")):
        is_llm_name = True
    if is_llm_name:
        logger.warning(
            f"[Modality Guard] LLM identifier '{provider}' passed to image generator; routing to '{default_prov}'."
        )
        return default_prov
    return str(provider)


def should_auto_ground_image(prompt: str, enable_web_grounding: Optional[bool], output_format: str = "png") -> bool:
    """Determines whether sparse entity/character prompts should run live web visual grounding."""
    import re
    if enable_web_grounding is False:
        return False
    if enable_web_grounding is True:
        return True
    if output_format == "svg":
        return False
    low = prompt.lower()
    if any(w in low for w in _PRIVACY_EXCLUSION_WORDS):
        return False
    has_visuals = sum(
        1 for w in ("hair", "eyes", "wearing", "shirt", "blazer", "uniform", "background", "lighting", "palette", "cel")
        if w in low
    )
    has_named_entity = bool(re.search(r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b", prompt))
    is_character_intent = bool(re.search(r"\b(character|anime|cosplay|manga|portrait of|appearance of|actor|singer)\b", low))
    if has_visuals >= 5:
        return False
    if is_character_intent and (has_visuals < 2 or has_named_entity):
        return True
    subject_match = re.search(
        r"\b(?:image|picture|photo|drawing|illustration|artwork|wallpaper|sketch)\s+of\s+(?:a\s+|an\s+|the\s+)?([a-z][a-z0-9\s'-]{2,40})",
        low,
    )
    if subject_match and has_visuals < 2:
        subject_tokens = [
            tok for tok in re.split(r"\s+", subject_match.group(1).strip())
            if tok and tok not in {"in", "on", "at", "with", "from", "by", "of", "the", "a", "an", "and"}
        ]
        if subject_tokens and not any(tok in _COMMON_OBJECT_WORDS for tok in subject_tokens[:3]):
            return True
    return False


class ImageEngine:
    """Master entrypoint for Image Studio (100% open-source local-first routing)."""

    def __init__(self):
        self.local_diffusers = LocalDiffusersAdapter()
        self.local_comfy = LocalComfyUIAdapter()
        self.public_ai = PublicAIDiffusionAdapter()

    @staticmethod
    def _render_diagram_svg(request: ImageRequest) -> Tuple[bytes, str, float]:
        from opengen.engines.image.diagram_engine import DiagramEngine

        words = [w for w in request.prompt.strip().split() if w][:6]
        label = " ".join(words) or "Vector Concept"
        svg = DiagramEngine.render_svg(
            nodes=[
                {"id": "src", "label": label[:26], "connect_to": ["core"]},
                {"id": "core", "label": f"{request.style.title()} Layout", "connect_to": ["out"]},
                {"id": "out", "label": f"SVG {request.aspect_ratio}"},
            ],
            diagram_type="flowchart",
            title=label[:36],
        )
        return svg.encode("utf-8"), "image/svg+xml", 0.0

    def generate_image(self, request: ImageRequest, output_dir: Optional[Path] = None) -> ImageResponse:
        # 0. Prompt policy & moderation pre-check
        if not request.prompt or not request.prompt.strip():
            raise ValueError("Image generation prompt cannot be empty.")
        if len(request.prompt) > 4000:
            raise ValueError("Image generation prompt exceeds maximum length of 4000 characters.")

        if output_dir is not None:
            out_dir = Path(output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
        else:
            _, out_dir = settings.allocate_run_dir("images")

        # Modality Interceptor: Guard against LLM identifiers passed as image generation providers/models
        if request.provider_preference:
            request.provider_preference = sanitize_image_provider(request.provider_preference, request.output_format)

        target_provider = sanitize_image_provider(request.provider_preference, request.output_format)
        if not request.provider_preference and target_provider == "flux":
            caps = hardware_governor.get_capabilities()
            if caps.get("services", {}).get("comfyui"):
                target_provider = "comfy"
            elif caps.get("packages", {}).get("torch_cuda") and caps.get("packages", {}).get("diffusers"):
                target_provider = "local"

        # Grounding BEFORE optical expansion so subject/character tags fit inside 77-token CLIP window
        if should_auto_ground_image(request.prompt, request.enable_web_grounding, request.output_format):
            try:
                from opengen.search.retriever import live_web_retriever
                ground_rep = live_web_retriever.ground_topic(request.prompt, engine_target="character", num_results=2)
                if ground_rep.visual_tags:
                    tag_str = ", ".join(ground_rep.visual_tags)
                    request.prompt = f"{request.prompt}, {tag_str}"
                    logger.info(f"Enriched prompt with grounded visual tags: {tag_str}")
            except Exception as e:
                logger.warning(f"Web grounding enrichment bypassed: {e}")

        # Expand prompt with camera optics & lighting physics for raster photorealistic renders only
        if request.apply_optical_physics and request.output_format != "svg" and request.style in ["photorealistic", "realistic"]:
            from opengen.brand.store import brand_kit_store
            brand = brand_kit_store.get_brand(request.brand_id) if request.brand_id else None
            if not request.prompt.startswith("Commercial photography of"):
                is_local_clip = target_provider in {"local", "diffusers", "gpu"}
                request.prompt = OpticalPromptDirector.expand_prompt(
                    raw_prompt=request.prompt,
                    style=request.style,
                    reserve_negative_space=request.reserve_negative_space,
                    brand=brand,
                    compact=is_local_clip,
                )

        # Inject standard anti-slop negative constraints if not provided
        if not request.negative_prompt:
            request.negative_prompt = OpticalPromptDirector.get_negative_prompt(request.style)

        prompt_hash = ImageCache.compute_hash(
            request.prompt,
            request.aspect_ratio,
            request.style,
            target_provider,
            output_format=request.output_format,
            transparent_background=request.transparent_background,
            seed=request.seed,
        )

        # 1. Check persistent L2 cache (stored immutably inside cache/images/, never output/)
        cached_path = None if request.bypass_cache else ImageCache.get_cached_image(prompt_hash)
        if cached_path and Path(cached_path).exists():
            logger.info("Retrieved image from L2 cache (0 credits consumed)")
            cached_src = Path(cached_path)
            ext = cached_src.suffix or (".svg" if request.output_format == "svg" else ".png")
            is_vec = ext.lower() == ".svg"
            out_file = out_dir / f"img_{prompt_hash[:16]}{ext}"
            shutil.copy2(str(cached_src), str(out_file))

            w, h = 1024, 1024
            if not is_vec:
                try:
                    with Image.open(out_file) as im:
                        w, h = im.size
                except Exception:
                    pass

            return ImageResponse(
                file_path=str(out_file),
                mime_type="image/svg+xml" if is_vec else "image/png",
                width=w,
                height=h,
                provider_used="cache",
                model_used="cache",
                cost_usd=0.0,
                is_vector=is_vec
            )

        # 2. Route to 100% open-source local-first providers with MemoryGuard protection
        is_fallback = False
        fallback_reason: Optional[str] = None
        with hardware_governor.guard("image_generation"):
            if target_provider in {"recraft", "diagram", "svg"} or request.output_format == "svg":
                raw_bytes, mime, cost = self._render_diagram_svg(request)
                ext = ".svg"
                is_vec = True
                target_provider = "diagram_svg"
                is_fallback = True
                fallback_reason = "local_diagram_svg_renderer"
            elif target_provider in ["comfy", "local_comfy"]:
                if self.local_comfy.is_available():
                    try:
                        raw_bytes, mime, cost = self.local_comfy.generate(request)
                        ext = ".png"
                        is_vec = False
                    except Exception as comfy_err:
                        raw_bytes, mime, cost, ext, is_vec, is_fallback, fallback_reason = self._fallback_raster_route(
                            request, comfy_err
                        )
                else:
                    raw_bytes, mime, cost, ext, is_vec, is_fallback, fallback_reason = self._fallback_raster_route(
                        request, RuntimeError("ComfyUI offline")
                    )
            elif target_provider in ["local", "diffusers", "gpu"]:
                if self.local_diffusers.is_available():
                    try:
                        raw_bytes, mime, cost = self.local_diffusers.generate(request)
                        ext = ".png"
                        is_vec = False
                    except Exception as local_err:
                        raw_bytes, mime, cost, ext, is_vec, is_fallback, fallback_reason = self._fallback_raster_route(
                            request, local_err
                        )
                else:
                    raw_bytes, mime, cost, ext, is_vec, is_fallback, fallback_reason = self._fallback_raster_route(
                        request, RuntimeError("Local diffusers unavailable")
                    )
            elif target_provider in ["public", "free"]:
                raw_bytes, mime, cost = self.public_ai.generate(request)
                ext = ".png" if "png" in mime else ".jpg"
                is_vec = False
            else:
                raw_bytes, mime, cost, ext, is_vec, is_fallback, fallback_reason = self._fallback_raster_route(
                    request, RuntimeError(f"Paid provider '{target_provider}' disabled; using local-first routing")
                )

        # 3. Post-Process via Compositor & Modern Vector/Shader Pipeline
        processed_bytes = ImageCompositor.process_image(raw_bytes, mime, request.transparent_background)

        # If vector style requested but raster produced, trace vector contours to SVG
        if (request.style == "vector" or request.output_format == "svg") and not is_vec:
            try:
                from opengen.engines.image.line_art import LineArtVectorTracer
                import io
                raster_img = Image.open(io.BytesIO(processed_bytes))
                svg_str = LineArtVectorTracer.trace_contours_to_svg(raster_img)
                processed_bytes = svg_str.encode("utf-8")
                ext = ".svg"
                mime = "image/svg+xml"
                is_vec = True
            except Exception as tr_err:
                logger.warning(f"Line art vector tracing fallback bypassed: {tr_err}")
        elif not is_vec and request.style in ["cinematic", "photorealistic"]:
            try:
                from opengen.engines.image.shaders import ShadercnPostProcessor
                import io
                pil_in = Image.open(io.BytesIO(processed_bytes))
                pil_out = ShadercnPostProcessor.process_pipeline(pil_in, enable_grain=True, enable_chroma=True)
                buf = io.BytesIO()
                pil_out.save(buf, format="PNG" if "png" in mime else "JPEG")
                processed_bytes = buf.getvalue()
            except Exception as sh_err:
                logger.debug(f"Shadercn post-processing bypassed: {sh_err}")

        # 4. Write to immutable L2 cache binary store AND isolated output run folder
        cache_img_dir = settings.CACHE_DIR / "images"
        cache_img_dir.mkdir(parents=True, exist_ok=True)
        cached_file = cache_img_dir / f"{prompt_hash}{ext}"
        with open(cached_file, "wb") as cf:
            cf.write(processed_bytes)

        out_file = out_dir / f"img_{prompt_hash[:16]}{ext}"
        shutil.copy2(str(cached_file), str(out_file))

        # 5. Index immutable cache entry
        ImageCache.set_cached_image(prompt_hash, str(cached_file))

        w, h = 1024, 1024
        if not is_vec:
            try:
                with Image.open(io.BytesIO(processed_bytes)) as im:
                    w, h = im.size
            except Exception:
                pass

        return ImageResponse(
            file_path=str(out_file),
            mime_type=mime,
            width=w,
            height=h,
            provider_used=target_provider,
            model_used=target_provider,
            cost_usd=cost,
            is_vector=is_vec,
            is_fallback=is_fallback,
            fallback_reason=fallback_reason,
        )

    def _fallback_raster_route(self, request: ImageRequest, root_err: Exception):
        """Tries ComfyUI, local diffusers, opt-in Public AI, and DiagramEngine SVG (or raises under strict mode)."""
        import os
        from opengen.config import is_offline_only, is_strict_no_placeholder
        from opengen.domain.errors import MissingBackendError

        if self.local_comfy.is_available():
            try:
                raw_bytes, mime, cost = self.local_comfy.generate(request)
                return raw_bytes, mime, cost, ".png", False, False, None
            except Exception as comfy_err:
                logger.info(f"Local ComfyUI skipped ({comfy_err})")
        if self.local_diffusers.is_available():
            try:
                raw_bytes, mime, cost = self.local_diffusers.generate(request)
                return raw_bytes, mime, cost, ".png", False, False, None
            except Exception as local_err:
                logger.info(f"Local diffusers failed ({local_err})")
        if is_strict_no_placeholder():
            raise MissingBackendError(
                "No local image backend (ComfyUI or Diffusers) is available. Run `opengen init` to configure one."
            )
        if not is_offline_only() and os.environ.get("OPENGEN_ALLOW_PUBLIC_AI") == "1":
            try:
                raw_bytes, mime, cost = self.public_ai.generate(request)
                ext = ".png" if "png" in mime else ".jpg"
                return raw_bytes, mime, cost, ext, False, True, "cloud_diffusion_fallback_public_ai"
            except Exception as pub_err:
                logger.info(f"Public AI failed ({pub_err}); using local DiagramEngine SVG fallback ({root_err}).")
        raw_bytes, mime, cost = self._render_diagram_svg(request)
        return raw_bytes, mime, cost, ".svg", True, True, "image_providers_unavailable_svg_fallback"

    def edit_image(
        self,
        image_path: str,
        instruction: str,
        mask_path: Optional[str] = None,
        output_path: Optional[str] = None,
    ) -> ImageResponse:
        """Applies instruction-driven edits via Local ComfyUI inpaint (if online) or Pillow compositor."""
        src = Path(image_path)
        if not src.exists():
            raise FileNotFoundError(f"Source image not found for edit: {image_path}")

        out = Path(output_path) if output_path else settings.allocate_run_dir("images")[1] / f"{src.stem}_edited.png"
        out.parent.mkdir(parents=True, exist_ok=True)

        if self.local_comfy.is_available():
            try:
                raw_bytes, mime, cost = self.local_comfy.edit_image(str(src), instruction, mask_path=mask_path)
                out.write_bytes(raw_bytes)
                with Image.open(out) as im:
                    w, h = im.size
                return ImageResponse(
                    file_path=str(out), mime_type=mime, width=w, height=h,
                    provider_used="local_comfy", model_used="comfy_inpaint", cost_usd=cost,
                )
            except Exception as exc:
                logger.info(f"ComfyUI edit skipped ({exc}); using Pillow pixel editor.")

        from PIL import ImageEnhance, ImageFilter, ImageOps
        with Image.open(src) as orig_im:
            base = orig_im.convert("RGBA")

        edited = base.copy()
        inst = instruction.lower()
        matched_edit = False
        if any(k in inst for k in ("grayscale", "monochrome", "black and white", "b&w")):
            edited = ImageOps.grayscale(edited.convert("RGB")).convert("RGBA")
            matched_edit = True
        if any(k in inst for k in ("bright", "lighten", "exposure")):
            edited = ImageEnhance.Brightness(edited).enhance(1.25)
            matched_edit = True
        if any(k in inst for k in ("dark", "moody", "dim")):
            edited = ImageEnhance.Brightness(edited).enhance(0.78)
            matched_edit = True
        if any(k in inst for k in ("contrast", "punchy", "dramatic")):
            edited = ImageEnhance.Contrast(edited).enhance(1.3)
            matched_edit = True
        if any(k in inst for k in ("vibrant", "saturate", "pop")):
            edited = ImageEnhance.Color(edited).enhance(1.35)
            matched_edit = True
        if any(k in inst for k in ("blur", "soften", "bokeh")):
            edited = edited.filter(ImageFilter.GaussianBlur(radius=3.5))
            matched_edit = True
        if any(k in inst for k in ("sharpen", "crisp", "detail")):
            edited = edited.filter(ImageFilter.SHARPEN)
            matched_edit = True
        if "invert" in inst:
            edited = ImageOps.invert(edited.convert("RGB")).convert("RGBA")
            matched_edit = True

        if mask_path and Path(mask_path).exists():
            with Image.open(mask_path) as m_im:
                alpha_mask = m_im.convert("L").resize(base.size, Image.Resampling.BILINEAR)
            edited = Image.composite(edited, base, alpha_mask)

        edited.save(str(out), format="PNG")
        fb_reason = "comfyui_offline_pillow_editor" if matched_edit else "unsupported_semantic_edit_offline_comfy_required"
        return ImageResponse(
            file_path=str(out), mime_type="image/png", width=edited.width, height=edited.height,
            provider_used="pillow_editor", model_used="instruction_compositor", cost_usd=0.0,
            is_fallback=True, fallback_reason=fb_reason,
        )

    def composite_product_shadow(
        self,
        product_png_path: str,
        background_jpg_path: str,
        output_path: str,
        light_angle_deg: float = 45.0,
        shadow_intensity: float = 0.65
    ) -> str:
        """Synthesizes dual-pass contact shadow beneath product cutout over background."""
        return StudioShadowSynthesizer.composite_product_with_contact_shadow(
            product_png_path=product_png_path,
            background_jpg_path=background_jpg_path,
            output_path=output_path,
            light_angle_deg=light_angle_deg,
            shadow_intensity=shadow_intensity
        )

    def isolate_product(
        self,
        image_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """Removes background from product image, returning transparent RGBA PNG."""
        out_p = output_path or str(Path(image_path).with_name(f"{Path(image_path).stem}_isolated.png"))
        StudioMattingEngine.remove_background(image_path, output_path=out_p)
        return str(out_p)

    def raster_to_svg(
        self,
        image_path: str,
        output_svg_path: Optional[str] = None,
        color_hex: str = "#38bdf8"
    ) -> str:
        """Traces contours and converts raster image into clean SVG file."""
        out_svg = output_svg_path or str(Path(image_path).with_suffix(".svg"))
        RasterVectorizer.vectorize_to_svg(
            image_input=image_path,
            output_svg_path=out_svg,
            color_hex=color_hex
        )
        return str(out_svg)


image_engine = ImageEngine()
