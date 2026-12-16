"""Zero-token CPU multi-engine pipeline: Bento PPTX + Editorial SVG Diagram + UI Dashboard."""
from opengen import OpenGenClient

client = OpenGenClient()
deck = client.presentations.create(topic="Model-Agnostic AI Systems", slide_count=4)
diagram = client.images.diagram(
    nodes=[{"label": "Input", "sub": "Brief"}, {"label": "Router", "sub": "Local-First"}, {"label": "Compiler", "sub": "0-Slop Output"}],
    title="OpenGen Pipeline",
    design_world="swiss_editorial",
)
ui = client.ui.generate_bento_dashboard(
    title="OpenGen Telemetry",
    cards=[{"title": "Local Routing", "value": "100%", "description": "Zero cloud tokens for small tasks"}],
)
print("PPTX:", deck.pptx_path)
print("SVG:", diagram)
print("HTML:", ui.file_path)
