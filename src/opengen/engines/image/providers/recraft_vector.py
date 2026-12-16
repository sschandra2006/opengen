"""
Recraft AI Vector V4 Adapter.
Generates true, scalable, multi-layer SVG vector assets.
"""
import logging
from typing import Tuple
import httpx
from opengen.config import settings
from opengen.domain.image import ImageRequest
from opengen.engines.image.providers.base import AbstractImageProvider
from opengen.domain.errors import ProviderError

logger = logging.getLogger(__name__)

class RecraftVectorAdapter(AbstractImageProvider):
    """Adapter for Recraft AI Vector V4 API generating clean SVGs."""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.RECRAFT_API_KEY
        self.endpoint = "https://external.api.recraft.ai/v1/images/generations"
        self.last_is_fallback = False

    def generate(self, request: ImageRequest) -> Tuple[bytes, str, float]:
        self.last_is_fallback = False
        if not self.api_key:
            # Structured DiagramEngine SVG fallback rather than a static solid blue rectangle
            from opengen.engines.image.diagram_engine import DiagramEngine
            self.last_is_fallback = True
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

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "prompt": request.prompt,
            "style": "vector_illustration",
            "model": "recraft-v4-vector",
            "format": "svg"
        }

        try:
            with httpx.Client(timeout=60.0) as client:
                res = client.post(self.endpoint, json=payload, headers=headers)
                res.raise_for_status()
                data = res.json()
                svg_url = data["data"][0]["url"]
                svg_res = client.get(svg_url)
                return svg_res.content, "image/svg+xml", 0.040
        except Exception as e:
            logger.error(f"Recraft Vector generation failed: {e}")
            raise ProviderError(f"Recraft generation failed: {e}") from e
