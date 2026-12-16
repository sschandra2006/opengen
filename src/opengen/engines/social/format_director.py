"""
The 13 Short-Form Formats Engine for Engine 6 (Social Media Studio).
Implements narrative structure synthesis across all 3 Hero Buckets:
- Storytelling Formats (Hero's Journey, Personal Learning, Day In Life, Personal Update, Episodic Series)
- Application Content Formats (Scenario, Case Study, Live Build, Challenge)
- Tactical Education Formats (Breakdown, Tutorial, Listicle, Ranking)

Enforces strict structural invariants:
- Listicle vs Tutorial: (1 OR 2 OR 3) vs (1 THEN 2 THEN 3)
- Listicle vs Ranking: options vs relative tiered evaluation
- Case Study Hook: [Subject] achieved [Outcome] via [Mechanism]
- Breakdown Hook: Impossible Claim -> Rapid Context -> Mechanism Reveal -> So What -> Lingering Question
"""
from typing import Dict, List, Optional, Any
from opengen.engines.social.models import ReelScriptIR, StoryBeat


HERO_BUCKET_STORYTELLING = "Storytelling"
HERO_BUCKET_APPLICATION = "Application"
HERO_BUCKET_TACTICAL_EDUCATION = "Tactical Education"


FORMAT_SPECIFICATIONS = {
    # Bucket 1: Storytelling Formats
    "heros_journey": {
        "name": "Hero's Journey",
        "bucket": HERO_BUCKET_STORYTELLING,
        "default_effort": 8.0,
        "phases": ["Origin State", "Call to Adventure", "Road of Struggles", "Transformation Reveal", "After State", "CTA"],
        "summary": "Classic transformative hero narrative arc showing contrast between origin and triumph."
    },
    "personal_learning": {
        "name": "Personal Learning / Epiphany",
        "bucket": HERO_BUCKET_STORYTELLING,
        "default_effort": 3.5,
        "phases": ["Proof Lead", "Before State", "Process Reveal", "Lesson Epiphany", "CTA"],
        "summary": "Proof/solution led personal epiphany connecting a past struggle to a sudden mindset shift."
    },
    "day_in_the_life": {
        "name": "Day In The Life",
        "bucket": HERO_BUCKET_STORYTELLING,
        "default_effort": 5.0,
        "phases": ["Scenario Hook", "Context & Relatable Chaos", "Daily Routine Breakdown", "Reflection", "CTA"],
        "summary": "Real-world routine through intimate scenes combining relatable chaos and reflection."
    },
    "personal_update": {
        "name": "Personal Update",
        "bucket": HERO_BUCKET_STORYTELLING,
        "default_effort": 2.0,
        "phases": ["Lead Update", "Context Baseline", "Details with Tension", "Rationalize Decision", "CTA"],
        "summary": "Direct mission/life update introducing tension and rationalizing an important decision."
    },
    "episodic_series": {
        "name": "Episodic Series",
        "bucket": HERO_BUCKET_STORYTELLING,
        "default_effort": 7.0,
        "phases": ["Episode Mission", "Plot Arc Progression", "Climactic Conflict", "Cliffhanger Resolution", "CTA"],
        "summary": "Serial episodic short with clear mission, progression, and a retention cliffhanger."
    },

    # Bucket 2: Application Content Formats
    "scenario": {
        "name": "Scenario / Hypothetical",
        "bucket": HERO_BUCKET_APPLICATION,
        "default_effort": 7.5,
        "phases": ["Hypothetical Premise", "Context Baseline", "New-Way Solution Breakdown", "Implication", "CTA"],
        "summary": "What-if speculative premise demonstrating a counter-intuitive outcome or mechanism."
    },
    "case_study": {
        "name": "Case Study",
        "bucket": HERO_BUCKET_APPLICATION,
        "default_effort": 8.5,
        "phases": ["Proof Formula Hook", "Baseline Case", "Playbook Breakdown", "Key Turning Point", "Comment CTA"],
        "summary": "Enforces '[X Subject] achieved [Y Outcome] via [Z Mechanism]' with documented proof."
    },
    "live_build": {
        "name": "Live Build",
        "bucket": HERO_BUCKET_APPLICATION,
        "default_effort": 7.0,
        "phases": ["Outcome Promise", "Objective Scoping", "Step-by-Step Replication", "Live Implication", "CTA"],
        "summary": "Hands-on replication of a tangible outcome constructed step-by-step on camera."
    },
    "challenge": {
        "name": "Challenge",
        "bucket": HERO_BUCKET_APPLICATION,
        "default_effort": 10.0,
        "phases": ["Mission Goal", "Context & Stakes", "Escalating Obstacles Arc", "Resolution Triumph", "CTA"],
        "summary": "High-stakes mission goal with escalating tension, real failure risks, and final resolution."
    },

    # Bucket 3: Tactical Education Formats
    "breakdown": {
        "name": "Breakdown / Explainer",
        "bucket": HERO_BUCKET_TACTICAL_EDUCATION,
        "default_effort": 6.5,
        "phases": ["Impossible Claim Hook", "Rapid Context", "Mechanism Reveal", "So What (Interesting -> Useful)", "Lingering Question CTA"],
        "summary": "Hooks with an impossible claim, reveals hidden mechanism, bridges to utility, ends on debate."
    },
    "tutorial": {
        "name": "Tutorial",
        "bucket": HERO_BUCKET_TACTICAL_EDUCATION,
        "default_effort": 7.0,
        "phases": ["Outcome Promise Hook", "Step 1 Foundation", "Step 2 Core Execution", "Step 3 Refinement", "Validation CTA"],
        "summary": "Sequential 1-then-2-then-3 execution showing every action actually working."
    },
    "listicle": {
        "name": "Listicle",
        "bucket": HERO_BUCKET_TACTICAL_EDUCATION,
        "default_effort": 2.0,
        "phases": ["Number Hook", "Option 1", "Option 2", "Option 3", "Pick Your Favorite CTA"],
        "summary": "Rapid-fire alternative choices (1 OR 2 OR 3). Never sequential steps."
    },
    "ranking": {
        "name": "Ranking / Tier List",
        "bucket": HERO_BUCKET_TACTICAL_EDUCATION,
        "default_effort": 5.5,
        "phases": ["Evaluation Scale Hook", "Lowest Tier", "Mid Tier Contenders", "S-Tier / No 1 Climax", "Debate CTA"],
        "summary": "Relative comparison on a defined scale (1-10 or S-F Tier) with insight on every tier."
    }
}


class FormatDirector:
    """Director agent for structuring and scripting reels across the 13 Short-Form Formats."""

    @classmethod
    def get_all_formats(cls) -> List[str]:
        return list(FORMAT_SPECIFICATIONS.keys())

    @classmethod
    def get_formats_by_bucket(cls, bucket: str) -> List[str]:
        return [k for k, v in FORMAT_SPECIFICATIONS.items() if v["bucket"] == bucket]

    @classmethod
    def get_format_metadata(cls, format_type: str) -> Dict[str, Any]:
        if format_type not in FORMAT_SPECIFICATIONS:
            raise KeyError(f"Unknown format type '{format_type}'. Supported: {list(FORMAT_SPECIFICATIONS.keys())}")
        return FORMAT_SPECIFICATIONS[format_type]

    @classmethod
    def generate_script_plan(
        cls,
        format_type: str,
        topic: str,
        character_names: Optional[List[str]] = None,
        duration: float = 29.7
    ) -> ReelScriptIR:
        """
        Synthesizes a timed StoryBeat plan conforming strictly to the grammar of the specified format.
        """
        spec = cls.get_format_metadata(format_type)
        char = character_names[0] if character_names else "John Smith"
        phases = spec["phases"]
        num_phases = len(phases)
        beat_dur = duration / num_phases

        beats: List[StoryBeat] = []
        for idx, phase in enumerate(phases):
            start = round(idx * beat_dur, 2)
            end = round(min(duration, (idx + 1) * beat_dur), 2)
            punch_in = idx == 0 or idx == (num_phases - 2)

            hook_text, visual, foley, overlay = cls._generate_beat_content(
                format_type=format_type,
                phase=phase,
                phase_idx=idx,
                total_phases=num_phases,
                topic=topic,
                character=char
            )

            beats.append(StoryBeat(
                timestamp_start=start,
                timestamp_end=end,
                phase_name=phase,
                spoken_hook=hook_text,
                visual_cue=visual,
                foley_cue=foley,
                overlay_directive=overlay,
                punch_in=punch_in
            ))

        full_caption = cls._synthesize_caption(format_type, topic, char, beats)
        hashtags = [
            "#anime", "#aura", f"#{char.lower().replace(' ', '')}",
            f"#{format_type.replace('_', '')}", "#reels", "#viral", "#shortform"
        ]

        return ReelScriptIR(
            format_type=format_type,
            hero_bucket=spec["bucket"],
            topic=topic,
            target_duration=duration,
            beats=beats,
            full_caption=full_caption,
            hashtags=hashtags
        )

    @classmethod
    def _generate_beat_content(
        cls,
        format_type: str,
        phase: str,
        phase_idx: int,
        total_phases: int,
        topic: str,
        character: str
    ):
        """Constructs narrative lines and directives enforcing grammatical invariants."""
        # 1. Listicle vs Tutorial vs Ranking Invariant Enforcements
        if format_type == "listicle":
            if phase_idx == 0:
                hook = f"3 reasons why {character} broke the anime internet"
                visual = "Fast punch-in onto character silhouette"
                foley = "whoosh_slide"
                overlay = "TOP 3 CHOICES"
            elif phase_idx == total_phases - 1:
                hook = f"Which of these 3 traits proves {character}'s dominance? Vote below!"
                visual = "Three split thumbnails pulsing"
                foley = "notification_ding"
                overlay = "WHICH ONE (1 OR 2 OR 3)?"
            else:
                opt_num = phase_idx
                hook = f"Option {opt_num}: The effortless speed and cold calculation"
                visual = f"Highlight reel clip showcasing alternative option {opt_num}"
                foley = "sub_impact_heavy"
                overlay = f"OPTION {opt_num}"
            return hook, visual, foley, overlay

        if format_type == "tutorial":
            if phase_idx == 0:
                hook = f"How to master {character}'s signature stance in 3 sequential steps"
                visual = "Presenter in safe zone demonstrating stance outline"
                foley = "riser_tension"
                overlay = "STEP-BY-STEP TUTORIAL"
            elif phase_idx == total_phases - 1:
                hook = "Execute these in sequence and save this reel for your next session!"
                visual = "Complete sequence playback at full speed"
                foley = "notification_ding"
                overlay = "SAVE FOR REPLICATION"
            else:
                step_num = phase_idx
                hook = f"Step {step_num}: First anchor the balance, THEN execute the strike"
                visual = f"Step {step_num} highlighted with white dashed guideline"
                foley = "sub_impact_heavy"
                overlay = f"STEP 0{step_num} (1 THEN 2 THEN 3)"
            return hook, visual, foley, overlay

        if format_type == "ranking":
            if phase_idx == 0:
                hook = f"Ranking {character}'s most ruthless forms from D to S-Tier"
                visual = "Tier list graphic appears with empty S tier"
                foley = "riser_tension"
                overlay = "DEFINITIVE TIER LIST"
            elif phase_idx == total_phases - 1:
                hook = "Do you agree with S-Tier or belongs lower? Argue in the comments!"
                visual = "Full tier list assembled on screen"
                foley = "notification_ding"
                overlay = "RATE THIS RANKING"
            else:
                tier_names = ["B-Tier Contender", "A-Tier Powerhouse", "Undisputed S-Tier"]
                t_name = tier_names[min(phase_idx - 1, len(tier_names) - 1)]
                hook = f"{t_name}: The raw aura entrance that shattered expectations"
                visual = "Tier card slides in with evaluation stat badge"
                foley = "sub_impact_heavy"
                overlay = f"TIER: {t_name.split()[0]}"
            return hook, visual, foley, overlay

        # 2. Case Study Hook Formula: [X Subject] achieved [Y Outcome] via [Z Mechanism]
        if format_type == "case_study":
            if phase_idx == 0:
                hook = f"How {character} achieved 300,000 views in 24 hours via the Infinite Aura Entrance"
                visual = "Twitter card view counter metric highlighted"
                foley = "sub_impact_heavy"
                overlay = "CASE STUDY: PROOF LEAD"
            elif phase_idx == total_phases - 1:
                hook = "Drop 'AURA' in the comments to receive the full blueprint breakdown!"
                visual = "Call to action banner 'Name in comment' pulses"
                foley = "notification_ding"
                overlay = "COMMENT 'AURA' BELOW"
            else:
                hook = f"{phase}: Breaking down the precise turning point behind {character}'s impact"
                visual = "Slow-motion analysis with green safe-zone bracket"
                foley = "whoosh_slide"
                overlay = phase.upper()
            return hook, visual, foley, overlay

        # 3. Breakdown / Explainer Formula
        if format_type == "breakdown":
            if phase_idx == 0:
                hook = f"Why {character}'s train entry is scientifically impossible to ignore"
                visual = "High-tension scene freeze frame on wire strike"
                foley = "sub_impact_heavy"
                overlay = "IMPOSSIBLE CLAIM HOOK"
            elif phase_idx == total_phases - 1:
                hook = "Did this scene give you chills or was it overhyped? Let's settle it below."
                visual = "Lingering question text over obsidian card"
                foley = "notification_ding"
                overlay = "LINGERING QUESTION"
            else:
                hook = f"{phase}: The psychological mechanism that forces instant re-watches"
                visual = "Visual explainer breakdown with yellow highlight pill"
                foley = "riser_tension"
                overlay = phase.upper()
            return hook, visual, foley, overlay

        # Default fallback for Storytelling & Application formats
        hook = f"{phase} of {character} in {topic}"
        visual = f"Scene framing demonstrating {phase.lower()}"
        foley = "whoosh_slide" if phase_idx % 2 == 0 else "sub_impact_heavy"
        overlay = phase.upper()
        return hook, visual, foley, overlay

    @classmethod
    def _synthesize_caption(cls, format_type: str, topic: str, character: str, beats: List[StoryBeat]) -> str:
        lead = beats[0].spoken_hook if beats else f"The story of {character}"
        cta = beats[-1].spoken_hook if beats else "What do you think? Comment below!"
        spec = cls.get_format_metadata(format_type)

        return (
            f"{lead}\n\n"
            f"Format: {spec['name']} ({spec['bucket']})\n"
            f"Topic: {topic}\n\n"
            f"{cta}\n"
        )
