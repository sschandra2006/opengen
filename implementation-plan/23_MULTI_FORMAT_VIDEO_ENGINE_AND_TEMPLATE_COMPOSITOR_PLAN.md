# Implementation Plan 23: Universal Multi-Format Video Engine & Dynamic Template Compositor
## Architectural Blueprint for Human-Centric Educational Reels, Developer Code Velocity, Data/Metric Explainers, UI Demos, Documentary B-Roll & Social Split-Screen Formats

> **Plan ID:** `PLAN-23-MULTI-FORMAT-VIDEO-2026`  
> **Workspace Target:** `F:\document generator\opengen`  
> **Target Subsystems:** `src/opengen/engines/social`, `src/opengen/engines/motion`, `src/opengen/engines/audio`, `src/opengen/creative`, `src/opengen/cli`  
> **Status:** APPROVED FOR IMPLEMENTATION  

---

## 1. Executive Vision & Core Philosophy

The goal of this implementation plan is to elevate OpenGen's video generation capabilities from single-template scripts into a **Universal Multi-Format Video Engine**. 

While the provided Master Prompt defines a gold-standard **Educational Talking-Head Creator Reel** (featuring human speakers, upper yellow title hooks, word-by-word kinetic captions with yellow rounded pill highlights, 9-phase educational overlays, and speech-motivated punch-ins), modern content ecosystems demand versatility. The engine must accept diverse input data types—including **human talking-head footage, software screen recordings, raw code diffs, tabular CSV/JSON financial metrics, and narrative text prompts**—and dynamically compose them into platform-compliant, high-retention 9:16 vertical videos ($1080 \times 1920$).

```
==================================================================================================
                        OPENGEN UNIVERSAL MULTI-FORMAT VIDEO ENGINE
==================================================================================================
INPUT DATA STREAM                                              VISUAL FORMAT ARCHETYPES
-----------------                                              ------------------------
[Human Speaker Video / Podcast Clip]       ---+             -> [1. HUMAN EDUCATIONAL TUTORIAL]
[Screen Recording / App Walkthrough]          |                [2. CODE & DEVELOPER VELOCITY]
[Code Repository / Terminal Session]          +--> [FORMAT  ]-> [3. METRICS, FINANCE & KPI POP]
[Tabular Financial / Metric Dataset]          |    [ROUTER  ]  [4. SAAS PRODUCT & FEATURE BLITZ]
[Narrative Script / Audio Voiceover]          |                [5. DOCUMENTARY COLLAGE & B-ROLL]
[Social Media Post / Tweet Metadata]       ---+                [6. SPLIT-SCREEN REACTION/VERSUS]
                                                               [7. TWEET AURA GLASSERPHISM]
                                                                              |
                                                                              v
[COMPOSITOR PIPELINE] <-------------------------------------------------------+
├── 1. UI Scrubber & Aspect Guard (Strips status bars, platform chrome, black bars)
├── 2. Audio Forced Alignment (Word timestamps, acoustic stress detection)
├── 3. Saliency & Face Protection (Exclusion corridor prevents text on facial features)
├── 4. Vector Pill & Kinetic Caption Engine (Anti-aliased rounded pills, active highlights)
├── 5. Multi-Phase Overlay Compositor (Safe zones, danger plates, dashed lines, highlight bands)
└── 6. Tier G6 Quality Gauntlet (12 pre-flight verification checks)
                                      |
                                      v
FINAL OUTPUT: 1080x1920 MP4 (H.264 / NVENC / libx264)
==================================================================================================
```

---

## 2. The 7 Universal Visual Format Archetypes

To prevent the engine from being locked into a single aesthetic, the compositor will support **7 distinct format archetypes**, each tailored to a specific data modality and audience expectation:

### Archetype 1: Human Creator / Talking-Head Educational Reel (The Master Template)
* **Primary Data Input:** Recorded video of a human speaker, interview, or tutorial screen recording.
* **Composition & Framing:** 
  * Primary speaker framed as vertical medium close-up, eyes positioned along the upper third line ($y \approx 640\text{px}$).
  * Upper Safe Zone ($y = 240 - 420\text{px}$): Yellow rounded title hook (`#FFDE00`, $r = 48\text{px}$, bold sans-serif `#111827`).
  * Middle Zone ($y = 420 - 1350\text{px}$): Speaker gestures, green translucent safe-zone box overlay (`0x22C55E` @ 0.22), yellow horizontal highlight band.
  * Lower-Middle Zone ($y = 1380 - 1540\text{px}$): Word-by-word kinetic captions with yellow rounded pill backgrounds on stressed words.
  * Danger Zones ($y < 220\text{px}$ and $y > 1560\text{px}$): Red translucent warning overlays (`0xEF4444` @ 0.25) bounded by thin white dashed lines during demonstration.
* **Camera Effects:** Subtle digital punch-in ($1.15\times - 1.25\times$) motivated strictly by speech emphasis and narrative transitions.

### Archetype 2: Code & Developer Velocity Reel
* **Primary Data Input:** Code snippets, Git diffs, terminal command sessions, GitHub repository URLs.
* **Composition & Framing:**
  * Background: Dark obsidian surface (`#050811`) with subtle glowing terminal grid lines or ambient noise.
  * Upper Region: Monospaced topic badge (e.g. `$ opengen compile --prod`) inside a cyan rounded pill (`#00F0FF` border).
  * Middle Focus: High-contrast syntax-highlighted code editor window with simulated typing cursor, line highlight sweeps, and colored diff markers (`+` green, `-` red).
  * Lower-Middle: Monospaced kinetic captions with cyan or amber pill highlights.
  * Audio: Mechanical keyboard Foley sound design synced with character typing + sub-bass drops on command execution.

### Archetype 3: Metrics, Finance & KPI Explainer
* **Primary Data Input:** CSV/JSON datasets, quarterly financial figures, growth metrics, conversion percentages.
* **Composition & Framing:**
  * Upper Region: Metric milestone header inside an emerald green rounded pill (`#10B981` or `#FFDE00`).
  * Middle Focus: Large accelerating rolling odometer stat counter (e.g. `$0 -> $1,420,000`), accompanied by animated spline area charts and before-and-after metric comparison cards.
  * Lower-Middle: High-legibility captions explaining the insight.
  * Visual Effects: Pulsing highlight rings around inflection points, grid hairline scales, and subtle camera drift.

### Archetype 4: SaaS Product UI & Feature Blitz
* **Primary Data Input:** Desktop or web application screen recordings, software feature walkthroughs.
* **Composition & Framing:**
  * Screen Scrubber: Automated removal of browser tabs, OS taskbars, and URL bars.
  * Camera Reframing: Dynamic smooth pan-and-scan following cursor clicks and modal popups.
  * Isometric Popout: Transforming flat UI cards into 3D floating tilted layers with soft drop shadows.
  * Annotations: Floating callout arrows, pulsed click ripple rings, and feature badges.

### Archetype 5: Documentary Collage & Narrative B-Roll
* **Primary Data Input:** Historical imagery, documentary script, stock B-roll clips, voiceover narration.
* **Composition & Framing:**
  * Dynamic multi-layer collage with organic paper-tear edge masks, map pans with glowing route lines, and archival photo Ken Burns zooms.
  * Cinematic color grading (warm 35mm film grain, subtle halation).
  * Punchy center-staged title cards with cinematic serif or bold grotesk typography.

### Archetype 6: Split-Screen Comparison & Reaction
* **Primary Data Input:** Two video streams (e.g. Speaker reaction + demonstration video, or "Old Way" vs. "New Way").
* **Composition & Framing:**
  * 50/50 vertical split or 40/60 top-bottom split.
  * Animated dividing hairline with glowing accent bead.
  * Top Panel: Human speaker / reactor with face tracking and kinetic reaction captions.
  * Bottom Panel: Demonstration footage, code run, or workflow comparison.

### Archetype 7: Social Media Post / Tweet Aura (Existing Enhanced)
* **Primary Data Input:** Social media post text, handle, avatar, background B-roll or anime clip.
* **Composition & Framing:**
  * 3-tier vertical composition: ambient blurred top plate, centered dark glassmorphism card with verified badge and emotional hook, bottom engaging loop + callout banner.

---

## 3. Unified Media Intermediate Representation (`VideoProjectIR` v1.2.0)

To unify these formats under a single extensible data contract, the `MotionProjectIR` and `StagedReelIR` schemas will be expanded into `VideoProjectIR` v1.2.0:

```python
class VisualFormatType(str, Enum):
    HUMAN_EDUCATIONAL = "human_educational"       # Master Prompt Template
    CODE_VELOCITY = "code_velocity"               # Code diffs & terminal
    METRIC_EXPLAINER = "metric_explainer"         # KPI counters & charts
    SAAS_FEATURE_BLITZ = "saas_feature_blitz"     # UI screen pans & popouts
    DOCUMENTARY_BROLL = "documentary_broll"       # Paper tear & map pans
    SPLIT_COMPARISON = "split_comparison"         # 50/50 reaction or versus
    TWEET_AURA = "tweet_aura"                     # 3-tier glass card

class PillStyleSpec(BaseModel):
    fill_color: str = "#FFDE00"                   # Hex color
    text_color: str = "#111827"                   # Contrasting text color
    corner_radius: int = 40                       # Radius in px
    padding_x: int = 40                           # Horizontal padding
    padding_y: int = 16                           # Vertical padding
    drop_shadow: bool = True                      # Soft drop shadow
    border_color: Optional[str] = None
    border_width: int = 0

class OverlaySpec(BaseModel):
    type: str                                     # "safe_zone_box", "danger_zone", "dashed_line", "highlight_band"
    color: str                                    # Hex color
    opacity: float                                # Alpha (0.0 to 1.0)
    bounding_box: Tuple[int, int, int, int]       # (x, y, w, h)
    start_time: float                             # In seconds
    end_time: float                               # In seconds
    fade_duration: float = 0.25                   # Smooth alpha in/out
    style: Optional[str] = "solid"                # "solid", "dashed", "pill"

class KineticWordToken(BaseModel):
    word: str
    start: float
    end: float
    confidence: float = 1.0
    acoustic_stress: float = 0.5                  # 0.0 to 1.0
    is_highlighted: bool = False                  # Receives yellow rounded pill
    custom_pill: Optional[PillStyleSpec] = None

class VideoProjectIR(BaseModel):
    schema_version: str = "1.2.0"
    project_id: str
    format_type: VisualFormatType
    aspect_ratio: str = "9:16"                    # 1080x1920
    duration: float
    fps: int = 30
    title_hook: Optional[str] = None
    title_pill_style: PillStyleSpec = Field(default_factory=PillStyleSpec)
    word_tokens: List[KineticWordToken] = Field(default_factory=list)
    overlays: List[OverlaySpec] = Field(default_factory=list)
    face_exclusion_zone: Optional[Tuple[int, int, int, int]] = None
    punch_in_cues: List[Dict[str, Any]] = Field(default_factory=list)
    audio_mastering: Dict[str, Any] = Field(default_factory=lambda: {
        "target_lufs": -14.0,
        "true_peak": -1.0,
        "high_pass_hz": 80.0
    })
```

---

## 4. Subsystem Modernization Specifications

```
==================================================================================================
                                    SUBSYSTEM PIPELINE MAP
==================================================================================================
src/opengen/
├── engines/
│   ├── social/
│   │   ├── template_router.py          <-- [NEW] Auto-routes data to 7 visual formats
│   │   ├── pill_renderer.py            <-- [NEW] Generates anti-aliased rounded yellow pill overlays
│   │   ├── kinetic_captions.py         <-- [NEW] Word-by-word subtitle engine with active pill highlights
│   │   ├── overlay_compositor.py       <-- [NEW] Multi-phase overlay engine (green, red, dashed, yellow)
│   │   ├── ui_scrubber.py              <-- [NEW] Strips screen recording status bars & platform chrome
│   │   ├── safezone_tutorial_factory.py<-- [OVERHAUL] Full rewrite with true pills, sync & proportional timeline
│   │   └── universal_video_factory.py  <-- [NEW] Unified multi-format hardware compositor
│   ├── motion/
│   │   ├── smart_reframer.py           <-- [UPGRADE] Adds Face Exclusion Corridor & UI Saliency tracking
│   │   ├── shotcraft.py                <-- [UPGRADE] Adds 12+ educational, code, and metric shot recipes
│   │   └── onetake_cutter.py           <-- [UPGRADE] Adds speech-motivated punch-in sync
│   └── audio/
│       ├── timing.py                   <-- [UPGRADE] Adds word-level forced alignment & stress detection
│       └── engine.py                   <-- [UPGRADE] Adds broadcast EBU R128 (-14 LUFS) DSP mastering
└── creative/
    └── quality_gauntlet.py             <-- [UPGRADE] Adds Tier G6 Multi-Format Pre-Flight Gauntlet
==================================================================================================
```

---

### Module 1: Screen-Recording Scrubber & Aspect Guard (`ui_scrubber.py`)
* **Problem:** Input reference screen recordings often contain phone battery/time status bars, Instagram like buttons, comments, or black pillarboxes.
* **Solution:**
  1. Detect black pillarbox/letterbox margins using edge luminance thresholds and crop them.
  2. Detect mobile status bars ($y < 120\text{px}$) and navigation/home bars ($y > 1800\text{px}$) and crop them out.
  3. Re-scale the clean footage to $1080 \times 1920$ using `force_original_aspect_ratio=increase` followed by centering crop, ensuring natural skin tones and zero stretching.

### Module 2: Anti-Aliased Vector Pill Renderer (`pill_renderer.py`)
* **Problem:** FFmpeg `drawbox` cannot produce smooth rounded corners.
* **Solution:**
  * Uses Python Pillow / Cairo to render transparent RGBA PNG overlays with exact mathematical rounded rectangles:
    $$\text{DrawRoundedRect}(x, y, w, h, r = 32\text{px} - 48\text{px}, \text{fill} = \text{\#FFDE00})$$
  * Integrates ambient $12\%$ opacity drop shadow for separation against complex video backgrounds.
  * Typesets bold sans-serif text centered with automatic font-size downscaling if string length exceeds safe width ($w_{\text{max}} = 780\text{px}$).

### Module 3: Word-by-Word Kinetic Caption Compositor (`kinetic_captions.py`)
* **Problem:** Captions are either static blocks or desynchronized from the actual audio speech cadence.
* **Solution:**
  * Integrates Faster-Whisper / local ONNX forced alignment to extract word-level timestamps with $|t_{\text{caption}} - t_{\text{speech}}| \le 33\text{ms}$.
  * Emits an Advanced SubStation Alpha (`.ass`) subtitle stream where:
    * Standard words render in bold white ($52\text{px}$) with subtle dark outline.
    * Active spoken words render inside a rounded yellow pill box with dark `#111827` typography.
  * Groups words into short bursts ($1 - 4$ words per line) placed strictly within the lower-middle safe zone ($y = 1380 - 1540\text{px}$).

### Module 4: Multi-Phase Parametric Overlay Engine (`overlay_compositor.py`)
* **Problem:** Hardcoded timestamps and abrupt step-function overlay cut-offs.
* **Solution:**
  * Maps the 9-part tutorial sequence proportionally across any source video duration $D$:
    * Phase 1 ($0\% - 10\%$): Opening footage with hook caption.
    * Phase 2 ($10\% - 20\%$): Upper title pill drop-in.
    * Phase 3 ($20\% - 35\%$): Green translucent safe-zone box (`0x22C55E` @ 0.22).
    * Phase 4 ($35\% - 50\%$): Middle kinetic captions with alternating word emphasis.
    * Phase 5 ($50\% - 62\%$): Red translucent danger-zone plates (top 220px, bottom 360px).
    * Phase 6 ($62\% - 73\%$): White dashed horizontal guide lines ($12\text{px}$ stroke, $8\text{px}$ gap).
    * Phase 7 ($73\% - 82\%$): Yellow horizontal highlight band ($y = 800 - 960\text{px}$, $\alpha = 0.20$).
    * Phase 8 ($82\% - 90\%$): Large yellow title hook card.
    * Phase 9 ($90\% - 100\%$): Final punch-in ($1.18\times$) + CTA kinetic captions.
  * Implements smooth alpha in/out easing (`fade=t=in:d=0.25:alpha=1`) for every overlay layer.

### Module 5: Saliency Reframer & Facial Occlusion Guard (`smart_reframer.py`)
* **Problem:** Graphics or captions accidentally cover the speaker's face or gestures.
* **Solution:**
  * Real-time OpenCV / MediaPipe face tracking calculates the dynamic facial bounding box $\text{BBox}_{\text{face}}(t) = [x_{\text{min}}, y_{\text{min}}, x_{\text{max}}, y_{\text{max}}]$.
  * **Exclusion Corridor Invariant:** 
    * Title hooks must be clamped above $y_{\text{min}} - 30\text{px}$.
    * Captions must be clamped below $y_{\text{max}} + 40\text{px}$.
    * If a conflict occurs, element padding dynamically adapts to prevent facial overlap.

### Module 6: Expanded Shotcraft Recipe Catalog (`shotcraft.py`)
Add procedural shot cards across all format archetypes:
1. `human_safezone_sweep`: Smooth animated green/red safe-zone box reveal.
2. `human_dashed_guide_scan`: Horizontal scanning dashed guideline with glowing bead.
3. `code_diff_wipe`: Vertical split comparing pre-refactor vs post-refactor code with syntax highlights.
4. `metric_odometer_pop`: Numerical counter accelerating from $0$ to target with sub-bass impact Foley.
5. `ui_cursor_ripple`: Smooth zoom pan to button with animated click wave.
6. `broll_newspaper_rip`: Organic torn paper transition revealing historical archive footage.

### Module 7: Tier G6 Multi-Format Pre-Flight Quality Gauntlet (`quality_gauntlet.py`)
Enforce all 12 checks from Section 8 of the Master Prompt prior to final export:
1. **Aspect Ratio & Resolution:** $1080 \times 1920$ exactly (9:16 vertical).
2. **Title Hook Placement:** Centered horizontally, strictly within $y = 240 - 420\text{px}$.
3. **Caption Safe Placement:** Centered horizontally, strictly within $y = 1380 - 1540\text{px}$.
4. **Right Rail Clearance:** Interactive text clearing $x > 920\text{px}$ (preventing Instagram icon collision).
5. **Facial Occlusion Check:** Zero intersection between facial bounding box and graphics.
6. **Pill Geometry Check:** Corner radius $\ge 24\text{px}$, fill matching `#FFDE00`.
7. **Overlay Opacity Check:** Transparency verified ($0.18 \le \alpha \le 0.28$).
8. **Guide Line Pattern Check:** Dashed stroke styling verified.
9. **Audio-Caption Sync Drift:** Subtitle drift $\le 33\text{ms}$ against speech alignment.
10. **Screen Recording UI Leakage:** Zero residual status bars, home indicators, or controls.
11. **Camera Punch-In Limit:** Punch-in scale $\le 1.25\times$, smooth sinusoidal easing.
12. **Frame Distortions:** Zero black bars, stretching, or letterboxing.

---

## 5. Step-by-Step Implementation Roadmap

```mermaid
flowchart LR
    M1["Milestone 1<br/>Data Contracts & UI Scrubber"] --> M2["Milestone 2<br/>Pill & Subtitle Engine"]
    M2 --> M3["Milestone 3<br/>Proportional Overlays"]
    M3 --> M4["Milestone 4<br/>Face Protection & Punch-In"]
    M4 --> M5["Milestone 5<br/>Multi-Format Router"]
    M5 --> M6["Milestone 6<br/>G6 Gauntlet & Tests"]
```

### Milestone 1: Data Contracts & UI Scrubber
* Target Files: `src/opengen/engines/social/models.py`, `src/opengen/engines/social/ui_scrubber.py`
* Deliverables:
  * Implement `VideoProjectIR` v1.2.0, `VisualFormatType`, `PillStyleSpec`, `OverlaySpec`.
  * Build `ScreenRecordingScrubber` to detect and crop phone status bars and black borders.

### Milestone 2: Vector Pill & Kinetic Caption Engine
* Target Files: `src/opengen/engines/social/pill_renderer.py`, `src/opengen/engines/social/kinetic_captions.py`, `src/opengen/engines/audio/timing.py`
* Deliverables:
  * Build `VectorPillRenderer` for anti-aliased rounded yellow pill overlays (`rx=32-48px`).
  * Enhance `AudioTimingDirector` with word-level forced alignment and acoustic stress detection.
  * Build `KineticCaptionEngine` generating word-by-word `.ass` subtitles with active pill highlights.

### Milestone 3: Multi-Phase Overlay Compositor
* Target Files: `src/opengen/engines/social/overlay_compositor.py`, `src/opengen/engines/social/safezone_tutorial_factory.py`
* Deliverables:
  * Implement proportional 9-phase sequence scheduler for arbitrary video duration $D$.
  * Render smooth alpha in/out transitions for green safe-zone box, red danger plates, and yellow highlight band.
  * Render dashed horizontal guide lines at $y=220$ and $y=1560$.

### Milestone 4: Facial Clearance & Motivated Punch-In
* Target Files: `src/opengen/engines/motion/smart_reframer.py`, `src/opengen/creative/onetake_cutter.py`, `src/opengen/engines/motion/shotcraft.py`
* Deliverables:
  * Enhance `SmartReframer` with Face Exclusion Corridor preventing text over eyes/nose/mouth.
  * Synchronize digital punch-in ($1.18\times$) with speech energy and narrative milestones.
  * Add educational and technical shot recipes to `ShotcraftCatalog`.

### Milestone 5: Multi-Format Template Router & Factory
* Target Files: `src/opengen/engines/social/template_router.py`, `src/opengen/engines/social/universal_video_factory.py`, `src/opengen/engines/social/engine.py`
* Deliverables:
  * Build `TemplateRouter` to classify input data and assign one of the 7 format archetypes.
  * Build `UniversalVideoFactory` assembling the complete FFmpeg NVENC/libx264 filtergraph.
  * Expose `SocialMediaEngine.generate_multi_format_batch()`.

### Milestone 6: Tier G6 Quality Gauntlet & Comprehensive Test Suite
* Target Files: `src/opengen/creative/quality_gauntlet.py`, `tests/test_social_engine.py`, `tests/test_multi_format_video.py`
* Deliverables:
  * Implement `G6TemplateGauntlet` auditing all 12 pre-flight rules.
  * Add unit and integration tests verifying:
    * Resolution ($1080 \times 1920$) and absence of black bars.
    * Subtitle sync drift $\le 33\text{ms}$.
    * Zero facial occlusion collisions.
    * Correct alpha and dashed styling across all 4 overlay types.
    * Execution across all 7 format archetypes.

---

## 6. Verification & Acceptance Criteria

| Check # | Requirement | Acceptance Criterion | Test Method |
| :--- | :--- | :--- | :--- |
| **AC-01** | Aspect Ratio & Resolution | Exactly $1080 \times 1920$ (9:16 vertical), 0 black bars | `ffprobe -show_entries stream=width,height` |
| **AC-02** | UI Scrubber | No phone status bar ($y < 120$) or platform icons in output | Synthetic screen recording test fixture |
| **AC-03** | Yellow Pill Geometry | Rounded corners ($r \ge 24\text{px}$), fill `#FFDE00`, dark text | Visual raster inspection of overlay PNG |
| **AC-04** | Caption Sync Drift | Active word highlight within $\pm 33\text{ms}$ of speech audio | Audio alignment timestamp assertion |
| **AC-05** | Face Clearance | Zero pixels of title hook or caption overlap with face box | Bounding box intersection check ($\text{IoU} = 0$) |
| **AC-06** | Dashed Guide Lines | Visible dashed pattern ($12\text{px}$ stroke, $8\text{px}$ gap) at $y=220, 1560$| Frame probe at boundary coordinates |
| **AC-07** | Overlay Transitions | Smooth alpha fade in/out ($d \ge 0.2\text{s}$) on all colored overlays | Frame luminance curve evaluation |
| **AC-08** | Multi-Format Support | Successfully compiles reels across all 7 format archetypes | Batch test matrix across 7 archetypes |
| **AC-09** | G6 Gauntlet Gate | Fails on safe-zone breaches or face collisions; auto-corrects | Faulty project IR injection test |
| **AC-10** | Hardware Fallback | Seamless fallback from `h264_nvenc` to CPU `libx264` | GPU mock / CPU CI test execution |
