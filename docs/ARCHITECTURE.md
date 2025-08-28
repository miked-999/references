# Architecture Overview

This app visualizes internal report relationships with a FastAPI backend and a lightweight D3.js frontend.

- Backend (Python/FastAPI)
  - Serves API (`/api/graph`, `/api/import`) and static assets
  - Persists data in SQLite via SQLModel/SQLAlchemy
  - Import service converts a JSON array of report versions into tables
- Frontend (Static HTML/CSS/JS)
  - D3 force-directed graph
  - Controls for selection, depth filters (children/parents), zoom/pan
  - Sidebars list visible nodes and show details for the selected node

## Request Flow

1. Browser loads `/` → static `index.html` + CSS/JS
2. JS fetches `/api/graph` → `{ nodes, links }` representing report versions and directed edges
3. User interactions update the in-memory view (filtering, depth sliders), re-rendering graph and lists
4. Optional: bulk import via Settings (POST `/api/import`)

## Files of Interest

- `app/main.py` – FastAPI app creation, routers, static mounting
- `app/models.py` – SQLModel tables (`Report`, `ReportVersion`, `VersionReference`)
- `app/services/importer.py` – JSON import pipeline
- `app/routers/graph.py` – Aggregates DB rows into graph nodes/links
- `app/routers/admin.py` – Bulk import endpoint (JSON file upload)
- `static/index.html` – All-in-one page (UI + D3 graph logic)
- `static/styles.css` – Theme variables + layout styles

