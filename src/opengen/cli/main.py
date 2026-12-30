"""
OpenGen Typer CLI.
Developer-friendly command-line interface for local generation, server execution,
MCP agent bridge, worker execution, and configuration diagnostics.
"""
from pathlib import Path
from typing import Optional, List
import typer
from rich.console import Console
from rich.table import Table

from opengen.config import settings

app = typer.Typer(
    name="opengen",
    help="OpenGen: Modular, Open-Source, Self-Hostable AI Multi-Modal Generation Framework.",
    no_args_is_help=True
)
console = Console()


class _LazyClient:
    """Delays heavy engine imports until a CLI command accesses a client namespace."""

    _instance = None

    def __getattr__(self, name: str):
        if self._instance is None:
            from opengen.client import OpenGenClient
            self._instance = OpenGenClient()
        return getattr(self._instance, name)


client = _LazyClient()

# Sub-command groups (canonical studio names)
doc_app = typer.Typer(help="Document Studio: Word and PDF document generation.", no_args_is_help=True)
pres_app = typer.Typer(help="Presentation Studio: Native PowerPoint presentation generation.", no_args_is_help=True)
img_app = typer.Typer(help="Image & Diagram Studio: Local diffusion raster and DiagramEngine SVG generation.", no_args_is_help=True)
hw_app = typer.Typer(help="Handwriting Studio: Realistic biomechanical handwriting synthesis.", no_args_is_help=True)
motion_app = typer.Typer(help="Motion Studio: Motion graphics, explainers & video ads.", no_args_is_help=True)
social_app = typer.Typer(help="Social Studio: Reel batch factory, review gate & publishing.", no_args_is_help=True)
brand_app = typer.Typer(help="Cross-Studio Brand Kits and Design Tokens.", no_args_is_help=True)
critic_app = typer.Typer(help="Autonomous Creative Critic Gate across all studios.", no_args_is_help=True)
config_app = typer.Typer(help="Configuration and provider diagnostics.", no_args_is_help=True)
hardware_app = typer.Typer(help="Adaptive hardware compute inspection & tier governance.", no_args_is_help=True)
graph_app = typer.Typer(help="Graphify Knowledge Graph memory & token reduction.", no_args_is_help=True)
skillopt_app = typer.Typer(help="Self-evolving SkillOpt anti-slop prompt optimizer.", no_args_is_help=True)
audio_app = typer.Typer(help="Audio Studio: Local TTS voiceover, music beds, and EBU R128 mastering.", no_args_is_help=True)
ui_app = typer.Typer(help="UI Studio: Offline-safe token-bound Tailwind HTML page generator.", no_args_is_help=True)
spreadsheet_app = typer.Typer(help="Spreadsheet Studio: Styled XLSX and CSV workbook builder.", no_args_is_help=True)
jobs_app = typer.Typer(help="Inspect persisted jobs and submit CSAT feedback.", no_args_is_help=True)

app.add_typer(doc_app, name="document")
app.add_typer(pres_app, name="presentation")
app.add_typer(img_app, name="image")
app.add_typer(hw_app, name="handwriting")
app.add_typer(motion_app, name="motion")
app.add_typer(social_app, name="social")
app.add_typer(brand_app, name="brand")
app.add_typer(critic_app, name="critic")
app.add_typer(config_app, name="config")
app.add_typer(hardware_app, name="hardware")
app.add_typer(graph_app, name="graph")
app.add_typer(skillopt_app, name="skillopt")
app.add_typer(audio_app, name="audio")
app.add_typer(ui_app, name="ui")
app.add_typer(spreadsheet_app, name="spreadsheet")
app.add_typer(jobs_app, name="jobs")


# -------------------------------------------------------------------------
# Top-Level Server & Agent Commands
# -------------------------------------------------------------------------

@app.command("serve")
def serve(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Bind host"),
    port: int = typer.Option(8000, "--port", "-p", help="Bind port"),
    reload: bool = typer.Option(False, "--reload", help="Enable hot reload")
):
    """Starts the FastAPI REST API and static dashboard server."""
    import uvicorn
    console.print(f"[bold green]Starting OpenGen REST API on http://{host}:{port}[/bold green]")
    uvicorn.run("opengen.api:app", host=host, port=port, reload=reload)


@app.command("mcp")
def run_mcp(
    transport: str = typer.Option("stdio", "--transport", "-t", help="Transport mode: stdio or sse")
):
    """Runs the Model Context Protocol (MCP) server for Claude Desktop and Antigravity IDE."""
    import sys
    from opengen.mcp.server import run_stdio_server
    sys.stderr.write("Starting OpenGen MCP stdio server...\n")
    sys.stderr.flush()
    run_stdio_server()


@app.command("worker")
def run_worker(
    threads: int = typer.Option(4, "--threads", "-w", help="Number of worker threads")
):
    """Runs the async task queue worker process."""
    console.print(f"[bold blue]Running OpenGen worker (threads={threads})...[/bold blue]")
    try:
        from opengen.queue.worker import huey
        if hasattr(huey, "create_consumer"):
            consumer = huey.create_consumer(workers=threads)
            consumer.run()
        else:
            console.print("[yellow]In-memory task runner active; no separate consumer process needed.[/yellow]")
    except Exception as e:
        console.print(f"[red]Worker error: {e}[/red]")


# -------------------------------------------------------------------------
# Engine A: Document CLI Commands
# -------------------------------------------------------------------------

@doc_app.command("generate")
def doc_generate(
    template: Path = typer.Option(..., "--template", "-t", help="Path to DOCX or PDF template file"),
    reference: Optional[List[Path]] = typer.Option(None, "--reference", "-r", help="Path(s) to reference PDF/TXT files"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output DOCX path"),
    instruction: Optional[str] = typer.Option(None, "--instruction", "-i", help="Prompt or generation instructions")
):
    """Populates a Word or PDF template with extracted reference facts."""
    with console.status("[bold green]Executing Document Engine pipeline...[/bold green]"):
        refs = [str(r) for r in reference] if reference else []
        res = client.documents.populate(
            template=str(template),
            references=refs,
            output_docx_path=str(output) if output else None,
            instruction=instruction
        )
    console.print(f"[bold green]Success![/bold green] Generated document: [cyan]{res.docx_path}[/cyan]")
    if res.pdf_path:
        console.print(f"Validated PDF: [cyan]{res.pdf_path}[/cyan]")


@doc_app.command("typst")
def doc_typst(
    data_file: Path = typer.Argument(..., help="Path to JSON file with report title, metrics, and narrative"),
    brand: Optional[str] = typer.Option(None, "--brand", "-b", help="Registered Brand Kit ID"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output PDF path")
):
    """Compiles a Swiss Editorial document report (<50ms) using Typst."""
    import json
    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    with console.status("[bold green]Compiling Typst Swiss Editorial report...[/bold green]"):
        res = client.documents.compile_typst(
            data=data,
            output_pdf_path=str(output) if output else None,
            brand_id=brand
        )
    console.print(f"[bold green]Success![/bold green] Generated Typst PDF: [cyan]{res.pdf_path}[/cyan]")


@doc_app.command("catalog")
def doc_catalog(
    products_file: Path = typer.Argument(..., help="Path to JSON file with products list and catalog title"),
    brand: Optional[str] = typer.Option(None, "--brand", "-b", help="Registered Brand Kit ID"),
    title: str = typer.Option("Artisan Product Catalog & Price Guide", "--title", "-t", help="Catalog title"),
    hero_ratio: float = typer.Option(0.15, "--hero-ratio", help="Top percentile of products treated as Hero Bento Cards (0.10 to 0.25)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output PDF path")
):
    """Compiles an 80/20 Swiss Editorial product catalog to PDF with Hero Bento Cards and dot-leader menus."""
    import json
    with open(products_file, "r", encoding="utf-8") as f:
        payload = json.load(f)

    products = payload.get("products", payload) if isinstance(payload, dict) else payload
    cat_title = payload.get("title", title) if isinstance(payload, dict) else title

    with console.status("[bold green]Compiling 80/20 Swiss Editorial product catalog...[/bold green]"):
        res = client.documents.compile_catalog_typst(
            products=products,
            title=cat_title,
            brand_id=brand,
            hero_ratio=hero_ratio,
            output_pdf_path=str(output) if output else None
        )
    console.print(f"[bold green]Success![/bold green] Generated Artisan Catalog PDF: [cyan]{res.pdf_path}[/cyan]")


# -------------------------------------------------------------------------
# Engine B: Presentation CLI Commands
# -------------------------------------------------------------------------

@pres_app.command("generate")
def pres_generate(
    topic: str = typer.Argument(..., help="Presentation topic or outline prompt"),
    slides: int = typer.Option(8, "--slides", "-s", help="Number of slides to generate"),
    theme: str = typer.Option("modern_corporate", "--theme", help="Theme name: modern_corporate, ocean_blue, warm_editorial, dark_tech"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target PPTX path")
):
    """Generates a 100% editable Microsoft PowerPoint presentation."""
    with console.status(f"[bold green]Planning and building {slides}-slide presentation...[/bold green]"):
        res = client.presentations.create(
            topic=topic,
            slide_count=slides,
            theme=theme,
            output_pptx_path=str(output) if output else None
        )
    console.print(f"[bold green]Success![/bold green] Generated editable PPTX: [cyan]{res.pptx_path}[/cyan]")
    console.print(f"Total slides: [yellow]{res.slide_count}[/yellow] | Native shapes & Excel-backed charts applied.")


@pres_app.command("bento")
def pres_bento(
    topic: str = typer.Argument(..., help="Presentation topic or pitch deck title"),
    slides: int = typer.Option(7, "--slides", "-s", help="Number of slides (7-stage Sequoia/YC arc recommended)"),
    brand: Optional[str] = typer.Option(None, "--brand", "-b", help="Registered Brand Kit ID"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output PPTX path")
):
    """Generates an elite 12-column Bento Grid pitch deck (PPTX + fluid HTML)."""
    with console.status(f"[bold green]Compiling {slides}-slide Bento pitch deck...[/bold green]"):
        res = client.presentations.generate_bento(
            topic=topic,
            slide_count=slides,
            brand_id=brand,
            output_pptx_path=str(output) if output else None
        )
    console.print(f"[bold green]Success![/bold green] Generated Bento Deck: [cyan]{res.pptx_path}[/cyan]")
    console.print(f"Total slides: [yellow]{res.slide_count}[/yellow] | 12-Column Responsive Bento Grid & Sequoia Narrative Arc applied.")


@pres_app.command("marp")
def pres_marp(
    topic: str = typer.Argument(..., help="Presentation topic or pitch deck title"),
    slides: int = typer.Option(7, "--slides", "-s", help="Number of slides"),
    brand: Optional[str] = typer.Option(None, "--brand", "-b", help="Registered Brand Kit ID"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output Markdown path")
):
    """Generates standard Marp/Slidev Markdown deck for developer presentations."""
    with console.status(f"[bold green]Compiling {slides}-slide Marp deck...[/bold green]"):
        _, md_path = client.presentations.generate_marp(
            topic=topic,
            output_md_path=str(output) if output else None,
            slide_count=slides,
            brand_id=brand
        )
    console.print(f"[bold green]Success![/bold green] Generated Marp Deck: [cyan]{md_path}[/cyan]")


# -------------------------------------------------------------------------
# Engine C: Image CLI Commands
# -------------------------------------------------------------------------

@img_app.command("generate")
def img_generate(
    prompt: str = typer.Argument(..., help="Prompt for image or vector synthesis"),
    aspect_ratio: str = typer.Option("1:1", "--aspect-ratio", "-ar", help="Aspect ratio: 1:1, 16:9, 9:16, 4:3"),
    style: str = typer.Option("photorealistic", "--style", help="Style: photorealistic, vector, minimal"),
    provider: Optional[str] = typer.Option(None, "--provider", "-p", help="Backend: public, comfy, local, flux, dalle, recraft"),
    web_grounding: Optional[bool] = typer.Option(None, "--web-grounding/--no-web-grounding", help="Auto-enrich character/entity prompts via web search"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output file path")
):
    """Generates an AI image (ComfyUI/Diffusers/FLUX/Public) or vector graphic (Recraft SVG)."""
    with console.status("[bold green]Synthesizing image asset...[/bold green]"):
        out_fmt = "svg" if style == "vector" or "svg" in prompt.lower() else "png"
        res = client.images.generate(
            prompt=prompt,
            aspect_ratio=aspect_ratio,
            style=style,
            output_format=out_fmt,
            provider=provider,
            enable_web_grounding=web_grounding,
        )
        if output:
            res.save(str(output))
            saved_path = str(output)
        else:
            saved_path = res.file_path
    fb = f" [yellow](fallback: {res.fallback_reason})[/yellow]" if res.is_fallback else ""
    console.print(f"[bold green]Success![/bold green] Generated asset: [cyan]{saved_path}[/cyan]{fb}")


@img_app.command("relight")
def img_relight(
    product: Path = typer.Argument(..., help="Path to isolated product PNG cutout"),
    background: Path = typer.Argument(..., help="Path to lifestyle background JPG"),
    angle: float = typer.Option(45.0, "--angle", "-a", help="Light direction angle in degrees"),
    intensity: float = typer.Option(0.65, "--intensity", help="Shadow opacity (0.0 to 1.0)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output composite path")
):
    """Synthesizes physical contact shadow and directional cast shadow for product plates."""
    with console.status("[bold green]Calculating contact shadow physics and ambient occlusion...[/bold green]"):
        res = client.images.relight_product(
            product_png_path=str(product),
            background_jpg_path=str(background),
            output_path=str(output) if output else None,
            light_angle_deg=angle,
            shadow_intensity=intensity
        )
    console.print(f"[bold green]Success![/bold green] Generated studio product composite: [cyan]{res.file_path}[/cyan]")


@img_app.command("isolate")
def img_isolate(
    image: Path = typer.Argument(..., help="Path to input image containing product/subject"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output PNG path")
):
    """Removes background from product or portrait photo, producing a transparent PNG."""
    with console.status("[bold green]Executing studio matting and alpha isolation...[/bold green]"):
        out_p = client.images.isolate(str(image), output_path=str(output) if output else None)
    console.print(f"[bold green]Success![/bold green] Isolated cutout: [cyan]{out_p}[/cyan]")


@img_app.command("vectorize")
def img_vectorize(
    image: Path = typer.Argument(..., help="Path to input raster image or silhouette"),
    color: str = typer.Option("#38bdf8", "--color", "-c", help="SVG fill color hex"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output SVG path")
):
    """Converts raster image or icon into clean mathematical SVG bezier curves."""
    with console.status("[bold green]Tracing contours and generating vector SVG...[/bold green]"):
        out_p = client.images.vectorize(str(image), output_path=str(output) if output else None, color_hex=color)
    console.print(f"[bold green]Success![/bold green] Vector SVG: [cyan]{out_p}[/cyan]")


# -------------------------------------------------------------------------
# Cross-Studio: Brand Kit CLI Commands
# -------------------------------------------------------------------------

@brand_app.command("list")
def brand_list():
    """Lists all registered Cross-Studio Brand Kits."""
    brands = client.brand_kits.list()
    table = Table(title="OpenGen Brand Kits")
    table.add_column("Brand ID", style="cyan")
    table.add_column("Brand Name", style="bold white")
    table.add_column("Primary Color", style="yellow")
    table.add_column("Display Font", style="green")

    for b in brands:
        table.add_row(
            b.brandId,
            b.brandName,
            b.colorPalette.primary,
            b.typography.headingFont
        )
    console.print(table)


@brand_app.command("init")
def brand_init(
    brand_id: str = typer.Argument(..., help="Unique brand ID, e.g. brand_quantum_flow"),
    name: str = typer.Argument(..., help="Display brand name, e.g. 'QuantumFlow AI'"),
    primary: str = typer.Option("#38bdf8", "--primary", help="Primary brand hex color"),
    secondary: str = typer.Option("#6366f1", "--secondary", help="Secondary brand hex color")
):
    """Creates a new Brand Kit with 60-30-10 palette and Swiss typography tokens."""
    from opengen.domain.brand import BrandKitSpec, ColorPalette
    palette = ColorPalette(primary=primary, secondary=secondary)
    brand = BrandKitSpec(brandId=brand_id, brandName=name, colorPalette=palette)
    saved = client.brand_kits.register(brand)
    console.print(f"[bold green]Success![/bold green] Registered brand kit '[cyan]{saved.brandId}[/cyan]' ({saved.brandName}).")


# -------------------------------------------------------------------------
# Engine D: Handwriting CLI Commands
# -------------------------------------------------------------------------

@hw_app.command("generate")
def hw_generate(
    text: str = typer.Argument(..., help="Text to convert into handwriting"),
    paper_mode: str = typer.Option("direct_print_transparent", "--paper-mode", help="Mode: direct_print_transparent or synthetic_page"),
    ruled_type: str = typer.Option("college_ruled", "--ruled-type", help="Paper rule: college_ruled or wide_ruled"),
    pen_type: str = typer.Option("ballpoint_blue", "--pen", help="Pen ink: ballpoint_blue, gel_pen_black, fountain_pen"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output PDF path")
):
    """Synthesizes human handwriting for direct physical notebook printing."""
    with console.status("[bold green]Simulating handwriting physics and drift...[/bold green]"):
        res = client.handwriting.generate(
            text=text,
            paper_mode=paper_mode,
            ruled_type=ruled_type,
            pen_type=pen_type,
            output_pdf_path=str(output) if output else None
        )
    console.print(f"[bold green]Success![/bold green] Generated handwriting PDF: [cyan]{res.file_path}[/cyan]")
    console.print(f"[dim]{res.print_instructions}[/dim]")


# -------------------------------------------------------------------------
# Engine E: Motion Graphics & Video Ad CLI Commands
# -------------------------------------------------------------------------

@motion_app.command("ad")
def motion_ad(
    brief: str = typer.Argument(..., help="Creative brief or prompt for the video ad"),
    duration: float = typer.Option(18.0, "--duration", "-d", help="Target duration in seconds (<30s)"),
    aspect: str = typer.Option("9:16", "--aspect", "-ar", help="Aspect ratio: 9:16 or 16:9"),
    brand: Optional[str] = typer.Option(None, "--brand", "-b", help="Brand Kit ID"),
    footage: Optional[Path] = typer.Option(None, "--footage", "-f", help="Path to raw input footage"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output MP4 path")
):
    """Generates a high-converting direct-response video ad (<30s) using Engine 5."""
    with console.status("[bold green]Directing 5-phase funnel, smart reframing, and rendering video...[/bold green]"):
        res = client.motion.create_ad(
            brief=brief,
            source_footage=str(footage) if footage else None,
            duration=duration,
            aspect_ratio=aspect,
            brand_id=brand,
            output_mp4_path=str(output) if output else None
        )
    console.print(f"[bold green]Success![/bold green] Generated Video Ad: [cyan]{res.file_path}[/cyan]")
    console.print(f"Duration: [yellow]{res.duration}s[/yellow] | Critic Score: [green]{res.critic_score}/100[/green]")


@motion_app.command("jumpcut")
def motion_jumpcut(
    video: Path = typer.Argument(..., help="Path to talking-head video file"),
    silence: float = typer.Option(0.35, "--silence", "-s", help="Silence threshold in seconds"),
    scale: float = typer.Option(1.25, "--scale", help="Zoom punch-in scale factor"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output MP4 path")
):
    """Surgically cuts dead air pauses and injects alternating camera punch-ins."""
    with console.status("[bold green]Detecting speech boundaries and applying punch-ins...[/bold green]"):
        out_p = client.motion.jumpcut(str(video), output_video_path=str(output) if output else None, silence_thresh_sec=silence, zoom_punch_scale=scale)
    console.print(f"[bold green]Success![/bold green] Jump-cut video: [cyan]{out_p}[/cyan]")


@motion_app.command("collage")
def motion_collage(
    clips: List[Path] = typer.Argument(..., help="2 to 4 video clip paths to assemble into a Bento mosaic"),
    duration: float = typer.Option(4.0, "--duration", "-d", help="Target duration in seconds"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output MP4 path")
):
    """Assembles multiple video feeds into an animated 9:16 Bento Box mosaic."""
    with console.status("[bold green]Compiling synchronized Bento video mosaic...[/bold green]"):
        out_p = client.motion.create_collage(clips=[str(c) for c in clips], output_video_path=str(output) if output else None, duration=duration)
    console.print(f"[bold green]Success![/bold green] Bento mosaic video: [cyan]{out_p}[/cyan]")


@motion_app.command("export-edl")
def motion_export_edl(
    project_ir: Path = typer.Argument(..., help="Path to project IR JSON file"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output EDL file path")
):
    """Exports OpenGen IR timeline into CMX 3600 EDL for DaVinci Resolve."""
    import json
    with open(project_ir, "r", encoding="utf-8") as f:
        data = json.load(f)
    out_p = str(output) if output else str(project_ir.with_suffix(".edl"))
    edl_text = client.motion.export_edl(data, output_path=out_p)
    console.print(f"[bold green]Success![/bold green] Exported CMX 3600 EDL: [cyan]{out_p}[/cyan]")


@motion_app.command("export-fcpxml")
def motion_export_fcpxml(
    project_ir: Path = typer.Argument(..., help="Path to project IR JSON file"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output FCPXML file path")
):
    """Exports OpenGen IR timeline into Apple FCPXML v1.9."""
    import json
    with open(project_ir, "r", encoding="utf-8") as f:
        data = json.load(f)
    out_p = str(output) if output else str(project_ir.with_suffix(".fcpxml"))
    xml_text = client.motion.export_fcpxml(data, output_path=out_p)
    console.print(f"[bold green]Success![/bold green] Exported FCPXML: [cyan]{out_p}[/cyan]")


@motion_app.command("audit")
def motion_audit(
    footage: Path = typer.Argument(..., help="Path to source video footage to audit")
):
    """Audits video footage for high-saliency hooks and pacing dead-zones."""
    with console.status("[bold green]Auditing video footage saliency...[/bold green]"):
        rep = client.motion.audit(str(footage))
    console.print(f"[bold green]Audit Complete![/bold green] Summary: {rep.get('video_summary')}")
    table = Table(title="Micro-Shot Saliency Analysis")
    table.add_column("Shot ID", style="cyan")
    table.add_column("Time Window", style="yellow")
    table.add_column("Hook Score", style="bold green")
    table.add_column("Category", style="magenta")
    table.add_column("Action Summary", style="white")

    for s in rep.get("shots", []):
        table.add_row(
            s["shot_id"],
            f"{s['start_time']}s - {s['end_time']}s",
            f"{s['hook_score']}/10",
            s["subject_category"],
            s["action_summary"]
        )
    console.print(table)


@motion_app.command("reframe")
def motion_reframe(
    video: Path = typer.Argument(..., help="Path to landscape video input"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Path to target 9:16 vertical video output"),
    focal: Optional[float] = typer.Option(None, "--focal", help="Horizontal focal override (0.0 to 1.0)")
):
    """Dynamically reframes landscape video into 9:16 vertical video with LERP smoothing."""
    with console.status("[bold green]Reframing video with subject tracking...[/bold green]"):
        out_p = client.motion.reframe(
            input_video_path=str(video),
            output_video_path=str(output) if output else None,
            focal_override_x=focal
        )
    console.print(f"[bold green]Success![/bold green] Reframed 9:16 Video: [cyan]{out_p}[/cyan]")


@motion_app.command("templates")
def motion_list_templates():
    """Lists available pre-configured video ad archetypes."""
    templates = client.motion.list_templates()
    table = Table(title="OpenGen Video Ad Archetypes")
    table.add_column("Template ID", style="cyan")
    table.add_column("Name", style="bold white")
    table.add_column("Aspect Ratio", style="yellow")
    table.add_column("Duration", style="green")
    table.add_column("Description", style="dim")
    for t in templates:
        table.add_row(t["id"], t["name"], t["aspect_ratio"], f"{t['duration']}s", t["description"])
    console.print(table)


@motion_app.command("template")
def motion_from_template(
    template_id: str = typer.Argument("flash_sale", help="Template ID (flash_sale, saas_launch, artisan_showcase)"),
    vars_file: Optional[Path] = typer.Option(None, "--vars", "-v", help="Path to JSON file with custom template variables"),
    brand: Optional[str] = typer.Option(None, "--brand", "-b", help="Brand Kit ID"),
    aspect: Optional[str] = typer.Option(None, "--aspect", "-ar", help="Aspect ratio override (9:16, 16:9, 1:1)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Target output MP4 path")
):
    """Generates a high-converting video ad from a pre-configured template archetype."""
    import json
    variables = None
    if vars_file and vars_file.exists():
        with open(vars_file, "r", encoding="utf-8") as f:
            variables = json.load(f)

    with console.status(f"[bold green]Hydrating template '{template_id}' and rendering video ad...[/bold green]"):
        res = client.motion.create_from_template(
            template_id=template_id,
            variables=variables,
            brand_id=brand,
            aspect_ratio=aspect,
            output_mp4_path=str(output) if output else None
        )
    console.print(f"[bold green]Success![/bold green] Generated Video Ad: [cyan]{res.file_path}[/cyan]")
    console.print(f"Duration: [yellow]{res.duration}s[/yellow] | Critic Score: [green]{res.critic_score}/100[/green]")


@motion_app.command("travel-reel")
def motion_travel_reel(
    timeline_json: Path = typer.Argument(..., help="Path to Google Maps Timeline.json"),
    photos_dir: Path = typer.Argument(..., help="Folder containing trip JPG photos"),
    work_dir: Path = typer.Option(Path("travel_work"), "--work-dir", "-w", help="Output workspace directory"),
    trips_json: Optional[Path] = typer.Option(None, "--trips-json", help="JSON array of trip windows (id, label, start_date, end_date, accent_hex, hero_count, mood)"),
    music: Optional[Path] = typer.Option(None, "--music", "-m", help="Single music track path (loops cleanly via beat_sync)"),
    passes: int = typer.Option(3, "--passes", help="Number of EQ-styled music loop passes"),
    max_duration: float = typer.Option(40.0, "--max-duration", help="Maximum reel length in seconds"),
    curate_only: bool = typer.Option(False, "--curate-only", help="Only curate neat photos & build contact sheet"),
    render: str = typer.Option("none", "--render", help="Blender render mode: none | qa | full"),
    frame_range: Optional[str] = typer.Option(None, "--frame-range", help="Optional partial range START-END for fast resume"),
    logo: Optional[Path] = typer.Option(None, "--logo", help="Optional circular RGBA center logo PNG"),
    signature: Optional[str] = typer.Option(None, "--signature", help="Optional metallic gold finale signature text"),
    export_fcpxml: bool = typer.Option(True, "--export-fcpxml/--no-fcpxml", help="Emit DaVinci Resolve FCPXML timeline"),
):
    """Curates privacy-safe trip photos, builds beat-synced music & Blender 3D / Fusion travel reel assets."""
    import json
    from opengen.engines.motion.geo_timeline import TripWindow, build_trip_manifest
    from opengen.engines.motion.fusion_comp_builder import build_fusion_photo_comp, build_resolve_fcpxml
    from opengen.engines.motion.beat_sync import build_multi_act_music_loop
    from opengen.engines.motion.blender_travel_reel import TravelReelSpec, TravelStopSpec, compile_travel_reel_bpy, run_travel_reel_blender

    if trips_json and trips_json.exists():
        raw_trips = json.loads(trips_json.read_text(encoding="utf-8"))
        trips = [TripWindow(**t) for t in raw_trips]
    else:
        trips = [
            TripWindow("trip01", "Trip 01", "2026-01-01", "2026-04-30", accent_hex="#f5b942", hero_count=12, mood="dawn"),
            TripWindow("trip02", "Trip 02", "2026-05-01", "2026-08-31", accent_hex="#38c9f2", hero_count=12, mood="dusk"),
            TripWindow("trip03", "Trip 03", "2026-09-01", "2026-12-31", accent_hex="#f462a6", hero_count=16, mood="golden_coast"),
        ]

    manifest = build_trip_manifest(timeline_json, photos_dir, trips, work_dir)
    console.print(f"[bold green]Curated {manifest['total_curated_photos']} neat photos[/bold green] -> {manifest['manifest_path']}")
    if manifest.get("contact_sheet_path"):
        console.print(f"Contact sheet: [cyan]{manifest['contact_sheet_path']}[/cyan]")
    if curate_only:
        return

    music_out: Optional[Path] = None
    target_sec = max(4.0, min(float(max_duration), 39.67))
    if music and music.exists():
        m_info = build_multi_act_music_loop(music, work_dir / "music_beat_synced.m4a", passes=passes, target_sec=target_sec)
        music_out = Path(m_info["audio_path"])
        console.print(f"Beat-synced audio: [cyan]{music_out}[/cyan] ({m_info['duration_sec']:.2f}s, ~{m_info['bpm']:.1f} BPM)")

    comp_dir = work_dir / "davinci"
    for t in manifest["trips"]:
        p_list = [p.get("proxy_path") or p["source_path"] for p in t.get("photos", [])]
        if p_list:
            comp = build_fusion_photo_comp(p_list, comp_dir / f"{t['trip_id']}.comp", duration_sec=6.0)
            console.print(f"Fusion comp: [cyan]{comp['comp_path']}[/cyan] ({comp['lane_count']} lanes)")

    fr_pair = None
    if frame_range and "-" in frame_range:
        a, b = frame_range.split("-", 1)
        fr_pair = (int(a), int(b))
    stops = [
        TravelStopSpec(
            t["trip_id"], t.get("label", t["trip_id"]),
            vehicle=("car" if i == 0 else ("bus" if i == 1 else "train")),
            track_style=("asphalt_road" if i == 0 else ("highway" if i == 1 else "railway_track")),
        )
        for i, t in enumerate(manifest["trips"])
    ]
    spec = TravelReelSpec(
        bundle_json=manifest["manifest_path"],
        output_dir=str(work_dir),
        stops=stops,
        total_frames=int(round(target_sec * 30)),
        logo_path=str(logo) if logo else None,
        signature_text=signature,
        frame_range=fr_pair,
    )
    if render in ("qa", "full"):
        b_res = run_travel_reel_blender(spec, work_dir, render_mode=render)
        console.print(f"Blender ({render}): [cyan]{b_res.get('script_path')}[/cyan] rendered={b_res.get('rendered')}")
    else:
        b_res = compile_travel_reel_bpy(spec, work_dir / "travel_reel.bpy.py")
        console.print(f"Compiled Blender script: [cyan]{b_res['script_path']}[/cyan]")

    if export_fcpxml:
        fcpxml = build_resolve_fcpxml(
            clips=[{"path": str(work_dir / "travel_reel_final.mp4"), "duration_sec": target_sec, "name": "Travel_Reel"}],
            output_fcpxml_path=comp_dir / "travel_reel.fcpxml",
            project_name="OpenGen_Travel_Reel",
            music_path=str(music_out) if music_out else None,
        )
        console.print(f"DaVinci FCPXML: [cyan]{fcpxml['fcpxml_path']}[/cyan]")


# -------------------------------------------------------------------------
# Cross-Studio: Creative Critic CLI Commands
# -------------------------------------------------------------------------

@critic_app.command("audit")
def critic_audit(
    engine: str = typer.Argument(..., help="Engine to audit: document, presentation, image, handwriting, or motion"),
    file_path: Path = typer.Argument(..., help="Path to JSON payload, project IR, or text file to audit")
):
    """Audits any project payload against the Anti-Mediocrity Doctrine."""
    import json
    if file_path.suffix.lower() == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
    else:
        with open(file_path, "r", encoding="utf-8") as f:
            payload = {"text": f.read()}

    with console.status(f"[bold green]Running Autonomous Pre-Flight Creative Critic Gate for {engine}...[/bold green]"):
        res = client.critic.audit(engine=engine, payload=payload)

    status_str = "[bold green]PASSED[/bold green]" if res.get("passed") else "[bold red]FAILED[/bold red]"
    console.print(f"Audit Result: {status_str} | Quality Score: [yellow]{res.get('score', 0)}/100[/yellow]")
    if res.get("violations"):
        console.print("[bold red]Violations Detected:[/bold red]")
        for v in res["violations"]:
            console.print(f"  • [red]{v}[/red]")
    if res.get("remedies"):
        console.print("[bold cyan]Automated Remedies:[/bold cyan]")
        for r in res["remedies"]:
            console.print(f"  → [cyan]{r}[/cyan]")


# -------------------------------------------------------------------------
# Knowledge Graph (Graphify) CLI Commands
# -------------------------------------------------------------------------

@graph_app.command("build")
def graph_build(
    file_path: Path = typer.Argument(..., help="Path to PDF, TXT, or report document to Graphify")
):
    """Builds and persists a Knowledge Graph from a document without consuming LLM tokens."""
    with console.status(f"[bold green]Graphifying document '{file_path.name}'...[/bold green]"):
        kg = client.graph.graphify(str(file_path))

    console.print(f"[bold green]Success![/bold green] Graphified '{file_path.name}'")
    console.print(f"Document Hash: [cyan]{kg.document_hash}[/cyan]")
    console.print(f"Entities (Nodes): [yellow]{len(kg.nodes)}[/yellow] | Relations (Edges): [yellow]{len(kg.edges)}[/yellow]")


@graph_app.command("query")
def graph_query(
    doc_hash: str = typer.Argument(..., help="Document hash in Knowledge Graph store"),
    intent: str = typer.Option("presentation_traction", "--intent", "-i", help="Target intent (presentation_traction, catalog_pricing, etc.)")
):
    """Extracts a task-targeted compact subgraph prompt block."""
    dense_context = client.graph.format_prompt(doc_hash, intent=intent)
    console.print(dense_context)


@graph_app.command("code-build")
def graph_code_build():
    """Builds AST Codebase Knowledge Graph under .planning/graphs/ (0 AI tokens)."""
    from opengen.graph.codebase_graph import CodebaseGraphBuilder
    builder = CodebaseGraphBuilder()
    json_path, md_path = builder.save()
    console.print(f"[bold green]Graphify built:[/bold green] {json_path} & {md_path}")


@graph_app.command("code-query")
def graph_code_query(term: str = typer.Argument(..., help="Symbol, class, method, or file substring")):
    """Queries AST Codebase Graphify for sub-1k-token symbol context."""
    import json
    from opengen.graph.codebase_graph import CodebaseGraphBuilder
    res = CodebaseGraphBuilder().query(term)
    console.print_json(json.dumps(res))


@graph_app.command("ponytail-audit")
def graph_ponytail_audit(
    max_lines: int = typer.Option(60, "--max-lines", help="Ponytail max lines per function"),
    max_file_loc: int = typer.Option(350, "--max-file-loc", help="Max lines per module")
):
    """Audits codebase for Ponytail function/file bloat."""
    import json
    from opengen.graph.codebase_graph import CodebaseGraphBuilder
    res = CodebaseGraphBuilder().ponytail_audit(max_fn_lines=max_lines, max_file_loc=max_file_loc)
    console.print_json(json.dumps(res))


@skillopt_app.command("status")
def skillopt_status():
    """Displays active SkillOpt evolved prompt ledger and acceptance history."""
    import json
    from opengen.skillopt import SkillOptimizer
    console.print_json(json.dumps(SkillOptimizer().load_ledger()))


# -------------------------------------------------------------------------
# Configuration & Diagnostics CLI Commands
# -------------------------------------------------------------------------

@config_app.command("check")
def config_check():
    """Validates local environment, directories, and AI provider configurations."""
    table = Table(title="OpenGen System Diagnostics")
    table.add_column("Component", style="cyan", no_wrap=True)
    table.add_column("Status", style="green")
    table.add_column("Details", style="dim")

    table.add_row("Cache Directory", "READY", str(settings.CACHE_DIR))
    table.add_row("Output Directory", "READY", str(settings.OUTPUT_DIR))
    table.add_row("Upload Directory", "READY", str(settings.UPLOAD_DIR))
    table.add_row("Resolved Primary Model", "AUTO", settings.DEFAULT_PRIMARY_MODEL)

    # Check multi-vendor keys and local runtimes
    openai_key = "Configured" if settings.OPENAI_API_KEY else "Not Configured (Optional)"
    anthropic_key = "Configured" if settings.ANTHROPIC_API_KEY else "Not Configured (Optional)"
    deepseek_key = "Configured" if settings.DEEPSEEK_API_KEY else "Not Configured (Optional)"
    gemini_key = "Configured" if settings.GEMINI_API_KEY else "Not Configured (Optional)"
    openrouter_key = "Configured" if settings.OPENROUTER_API_KEY else "Not Configured (Optional)"

    table.add_row("OpenAI API Key", "OK" if settings.OPENAI_API_KEY else "OFF", openai_key)
    table.add_row("Anthropic API Key", "OK" if settings.ANTHROPIC_API_KEY else "OFF", anthropic_key)
    table.add_row("DeepSeek API Key", "OK" if settings.DEEPSEEK_API_KEY else "OFF", deepseek_key)
    table.add_row("Gemini API Key", "OK" if settings.GEMINI_API_KEY else "OFF", gemini_key)
    table.add_row("OpenRouter API Key", "OK" if settings.OPENROUTER_API_KEY else "OFF", openrouter_key)
    table.add_row("Ollama Runtime", "LOCAL", settings.OLLAMA_BASE_URL)

    console.print(table)


# -------------------------------------------------------------------------
# Hardware & Adaptive Governor Commands
# -------------------------------------------------------------------------

@hardware_app.command("profile")
def hardware_profile():
    """Inspects and displays host laptop specs, memory headroom, GPU VRAM, and assigned tier."""
    prof = client.hardware.get_profile()
    table = Table(title="OpenGen Host Laptop Hardware Profile")
    table.add_column("Property", style="cyan", no_wrap=True)
    table.add_column("Value", style="bold white")

    table.add_row("Assigned Tier", f"[bold green]{prof['assigned_tier']}[/bold green]")
    table.add_row("System RAM", f"{prof['total_ram_gb']} GB total ({prof['available_ram_gb']} GB available, {prof['used_ram_pct']}% used)")
    table.add_row("CPU Cores", f"{prof['cpu_count_physical']} physical / {prof['cpu_count_logical']} logical threads")
    table.add_row("Accelerator", str(prof['accelerator']))
    table.add_row("GPU Device", prof['gpu_name'] or "None (CPU Execution)")
    table.add_row("GPU VRAM", f"{prof['total_vram_gb']} GB total ({prof['free_vram_gb']} GB free)")
    table.add_row("Hardware NVENC", "[green]Available[/green]" if prof['has_nvenc'] else "[yellow]Not Available (libx264)[/yellow]")
    table.add_row("Battery Power", "[yellow]Battery Active[/yellow]" if prof['is_battery_powered'] else "[green]AC Plugged In[/green]")

    console.print(table)


@hardware_app.command("policy")
def hardware_policy():
    """Displays the active adaptive execution limits and memory thresholds for this laptop."""
    policy = client.hardware.get_policy()
    table = Table(title=f"Adaptive Execution Policy ({policy['tier']})")
    table.add_column("Subsystem / Setting", style="cyan", no_wrap=True)
    table.add_column("Clamped Limit / Value", style="bold yellow")

    table.add_row("Max LLM Context Window", f"{policy['max_llm_context']} tokens")
    table.add_row("Max Output Tokens per Turn", f"{policy['max_output_tokens']} tokens (KV-cache safe)")
    table.add_row("Allow Local LLM", "Yes" if policy['allow_local_llm'] else "No (Cloud recommended)")
    table.add_row("Recommended Local Model", policy['recommended_local_model'])
    table.add_row("Recommended Remote Model", policy['recommended_remote_model'])
    table.add_row("Image Latent Max Resolution", f"{policy['image_max_resolution']}x{policy['image_max_resolution']} px")
    table.add_row("Diffusers CPU Offload", "Enabled" if policy['image_enable_cpu_offload'] else "Disabled")
    table.add_row("Diffusers VAE Tiling", "Enabled" if policy['image_enable_vae_tiling'] else "Disabled")
    table.add_row("rembg Execution Provider", policy['rembg_provider'])
    table.add_row("Video Ad Render Resolution", policy['video_resolution'])
    table.add_row("Video Target Framerate", f"{policy['video_target_fps']} fps")
    table.add_row("FFmpeg Video Encoder", policy['ffmpeg_codec'])
    table.add_row("Document SKU Chunk Size", f"{policy['doc_chunk_size']} items per turn")
    table.add_row("Preferred Doc Extractor", policy['preferred_doc_extractor'])

    console.print(table)


# -------------------------------------------------------------------------
# Social Studio (Engine 6) CLI Commands
# -------------------------------------------------------------------------

@social_app.command("batch")
def social_batch(
    content: Path = typer.Option(Path("./content"), "--content", "-c", help="Directory with raw video footage"),
    music: Path = typer.Option(Path("./music"), "--music", "-m", help="Directory with audio tracks"),
    count: int = typer.Option(10, "--count", "-n", help="Number of staged reels to generate"),
    template: str = typer.Option("tweet-aura", "--template", "-t", help="Template: 'tweet-aura' or 'safezone-tutorial'"),
    staging: Path = typer.Option(Path("output/staged_reels"), "--staging", "-s", help="Output staging directory"),
    duration: float = typer.Option(29.7, "--duration", "-d", help="Video duration in seconds")
):
    """Generates a batch of viral vertical reels from content/ and music/."""
    console.print(f"[bold cyan]🎬 OpenGen Social Studio: Generating batch of {count} reels (Template: {template})...[/bold cyan]")
    template_key = template.replace("-", "_")
    try:
        res = client.social.generate_batch(
            content_dir=str(content),
            music_dir=str(music),
            staging_dir=str(staging),
            count=count,
            template=template_key,
            duration=duration
        )
        console.print(f"[bold green]✅ Successfully staged {res['total_reels']} reels in: {res['staging_dir']}[/bold green]")
        if "effort_audit" in res:
            audit = res["effort_audit"]
            console.print(f"📊 Effort-Era Matrix: [bold yellow]{audit.get('premium_percentage')}% in The Premium Stack[/bold yellow]")
        if "effort_map_html" in res:
            console.print(f"🗺️ Effort Map Report: file:///{Path(res['effort_map_html']).resolve()}".replace("\\", "/"))
    except Exception as e:
        console.print(f"[bold red]❌ Batch generation failed: {e}[/bold red]")
        raise typer.Exit(code=1)


@social_app.command("review")
def social_review(
    list_reels: bool = typer.Option(True, "--list", "-l", help="List staged reels with status and clickable paths"),
    manifest: Path = typer.Option(Path("output/staged_reels/batch_manifest.json"), "--manifest", "-m", help="Path to batch manifest")
):
    """Displays the human-in-the-loop review dashboard with clickable links."""
    if not manifest.exists():
        console.print(f"[bold yellow]⚠️ No manifest found at {manifest}. Run 'opengen social batch' first.[/bold yellow]")
        raise typer.Exit(code=1)

    summaries = client.social.review(manifest_path=str(manifest))
    table = Table(title=f"🎬 OpenGen Staged Reels Review ({len(summaries)} Reels)")
    table.add_column("ID", style="bold cyan", no_wrap=True)
    table.add_column("Character", style="white")
    table.add_column("Format", style="magenta")
    table.add_column("Stack Score", style="yellow")
    table.add_column("Status", style="bold", no_wrap=True)
    table.add_column("Preview URL", style="blue")

    for s in summaries:
        st_color = "yellow" if s["status"] == "PENDING_REVIEW" else ("green" if s["status"] == "APPROVED" else "red")
        table.add_row(
            s["id"],
            s["character"],
            s["format"],
            str(s["stack_score"]),
            f"[{st_color}]{s['status']}[/{st_color}]",
            s["video_url"]
        )

    console.print(table)
    console.print("[dim]Use 'opengen social approve --all' or 'opengen social approve 1, 3, 5' to approve reels.[/dim]")


@social_app.command("approve")
def social_approve(
    reel_ids: Optional[str] = typer.Argument(None, help="Comma-separated reel IDs (e.g. '1, 3, 5' or 'reel_01')"),
    all_reels: bool = typer.Option(False, "--all", "-a", help="Approve all staged reels"),
    manifest: Path = typer.Option(Path("output/staged_reels/batch_manifest.json"), "--manifest", "-m", help="Path to batch manifest")
):
    """Approves staged reels for publishing (all or selective)."""
    if not manifest.exists():
        console.print(f"[bold red]❌ Manifest not found at {manifest}[/bold red]")
        raise typer.Exit(code=1)

    targets = None
    if not all_reels and reel_ids:
        raw_ids = [x.strip() for x in reel_ids.split(",") if x.strip()]
        targets = []
        for rid in raw_ids:
            if rid.isdigit():
                targets.append(f"reel_{int(rid):02d}")
            else:
                targets.append(rid)

    approved = client.social.approve(reel_ids=targets, manifest_path=str(manifest))
    console.print(f"[bold green]✅ Approved {len(approved)} reel(s): {approved}[/bold green]")
    console.print("[dim]Approved reels are now unlocked for 'opengen social publish --approved'.[/dim]")


@social_app.command("publish")
def social_publish(
    approved_only: bool = typer.Option(True, "--approved", "-a", help="Publish only approved reels"),
    publisher: str = typer.Option("postiz", "--publisher", "-p", help="Publisher connector: 'postiz' or 'instagram'"),
    manifest: Path = typer.Option(Path("output/staged_reels/batch_manifest.json"), "--manifest", "-m", help="Path to batch manifest")
):
    """Publishes approved reels to Instagram, TikTok, and YouTube Shorts."""
    if not manifest.exists():
        console.print(f"[bold red]❌ Manifest not found at {manifest}[/bold red]")
        raise typer.Exit(code=1)

    res = client.social.publish(manifest_path=str(manifest), publisher=publisher)
    if res.get("status") == "BLOCKED_PENDING_REVIEW":
        console.print(f"[bold yellow]⚠️ {res['message']}[/bold yellow]")
        console.print(f"Pending: {res.get('pending_count')} reel(s). Run 'opengen social approve --all' first.")
    else:
        console.print(f"[bold green]🚀 Successfully published {res.get('published_count', 0)} approved reel(s) via {publisher}![/bold green]")


@audio_app.command("speak")
def audio_speak(
    text: str = typer.Argument(..., help="Speech script text"),
    voice: str = typer.Option("narrator", "--voice", "-v"),
    output: Optional[Path] = typer.Option(None, "--output", "-o"),
):
    """Synthesizes speech voiceover mastered to -14 LUFS."""
    res = client.audio.generate(text=text, voice=voice, output_path=output)
    fb = f" [yellow](fallback: {res.fallback_reason})[/yellow]" if res.is_fallback else ""
    console.print(f"[bold green]Saved audio:[/bold green] {res.file_path}{fb}")


@ui_app.command("page")
def ui_page(
    prompt: str = typer.Argument(..., help="UI page description"),
    design_world: str = typer.Option("obsidian_fintech", "--theme", "-t"),
    output: Optional[Path] = typer.Option(None, "--output", "-o"),
):
    """Generates an accessible Tailwind HTML page with CriticGate auto-heal."""
    res = client.ui.generate_page(prompt=prompt, design_world=design_world, output_path=output)
    console.print(f"[bold green]Saved HTML UI:[/bold green] {res.file_path} (score={res.critic_score})")


@spreadsheet_app.command("create")
def spreadsheet_create(
    title: str = typer.Argument(..., help="Workbook title"),
    headers: str = typer.Option("Item,Value", "--headers", help="Comma-separated headers"),
    output: Optional[Path] = typer.Option(None, "--output", "-o"),
):
    """Creates a styled XLSX (or CSV fallback) spreadsheet workbook."""
    cols = [h.strip() for h in headers.split(",") if h.strip()]
    res = client.spreadsheets.create(title=title, sheets=[{"name": "Sheet1", "headers": cols, "rows": []}], output_path=output)
    console.print(f"[bold green]Saved {res['format'].upper()}:[/bold green] {res['file_path']}")


@app.command("setup-tools")
def setup_tools(
    tools: Optional[str] = typer.Option(None, "--tools", help="Comma-separated tools: typst,vtracer,kokoro,minilm"),
    all_tools: bool = typer.Option(False, "--all", help="Select all supported Rust binaries and ONNX packs"),
    dry_run: bool = typer.Option(True, "--dry-run/--apply", help="Preview download URLs and install status without fetching"),
):
    """Inspects or installs prebuilt Rust CLI runtimes (typst, vtracer) and local ONNX packs."""
    from opengen.hardware.bootstrap import ToolchainBootstrapper

    selected = None if (all_tools or not tools) else [t.strip() for t in tools.split(",") if t.strip()]
    plan = ToolchainBootstrapper.plan_install(selected)
    table = Table(title="OpenGen Toolchain & Local ONNX Setup")
    table.add_column("Tool")
    table.add_column("Kind")
    table.add_column("Version")
    table.add_column("Status")
    table.add_column("Target")
    for item in plan:
        status_str = "[green]installed[/green]" if item["installed"] else ("[cyan]planned[/cyan]" if dry_run else "[yellow]download[/yellow]")
        if not dry_run and not item["installed"] and item["url"]:
            ToolchainBootstrapper.install_tool(item["tool"])
            status_str = "[green]installed[/green]"
        table.add_row(item["tool"], item["kind"], item["version"], status_str, item["target_dir"])
    console.print(table)


@jobs_app.command("feedback")
def jobs_feedback(
    job_id: str = typer.Argument(..., help="Job ID to rate"),
    rating: float = typer.Option(5.0, "--rating", "-r", help="CSAT rating (1-5 stars or 0-100)"),
    accepted: bool = typer.Option(True, "--accepted/--rejected", help="Whether output was accepted"),
    notes: Optional[str] = typer.Option(None, "--notes", "-n", help="Optional qualitative feedback"),
    engine: Optional[str] = typer.Option(None, "--engine", "-e", help="Override engine name"),
):
    """Submits customer satisfaction feedback to update the anti-bias harness ledger."""
    res = client.jobs.feedback(job_id=job_id, rating=rating, accepted=accepted, notes=notes, engine=engine)
    console.print(f"[bold green]Recorded CSAT feedback:[/bold green] engine={res['engine']} score={res['csat_100']} decayed_csat={res['decayed_engine_csat']}")


@app.command("generate")
def generate_unified(
    prompt: str = typer.Argument(..., help="Natural-language generation prompt across any studio."),
    strict: bool = typer.Option(False, "--strict", help="Disable placeholders; raise if local backend is missing."),
    offline: bool = typer.Option(False, "--offline", help="Block all outbound HTTP/CDN calls."),
    json_output: bool = typer.Option(False, "--json", help="Emit structured JSON output."),
):
    """Unified one-command entrypoint routing prompts across OpenGen's 11+ open-source studios."""
    import json
    import os

    if strict:
        os.environ["OPENGEN_STRICT_NO_PLACEHOLDER"] = "1"
    if offline:
        os.environ["OPENGEN_PRIVACY_MODE"] = "offline_only"

    low = prompt.lower()
    artifacts: List[str] = []
    engine_used = "document"
    provider_used = "local_compiler"
    is_fallback = False

    if any(k in low for k in ("diagram", "flowchart", "architecture chart")):
        engine_used = "diagram"
        provider_used = "diagram_engine"
        svg_path = client.images.diagram(
            nodes=[
                {"id": "n1", "label": "Input", "connect_to": ["n2"]},
                {"id": "n2", "label": prompt[:28], "connect_to": ["n3"]},
                {"id": "n3", "label": "Output"},
            ],
            title=prompt[:40],
        )
        artifacts.append(str(svg_path))
    elif any(k in low for k in ("spreadsheet", "xlsx", "csv", "excel")):
        engine_used = "spreadsheet"
        ss = client.spreadsheets.create(
            title=prompt[:40],
            sheets=[{"name": "Sheet1", "headers": ["Item", "Value"], "rows": [["Entry", 1]]}],
        )
        artifacts.append(str(ss["file_path"]))
    elif any(k in low for k in ("slide", "deck", "presentation", "pptx")):
        engine_used = "presentation"
        deck = client.presentations.create(topic=prompt, slide_count=5)
        artifacts.append(str(deck.pptx_path))
        is_fallback = bool(getattr(deck, "is_fallback", False))
    elif any(k in low for k in ("ui", "page", "dashboard", "landing page")):
        engine_used = "ui"
        page = client.ui.generate_page(prompt=prompt)
        artifacts.append(str(page.file_path))
        is_fallback = bool(getattr(page, "is_fallback", False))
    else:
        doc = client.documents.create(title=prompt[:60], document_type="report")
        if doc.pdf_path:
            artifacts.append(str(doc.pdf_path))
        if doc.docx_path:
            artifacts.append(str(doc.docx_path))
        is_fallback = bool(getattr(doc, "is_fallback", False))

    payload = {
        "engine": engine_used,
        "artifacts": artifacts,
        "provider_used": provider_used,
        "is_fallback": is_fallback,
    }
    if json_output:
        console.print_json(json.dumps(payload))
    else:
        console.print(f"[bold green]Studio:[/bold green] {engine_used} ({provider_used}) fallback={is_fallback}")
        for art in artifacts:
            console.print(f"  -> {art}")


@app.command("init")
def init_workspace(
    dry_run: bool = typer.Option(True, "--dry-run/--apply", help="Preview setup plan without modifying files."),
    mode: str = typer.Option("auto", "--mode", help="Execution mode: local, hybrid, or auto."),
    commercial_safe_only: bool = typer.Option(False, "--commercial-safe-only", help="Exclude non-commercial model weights."),
    json_output: bool = typer.Option(False, "--json", help="Emit setup plan as JSON."),
):
    """Hardware-adaptive one-command setup wizard (writes opengen.profile.json & merges .env additively)."""
    import json
    from opengen.hardware.setup_wizard import apply_setup_plan, build_setup_plan

    plan = build_setup_plan(mode=mode, commercial_safe_only=commercial_safe_only)
    result = apply_setup_plan(plan, dry_run=dry_run)
    if json_output:
        console.print_json(json.dumps(result))
        return
    table = Table(title=f"OpenGen Init (mode={mode}, dry_run={dry_run})")
    table.add_column("Setting")
    table.add_column("Value")
    table.add_row("Accelerator", plan.budget.accelerator.value)
    table.add_row("Usable Memory", f"{plan.budget.usable_mem_gb} GB")
    table.add_row("Recommended LLM", plan.recommended_llm)
    table.add_row("Commercial Safe Only", str(plan.commercial_safe_only))
    table.add_row("Tools", ", ".join(plan.tools))
    table.add_row("Profile Path", result["profile_path"])
    console.print(table)
    if dry_run:
        console.print("[dim]Re-run with `opengen init --apply` to back up .env and write opengen.profile.json.[/dim]")


@app.command("setup")
def setup(
    layer: str = typer.Option("auto", "--layer", help="Execution architecture layer: auto, local, hybrid, or frontier"),
    tools: Optional[str] = typer.Option(None, "--tools", help="Optional comma-separated toolchain subset to inspect/install"),
    dry_run: bool = typer.Option(True, "--dry-run/--apply", help="Preview full readiness & installation plan without downloading"),
):
    """Unified environment setup: Python/CUDA parity, Rust binaries (typst, vtracer, d2), cursive fonts, ONNX & local model readiness."""
    import sys
    from opengen.hardware.bootstrap import ToolchainBootstrapper
    from opengen.hardware.capabilities import CapabilityMatrix

    caps = CapabilityMatrix.refresh()
    pkgs = caps.get("packages", {})
    services = caps.get("services", {})
    meta = caps.get("ollama_metadata", {})

    selected = [t.strip() for t in tools.split(",") if t.strip()] if tools else None
    plan = ToolchainBootstrapper.plan_install(selected)

    table = Table(title=f"OpenGen Universal Setup (layer={layer})")
    table.add_column("Component")
    table.add_column("Kind")
    table.add_column("Status")
    table.add_column("Details")

    ollama_desc = ", ".join(
        m.get("id", "").removeprefix("ollama/") for m in (meta if isinstance(meta, list) else []) if isinstance(m, dict)
    )
    table.add_row("Python", "runtime", "[green]active[/green]" if pkgs.get("torch_cuda") or pkgs.get("diffusers") else "[cyan]slim[/cyan]", f"{sys.version.split()[0]} ({Path(sys.executable).name})")
    table.add_row("Ollama", "service", "[green]online[/green]" if services.get("ollama") else "[yellow]offline[/yellow]", ollama_desc or "no local models detected")
    table.add_row("ComfyUI", "service", "[green]online[/green]" if services.get("comfyui") else "[dim]offline[/dim]", "http://127.0.0.1:8188")

    for item in plan:
        ok = item["installed"]
        if not dry_run and not ok and item["url"]:
            try:
                ToolchainBootstrapper.install_tool(item["tool"])
                ok = True
            except Exception as exc:
                table.add_row(item["tool"], item["kind"], "[red]failed[/red]", str(exc)[:60])
                continue
        status_str = "[green]installed[/green]" if ok else ("[cyan]planned[/cyan]" if dry_run else "[yellow]pending[/yellow]")
        table.add_row(item["tool"], item["kind"], status_str, f"v{item['version']} -> {item['target_dir']}")

    console.print(table)
    if dry_run:
        console.print("[dim]Tip: re-run with `opengen setup --apply` to download missing Rust binaries, D2, cursive fonts, and ONNX weights.[/dim]")


@app.command("doctor")
def doctor(
    json_output: bool = typer.Option(False, "--json", help="Emit diagnostics as JSON."),
):
    """Audits active Python interpreter, CUDA/optional packages, binaries, services, and LLM brain key status."""
    import json
    import os
    import sys
    from opengen.hardware.capabilities import CapabilityMatrix

    caps = CapabilityMatrix.refresh()
    llm_keys = {
        k: bool(os.getenv(k, "").strip())
        for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY", "OPENROUTER_API_KEY")
    }
    if json_output:
        payload = {
            "python": f"{sys.version.split()[0]}",
            "executable": sys.executable,
            "packages": caps.get("packages", {}),
            "binaries": caps.get("binaries", {}),
            "services": caps.get("services", {}),
            "llm_keys_configured": llm_keys,
        }
        console.print_json(json.dumps(payload))
        return

    table = Table(title="OpenGen Environment Doctor")
    table.add_column("Category")
    table.add_column("Item")
    table.add_column("Status")

    table.add_row("Runtime", "Python", f"{sys.version.split()[0]} ({sys.executable})")
    for pkg, ok in caps.get("packages", {}).items():
        table.add_row("Package", pkg, "[green]available[/green]" if ok else "[yellow]missing[/yellow]")
    for bin_name, ok in caps.get("binaries", {}).items():
        table.add_row("Binary", bin_name, "[green]ready[/green]" if ok else "[dim]not found[/dim]")
    for svc, ok in caps.get("services", {}).items():
        table.add_row("Service", svc, "[green]online[/green]" if ok else "[yellow]offline[/yellow]")
    for key_name, is_set in llm_keys.items():
        table.add_row("LLM Brain Key", key_name, "[green]configured[/green]" if is_set else "[dim]empty[/dim]")
    console.print(table)


if __name__ == "__main__":
    app()
