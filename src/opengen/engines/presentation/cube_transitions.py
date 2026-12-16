"""
Cube Motion Web Animations API (WAAPI) Transitions for Engine 5 (Presentation Studio).
Implements zero-dependency, hardware-accelerated 60fps slide transitions:
- Rise (smooth vertical elevation curve)
- Leave (directional exit easing)
- Morph (cross-element bounds interpolation)
- Reveal (unmasking with cubic-bezier easing)
"""
from typing import Dict, Any


class CubeMotionTransitions:
    """Delivers 60fps WAAPI motion curves for fluid slide transitions without external JS runtimes."""

    CURVES = {
        "rise": {
            "keyframes": [
                {"transform": "translateY(40px) scale(0.96)", "opacity": "0"},
                {"transform": "translateY(0px) scale(1.0)", "opacity": "1"}
            ],
            "options": {
                "duration": 450,
                "easing": "cubic-bezier(0.16, 1, 0.3, 1)",
                "fill": "forwards"
            }
        },
        "leave": {
            "keyframes": [
                {"transform": "translateY(0px) scale(1.0)", "opacity": "1"},
                {"transform": "translateY(-30px) scale(0.98)", "opacity": "0"}
            ],
            "options": {
                "duration": 350,
                "easing": "cubic-bezier(0.7, 0, 0.84, 0)",
                "fill": "forwards"
            }
        },
        "morph": {
            "keyframes": [
                {"transform": "scale(0.92)", "filter": "blur(4px)"},
                {"transform": "scale(1.0)", "filter": "blur(0px)"}
            ],
            "options": {
                "duration": 500,
                "easing": "cubic-bezier(0.34, 1.56, 0.64, 1)",
                "fill": "forwards"
            }
        },
        "reveal": {
            "keyframes": [
                {"clipPath": "inset(0 100% 0 0)", "opacity": "0.3"},
                {"clipPath": "inset(0 0% 0 0)", "opacity": "1.0"}
            ],
            "options": {
                "duration": 600,
                "easing": "cubic-bezier(0.25, 1, 0.5, 1)",
                "fill": "forwards"
            }
        }
    }

    @classmethod
    def get_transition_script(cls) -> str:
        """Returns client-side JavaScript injecting the 4 Cube Motion curves into Slidev / HTML decks."""
        return """
        function applyCubeMotion(element, transitionName) {
            const curves = {
                rise: [
                    [{ transform: 'translateY(40px) scale(0.96)', opacity: 0 }, { transform: 'translateY(0) scale(1)', opacity: 1 }],
                    { duration: 450, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' }
                ],
                leave: [
                    [{ transform: 'translateY(0) scale(1)', opacity: 1 }, { transform: 'translateY(-30px) scale(0.98)', opacity: 0 }],
                    { duration: 350, easing: 'cubic-bezier(0.7, 0, 0.84, 0)', fill: 'forwards' }
                ],
                morph: [
                    [{ transform: 'scale(0.92)', filter: 'blur(4px)' }, { transform: 'scale(1)', filter: 'blur(0px)' }],
                    { duration: 500, easing: 'cubic-bezier(0.34, 1.56, 0.64, 1)', fill: 'forwards' }
                ],
                reveal: [
                    [{ clipPath: 'inset(0 100% 0 0)', opacity: 0.3 }, { clipPath: 'inset(0 0% 0 0)', opacity: 1.0 }],
                    { duration: 600, easing: 'cubic-bezier(0.25, 1, 0.5, 1)', fill: 'forwards' }
                ]
            };
            const config = curves[transitionName] || curves.rise;
            return element.animate(config[0], config[1]);
        }
        """
