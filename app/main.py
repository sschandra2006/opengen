"""
Main FastAPI Application Entrypoint.
Initializes routers, static file mounting, CORS, and system health checks.
"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.web.routes import api_router
from opengen.api.v1.routes import router as opengen_v1_router
from opengen.config import settings as opengen_settings

app = FastAPI(
    title="OpenGen AI Universal Generation Platform",
    description="Multi-engine autonomous generation platform powered by Qwen 2.5 7B GPU infrastructure",
    version="2.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API endpoints
app.include_router(opengen_v1_router)
app.include_router(api_router)

# Mount Static UI
static_dir = Path(__file__).resolve().parent / "web" / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/")
async def serve_index():
    return FileResponse(static_dir / "index.html")

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "platform": "OpenGen Universal Generation Platform",
        "remote_gpu_endpoint": opengen_settings.REMOTE_BASE_URL,
        "model": opengen_settings.DEFAULT_PRIMARY_MODEL,
        "engines": {
            "document": "WORKING",
            "presentation": "WORKING",
            "image": "WORKING",
            "handwriting": "WORKING",
            "motion": "WORKING"
        }
    }
