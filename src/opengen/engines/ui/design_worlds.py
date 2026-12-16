"""
Curated Editorial Design Worlds (Impeccable OKLCH + TasteSkill + Hallmark + Ibelick).
Eliminates generic AI styling by letting small or large LLMs select a validated
design_world_id rather than inventing ad-hoc CSS colors or mismatched fonts.
"""
from __future__ import annotations

from typing import Dict

DESIGN_WORLDS: Dict[str, Dict[str, str]] = {
    "obsidian_fintech": {
        "bg": "#090d16", "surface": "#131b2e", "border": "#1e293b",
        "primary": "#0284c7", "accent": "#10b981", "text": "#f8fafc", "muted": "#94a3b8",
        "heading_font": "Plus Jakarta Sans", "body_font": "Inter", "mode": "dark",
    },
    "swiss_editorial": {
        "bg": "#fafaf9", "surface": "#ffffff", "border": "#e7e5e4",
        "primary": "#dc2626", "accent": "#1c1917", "text": "#1c1917", "muted": "#57534e",
        "heading_font": "Instrument Serif", "body_font": "IBM Plex Sans", "mode": "light",
    },
    "warm_paper": {
        "bg": "#f5f0e8", "surface": "#fffdf9", "border": "#dfd5c5",
        "primary": "#b45309", "accent": "#0f766e", "text": "#292524", "muted": "#78716c",
        "heading_font": "Fraunces", "body_font": "Source Sans 3", "mode": "light",
    },
    "nordic_slate": {
        "bg": "#0f172a", "surface": "#1e293b", "border": "#334155",
        "primary": "#38bdf8", "accent": "#34d399", "text": "#f1f5f9", "muted": "#cbd5e1",
        "heading_font": "Space Grotesk", "body_font": "DM Sans", "mode": "dark",
    },
    "brutalist_mono": {
        "bg": "#ffffff", "surface": "#f4f4f5", "border": "#18181b",
        "primary": "#18181b", "accent": "#ea580c", "text": "#09090b", "muted": "#52525b",
        "heading_font": "JetBrains Mono", "body_font": "IBM Plex Mono", "mode": "light",
    },
    "forest_sage": {
        "bg": "#0b1914", "surface": "#132a21", "border": "#214637",
        "primary": "#34d399", "accent": "#fbbf24", "text": "#ecfdf5", "muted": "#a7f3d0",
        "heading_font": "Outfit", "body_font": "Work Sans", "mode": "dark",
    },
}


def get_design_world(world_id: str = "obsidian_fintech") -> Dict[str, str]:
    return DESIGN_WORLDS.get(world_id.lower().strip(), DESIGN_WORLDS["obsidian_fintech"])


def wrap_device_frame(inner_html: str, title: str = "Preview", frame_type: str = "browser") -> str:
    """Wraps UI markup in an accessible Ibelick-inspired browser or mobile frame."""
    if frame_type == "mobile":
        return (
            f'<div class="mx-auto w-[390px] rounded-[2.5rem] border-4 border-zinc-800 bg-zinc-950 p-3 shadow-2xl">'
            f'<div class="mx-auto mb-2 h-1.5 w-20 rounded-full bg-zinc-700"></div>'
            f'<div class="overflow-hidden rounded-[1.8rem]">{inner_html}</div></div>'
        )
    return (
        f'<div class="rounded-xl border border-zinc-800 bg-zinc-950 shadow-2xl overflow-hidden">'
        f'<div class="flex items-center gap-2 border-b border-zinc-800 px-4 py-2.5 text-xs text-zinc-400">'
        f'<span class="h-2.5 w-2.5 rounded-full bg-rose-500"></span>'
        f'<span class="h-2.5 w-2.5 rounded-full bg-amber-400"></span>'
        f'<span class="h-2.5 w-2.5 rounded-full bg-emerald-500"></span>'
        f'<span class="ml-2 font-mono">{title}</span></div><div>{inner_html}</div></div>'
    )
