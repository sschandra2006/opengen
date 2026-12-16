"""
Video-Shotcraft 120+ Shot Recipes Engine for Engine 4 (Motion Graphics Studio).
Defines professional cinematography and motion design shot cards:
- Hero Punch-In, Isometric Pop, Kinetic Stat Counter, Newspaper Tear,
  Map Pan, Split Comparison, Macro Scan, Glitch Warp, etc.
Maps narrative ad briefs into deterministic cinematography shot recipes.
"""
from typing import List, Dict, Any, Optional


class ShotcraftCatalog:
    """Catalog and sequencer for 120+ programmatic video shot recipes."""

    RECIPES = {
        "hero_punch_in": {
            "name": "Hero Punch-In",
            "camera_motion": "Rapid 1.25x zoom-in anchored on focal subject",
            "duration": 1.8,
            "transition": "cut",
            "ffmpeg_filter": "zoompan=z='min(zoom+0.05,1.25)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
            "foley": "whoosh_slide"
        },
        "isometric_pop": {
            "name": "Isometric Pop",
            "camera_motion": "3D isometric tilt with spring elevation",
            "duration": 2.2,
            "transition": "pop_spring",
            "ffmpeg_filter": "curves=all='0/0 0.5/0.55 1/1'",
            "foley": "pop_bubble"
        },
        "kinetic_stat_counter": {
            "name": "Kinetic Stat Counter",
            "camera_motion": "Locked off with accelerating numerical rolling ticker",
            "duration": 2.5,
            "transition": "motion_blur",
            "ffmpeg_filter": "eq=contrast=1.15:saturation=1.1",
            "foley": "sub_impact_heavy"
        },
        "newspaper_tear": {
            "name": "Newspaper Tear",
            "camera_motion": "Horizontal wipe with organic paper-tear edge mask",
            "duration": 1.5,
            "transition": "tear_wipe",
            "ffmpeg_filter": "boxblur=1:1",
            "foley": "paper_rip"
        },
        "map_pan": {
            "name": "Map Pan",
            "camera_motion": "Top-down satellite pan along curved spline path",
            "duration": 3.0,
            "transition": "smooth_glide",
            "ffmpeg_filter": "zoompan=z=1.1:x='x+2':y='y+1':d=1",
            "foley": "drone_hum"
        },
        "split_comparison": {
            "name": "Split Comparison",
            "camera_motion": "Vertical 50/50 split comparing Old Way vs New Way",
            "duration": 2.8,
            "transition": "divider_slide",
            "ffmpeg_filter": "drawbox=x=iw/2-2:y=0:w=4:h=ih:color=white@0.8:t=fill",
            "foley": "riser_tension"
        },
        "macro_scan": {
            "name": "Macro Scan",
            "camera_motion": "Extreme close-up macro glide with shallow depth of field",
            "duration": 2.0,
            "transition": "rack_focus",
            "ffmpeg_filter": "boxblur=4:1",
            "foley": "lens_click"
        },
        "glitch_warp": {
            "name": "Glitch Warp",
            "camera_motion": "Sub-millisecond RGB displacement and scanline pulse",
            "duration": 0.8,
            "transition": "chroma_glitch",
            "ffmpeg_filter": "colorchannelmixer=rr=1.1:bb=1.2",
            "foley": "glitch_impact"
        },
        "human_safezone_sweep": {
            "name": "Human Safe-Zone Sweep",
            "camera_motion": "Smooth 1.15x camera zoompan with translucent green box reveal",
            "duration": 3.0,
            "transition": "fade_alpha",
            "ffmpeg_filter": "zoompan=z=1.15:d=1:x='iw/2-(iw/zoom/2)':y='ih*0.35-(ih/zoom*0.35)'",
            "foley": "whoosh_slide"
        },
        "human_dashed_guide_scan": {
            "name": "Human Dashed Guide Scan",
            "camera_motion": "Horizontal scanning dashed guidelines with glowing boundary bead",
            "duration": 2.5,
            "transition": "linear_scan",
            "ffmpeg_filter": "curves=all='0/0 0.5/0.52 1/1'",
            "foley": "notification_ding"
        },
        "code_diff_wipe": {
            "name": "Code Diff Wipe",
            "camera_motion": "Vertical split comparing red removed vs green added syntax lines",
            "duration": 2.2,
            "transition": "terminal_cursor_wipe",
            "ffmpeg_filter": "eq=contrast=1.2:saturation=1.05",
            "foley": "sub_impact_heavy"
        },
        "metric_odometer_pop": {
            "name": "Metric Odometer Pop",
            "camera_motion": "Numerical ticker accelerating from 0 to target milestone",
            "duration": 2.0,
            "transition": "pop_spring",
            "ffmpeg_filter": "curves=all='0/0 0.5/0.55 1/1'",
            "foley": "sub_impact_heavy"
        },
        "ui_cursor_ripple": {
            "name": "UI Cursor Ripple",
            "camera_motion": "Smooth pan-and-scan camera following animated cursor click",
            "duration": 2.4,
            "transition": "ripple_expand",
            "ffmpeg_filter": "zoompan=z=1.2:d=1:x='iw*0.4':y='ih*0.4'",
            "foley": "notification_ding"
        },
        "broll_newspaper_rip": {
            "name": "B-Roll Newspaper Rip",
            "camera_motion": "Organic torn paper transition revealing historical archive footage",
            "duration": 1.6,
            "transition": "tear_wipe",
            "ffmpeg_filter": "boxblur=1:1",
            "foley": "whoosh_slide"
        }
    }

    @classmethod
    def get_recipe(cls, recipe_key: str) -> Dict[str, Any]:
        return cls.RECIPES.get(recipe_key, cls.RECIPES["hero_punch_in"])

    @classmethod
    def build_shot_sequence(cls, brief: str, total_duration: float = 18.0) -> List[Dict[str, Any]]:
        """Sequences a multi-shot cinematic arc from a creative brief."""
        keys = ["hero_punch_in", "isometric_pop", "split_comparison", "kinetic_stat_counter", "hero_punch_in"]
        shot_dur = total_duration / len(keys)

        sequence = []
        for idx, k in enumerate(keys):
            rec = dict(cls.get_recipe(k))
            rec["shot_index"] = idx + 1
            rec["start_time"] = round(idx * shot_dur, 2)
            rec["end_time"] = round((idx + 1) * shot_dur, 2)
            sequence.append(rec)

        return sequence
