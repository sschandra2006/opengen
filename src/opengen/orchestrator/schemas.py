"""
Pydantic Schemas for Engine Tool Calling.
Validates all parameters produced by LLMs (Qwen 2.5 7B) before engine execution.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class DocumentSectionArg(BaseModel):
    heading: str = Field(..., description="Section title or heading")
    content: str = Field(..., description="Paragraph text or bullet points")


class DocumentToolArgs(BaseModel):
    topic: str = Field(..., description="The subject or topic of the document")
    title: Optional[str] = Field(None, description="Formal document title")
    sections: Optional[List[DocumentSectionArg]] = Field(None, description="Structured document sections")
    format: str = Field("both", description="Output format: 'pdf', 'docx', or 'both'")
    page_target: int = Field(2, description="Approximate target page count")
    enable_web_grounding: Optional[bool] = Field(None, description="Auto-enrich facts via web search & Graph RAG")


class PresentationToolArgs(BaseModel):
    topic: str = Field(..., description="Presentation topic or core subject")
    slide_count: int = Field(8, ge=1, le=50, description="Total number of slides to generate")
    theme: str = Field("modern_corporate", description="Visual theme: 'modern_corporate', 'dark_mode', 'minimal'")
    source_materials: Optional[str] = Field(None, description="Raw source text or notes to structure into slides")
    enable_web_grounding: Optional[bool] = Field(None, description="Auto-enrich facts via web search & Graph RAG")


class ImageToolArgs(BaseModel):
    prompt: str = Field(..., description="Detailed visual prompt describing the desired image")
    aspect_ratio: str = Field("1:1", description="Aspect ratio: '1:1', '16:9', '9:16', '4:3'")
    style: str = Field("photorealistic", description="Visual style: 'photorealistic', 'cinematic', 'vector'")
    output_format: str = Field("png", description="Output file format: 'png' or 'jpg'")
    provider: Optional[str] = Field(None, description="Optional visual backend: 'comfy', 'local', 'public', 'flux', 'dalle', 'recraft'")
    enable_web_grounding: Optional[bool] = Field(None, description="Auto-enrich named characters/topics via live web search")


class HandwritingToolArgs(BaseModel):
    text: str = Field(..., description="The handwritten body text to synthesize onto lined paper")
    ruled_type: str = Field("college_ruled", description="Notebook rule: 'college_ruled', 'blank', 'grid'")
    pen_type: str = Field("ballpoint_blue", description="Pen ink: 'ballpoint_blue', 'fountain_black', 'gel_pen_red'")
    paper_mode: str = Field("direct_print_transparent", description="Paper background: 'direct_print_transparent' or 'textured_paper'")


class MotionToolArgs(BaseModel):
    brief: str = Field(..., description="Creative video brief or storyboard description")
    duration: float = Field(10.0, ge=3.0, le=60.0, description="Video duration in seconds")
    aspect_ratio: str = Field("9:16", description="Video aspect ratio: '9:16' (vertical) or '16:9' (landscape)")


class SocialToolArgs(BaseModel):
    topic: str = Field("Anime Aura Moments", description="Topic or character focus for the reels")
    count: int = Field(10, ge=1, le=50, description="Number of staged reels to generate")
    template: str = Field("tweet_aura", description="Template format: 'tweet_aura' or 'safezone_tutorial'")
    format_type: Optional[str] = Field(None, description="Optional specific 13-format identifier")
    content_dir: str = Field("content", description="Directory containing raw video clips")
    music_dir: str = Field("music", description="Directory containing audio tracks")


class AudioToolArgs(BaseModel):
    text: str = Field(..., description="Narration or voiceover script text")
    voice: str = Field("narrator", description="Voice persona identifier")
    style: str = Field("conversational", description="Delivery style")
    apply_dsp_mastering: bool = Field(True, description="Apply -14 LUFS EBU R128 mastering")
    audio_prompt_path: Optional[str] = Field(None, description="Optional local WAV/MP3 voice reference for cloning")


class UIToolArgs(BaseModel):
    title: str = Field(..., description="Dashboard or UI component title")
    subtitle: Optional[str] = Field(None, description="Optional UI subtitle")
    cards: List[Dict[str, Any]] = Field(default_factory=list, description="Bento dashboard cards")
    brand_id: Optional[str] = Field(None, description="Optional BrandKit identifier")


class DiagramToolArgs(BaseModel):
    nodes: List[Dict[str, Any]] = Field(..., description="Diagram nodes list with id, label, optional connect_to")
    diagram_type: str = Field("flowchart", description="flowchart, architecture, sequence, erd")
    title: str = Field("System Architecture", description="Diagram header title")
    design_world: str = Field("obsidian_fintech", description="Design world theme identifier")


class Model3DToolArgs(BaseModel):
    pipe_expr: str = Field(..., description="Forma CAD pipe expression or shape spec")
    export_format: str = Field("glb", description="3D export format: 'glb', 'obj', or 'stl'")


class SpreadsheetToolArgs(BaseModel):
    title: str = Field(..., description="Workbook title")
    sheets: List[Dict[str, Any]] = Field(..., description="List of sheets with name, headers, rows")
    enable_web_grounding: Optional[bool] = Field(None, description="Auto-enrich metrics via web search & Graph RAG")
