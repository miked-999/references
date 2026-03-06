"""FastAPI app setup: API backend + optional built frontend serving.

Routes
- /api/graph   → versioned graph data (see app.routers.graph)
- /api/import  → bulk JSON import (see app.routers.admin)
- /            → built React frontend (if frontend/dist/ exists)

In development, the Vite dev server (port 5173) proxies /api to this backend.
In production, this backend serves the built frontend from frontend/dist/.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.staticfiles import StaticFiles

from app.db import init_db
from app.routers import graph
from app.routers import admin


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"

app = FastAPI(title="References Graph")


# CORS for local dev (Vite on :5173) and potential embedded usage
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


# Serve built frontend if available (mounted LAST so API routes take priority)
if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
