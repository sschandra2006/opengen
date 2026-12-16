"""
Spring Physics & Kinetic Motion Curve Engine.
Inspired by Motion-Design-Skill, Anime.js, and Reanimate.

Implements damped harmonic oscillator physics and cubic bezier easing to generate
organic camera punch-ins, badge bounce animations, and kinetic zooms.
"""
from __future__ import annotations

import math
from typing import List, Dict, Any, Callable


class SpringMotionEngine:
    """
    Computes analytical damped harmonic oscillator curves and cubic easing curves
    for frame-rate locked video compositing (OpenCV / Pillow).
    """

    @staticmethod
    def spring(
        t: float,
        duration: float,
        start_val: float = 1.0,
        end_val: float = 1.25,
        tension: float = 170.0,
        damping: float = 14.0,
        mass: float = 1.0
    ) -> float:
        """
        Calculates position at time t (0.0 to duration) using analytical damped harmonic motion.
        Produces natural overshoot and gentle settling.
        """
        if duration <= 0:
            return end_val
        t_clamped = max(0.0, min(t, duration))
        delta = end_val - start_val

        # Angular frequency and damping ratio
        omega0 = math.sqrt(tension / mass)
        zeta = damping / (2.0 * math.sqrt(tension * mass))

        if zeta < 1.0:
            # Underdamped system (subtle organic bounce)
            omega_d = omega0 * math.sqrt(1.0 - zeta * zeta)
            decay = math.exp(-zeta * omega0 * t_clamped)
            progress = 1.0 - decay * (
                math.cos(omega_d * t_clamped) + (zeta / math.sqrt(1.0 - zeta * zeta)) * math.sin(omega_d * t_clamped)
            )
        else:
            # Critically or overdamped
            decay = math.exp(-omega0 * t_clamped)
            progress = 1.0 - decay * (1.0 + omega0 * t_clamped)

        return start_val + delta * progress

    @staticmethod
    def ease_out_back(t: float, start_val: float = 0.0, end_val: float = 1.0, s: float = 1.70158) -> float:
        """Classic ease-out-back curve with noticeable playful overshoot."""
        t_norm = max(0.0, min(t, 1.0)) - 1.0
        val = (t_norm * t_norm * ((s + 1.0) * t_norm + s) + 1.0)
        return start_val + (end_val - start_val) * val

    @staticmethod
    def ease_out_elastic(t: float, start_val: float = 0.0, end_val: float = 1.0) -> float:
        """Rubber-band elastic easing for pop-out badges and verified checkmarks."""
        t_norm = max(0.0, min(t, 1.0))
        if t_norm == 0.0:
            return start_val
        if t_norm == 1.0:
            return end_val
        p = 0.3
        s = p / 4.0
        val = math.pow(2.0, -10.0 * t_norm) * math.sin((t_norm - s) * (2.0 * math.pi) / p) + 1.0
        return start_val + (end_val - start_val) * val

    @staticmethod
    def ease_in_out_quart(t: float, start_val: float = 0.0, end_val: float = 1.0) -> float:
        """Cinematic smooth pan acceleration and deceleration."""
        t_norm = max(0.0, min(t, 1.0))
        if t_norm < 0.5:
            val = 8.0 * t_norm * t_norm * t_norm * t_norm
        else:
            val = 1.0 - math.pow(-2.0 * t_norm + 2.0, 4) / 2.0
        return start_val + (end_val - start_val) * val

    def generate_punch_in_trajectory(
        self,
        fps: int = 30,
        duration_sec: float = 0.45,
        start_scale: float = 1.0,
        target_scale: float = 1.20,
        curve_type: str = "spring"
    ) -> List[float]:
        """
        Generates a sequence of scale multipliers for every frame in a punch-in cut.
        """
        total_frames = max(1, int(fps * duration_sec))
        frames: List[float] = []

        for f in range(total_frames):
            t = f / float(fps)
            if curve_type == "spring":
                scale = self.spring(t, duration_sec, start_scale, target_scale, tension=210.0, damping=16.0)
            elif curve_type == "elastic":
                scale = self.ease_out_elastic(t / duration_sec, start_scale, target_scale)
            elif curve_type == "back":
                scale = self.ease_out_back(t / duration_sec, start_scale, target_scale)
            else:
                scale = self.ease_in_out_quart(t / duration_sec, start_scale, target_scale)
            frames.append(round(scale, 4))

        return frames
