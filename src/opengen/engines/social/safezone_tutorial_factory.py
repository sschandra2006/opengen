"""
Safe-Zone Tutorial & Word-by-Word Kinetic Caption Compositor for Engine 6.
Replicates the Educational Creator Tutorial Reel specified in the Master Prompt:
- 1080x1920 (9:16) vertical composition
- Primary speaker as central focus with digital punch-in zoompan
- Word-by-word animated captions with yellow rounded highlight pills
- Prominent upper yellow rounded title hook with smooth pop-in timing
- 4 Color-coded educational screen overlays:
  1. Green translucent safe-zone box overlay (0x22C55E @ 0.22)
  2. Red translucent interface danger-zone overlays (0xEF4444 @ 0.25)
  3. White dashed horizontal guide lines (y = 220 & y = 1560)
  4. Yellow translucent horizontal highlight band (y = 820 to 980)
- Proportional 9-phase sequence adapting to any source duration
- Strict safe-zone clearances (no interference with Instagram/TikTok controls)
- Audio normalization to -14 LUFS
"""
from pathlib import Path
from typing import List, Dict, Any, Optional
import subprocess
import logging
import tempfile
import os
import shutil

from opengen.engines.social.tweet_reel_factory import check_nvenc_available
from opengen.engines.social.pill_renderer import VectorPillRenderer
from opengen.engines.social.kinetic_captions import KineticCaptionEngine
from opengen.engines.social.overlay_compositor import ProceduralOverlayCompositor
from opengen.engines.social.ui_scrubber import ScreenRecordingScrubber
from opengen.engines.social.models import KineticWordToken, PillStyleSpec
from opengen.engines.audio.timing import AudioTimingDirector

logger = logging.getLogger(__name__)


class SafeZoneTutorialCompositor:
    """Renders high-retention educational safe-zone reels with kinetic captions and overlays."""

    def __init__(self, use_nvenc: Optional[bool] = None):
        if use_nvenc is None:
            self.use_nvenc = check_nvenc_available()
        else:
            self.use_nvenc = use_nvenc and check_nvenc_available()
        self.scrubber = ScreenRecordingScrubber(use_nvenc=self.use_nvenc)

    @staticmethod
    def generate_karaoke_ass(
        word_segments: List[Dict[str, Any]],
        output_ass_path: str
    ) -> str:
        """
        Creates an Advanced SubStation Alpha (.ass) subtitle file formatted for
        word-by-word synchronized caption display in the lower-middle safe zone.
        """
        tokens: List[KineticWordToken] = []
        for s in word_segments:
            tokens.append(KineticWordToken(
                word=str(s.get("word") or s.get("text", "")).strip(),
                start=float(s.get("start", 0.0)),
                end=float(s.get("end", 2.0)),
                confidence=float(s.get("confidence", 1.0)),
                is_highlighted=bool(s.get("is_highlighted", False))
            ))
        return KineticCaptionEngine.generate_ass(tokens, output_ass_path)

    def render_safezone_reel(
        self,
        speaker_video_path: str,
        output_mp4_path: str,
        title_hook: str = "SAFE ZONE SECRET",
        duration: Optional[float] = None,
        word_segments: Optional[List[Dict[str, Any]]] = None,
        scrub_ui: bool = True
    ) -> str:
        """
        Renders the complete 9-phase educational safe-zone video via hardware FFmpeg.
        Proportionally adapts all overlays, title hooks, captions, and punch-ins.
        """
        out_path = Path(output_mp4_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        in_path = Path(speaker_video_path).resolve()

        if not in_path.exists():
            raise FileNotFoundError(f"Source video not found: {in_path}")

        # Determine effective duration
        probe = self.scrubber.probe_video(str(in_path))
        src_dur = probe.get("duration", 0.0)
        eff_duration = duration if (duration and duration > 0) else (src_dur if src_dur > 0 else 29.7)

        # Temporary working directory for generated plates
        temp_dir = Path(tempfile.mkdtemp(prefix="opengen_safezone_"))

        try:
            # 1. UI Scrubbing & 1080x1920 Normalization
            scrubbed_video = str(temp_dir / "scrubbed_base.mp4")
            if scrub_ui:
                self.scrubber.scrub_and_reframe(
                    input_video_path=str(in_path),
                    output_video_path=scrubbed_video,
                    strip_status_bar=True
                )
            else:
                scrubbed_video = str(in_path)

            # 2. Extract or Synthesize Word Tokens
            if word_segments:
                tokens = [
                    KineticWordToken(
                        word=str(s.get("word") or s.get("text", "")).strip(),
                        start=float(s.get("start", 0.0)),
                        end=float(s.get("end", 1.0)),
                        confidence=float(s.get("confidence", 1.0)),
                        is_highlighted=bool(s.get("is_highlighted", False))
                    )
                    for s in word_segments
                ]
            else:
                raw_words = AudioTimingDirector.align_word_timestamps(
                    scrubbed_video,
                    transcript_hint="NEVER place captions outside safe zones follow the rule"
                )
                tokens = [
                    KineticWordToken(
                        word=w["word"],
                        start=w["start"],
                        end=w["end"],
                        confidence=w.get("confidence", 1.0),
                        is_highlighted=w.get("acoustic_stress", 0.5) > 0.8
                    )
                    for w in raw_words
                ]

            # 3. Generate Kinetic ASS Subtitles
            ass_path = str(temp_dir / "kinetic_captions.ass")
            KineticCaptionEngine.generate_ass(tokens, ass_path)

            # 4. Generate Visual Overlay Plates
            title_pill_path = str(temp_dir / "title_pill.png")
            VectorPillRenderer.render_pill_image(
                text=title_hook,
                style=PillStyleSpec(fill_color="#FFDE00", text_color="#111827", corner_radius=44, font_size=46),
                output_png_path=title_pill_path
            )

            green_plate_path = str(temp_dir / "overlay_green_box.png")
            ProceduralOverlayCompositor.render_green_safezone_plate(green_plate_path)

            red_plate_path = str(temp_dir / "overlay_red_danger.png")
            ProceduralOverlayCompositor.render_red_danger_plate(red_plate_path)

            dashed_plate_path = str(temp_dir / "overlay_dashed_lines.png")
            ProceduralOverlayCompositor.render_dashed_guidelines_plate(dashed_plate_path)

            yellow_plate_path = str(temp_dir / "overlay_yellow_highlight.png")
            ProceduralOverlayCompositor.render_yellow_highlight_plate(yellow_plate_path)

            # 5. Calculate Proportional 9-Phase Timings based on eff_duration
            D = eff_duration
            t_p2_s, t_p2_e = round(0.10 * D, 2), round(0.24 * D, 2)   # Title Pill
            t_p3_s, t_p3_e = round(0.22 * D, 2), round(0.38 * D, 2)   # Green Box
            t_p5_s, t_p5_e = round(0.50 * D, 2), round(0.64 * D, 2)   # Red Danger
            t_p6_s, t_p6_e = round(0.62 * D, 2), round(0.74 * D, 2)   # Dashed Lines
            t_p7_s, t_p7_e = round(0.72 * D, 2), round(0.84 * D, 2)   # Yellow Band
            t_p8_s, t_p8_e = round(0.82 * D, 2), round(0.92 * D, 2)   # Title Hook Return
            t_p9_s, t_p9_e = round(0.90 * D, 2), round(1.00 * D, 2)   # Final Punch-in

            # Punch-in windows: P1 opening (t=0.5 to 2.5) and P9 final (t_p9_s to D)
            punch_cond = f"if(between(it,0.5,2.5)+between(it,{t_p9_s},{D}),1.18,1.0)"

            # Title Pill coordinates: Centered horizontally, y=260px
            # Measure title pill width/height
            from PIL import Image
            t_img = Image.open(title_pill_path)
            tw, th = t_img.size
            tx = (1080 - tw) // 2
            ty = 260

            # Use relative filenames in temp_dir to avoid Windows path-escaping issues in FFmpeg
            ff_ass = "kinetic_captions.ass"

            # 6. Assemble Complete Multi-Phase Hardware Filtergraph
            filtergraph = (
                # Stream 0: Base video scaled and punched in
                f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[base_v];"
                f"[base_v]zoompan=z='{punch_cond}':d=1:x='iw/2-(iw/zoom/2)':y='ih*0.35-(ih/zoom*0.35)':s=1080x1920[zoomed_v];"
                # Overlay 1: Green Safe-Zone Box (P3)
                f"[1:v]fade=t=in:st={t_p3_s}:d=0.25:alpha=1,fade=t=out:st={t_p3_e-0.25}:d=0.25:alpha=1[green_faded];"
                f"[zoomed_v][green_faded]overlay=0:0:enable='between(t,{t_p3_s},{t_p3_e})'[with_green];"
                # Overlay 2: Red Danger Plates (P5)
                f"[2:v]fade=t=in:st={t_p5_s}:d=0.25:alpha=1,fade=t=out:st={t_p5_e-0.25}:d=0.25:alpha=1[red_faded];"
                f"[with_green][red_faded]overlay=0:0:enable='between(t,{t_p5_s},{t_p5_e})'[with_red];"
                # Overlay 3: White Dashed Guide Lines (P6)
                f"[3:v]fade=t=in:st={t_p6_s}:d=0.25:alpha=1,fade=t=out:st={t_p6_e-0.25}:d=0.25:alpha=1[dash_faded];"
                f"[with_red][dash_faded]overlay=0:0:enable='between(t,{t_p6_s},{t_p6_e})'[with_dashed];"
                # Overlay 4: Yellow Highlight Band (P7)
                f"[4:v]fade=t=in:st={t_p7_s}:d=0.25:alpha=1,fade=t=out:st={t_p7_e-0.25}:d=0.25:alpha=1[yel_faded];"
                f"[with_dashed][yel_faded]overlay=0:0:enable='between(t,{t_p7_s},{t_p7_e})'[with_highlight];"
                # Overlay 5: Title Hook Pill (P2 and P8)
                f"[5:v]fade=t=in:st={t_p2_s}:d=0.25:alpha=1,fade=t=out:st={t_p2_e-0.25}:d=0.25:alpha=1[title_faded1];"
                f"[with_highlight][title_faded1]overlay={tx}:{ty}:enable='between(t,{t_p2_s},{t_p2_e})'[with_title1];"
                f"[5:v]fade=t=in:st={t_p8_s}:d=0.25:alpha=1,fade=t=out:st={t_p8_e-0.25}:d=0.25:alpha=1[title_faded2];"
                f"[with_title1][title_faded2]overlay={tx}:{ty}:enable='between(t,{t_p8_s},{t_p8_e})'[with_titles];"
                # Subtitles: Word-by-word kinetic captions with yellow active pills
                f"[with_titles]subtitles=filename='{ff_ass}'[final_v]"
            )

            encoder = (
                ["-c:v", "h264_nvenc", "-preset", "p5", "-b:v", "5000k"]
                if self.use_nvenc
                else ["-c:v", "libx264", "-preset", "fast", "-crf", "18"]
            )

            cmd = [
                "ffmpeg", "-y",
                "-stream_loop", "-1", "-i", scrubbed_video,
                "-loop", "1", "-i", green_plate_path,
                "-loop", "1", "-i", red_plate_path,
                "-loop", "1", "-i", dashed_plate_path,
                "-loop", "1", "-i", yellow_plate_path,
                "-loop", "1", "-i", title_pill_path,
                "-filter_complex", filtergraph,
                "-map", "[final_v]",
                "-map", "0:a?",
                "-t", str(eff_duration),
                *encoder,
                "-c:a", "aac", "-b:a", "192k",
                "-af", "loudnorm=I=-14:TP=-1.0:LRA=7",
                str(out_path)
            ]

            logger.info(f"Rendering Master Safe-Zone Tutorial Reel to {out_path}...")
            try:
                subprocess.run(cmd, check=True, capture_output=True, cwd=str(temp_dir))
            except subprocess.CalledProcessError as e:
                if self.use_nvenc:
                    logger.warning("NVENC safe-zone render failed, falling back to libx264...")
                    self.use_nvenc = False
                    return self.render_safezone_reel(speaker_video_path, output_mp4_path, title_hook, duration, word_segments, scrub_ui)
                raise RuntimeError(f"Safe-zone render failed: {e.stderr.decode('utf-8', errors='ignore')}") from e

        finally:
            # Clean up temporary overlay files
            shutil.rmtree(temp_dir, ignore_errors=True)

        return str(out_path)
