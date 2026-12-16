# Implementation Plan 22: Engine 6 (Social Media Studio) & Cross-Engine Modernization
## Definitive Engineering Specification for 10-Reel Batch Factory, 300K Tweet Template, 13 Formats, Effort-Era Critic, Review Gate & 13 Motion Tools

> **Plan ID:** `PLAN-22-SOCIAL-INNOVATION-2026`  
> **Workspace Target:** `F:\document generator\opengen`  
> **Target Subsystems:** `src/opengen/engines/social`, `src/opengen/orchestrator`, `src/opengen/cli`, `app/config.py`  
> **Status:** APPROVED FOR IMMEDIATE EXECUTION  

---

## 1. Scope & Objective
This plan formalizes the installation of **Engine 6: Social Media Studio (`opengen.engines.social`)** into OpenGen and establishes the modernization vectors across Engines 1 through 5.

### Key Functional Requirements:
1. **Directory Contract:** Ingest raw clips from `content/`, audio tracks from `music/`, and credentials from `.env` or `credentials/`.
2. **Batch Factory:** Automatically segment and render **at least 10 vertical reels (9:16)** matching the user's 300K-view "Aura Entry" Twitter glassmorphism template.
3. **13 Short-Form Formats:** Narrative scripting engine adhering to the 3 Hero Buckets (Storytelling, Application, Tactical Education).
4. **Effort-Era Quality Gate:** Evaluates each reel on the 2×2 Effort Map, ensuring $80\%$ of batch output lands in The Premium Stack.
5. **Human-in-the-Loop Review Gate:** Generates `batch_manifest.json` and stages videos in `output/staged_reels/` for explicit creator review (`opengen social review`, `opengen social approve`) before any upload.
6. **Social Distribution:** Automated scheduled publishing to Instagram, TikTok, and YouTube Shorts via Postiz API or Instagram Session Agent.
7. **Cross-Engine Upgrades:** Integrates the 13 motion/shader tools (GSAP, Cube Motion, Oil Motion, Shadercn, Hairline, Remotion, EvilButtons, Motion B-Roll, Lemo-Opuscar, Diffusion Studio, Whiteboard Video, Video-Shotcraft, Howseen).

---

## 2. Directory Scaffolding

Create the following files in `src/opengen/engines/social`:
```
src/opengen/engines/social/
├── __init__.py                   # Package exports
├── models.py                     # Pydantic schemas (TweetCardMetadata, StagedReelIR, BatchManifest)
├── format_director.py            # 13 Short-Form Formats narrative & hook engine
├── effort_critic.py              # Effort-Era 2x2 scoring engine & Next 5 recommender
├── tweet_reel_factory.py         # Hardware FFmpeg blurred-BG Twitter compositor
├── review_gate.py                # Human review manager & approval dispatcher
├── publisher_postiz.py           # Postiz REST API client
├── publisher_instagram.py        # Instagrapi / Agent Browser session manager
└── engine.py                     # Master SocialMediaEngine facade
```

---

## 3. Engineering Implementation Milestones

### Milestone 1: Data Contracts & Models (`models.py`)
- Define `TweetCardMetadata` with avatar, display name, handle, hook lines, timestamp, and pre-loaded social stats.
- Define `StagedReelIR` with reel ID, paths, status (`PENDING_REVIEW`, `APPROVED`, `PUBLISHED`), and caption.
- Define `BatchManifest` for JSON ledger serialization.

### Milestone 2: Narrative Director (`format_director.py`)
- Implement all 13 formats:
  - Storytelling: Hero's Journey, Personal Epiphany, Day In The Life, Personal Update, Episodic Series.
  - Application: Scenarios, Case Studies (`[X] achieved [Y] in [Z way]`), Live Builds, Challenges.
  - Tactical Education: Breakdowns, Tutorials, Listicles, Rankings.
- Enforce the Listicle vs. Tutorial and Listicle vs. Ranking distinctions.

### Milestone 3: Effort-Era Critic (`effort_critic.py`)
- Implement Format Effort ($1.0–10.0$) and Layout Polish ($1.0–10.0$) calculation.
- Evaluate Stack Score $= (\text{Effort} + \text{Polish}) / 2$.
- Auto-generate the HTML 2×2 Effort Map report and `effort_map.xlsx`.

### Milestone 4: Dual-Stream Video Compositor (`tweet_reel_factory.py`)
- Hardware-accelerated NVENC FFmpeg filtergraph:
  - Stream 1: Scale to 1080x1920, apply `boxblur=25:5`, dark vignette tint.
  - Stream 2: Scale 16:9 clip to 1000x562, overlay onto obsidian post card (`#050811`).
  - Text: Montserrat-Bold for name, Montserrat-Black for aura hook, pre-loaded retweet/like counters.
  - Audio: Sync background track from `music/` ducked to -14 LUFS.

### Milestone 5: Human Review Gate & CLI (`review_gate.py`)
- Output staged reels and thumbnails to `output/staged_reels/`.
- Serialize `batch_manifest.json`.
- Implement CLI commands:
  - `opengen social batch --content ./content --music ./music --count 10`
  - `opengen social review --list`
  - `opengen social approve --all` (or selective: `opengen social approve 1, 3, 5`)
  - `opengen social publish --approved`

### Milestone 6: Orchestrator & Client Integration
- Register `generate_reels` and `generate_social_campaign` inside `src/opengen/orchestrator/dispatcher.py`.
- Expose `client.social.create_batch()` in `src/opengen/client.py`.

---

## 4. Cross-Engine Enhancement Rollout

1. **Engine 1 (Document):** Incorporate `HairlineGridBuilder` for Swiss $0.5\text{pt}$ dividers in `typst_compiler.py`.
2. **Engine 2 (Image):** Connect `Shadercn` GLSL shaders for real-time post-processing in `engine.py`.
3. **Engine 3 (Handwriting):** Connect `Whiteboard Video` stroke animation in `handwriting/engine.py`.
4. **Engine 4 (Motion):** Connect `Video-Shotcraft` shot cards and `Lemo-Opuscar` 100-film grading in `motion/engine.py`.
5. **Engine 5 (Presentation):** Incorporate `EvilButtons` and `Cube Motion` into `bento_compiler.py`.

---

## 5. Verification & Acceptance Criteria

1. **Batch Generation Test:** Run batch creation with 1 sample video in `content/` and 1 audio track in `music/`; verify 10 distinct reels are compiled under $60\text{ seconds}$ on GPU.
2. **Layout Compliance:** Verify generated video resolution is $1080\times1920$ with active background blur and centered Twitter post card.
3. **Review Gate Invariant:** Confirm that zero social uploads occur while status is `PENDING_REVIEW`.
4. **Approval Execution:** Confirm that running `approve` updates `batch_manifest.json` and permits publishing.
