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

4. Multiple Databases (UI selector)

   - The UI header includes a "Database" dropdown. Choose between:
     - `sample_data` – your sandbox dataset
     - `smr_data` – references extracted from sample PDFs
   - The graph reloads automatically when switching.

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
  - `title`, `author`, `issued_date` (YYYY-MM-DD)
  - `version` (string): issued versions are `X.0` (e.g., `1.0`, `2.0`), drafts may be `X.Y` (e.g., `1.1`, `2.4`)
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

## Reference Extraction (Standalone Scripts)

The extractor parses references directly from PDFs/DOCX without integrating with the app yet. It expects the References chapter to be the last heading matching `<number> References` (case sensitive). Headers/footers repeated across pages are heuristically removed for PDFs.

- Classic (regex/NLP heuristics):

  - Command: `python3 -m scripts.extract_references_regex data/sample_reports/pdfs -o data/refs_regex.json`
  - Output: JSON array per file with fields per reference: `index`, `raw`, `primary_id`, `alt_ids`, `title`, `version`, `issue`, `date_text`, `date_norm`.
  - Dependencies (optional, choose one for PDFs): `pip install pypdf` or `pip install pdfminer.six`. For DOCX: `pip install python-docx`.
  - Heuristics (promoted defaults):
    - Finds the last numbered heading matching section patterns like `1.9 References`, including alphanumeric sections such as `9A.11 References`.
    - If a Table of Contents is present, uses its page numbers to bound the references range (from the TOC “References … <page>” entry up to the next chapter listed).
    - Trims at common sentinels after the heading (e.g., `Appendix`, `Abbreviations`, `Acronyms`, `Glossary`).
    - Accepts heading synonyms as fallbacks: `Reference List`, `Bibliography`, `Citations`.

Notes:
- The parser looks for the last occurrence of a heading matching `^\d+\s+References$`. If not found, it falls back to a standalone `References` line and flags a warning.
- PDF header/footer removal uses repeated top/bottom lines across the first 10 pages; adjust in `scripts/utils/text_extract.py` if needed.
- Heuristics aim to extract report IDs (e.g., tokens with letters, digits and dashes/underscores), versions (`v2.0.3` or `Version 2.0`), issues (`Issue 3`), and month-year dates. Titles are inferred from the remainder.

### Batch, Logging, and CSV export

- Run over a directory of PDFs/DOCX and write per-file JSON and a summary:

  `python3 -m scripts.batch_extract_regex data/sample_reports/pdfs --outdir data/sample_reports/results --summary data/sample_reports/results/summary.json --log data/sample_reports/results/batch.log`

- Export all parsed references to CSV (for quick QA):

  `python3 -m scripts.export_refs_csv data/sample_reports/results --out data/sample_reports/results/all_refs.csv`

### End-to-End: Extract → Import → View

1) Extract references from PDFs (per-file JSON + summary):

   `python3 -m scripts.batch_extract_regex data/sample_reports/pdfs --outdir data/sample_reports/results/final --summary data/sample_reports/results/final/summary.json --log data/sample_reports/results/final/batch.log`

2) Build importer-ready JSON from extraction results:

   `python3 -m scripts.extracted_to_import_json data/sample_reports/results/final --out data/smr_import.json`

3) Import into the `smr_data` SQLite DB (creates DB file if missing):

   `python3 -m scripts.import_reports_json --truncate -i data/smr_import.json --db smr_data`

4) Start the app and select the `smr_data` DB in the header dropdown.

## WebCenter Pipeline (Scaffold)

In production, reports will be stored in Oracle WebCenter. This repo includes a scaffolded pipeline you can adapt without changing the extractor or app models.

- Client stub: `sources/webcenter_client.py` – define `list_documents`, `get_metadata`, `get_file_bytes` with your API/auth.
- Demo pipeline (no network):

  1) Stage extraction to JSONL (uses local PDFs for now):

     `python3 -m scripts.pipeline_webcenter_extract --demo-dir data/sample_reports/pdfs --out data/webcenter/extract.jsonl`

  2) Build importer JSON from staged JSONL:

     `python3 -m scripts.build_import_from_webcenter -i data/webcenter/extract.jsonl -o data/webcenter/import.json`

  3) Import into a DB (e.g., `smr_data`) and view in the app:

     `python3 -m scripts.import_reports_json --truncate -i data/webcenter/import.json --db smr_data`

Notes:
- The staged JSONL keeps per-document results for auditing and replay.
- The importer JSON maps metadata and references into the existing schema (`report`/`reportversion`/`versionreference`).
