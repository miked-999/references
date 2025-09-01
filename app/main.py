"""FastAPI app setup: mounts APIs and serves static frontend.

Routes
- /            → static/index.html
- /static/*    → static assets
- /api/graph   → versioned graph data (see app.routers.graph)
- /api/import  → bulk JSON import (see app.routers.admin)
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles

from app.db import init_db
from app.routers import graph
from app.routers import admin
from app.routers import references


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="References Graph")


# CORS for easy local dev and potential embedded usage
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Create tables if missing (idempotent)."""
    init_db()


# API routers
app.include_router(graph.router)
app.include_router(admin.router)
app.include_router(references.router)


# Static files and index
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    """Serve the single-page app (SPA)."""
    index_file = STATIC_DIR / "index.html"
    return FileResponse(index_file)
