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
  - `doc_number` (string; organization-specific identifier)
  - `title`, `author`, `issued_date` (YYYY-MM-DD)
  - `version` (string): issued versions are `X.0` (e.g., `1.0`, `2.0`), drafts may be `X.Y` (e.g., `1.1`, `2.4`)
  - `summary` (string)
  - `references` (list) where each item is either:
    - Rich ref object (recommended): `{ "doc_number": "EDNS_...", "version": "X.Y", "title": "...", "author": "...", "issued_date": "YYYY-MM-DD" }`
    - External ref: `{ "external": "URL:..." | "STD:..." | "DOI:..." }` (ignored by importer)

Commands:

```bash
python3 -m scripts.generate_reports_json --count 40 --seed 42
# Output: data/reports.json (default)

# Custom output and some external references
python3 -m scripts.generate_reports_json -n 50 -o data/custom.json --external-ratio 0.1
```

You can later import this JSON into the app by mapping fields to the database schema.

Enrich references in an existing dataset (add title/author/issued_date to each reference):

```bash
python3 -m scripts.enrich_references_json -i data/reports.json
```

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
- The importer accepts rich reference objects but only requires `doc_number` and `version`; extra metadata is ignored on import.
- Legacy string refs (`"EDNS_..."`) are resolved to the highest known version of that doc if no version is included.
- `/api/graph` returns one node per report version with `id = "<doc_number>#v<version>"`, plus fields `doc_number`, `version`, `title`, etc.
- Version numbers are strings. If migrating from older datasets with integer versions, the importer normalizes them to `X.0`.

## Append More Sample Data

Append additional synthetic reports to an existing dataset and re-import:

```bash
# Append 50 new reports to data/reports.json
python3 -m scripts.append_reports_json -i data/reports.json -n 50 --seed 777

# Import into the database (rebuilds references)
.venv/bin/python -m scripts.import_reports_json --truncate -i data/reports.json

# Start or refresh the server
make dev
```

Notes:
- Appending grows the JSON with new doc_numbers and versions, wiring references into the existing pool.
- The importer recreates reference edges on each run; `--truncate` also clears existing reports/versions before import.

## API Overview

- `GET /api/graph` – Return `{ nodes, links }` (nodes are report versions; links are directed version→version)
- `POST /api/import` – Multipart JSON upload for bulk import (Settings modal UI uses this)

## Dev Notes

- Data persists to `./data.db` (SQLite). Delete the file to reset.
- The frontend is intentionally minimal and uses D3 via CDN. Swap in React/Vite later if desired.

## Further Reading

- Architecture: `docs/ARCHITECTURE.md`
- Data model: `docs/DATA_MODEL.md`
- Operations & common tasks: `docs/OPERATIONS.md`
- JSON Schema: `schemas/reports.schema.json`
