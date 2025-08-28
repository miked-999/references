# References Graph App

Minimal internal web app to visualize relationships between papers (like Connected Papers) using a Python FastAPI backend and a lightweight D3.js frontend.

## Features

- FastAPI backend with SQLite via SQLModel
- Endpoints to create/list papers and their references
- `/api/graph` returns nodes/links for visualization
- Static frontend served by the backend (D3 force-directed graph)

## Quickstart

1. Create a virtual environment and install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Run the server:

   ```bash
   make dev
   # or uvicorn app.main:app --reload --port 8001
   ```

3. Open the app in your browser:

   - App: http://127.0.0.1:8001/
   - API docs: http://127.0.0.1:8001/docs

4. (Optional) Seed sample data:

   ```bash
   python3 -m scripts.seed
   # or
   make seed
   ```

## Generate Synthetic JSON

Create a JSON dataset of internal reports matching the EDNS schema:

- Fields per report version:
  - `doc_number` (EDNS_XXXXXXXXXX)
  - `title`, `author`, `issued_date` (YYYY-MM-DD), `version` (int)
  - `summary` (string)
  - `references` (list) where each item is either:
    - `{ "doc_number": "EDNS_...", "version": N }` referencing a specific report version, or
    - `{ "external": "URL:..." | "STD:..." | "DOI:..." }` which is ignored by importer

Commands:

```bash
python3 -m scripts.generate_reports_json --count 40 --seed 42
# Output: data/reports.json (default)

# Custom output and some external references
python3 -m scripts.generate_reports_json -n 50 -o data/custom.json --external-ratio 0.1
```

You can later import this JSON into the app by mapping fields to the database schema.

## Import JSON into DB

Import the generated `data/reports.json` into SQLite and update the graph to use `doc_number` identifiers:

```bash
# Ensure server is stopped and old DB dropped if schema changed
rm -f data.db

# Import (creates tables if missing)
python3 -m scripts.import_reports_json --truncate -i data/reports.json

# Start the server
make dev
```

Notes:
- Schema is versioned:
  - `report` holds unique `doc_number`
  - `reportversion` holds each version’s metadata
  - references link `reportversion -> reportversion`
- The importer accepts the new reference format. Legacy string refs (`"EDNS_..."`) are resolved to the highest known version of that doc.
- `/api/graph` returns one node per report version with `id = "<doc_number>#v<version>"`, plus fields `doc_number`, `version`, `title`, etc.

## API Overview

- `POST /api/papers` – Create a paper with optional `reference_ids` to link citations
- `GET /api/papers` – List all papers
- `GET /api/papers/{paper_id}` – Get a single paper and its outbound references
- `GET /api/graph` – Return `{ nodes, links }` for visualization

## Dev Notes

- Data persists to `./data.db` (SQLite). Delete the file to reset.
- The frontend is intentionally minimal and uses D3 via CDN. Swap in React/Vite later if desired.
