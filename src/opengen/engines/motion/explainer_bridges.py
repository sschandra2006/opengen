"""
Compiled Programmatic Explainer Bridges (Motion Canvas & Manim).
Generates parameterized TS/Python explainer scripts from OpenGen IR so small LLMs
never write raw animation syntax from scratch.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict

from opengen.hardware.capabilities import CapabilityMatrix


class ExplainerBridges:
    """Capability-gated bridges for Motion Canvas (TS) and Manim (Python/OpenGL)."""

    @classmethod
    def can_run_manim(cls) -> bool:
        caps = CapabilityMatrix.snapshot()
        return bool(caps.get("binaries", {}).get("manim") or caps.get("packages", {}).get("manim_py"))

    @classmethod
    def can_run_motion_canvas(cls) -> bool:
        caps = CapabilityMatrix.snapshot()
        return bool(caps.get("binaries", {}).get("node") or caps.get("binaries", {}).get("bun"))

    @classmethod
    def compile_manim_scene(cls, title: str, formula_or_text: str, output_py_path: str) -> str:
        safe_title = title.replace('"', "'")[:60]
        safe_body = formula_or_text.replace('"', "'")[:120]
        code = (
            "from manim import *\n\n"
            "class OpenGenExplainer(Scene):\n"
            "    def construct(self):\n"
            f'        heading = Text("{safe_title}", font_size=42, color=BLUE_B)\n'
            f'        body = Text("{safe_body}", font_size=28).next_to(heading, DOWN, buff=0.6)\n'
            "        self.play(Write(heading))\n"
            "        self.play(FadeIn(body, shift=UP*0.3))\n"
            "        self.wait(1.5)\n"
        )
        out = Path(output_py_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        from opengen.engines.code.verifier import verify_syntax
        check = verify_syntax(code, language="python")
        if not check["valid"]:
            raise ValueError(f"Generated Manim script failed syntax check: {check['error']}")
        out.write_text(code, encoding="utf-8")
        return str(out)

    @classmethod
    def compile_motion_canvas_scene(cls, title: str, accent_hex: str = "#38bdf8", output_ts_path: str = "scene.tsx") -> str:
        safe_title = title.replace("`", "'")[:60]
        tsx = (
            "import {makeScene2D, Txt, Rect} from '@motion-canvas/2d';\n"
            "import {all, createRef} from '@motion-canvas/core';\n\n"
            "export default makeScene2D(function* (view) {\n"
            "  const card = createRef<Rect>();\n"
            f"  view.add(<Rect ref={{card}} width={{860}} height={{220}} radius={{24}} fill=\"#131b2e\" stroke=\"{accent_hex}\" lineWidth={{3}}>"
            f"<Txt text=\"{safe_title}\" fill=\"#f8fafc\" fontSize={{44}} fontWeight={{700}} /></Rect>);\n"
            "  yield* all(card().scale(1.04, 0.5).to(1, 0.4));\n"
            "});\n"
        )
        out = Path(output_ts_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(tsx, encoding="utf-8")
        return str(out)

    @classmethod
    def render_manim_if_available(cls, script_path: str, quality: str = "l") -> Dict[str, Any]:
        if not cls.can_run_manim():
            return {"rendered": False, "reason": "manim not installed"}
        from opengen.hardware.bootstrap import ToolchainBootstrapper
        manim_bin = ToolchainBootstrapper.resolve_binary("manim") or "manim"
        res = subprocess.run([manim_bin, f"-q{quality}", script_path, "OpenGenExplainer"], capture_output=True, text=True, timeout=120)
        return {"rendered": res.returncode == 0, "stderr": res.stderr[-300:] if res.returncode != 0 else ""}

    @classmethod
    def can_run_remotion(cls) -> bool:
        from opengen.hardware.bootstrap import ToolchainBootstrapper
        return bool(ToolchainBootstrapper.resolve_binary("remotion") or (cls.can_run_motion_canvas() and ToolchainBootstrapper.resolve_binary("npx")))

    @classmethod
    def default_explainer_backend(cls) -> str:
        """Defaults strictly to MIT-licensed programmatic video engines (Motion Canvas / Manim)."""
        return "motion_canvas" if cls.can_run_motion_canvas() else "manim"

    @classmethod
    def compile_remotion_scene(
        cls,
        title: str,
        subtitle: str = "Compiled Explainer",
        accent_hex: str = "#38bdf8",
        output_tsx_path: str = "RemotionScene.tsx",
        allow_remotion: bool = False,
    ) -> str:
        """Generates a React/Remotion TSX composition ONLY when allow_remotion=True (commercial license opt-in)."""
        if not allow_remotion:
            raise PermissionError(
                "Remotion requires explicit opt-in (`allow_remotion=True`) due to commercial licensing terms; "
                "default to MIT-licensed `Motion Canvas` or `Manim`."
            )
        safe_title = title.replace('"', "'")[:60]
        safe_sub = subtitle.replace('"', "'")[:90]
        tsx = (
            'import React from "react";\n'
            'import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from "remotion";\n\n'
            "export const OpenGenRemotionScene: React.FC = () => {\n"
            "  const frame = useCurrentFrame();\n"
            "  const {fps} = useVideoConfig();\n"
            "  const scale = spring({frame, fps, config: {damping: 14, stiffness: 120}});\n"
            "  return (\n"
            '    <AbsoluteFill style={{backgroundColor: "#090d16", justifyContent: "center", alignItems: "center"}}>\n'
            f'      <div style={{transform: `scale(${{scale}})`, border: "2px solid {accent_hex}", borderRadius: 24, padding: 48, maxWidth: 860}}>\n'
            f'        <h1 style={{color: "#f8fafc", fontSize: 54, margin: 0}}>{safe_title}</h1>\n'
            f'        <p style={{color: "#94a3b8", fontSize: 28, marginTop: 16}}>{safe_sub}</p>\n'
            "      </div>\n"
            "    </AbsoluteFill>\n"
            "  );\n"
            "};\n"
        )
        out = Path(output_tsx_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(tsx, encoding="utf-8")
        return str(out)

    @classmethod
    def render_remotion_if_available(
        cls,
        tsx_path: str,
        output_mp4_path: str,
        composition_id: str = "OpenGenRemotionScene",
    ) -> Dict[str, Any]:
        """Renders Remotion TSX when remotion CLI is present, otherwise returns script_ready_fallback."""
        from opengen.hardware.bootstrap import ToolchainBootstrapper
        remotion_bin = ToolchainBootstrapper.resolve_binary("remotion")
        if not remotion_bin:
            return {"rendered": False, "backend": "script_ready_fallback", "tsx_path": str(tsx_path)}
        res = subprocess.run(
            [remotion_bin, "render", str(tsx_path), composition_id, str(output_mp4_path)],
            capture_output=True, text=True, timeout=120,
        )
        return {
            "rendered": res.returncode == 0 and Path(output_mp4_path).exists(),
            "backend": "remotion_cli" if res.returncode == 0 else "script_ready_fallback",
            "file_path": str(output_mp4_path),
            "tsx_path": str(tsx_path),
        }
