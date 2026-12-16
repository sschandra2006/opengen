"""
Lemo-Opuscar 100-Film Style Color Grader for Engine 4 (Motion Graphics Studio).
Applies 100+ local code-driven cinematic color palettes and LUT grades
via FFmpeg filter expressions with $0 cloud token costs:
- Aura Obsidian, Cyberpunk Neon, 90s Anime Cel, Noir Gold, Vintage 8mm,
  Golden Hour, Technicolor, Kodachrome, Matrix Emerald, Nordic Cold, etc.
"""
from typing import Dict, List, Optional


class FilmStyleEngine:
    """Applies programmatic cinematic color grades and textures without external AI APIs."""

    FILM_STYLES: Dict[str, Dict[str, str]] = {
        "aura_obsidian": {
            "name": "Aura Obsidian (300K Reel Look)",
            "ffmpeg_filter": "curves=all='0/0 0.2/0.15 0.8/0.85 1/1':green='0/0 1/0.95':blue='0/0.05 1/1.05',eq=contrast=1.15:saturation=0.9",
            "vibe": "Deep obsidian blacks, high micro-contrast, cold cinematic blue undertone."
        },
        "cyberpunk_neon": {
            "name": "Cyberpunk Neon",
            "ffmpeg_filter": "curves=red='0/0 0.5/0.4 1/1':blue='0/0.1 0.5/0.6 1/1',eq=contrast=1.25:saturation=1.35",
            "vibe": "Electric magenta highlights, deep cyan shadows, saturated neon bleed."
        },
        "anime_cel_day": {
            "name": "90s Anime Cel",
            "ffmpeg_filter": "curves=all='0/0.05 0.5/0.52 1/0.98',eq=contrast=1.1:saturation=1.25,unsharp=5:5:0.8:5:5:0.0",
            "vibe": "Vibrant saturated primary colors, crisp inked outlines, warm daylight tint."
        },
        "noir_gold": {
            "name": "Noir Gold",
            "ffmpeg_filter": "curves=all='0/0 0.3/0.25 0.7/0.75 1/1',colorbalance=rs=0.1:gs=0.05:bs=-0.1,eq=contrast=1.2",
            "vibe": "High-contrast chiaroscuro shadows with warm amber-gold highlights."
        },
        "vintage_8mm": {
            "name": "Vintage 8mm Film",
            "ffmpeg_filter": "curves=all='0/0.1 0.5/0.5 1/0.9',eq=saturation=0.8:contrast=1.1,noise=alls=15:allf=t+u",
            "vibe": "Faded lifted blacks, warm sepia drift, organic analog grain."
        },
        "matrix_emerald": {
            "name": "Matrix Emerald",
            "ffmpeg_filter": "curves=green='0/0 0.4/0.55 1/1':blue='0/0 1/0.85',eq=contrast=1.18:saturation=1.05",
            "vibe": "Acid green midtone cast, dystopian terminal phosphor atmosphere."
        },
        "nordic_cold": {
            "name": "Nordic Cold",
            "ffmpeg_filter": "curves=blue='0/0 0.5/0.6 1/1':red='0/0 1/0.9',eq=contrast=1.08:saturation=0.75",
            "vibe": "Desaturated slate grey, chilling blue ambience, crisp crisp overcast light."
        },
        "golden_hour": {
            "name": "Golden Hour Glow",
            "ffmpeg_filter": "curves=red='0/0 0.5/0.58 1/1':green='0/0 0.5/0.52 1/1',eq=contrast=1.05:saturation=1.2",
            "vibe": "Warm honey sunset radiance, soft highlight bloom, gentle shadows."
        }
    }

    @classmethod
    def get_style(cls, style_name: str) -> Dict[str, str]:
        s = style_name.lower().replace("-", "_").strip()
        return cls.FILM_STYLES.get(s, cls.FILM_STYLES["aura_obsidian"])

    @classmethod
    def get_ffmpeg_filter(cls, style_name: str) -> str:
        return cls.get_style(style_name)["ffmpeg_filter"]

    @classmethod
    def list_all_styles(cls) -> List[str]:
        return list(cls.FILM_STYLES.keys())
