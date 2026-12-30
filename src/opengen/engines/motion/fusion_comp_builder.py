"""
Phase 51: DaVinci Resolve 21 Fusion 3D `.comp` & `.fcpxml` Generator (`fusion_comp_builder.py`).

Reverse-engineered from Reel #1 (`DhfSLBFuYnh`) clean 3D architecture:
- Upright (`0°` tilt), sharp-cornered, borderless floating `ImagePlane3D` lanes
- Converging `Merge3D` <- `Camera3D` (smooth forward Z-dolly, `0°` roll) -> `Renderer3D`
- Zero extra text/voice/SFX; emits editable `.comp` Lua + `.fcpxml` timeline for DaVinci Resolve.
"""
from __future__ import annotations

import html
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


def _lua_str(path_str: str) -> str:
    return path_str.replace("\\", "/")


def build_fusion_photo_comp(
    photo_paths: Sequence[str | Path],
    output_comp_path: str | Path,
    duration_sec: float = 6.0,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    bg_rgb: tuple[float, float, float] = (0.025, 0.042, 0.078),
    seed: int = 17,
) -> Dict[str, Any]:
    """Emits an editable DaVinci Resolve Fusion `.comp` file with parallel ImagePlane3D lanes."""
    photos = [str(Path(p).resolve()) for p in photo_paths if p]
    if not photos:
        raise ValueError("build_fusion_photo_comp requires at least 1 photo path.")

    frames = max(2, int(round(duration_sec * fps)))
    n = len(photos)
    tools: List[str] = []
    merge_inputs: List[str] = []

    # Deterministic scattered X/Y/Z depth layout (0° tilt, generous breathing room!)
    phi = 2.399963229728653  # golden angle for uniform non-overlapping spread
    z_start = -1.2
    z_spacing = 1.15
    cam_z_end = z_start - n * z_spacing + 1.8

    for i, p_str in enumerate(photos):
        lane = i + 1
        ang = (i + seed) * phi
        rad_x = 0.28 + 0.48 * ((i % 3) / 2.0)
        rad_y = 0.24 + 0.62 * (((i + 1) % 4) / 3.0)
        tx = round(math.cos(ang) * rad_x, 4)
        ty = round(math.sin(ang) * rad_y, 4)
        tz = round(z_start - i * z_spacing, 4)
        scale_val = round(0.88 + 0.18 * ((i * 7) % 5) / 4.0, 3)

        loader_name = f"Loader_{lane:02d}"
        plane_name = f"ImagePlane3D_{lane:02d}"
        tools.append(
            f'\t\t{loader_name} = Loader {{\n'
            f'\t\t\tClips = {{\n'
            f'\t\t\t\tClip {{\n'
            f'\t\t\t\t\tID = "Clip1",\n'
            f'\t\t\t\t\tFilename = "{_lua_str(p_str)}",\n'
            f'\t\t\t\t\tFormatID = "JpegFormat",\n'
            f'\t\t\t\t\tLength = {frames},\n'
            f'\t\t\t\t\tLoop = 1,\n'
            f'\t\t\t\t}},\n'
            f'\t\t\t}},\n'
            f'\t\t}},'
        )
        # Upright 0° tilt, sharp borderless card
        tools.append(
            f'\t\t{plane_name} = ImagePlane3D {{\n'
            f'\t\t\tInputs = {{\n'
            f'\t\t\t\t["Transform3DOp.Translate.X"] = Input {{ Value = {tx}, }},\n'
            f'\t\t\t\t["Transform3DOp.Translate.Y"] = Input {{ Value = {ty}, }},\n'
            f'\t\t\t\t["Transform3DOp.Translate.Z"] = Input {{ Value = {tz}, }},\n'
            f'\t\t\t\t["Transform3DOp.Rotate.X"] = Input {{ Value = 0, }},\n'
            f'\t\t\t\t["Transform3DOp.Rotate.Y"] = Input {{ Value = 0, }},\n'
            f'\t\t\t\t["Transform3DOp.Rotate.Z"] = Input {{ Value = 0, }},\n'
            f'\t\t\t\t["Transform3DOp.Scale.X"] = Input {{ Value = {scale_val}, }},\n'
            f'\t\t\t\tMaterialInput = Input {{\n'
            f'\t\t\t\t\tSourceOp = "{loader_name}",\n'
            f'\t\t\t\t\tSource = "Output",\n'
            f'\t\t\t\t}},\n'
            f'\t\t\t}},\n'
            f'\t\t}},'
        )
        merge_inputs.append(
            f'\t\t\t\tSceneInput{lane} = Input {{\n'
            f'\t\t\t\t\tSourceOp = "{plane_name}",\n'
            f'\t\t\t\t\tSource = "Output",\n'
            f'\t\t\t\t}},'
        )

    cam_slot = n + 1
    tools.append(
        f'\t\tCamera3D_Main = Camera3D {{\n'
        f'\t\t\tInputs = {{\n'
        f'\t\t\t\t["Transform3DOp.Translate.Z"] = Input {{\n'
        f'\t\t\t\t\tSourceOp = "CameraDollyZ",\n'
        f'\t\t\t\t\tSource = "Value",\n'
        f'\t\t\t\t}},\n'
        f'\t\t\t\tAoV = Input {{ Value = 34, }},\n'
        f'\t\t\t}},\n'
        f'\t\t}},'
    )
    tools.append(
        f'\t\tCameraDollyZ = BezierSpline {{\n'
        f'\t\t\tKeyFrames = {{\n'
        f'\t\t\t\t[0] = {{ 2.8, RH = {{ {frames * 0.33:.1f}, 2.2 }}, Flags = {{ Linear = false }} }},\n'
        f'\t\t\t\t[{frames - 1}] = {{ {cam_z_end:.3f}, LH = {{ {frames * 0.67:.1f}, {cam_z_end + 0.8:.3f} }}, Flags = {{ Linear = false }} }},\n'
        f'\t\t\t}},\n'
        f'\t\t}},'
    )
    merge_inputs.append(
        f'\t\t\t\tSceneInput{cam_slot} = Input {{\n'
        f'\t\t\t\t\tSourceOp = "Camera3D_Main",\n'
        f'\t\t\t\t\tSource = "Output",\n'
        f'\t\t\t\t}},'
    )
    tools.append(
        '\t\tMerge3D_Main = Merge3D {\n'
        '\t\t\tInputs = {\n' + "\n".join(merge_inputs) + '\n'
        '\t\t\t},\n'
        '\t\t},'
    )
    r, g, b = bg_rgb
    tools.append(
        f'\t\tBackground_Canvas = Background {{\n'
        f'\t\t\tInputs = {{\n'
        f'\t\t\t\tWidth = Input {{ Value = {width}, }},\n'
        f'\t\t\t\tHeight = Input {{ Value = {height}, }},\n'
        f'\t\t\t\tTopLeftRed = Input {{ Value = {r}, }},\n'
        f'\t\t\t\tTopLeftGreen = Input {{ Value = {g}, }},\n'
        f'\t\t\t\tTopLeftBlue = Input {{ Value = {b}, }},\n'
        f'\t\t\t}},\n'
        f'\t\t}},'
    )
    tools.append(
        f'\t\tRenderer3D_Main = Renderer3D {{\n'
        f'\t\t\tInputs = {{\n'
        f'\t\t\t\tWidth = Input {{ Value = {width}, }},\n'
        f'\t\t\t\tHeight = Input {{ Value = {height}, }},\n'
        f'\t\t\t\tSceneInput = Input {{\n'
        f'\t\t\t\t\tSourceOp = "Merge3D_Main",\n'
        f'\t\t\t\t\tSource = "Output",\n'
        f'\t\t\t\t}},\n'
        f'\t\t\t}},\n'
        f'\t\t}},'
    )
    tools.append(
        '\t\tFinalComp = Merge {\n'
        '\t\t\tInputs = {\n'
        '\t\t\t\tBackground = Input { SourceOp = "Background_Canvas", Source = "Output", },\n'
        '\t\t\t\tForeground = Input { SourceOp = "Renderer3D_Main", Source = "Output", },\n'
        '\t\t\t},\n'
        '\t\t},'
    )
    tools.append(
        '\t\tMediaOut1 = MediaOut {\n'
        '\t\t\tInputs = {\n'
        '\t\t\t\tInput = Input { SourceOp = "FinalComp", Source = "Output", },\n'
        '\t\t\t},\n'
        '\t\t},'
    )

    comp_txt = (
        "Composition {\n"
        f"\tCurrentTime = 0,\n"
        f"\tRenderRange = {{ 0, {frames - 1} }},\n"
        f"\tGlobalRange = {{ 0, {frames - 1} }},\n"
        "\tTools = ordered() {\n"
        + "\n".join(tools)
        + "\n\t},\n"
        "}\n"
    )
    out = Path(output_comp_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(comp_txt, encoding="utf-8")
    return {
        "comp_path": str(out),
        "lane_count": n,
        "frames": frames,
        "duration_sec": round(duration_sec, 2),
    }


def build_resolve_fcpxml(
    clips: Sequence[Dict[str, Any]],
    output_fcpxml_path: str | Path,
    project_name: str = "OpenGen_2026_Travel_Reel",
    music_path: Optional[str | Path] = None,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
) -> Dict[str, Any]:
    """Emits a clean FCPXML v1.10 timeline importable directly into DaVinci Resolve 21."""
    resources: List[str] = [
        f'        <format id="r1" name="FFVideoFormatVertical" frameDuration="1/{fps}s" width="{width}" height="{height}"/>'
    ]
    spine_items: List[str] = []
    offset_frames = 0

    for idx, clip in enumerate(clips, start=2):
        rid = f"r{idx}"
        dur_f = max(1, int(round(float(clip["duration_sec"]) * fps)))
        src_uri = "file:///" + _lua_str(str(Path(clip["path"]).resolve())).lstrip("/")
        name = html.escape(str(clip.get("name") or Path(clip["path"]).stem))
        resources.append(
            f'        <asset id="{rid}" name="{name}" src="{html.escape(src_uri)}" start="0s" duration="{dur_f}/{fps}s" hasVideo="1" format="r1"/>'
        )
        spine_items.append(
            f'                        <asset-clip name="{name}" ref="{rid}" offset="{offset_frames}/{fps}s" duration="{dur_f}/{fps}s" start="0s"/>'
        )
        offset_frames += dur_f

    audio_elem = ""
    if music_path:
        aid = f"r{len(clips) + 2}"
        m_uri = "file:///" + _lua_str(str(Path(music_path).resolve())).lstrip("/")
        resources.append(
            f'        <asset id="{aid}" name="Music" src="{html.escape(m_uri)}" start="0s" duration="{offset_frames}/{fps}s" hasAudio="1"/>'
        )
        audio_elem = (
            f'\n                            <asset-clip name="Music" ref="{aid}" lane="-1" offset="0s" duration="{offset_frames}/{fps}s" start="0s"/>'
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE fcpxml>\n'
        '<fcpxml version="1.10">\n'
        '    <resources>\n'
        + "\n".join(resources) + "\n"
        '    </resources>\n'
        '    <library>\n'
        f'        <event name="{html.escape(project_name)}">\n'
        f'            <project name="{html.escape(project_name)}">\n'
        f'                <sequence format="r1" duration="{offset_frames}/{fps}s">\n'
        '                    <spine>\n'
        + "\n".join(spine_items) + audio_elem + "\n"
        '                    </spine>\n'
        '                </sequence>\n'
        '            </project>\n'
        '        </event>\n'
        '    </library>\n'
        '</fcpxml>\n'
    )
    out = Path(output_fcpxml_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(xml, encoding="utf-8")
    return {
        "fcpxml_path": str(out),
        "clip_count": len(clips),
        "total_duration_sec": round(offset_frames / fps, 3),
        "music_attached": bool(music_path),
    }
