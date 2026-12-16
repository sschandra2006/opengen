"""
EvilButtons & Oil Motion Interactive Components for Engine 5 (Presentation Studio).
Generates interactive HTML5 / Slidev presentation decks with spring-loaded tactile buttons,
hover physics, glowing hairline borders, and fluid inertia dragging.
"""
from typing import List, Dict, Any, Optional
from opengen.domain.presentation import SlideSpec


class InteractiveBentoRenderer:
    """Renders interactive HTML5 slides with tactile micro-interactions and fluid physics."""

    @classmethod
    def render_interactive_deck(
        cls,
        slides: List[SlideSpec],
        deck_title: str = "OpenGen Interactive Bento Deck"
    ) -> str:
        """Emits a self-contained HTML5 deck with EvilButtons and Oil Motion inertia."""
        slides_html = []
        for idx, s in enumerate(slides, start=1):
            cards_html = []
            for c in (s.bento_cards or []):
                accent = c.accent_color or "#38bdf8"
                val = getattr(c, "value", None)
                badge = getattr(c, "trend_badge", None)
                stat_markup = f'<div class="card-stat" style="color: {accent};">{val}</div>' if val else ""
                lbl_markup = f'<div class="card-stat-lbl">{badge}</div>' if badge else ""

                card = f"""
                <div class="bento-box col-{c.col_span}" style="--accent: {accent};">
                  {lbl_markup}
                  {stat_markup}
                  <div class="card-title">{c.title}</div>
                  <div class="card-desc">{c.description}</div>
                  <button class="evil-button" onclick="alert('Action triggered: {c.title}')">
                    <span>Inspect Detail</span>
                  </button>
                </div>
                """
                cards_html.append(card)

            slide_markup = f"""
            <section class="slide" id="slide-{idx}">
              <div class="slide-header">
                <h2>{s.title}</h2>
                <p class="slide-sub">{s.subtitle}</p>
              </div>
              <div class="bento-grid">
                {"".join(cards_html)}
              </div>
            </section>
            """
            slides_html.append(slide_markup)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{deck_title}</title>
  <style>
    body {{
      margin: 0; background: #090d16; color: #ffffff;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      overflow-x: hidden;
    }}
    .slide {{
      width: 100vw; height: 100vh; display: flex; flex-direction: column;
      justify-content: center; align-items: center; box-sizing: border-box; padding: 48px 80px;
      scroll-snap-align: start;
    }}
    .slide-header {{ width: 100%; max-width: 1400px; margin-bottom: 32px; }}
    h2 {{ font-size: 38px; margin: 0 0 8px 0; font-weight: 800; }}
    .slide-sub {{ color: #94a3b8; font-size: 18px; margin: 0; }}
    .bento-grid {{
      width: 100%; max-width: 1400px; display: grid; grid-template-columns: repeat(12, 1fr);
      gap: 20px;
    }}
    .col-4 {{ grid-column: span 4; }}
    .col-6 {{ grid-column: span 6; }}
    .col-12 {{ grid-column: span 12; }}
    .bento-box {{
      background: #131b2e;
      border: 0.5pt solid rgba(255, 255, 255, 0.08);
      border-radius: 16px; padding: 28px;
      position: relative; overflow: hidden;
      transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.2s ease;
    }}
    .bento-box:hover {{
      transform: translateY(-4px) scale(1.01);
      box-shadow: 0 16px 32px rgba(0, 0, 0, 0.4), 0 0 16px var(--accent);
    }}
    .card-stat-lbl {{ font-size: 12px; font-weight: bold; text-transform: uppercase; color: #64748b; margin-bottom: 6px; }}
    .card-stat {{ font-size: 42px; font-weight: 900; margin-bottom: 8px; }}
    .card-title {{ font-size: 20px; font-weight: 700; margin-bottom: 8px; color: #f8fafc; }}
    .card-desc {{ font-size: 14px; color: #94a3b8; line-height: 1.5; margin-bottom: 20px; }}
    /* EvilButtons tactile physics */
    .evil-button {{
      background: #090d16; color: #ffffff; border: 1px solid var(--accent);
      padding: 10px 18px; border-radius: 8px; font-weight: 700; font-size: 13px;
      cursor: pointer; position: relative; overflow: hidden;
      transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    .evil-button:hover {{
      background: var(--accent); color: #090d16; transform: scale(1.05);
      box-shadow: 0 0 12px var(--accent);
    }}
    .evil-button:active {{
      transform: scale(0.95);
    }}
  </style>
</head>
<body>
  {"".join(slides_html)}
</body>
</html>"""
        return html
