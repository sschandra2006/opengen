"""
OpenAI-compatible Tool Definitions for OpenGen Engines.
Passed in `tools=[...]` during chat completions with Qwen 2.5 7B.
"""
from typing import List, Dict, Any

ENGINE_TOOLS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "generate_document",
            "description": "Generate a professional, multi-page structured document (DOCX and PDF report, letter, or whitepaper).",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "The central topic or subject of the document (e.g. 'Artificial Intelligence Report')"
                    },
                    "title": {
                        "type": "string",
                        "description": "The exact document title (e.g. 'Comprehensive Report: Artificial Intelligence in 2026')"
                    },
                    "sections": {
                        "type": "array",
                        "description": "Optional detailed structured sections",
                        "items": {
                            "type": "object",
                            "properties": {
                                "heading": {"type": "string", "description": "Section header"},
                                "content": {"type": "string", "description": "Paragraph text or detailed analysis"}
                            },
                            "required": ["heading", "content"]
                        }
                    },
                    "format": {
                        "type": "string",
                        "enum": ["pdf", "docx", "both"],
                        "description": "File format to generate. Defaults to 'both' (creates both DOCX and PDF)."
                    },
                    "page_target": {
                        "type": "integer",
                        "description": "Target page length, e.g. 2 for a two-page report"
                    },
                    "enable_web_grounding": {
                        "type": "boolean",
                        "description": "Auto-enrich report with web search and Knowledge Graph RAG"
                    }
                },
                "required": ["topic"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_presentation",
            "description": "Generate an editable native 16:9 PowerPoint (PPTX) presentation deck.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "Presentation topic or subject (e.g. 'Machine Learning Overview')"
                    },
                    "slide_count": {
                        "type": "integer",
                        "description": "Number of slides to generate (e.g. 5, 8, 10)",
                        "default": 8
                    },
                    "theme": {
                        "type": "string",
                        "enum": ["modern_corporate", "dark_mode", "minimal", "neon_cyber"],
                        "description": "Visual theme for typography and colors",
                        "default": "modern_corporate"
                    },
                    "source_materials": {
                        "type": "string",
                        "description": "Optional background notes, bullet points, or reference text"
                    },
                    "enable_web_grounding": {
                        "type": "boolean",
                        "description": "Auto-enrich slides with web search and Knowledge Graph RAG"
                    }
                },
                "required": ["topic"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_image",
            "description": "Generate a high-resolution visual artwork, photography, diagram, or illustration using generative AI diffusion.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "A detailed descriptive visual prompt for the image generation model"
                    },
                    "aspect_ratio": {
                        "type": "string",
                        "enum": ["1:1", "16:9", "9:16", "4:3"],
                        "description": "Aspect ratio of the image",
                        "default": "1:1"
                    },
                    "style": {
                        "type": "string",
                        "enum": ["photorealistic", "cinematic", "digital_art", "vector"],
                        "description": "Style of the rendered image",
                        "default": "photorealistic"
                    },
                    "output_format": {
                        "type": "string",
                        "enum": ["png", "jpg", "svg"],
                        "description": "Image file format",
                        "default": "png"
                    },
                    "provider": {
                        "type": "string",
                        "enum": ["flux", "dalle", "comfy", "local", "public", "recraft"],
                        "description": "Optional visual diffusion backend"
                    },
                    "enable_web_grounding": {
                        "type": "boolean",
                        "description": "Auto-search and learn visual traits for named characters/topics"
                    }
                },
                "required": ["prompt"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_handwriting",
            "description": "Synthesize realistic human handwriting onto ruled/lined notebook paper and output a print-ready PDF.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The exact body text or notes to render as handwriting"
                    },
                    "ruled_type": {
                        "type": "string",
                        "enum": ["college_ruled", "blank", "grid", "wide_ruled"],
                        "description": "Type of paper ruling",
                        "default": "college_ruled"
                    },
                    "pen_type": {
                        "type": "string",
                        "enum": ["ballpoint_blue", "fountain_black", "gel_pen_red"],
                        "description": "Ink style and color",
                        "default": "ballpoint_blue"
                    },
                    "paper_mode": {
                        "type": "string",
                        "enum": ["direct_print_transparent", "textured_paper"],
                        "description": "Background paper texture mode",
                        "default": "direct_print_transparent"
                    }
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_video",
            "description": "Generate an animated motion graphics video or direct-response advertisement (MP4).",
            "parameters": {
                "type": "object",
                "properties": {
                    "brief": {
                        "type": "string",
                        "description": "Creative brief or description of the video ad / animated scene"
                    },
                    "duration": {
                        "type": "number",
                        "description": "Duration in seconds (e.g. 10.0, 15.0)",
                        "default": 10.0
                    },
                    "aspect_ratio": {
                        "type": "string",
                        "enum": ["9:16", "16:9"],
                        "description": "Aspect ratio (9:16 vertical for reels/shorts/tiktok, 16:9 landscape for youtube)",
                        "default": "9:16"
                    }
                },
                "required": ["brief"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_reels",
            "description": "Generate staged vertical social media reels with safe zones, thumbnails, and effort matrix.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "Reel campaign topic"},
                    "count": {"type": "integer", "default": 5},
                    "template": {"type": "string", "default": "tweet_aura"},
                    "content_dir": {"type": "string", "default": "content"},
                    "music_dir": {"type": "string", "default": "music"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_audio",
            "description": "Synthesize conversational voiceover audio mastered to broadcast EBU R128 (-14 LUFS).",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Script text to synthesize"},
                    "voice": {"type": "string", "default": "narrator"},
                    "style": {"type": "string", "default": "conversational"},
                    "audio_prompt_path": {"type": "string", "description": "Optional voice cloning reference audio path"}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_ui",
            "description": "Generate an accessible, token-bound Tailwind/shadcn Bento dashboard HTML UI.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Dashboard title"},
                    "subtitle": {"type": "string"},
                    "cards": {"type": "array", "items": {"type": "object"}}
                },
                "required": ["title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_diagram",
            "description": "Render a clean vector SVG flowchart, architecture, or sequence diagram.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nodes": {
                        "type": "array",
                        "description": "Ordered list of diagram nodes with id, label, and optional connect_to array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "label": {"type": "string"},
                                "connect_to": {"type": "array", "items": {"type": "string"}},
                            },
                            "required": ["id", "label"],
                        },
                    },
                    "diagram_type": {"type": "string", "default": "flowchart"},
                    "title": {"type": "string", "default": "System Architecture"},
                    "design_world": {"type": "string", "default": "obsidian_fintech"}
                },
                "required": ["nodes"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_3d",
            "description": "Build a 3D mesh asset (GLB/OBJ/STL) via Forma CAD pipe expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pipe_expr": {"type": "string", "description": "Forma pipe expression, e.g. 'cube(2.0)'"},
                    "export_format": {"type": "string", "default": "glb"}
                },
                "required": ["pipe_expr"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_spreadsheet",
            "description": "Generate an Excel (.xlsx) or CSV spreadsheet workbook with styled headers and rows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Workbook title"},
                    "sheets": {"type": "array", "items": {"type": "object"}}
                },
                "required": ["title", "sheets"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generate_code",
            "description": "Write or patch syntax-verified source code inside a sandboxed directory (execution requires explicit opt-in).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative target file path"},
                    "content": {"type": "string", "description": "Source code content"},
                    "diff_text": {"type": "string", "description": "Optional unified diff patch"},
                    "language": {"type": "string", "default": "python"}
                },
                "required": ["path"]
            }
        }
    }
]
