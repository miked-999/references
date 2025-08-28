# Operations

## Common Tasks

- Start server
  - `make dev` → http://127.0.0.1:8001/
- Seed sample data
  - `python3 -m scripts.seed`
- Generate fresh dataset
  - `python3 -m scripts.generate_reports_json --count 40 --seed 42`
- Append to existing dataset
  - `python3 -m scripts.append_reports_json -i data/reports.json -n 50 --seed 777`
- Import JSON into DB
  - `.venv/bin/python -m scripts.import_reports_json --truncate -i data/reports.json`
- Bulk import via UI
  - Open app → gear icon → choose JSON → Import

## API

- `GET /api/graph` → `{ nodes, links }` for visualization
- `POST /api/import` (multipart/form-data) → `{ imported_papers, imported_references }`

## Data Reset

- Delete `data.db` to reset the SQLite database: `rm -f data.db`

