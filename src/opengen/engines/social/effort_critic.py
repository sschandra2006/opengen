"""
Effort-Era 2x2 Critic & Matrix Engine for Engine 6 (Social Media Studio).
Implements Kane's Effort Era scoring rules:
- Format Effort Spectrum (1.0 to 10.0)
- Layout Polish Spectrum (1.0 to 10.0)
- Stack Score Calculation = (Format Effort + Layout Polish) / 2.0
- 4-Quadrant Classification (The Crowded Corner, Carried by the Edit, Carried by the Research, The Premium Stack)
- 80% Premium Stack Batch Governance
- Interactive SVG & HTML Effort Map Generation & Next 5 Recommendations
"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from opengen.engines.social.models import StagedReelIR


QUADRANT_CROWDED_CORNER = "The Crowded Corner"
QUADRANT_CARRIED_BY_EDIT = "Carried by the Edit"
QUADRANT_CARRIED_BY_RESEARCH = "Carried by the Research"
QUADRANT_PREMIUM_STACK = "The Premium Stack"


FORMAT_EFFORT_SCORES: Dict[str, float] = {
    # Educational formats
    "yap": 1.0,
    "listicle": 2.0,
    "qa": 2.5,
    "common_trap": 3.0,
    "reaction": 3.5,
    "problem_solution": 4.0,
    "a_vs_b": 4.5,
    "levels": 5.0,
    "ranking": 5.5,
    "breakdown": 6.5,
    "tutorial": 7.0,
    "scenario": 7.5,
    "case_study": 8.5,
    "challenge": 10.0,

    # Storytelling formats (provisional scores)
    "personal_update": 2.0,
    "about_me": 3.0,
    "personal_learning": 3.5,
    "epiphany": 3.5,
    "day_in_the_life": 5.0,
    "skit_humor": 6.0,
    "episodic_series": 7.0,
    "episodic": 7.0,
    "heros_journey": 8.0,
    "live_build": 7.0
}


LAYOUT_POLISH_SCORES: Dict[str, float] = {
    "car_yap": 1.0,
    "office_yap": 1.5,
    "notes_greenscreen": 2.0,
    "text_conversation": 2.5,
    "gameplay": 3.0,
    "reaction_greenscreen": 3.0,
    "podcast_clip": 3.5,
    "reaction_explainer": 3.5,
    "whiteboard": 4.0,
    "clipping": 5.0,
    "visual_greenscreen": 5.0,
    "comparison_clone": 5.5,
    "basic_split_screen": 6.0,
    "physical_explainer": 6.0,
    "full_screen_hybrid": 7.0,
    "visual_explainer": 7.0,
    "opengen_3tier_split": 7.5,
    "split_screen_3tier": 7.5,
    "opengen_twitter_card": 7.5,
    "tweet_aura": 7.5,
    "safezone_tutorial": 8.0,
    "vlog_hybrid": 8.0,
    "animation": 8.5,
    "anime_cel": 8.5,
    "stop_motion": 9.0
}


class EffortEraCritic:
    """Evaluates reels against the 2x2 Effort Map and guides content up the premium stack."""

    @classmethod
    def score_video(cls, format_type: str, layout_type: str) -> Dict[str, Any]:
        """Calculates Format Effort, Layout Polish, Stack Score, and Quadrant."""
        fmt_key = format_type.lower().replace("-", "_").strip()
        lay_key = layout_type.lower().replace("-", "_").strip()

        effort = FORMAT_EFFORT_SCORES.get(fmt_key, 5.0)
        polish = LAYOUT_POLISH_SCORES.get(lay_key, 7.5)

        stack_score = round((effort + polish) / 2.0, 2)

        if effort < 5.0 and polish < 5.0:
            quadrant = QUADRANT_CROWDED_CORNER
        elif effort < 5.0 and polish >= 5.0:
            quadrant = QUADRANT_CARRIED_BY_EDIT
        elif effort >= 5.0 and polish < 5.0:
            quadrant = QUADRANT_CARRIED_BY_RESEARCH
        else:
            quadrant = QUADRANT_PREMIUM_STACK

        return {
            "format_type": format_type,
            "layout_type": layout_type,
            "format_effort": effort,
            "layout_polish": polish,
            "stack_score": stack_score,
            "quadrant": quadrant,
            "is_premium_stack": quadrant == QUADRANT_PREMIUM_STACK
        }

    @classmethod
    def audit_batch(cls, reels: List[StagedReelIR]) -> Dict[str, Any]:
        """Audits a batch of reels, verifying >= 80% Premium Stack presence."""
        if not reels:
            return {
                "total_reels": 0,
                "premium_count": 0,
                "premium_percentage": 0.0,
                "passed_gate": False,
                "quadrants": {}
            }

        scores = []
        premium_count = 0
        quadrant_counts = {
            QUADRANT_CROWDED_CORNER: 0,
            QUADRANT_CARRIED_BY_EDIT: 0,
            QUADRANT_CARRIED_BY_RESEARCH: 0,
            QUADRANT_PREMIUM_STACK: 0
        }

        for r in reels:
            eval_res = cls.score_video(r.format_type, getattr(r, "layout_type", "tweet_aura"))
            scores.append(eval_res)
            quad = eval_res["quadrant"]
            quadrant_counts[quad] = quadrant_counts.get(quad, 0) + 1
            if eval_res["is_premium_stack"]:
                premium_count += 1

        total = len(reels)
        pct = round((premium_count / total) * 100.0, 1)
        passed = pct >= 80.0

        # Centroid
        mean_effort = sum(s["format_effort"] for s in scores) / total
        mean_polish = sum(s["layout_polish"] for s in scores) / total

        return {
            "total_reels": total,
            "premium_count": premium_count,
            "premium_percentage": pct,
            "passed_gate": passed,
            "quadrants": quadrant_counts,
            "centroid": {
                "effort": round(mean_effort, 2),
                "polish": round(mean_polish, 2),
                "stack_score": round((mean_effort + mean_polish) / 2.0, 2)
            },
            "individual_evaluations": scores
        }

    @classmethod
    def recommend_next_5(cls, current_formula: Dict[str, str]) -> List[Dict[str, Any]]:
        """Recommends 5 concrete steps up the premium stack from the creator's current formula."""
        fmt = current_formula.get("format", "listicle")
        curr_eval = cls.score_video(fmt, current_formula.get("layout", "tweet_aura"))

        steps = [
            {
                "step": 1,
                "name": "Upgrade Format to Ranking / Tier List",
                "format": "ranking",
                "layout": "tweet_aura",
                "new_effort": 5.5,
                "new_polish": 7.5,
                "new_stack_score": 6.5,
                "shift": "Adds defensible evaluation criteria across tiers instead of unranked options."
            },
            {
                "step": 2,
                "name": "Upgrade Format to Breakdown / Explainer",
                "format": "breakdown",
                "layout": "safezone_tutorial",
                "new_effort": 6.5,
                "new_polish": 8.0,
                "new_stack_score": 7.25,
                "shift": "Hooks with impossible claim and reveals the hidden mechanism with safe-zone guides."
            },
            {
                "step": 3,
                "name": "Upgrade Format to Step-by-Step Tutorial",
                "format": "tutorial",
                "layout": "safezone_tutorial",
                "new_effort": 7.0,
                "new_polish": 8.0,
                "new_stack_score": 7.5,
                "shift": "Shifts from 1-or-2-or-3 options to sequential 1-then-2-then-3 execution with tangible proof."
            },
            {
                "step": 4,
                "name": "Upgrade Format to Case Study with Proof Hook",
                "format": "case_study",
                "layout": "tweet_aura",
                "new_effort": 8.5,
                "new_polish": 7.5,
                "new_stack_score": 8.0,
                "shift": "Proves '[Subject] achieved [Outcome] via [Mechanism]' with verified timeline metrics."
            },
            {
                "step": 5,
                "name": "Peak Premium: High-Stakes Challenge with 3-Tier Split",
                "format": "challenge",
                "layout": "split_screen_3tier",
                "new_effort": 10.0,
                "new_polish": 7.5,
                "new_stack_score": 8.75,
                "shift": "Full execution on camera through escalating obstacles with dynamic comment-bait CTA."
            }
        ]
        return steps

    @classmethod
    def render_effort_map_html(cls, reels: List[StagedReelIR], out_html_path: str) -> str:
        """Renders a self-contained interactive SVG 2x2 Effort Map report with styled quadrants."""
        audit = cls.audit_batch(reels)
        out_path = Path(out_html_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)

        dots_svg = []
        for r in reels:
            sc = cls.score_video(r.format_type, getattr(r, "layout_type", "tweet_aura"))
            # Map 0..10 to 60..740 on X, and 0..10 to 740..60 on Y (inverted SVG)
            cx = 60 + (sc["format_effort"] / 10.0) * 680
            cy = 740 - (sc["layout_polish"] / 10.0) * 680
            color = "#10b981" if sc["is_premium_stack"] else "#38bdf8"
            dots_svg.append(
                f'<circle cx="{cx}" cy="{cy}" r="9" fill="{color}" stroke="#ffffff" stroke-width="2">'
                f'<title>{r.id}: {r.format_type} ({r.character_name}) | Stack: {sc["stack_score"]}</title>'
                f'</circle>'
                f'<text x="{cx + 12}" y="{cy + 4}" fill="#ffffff" font-size="11" font-family="Inter, sans-serif">{r.id}</text>'
            )

        dots_markup = "\n".join(dots_svg)

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>OpenGen Effort-Era 2x2 Intelligence Map</title>
  <style>
    body {{ background: #090d16; color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 32px; }}
    .container {{ max-width: 1080px; margin: 0 auto; }}
    h1 {{ font-size: 28px; margin-bottom: 8px; color: #ffffff; }}
    .subtitle {{ color: #94a3b8; font-size: 15px; margin-bottom: 24px; }}
    .stats-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 28px; }}
    .stat-card {{ background: #131b2e; border: 1px solid #1e293b; border-radius: 12px; padding: 18px; }}
    .stat-label {{ font-size: 12px; text-transform: uppercase; color: #64748b; font-weight: bold; }}
    .stat-val {{ font-size: 26px; font-weight: bold; margin-top: 4px; color: #38bdf8; }}
    .chart-box {{ background: #0d1322; border: 1px solid #1e293b; border-radius: 16px; padding: 24px; display: flex; justify-content: center; }}
    .recs-box {{ margin-top: 32px; background: #131b2e; border: 1px solid #1e293b; border-radius: 12px; padding: 24px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 16px; }}
    th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #1e293b; font-size: 14px; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    .badge-premium {{ background: rgba(16, 185, 129, 0.2); color: #10b981; padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: bold; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>OpenGen Effort-Era 2×2 Intelligence Map</h1>
    <div class="subtitle">Evaluates 10-Reel Batch across Kane's Format Effort and Layout Polish spectrums to guarantee zero AI slop.</div>

    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-label">Total Staged Reels</div>
        <div class="stat-val">{audit['total_reels']}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">The Premium Stack</div>
        <div class="stat-val" style="color: #10b981;">{audit['premium_percentage']}%</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Batch Centroid Effort</div>
        <div class="stat-val">{audit['centroid']['effort']} / 10</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Batch Centroid Polish</div>
        <div class="stat-val">{audit['centroid']['polish']} / 10</div>
      </div>
    </div>

    <div class="chart-box">
      <svg width="800" height="800" viewBox="0 0 800 800">
        <!-- Quadrant Backgrounds -->
        <!-- Top-Left: Carried by the Edit (x: 60..400, y: 60..400) -->
        <rect x="60" y="60" width="340" height="340" fill="rgba(56, 189, 248, 0.05)" />
        <text x="75" y="90" fill="#38bdf8" font-size="14" font-weight="bold">CARRIED BY THE EDIT</text>
        <text x="75" y="110" fill="#64748b" font-size="11">Effort &lt; 5.0 | Polish ≥ 5.0</text>

        <!-- Top-Right: The Premium Stack (x: 400..740, y: 60..400) -->
        <rect x="400" y="60" width="340" height="340" fill="rgba(16, 185, 129, 0.08)" />
        <text x="415" y="90" fill="#10b981" font-size="14" font-weight="bold">THE PREMIUM STACK (Target)</text>
        <text x="415" y="110" fill="#64748b" font-size="11">Effort ≥ 5.0 | Polish ≥ 5.0</text>

        <!-- Bottom-Left: The Crowded Corner (x: 60..400, y: 400..740) -->
        <rect x="60" y="400" width="340" height="340" fill="rgba(239, 68, 68, 0.05)" />
        <text x="75" y="430" fill="#ef4444" font-size="14" font-weight="bold">THE CROWDED CORNER</text>
        <text x="75" y="450" fill="#64748b" font-size="11">Effort &lt; 5.0 | Polish &lt; 5.0 (Decaying)</text>

        <!-- Bottom-Right: Carried by the Research (x: 400..740, y: 400..740) -->
        <rect x="400" y="400" width="340" height="340" fill="rgba(234, 179, 8, 0.05)" />
        <text x="415" y="430" fill="#eab308" font-size="14" font-weight="bold">CARRIED BY THE RESEARCH</text>
        <text x="415" y="450" fill="#64748b" font-size="11">Effort ≥ 5.0 | Polish &lt; 5.0</text>

        <!-- Dividing Center Axes -->
        <line x1="400" y1="60" x2="400" y2="740" stroke="#334155" stroke-width="2" stroke-dasharray="4,4" />
        <line x1="60" y1="400" x2="740" y2="400" stroke="#334155" stroke-width="2" stroke-dasharray="4,4" />

        <!-- Outer Border -->
        <rect x="60" y="60" width="680" height="680" fill="none" stroke="#475569" stroke-width="1.5" />

        <!-- Axis Labels -->
        <text x="400" y="780" text-anchor="middle" fill="#cbd5e1" font-size="14" font-weight="600">FORMAT EFFORT (1.0 to 10.0) →</text>
        <text x="25" y="400" text-anchor="middle" fill="#cbd5e1" font-size="14" font-weight="600" transform="rotate(-90 25,400)">LAYOUT POLISH (1.0 to 10.0) →</text>

        <!-- Batch Dots -->
        {dots_markup}
      </svg>
    </div>

    <div class="recs-box">
      <h2 style="font-size: 20px; margin-top: 0;">Next 5 High-Leverage Upgrades to Shift Up the Premium Stack</h2>
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Upgrade Strategy</th>
            <th>Format Target</th>
            <th>Layout Target</th>
            <th>New Stack Score</th>
            <th>Strategic Shift</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>1</td>
            <td><strong>Ranking / Tier List</strong></td>
            <td>ranking (5.5)</td>
            <td>tweet_aura (7.5)</td>
            <td><span class="badge-premium">6.50</span></td>
            <td>Adds defensible evaluation criteria across tiers instead of unranked options.</td>
          </tr>
          <tr>
            <td>2</td>
            <td><strong>Breakdown / Explainer</strong></td>
            <td>breakdown (6.5)</td>
            <td>safezone_tutorial (8.0)</td>
            <td><span class="badge-premium">7.25</span></td>
            <td>Hooks with impossible claim and reveals the hidden mechanism with safe-zone guides.</td>
          </tr>
          <tr>
            <td>3</td>
            <td><strong>Step-by-Step Tutorial</strong></td>
            <td>tutorial (7.0)</td>
            <td>safezone_tutorial (8.0)</td>
            <td><span class="badge-premium">7.50</span></td>
            <td>Shifts from 1-or-2-or-3 options to sequential 1-then-2-then-3 execution with tangible proof.</td>
          </tr>
          <tr>
            <td>4</td>
            <td><strong>Case Study with Proof Hook</strong></td>
            <td>case_study (8.5)</td>
            <td>tweet_aura (7.5)</td>
            <td><span class="badge-premium">8.00</span></td>
            <td>Proves '[Subject] achieved [Outcome] via [Mechanism]' with verified timeline metrics.</td>
          </tr>
          <tr>
            <td>5</td>
            <td><strong>Peak Challenge + 3-Tier Split</strong></td>
            <td>challenge (10.0)</td>
            <td>split_screen_3tier (7.5)</td>
            <td><span class="badge-premium">8.75</span></td>
            <td>Full execution on camera through escalating obstacles with dynamic comment-bait CTA.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""
        out_path.write_text(html_content, encoding="utf-8")
        return str(out_path)

    @classmethod
    def export_effort_map_json(cls, reels: List[StagedReelIR], out_json_path: str) -> str:
        """Serializes the audit dataset to JSON."""
        audit = cls.audit_batch(reels)
        out_path = Path(out_json_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
        return str(out_path)


class RetentionAuditor:
    """Enforces dynamic pacing: flags RETENTION_FLATLINE on >3.5s static segments."""

    @classmethod
    def audit_timeline(cls, project_ir: Dict[str, Any], max_static_sec: float = 3.5) -> Dict[str, Any]:
        """Checks scene spans for cuts, zoom changes, caption events, or SFX cues within <= 3.5s."""
        scenes = project_ir.get("scenes") or []
        violations: List[str] = []
        flatlines: List[Dict[str, Any]] = []
        for idx, sc in enumerate(scenes):
            st = float(sc.get("start", 0.0))
            en = float(sc.get("end", st + float(sc.get("duration", 0.0))))
            span = round(max(0.0, en - st), 2)
            has_motion = bool(
                sc.get("zoom_punch") or sc.get("camera_motion") or sc.get("captions")
                or sc.get("pattern_interrupts") or sc.get("creativeAdDirectives", {}).get("audioPunctuation")
            )
            if span > max_static_sec and not has_motion:
                violations.append(
                    f"RETENTION_FLATLINE: Scene {idx + 1} ({st}s-{en}s, {span}s) exceeds {max_static_sec}s without cut/zoom/SFX."
                )
                flatlines.append({"scene_index": idx, "start": st, "end": en, "duration": span})
        score = max(0, 100 - len(violations) * 25)
        return {"passed": len(violations) == 0, "score": score, "flatlines": flatlines, "violations": violations}
