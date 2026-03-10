"""
Adaptive Diagnostic Engine - FastAPI Application
"""

import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import init_db, close_db
from app.core.config import get_settings
from app.routes.api import router as api_router

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Resolve paths relative to project root (one level above backend/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = PROJECT_ROOT / "frontend" / "static"
TEMPLATES_DIR = PROJECT_ROOT / "frontend" / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    await init_db()
    logger.info("Database initialized. Indexes created.")
    yield
    await close_db()
    logger.info("Database connection closed.")


app = FastAPI(
    title="AI-Driven Adaptive Diagnostic Engine",
    description="A 1-Dimension Adaptive Testing system using IRT for GRE preparation",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(api_router)

# Static files and templates
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/")
async def serve_index(request: Request):
    """Serve the main application page with Clerk config injected."""
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "clerk_publishable_key": settings.clerk_publishable_key,
            "clerk_frontend_api": settings.clerk_frontend_api,
        }
    )


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "adaptive-diagnostic-engine"}
