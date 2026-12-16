"""
Main FastAPI Application Factory for OpenGen.
Combines REST API, CORS middleware, lifespan events, and static dashboard serving.
"""
import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from opengen.config import settings
from opengen.api.v1.routes import router as v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    """Builds and configures the OpenGen FastAPI application."""
    app = FastAPI(
        title="OpenGen REST API",
        description="Self-hostable, model-agnostic AI generation framework for documents, presentations, images, handwriting, audio, UI, and motion.",
        version="1.1.0",
        lifespan=lifespan
    )

    raw_origins = os.environ.get("OPENGEN_CORS_ORIGINS", "*").strip()
    origins = [o.strip() for o in raw_origins.split(",") if o.strip()] or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=(origins != ["*"]),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def optional_api_key_auth(request: Request, call_next):
        required_key = os.environ.get("OPENGEN_API_KEY", "").strip()
        if required_key and request.url.path.startswith("/api/v1") and not request.url.path.endswith("/health"):
            auth = request.headers.get("Authorization", "")
            x_key = request.headers.get("X-API-Key", "")
            if auth != f"Bearer {required_key}" and x_key != required_key:
                return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key."})
        return await call_next(request)

    app.include_router(v1_router)

    legacy_static = Path("app/web/static")
    if legacy_static.exists():
        app.mount("/static", StaticFiles(directory=str(legacy_static)), name="static")

    return app


app = create_app()
