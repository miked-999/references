"""Pipeline: fetch docs from Oracle WebCenter, extract references, stage JSONL.

This script scaffolds the flow to integrate WebCenter without depending on its
API today. For now, use --demo-dir to read local PDFs/DOCX and simulate the
WebCenter source. In production, replace demo bits with sources.webcenter_client.

Output format (one JSON object per line):
{
  "source": { "doc_id": str, "source_system": "webcenter|demo", "fetched_at": ISO8601 },
  "meta": { "doc_number": str|null, "title": str|null, "version": str|null, "issued_date": str|null },
  "references": [ { ... as from regex extractor ... } ],
  "warnings": [str],
  "errors": [str]
}
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Dict, List

from scripts.utils.text_extract import iter_files
from scripts.utils.meta_extract import extract_report_meta
from scripts.extract_references_regex import extract_from_file as extract_refs_from_file


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_allowed_format(path: Path) -> bool:
    ext = path.suffix.lower()
    # Accept only PDF/DOCX; ignore legacy .doc files
    return ext in {".pdf", ".docx"}


def _is_issued_version(version: str | None) -> bool:
    if not version:
        return False
    # Treat versions like "N.0" as issued; others (e.g., 2.1, 2.0.3) as draft/WIP
    version = str(version).strip()
    import re
    return re.fullmatch(r"\d+\.0", version) is not None


def run_demo(input_dir: Path, out_jsonl: Path) -> None:
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with out_jsonl.open("w", encoding="utf-8") as out:
        for p in iter_files(input_dir):
            # Meta from front-matter (demo stand-in for WebCenter metadata)
            meta = extract_report_meta(p).to_dict()
            issued_date = (meta.get("date_norm") + "-01") if meta.get("date_norm") else None

            # Base record
            rec = {
                "source": {"doc_id": str(p), "source_system": "demo", "fetched_at": iso_now()},
                "meta": {
                    "doc_number": meta.get("doc_number"),
                    "title": meta.get("title"),
                    "version": meta.get("version"),
                    "issued_date": issued_date,
                },
                "references": [],
                "warnings": list(meta.get("warnings") or []),
                "errors": [],
            }

            # Format check
            if not _is_allowed_format(p):
                rec["errors"].append(f"SKIP: unsupported format {p.suffix}")
                rec["status"] = "skipped"
                rec["skip_reason"] = "unsupported_format"
                out.write(json.dumps(rec) + "\n")
                continue

            # Issue/draft check (only process issued documents)
            if not _is_issued_version(meta.get("version")):
                rec["warnings"].append("SKIP: draft/WIP (non-issued version)")
                rec["status"] = "skipped"
                rec["skip_reason"] = "draft_or_wip"
                out.write(json.dumps(rec) + "\n")
                continue

            # Extract references for issued, supported documents
            refs_res = extract_refs_from_file(p)
            rec["references"] = refs_res.get("references", [])
            if refs_res.get("warnings"):
                rec["warnings"].extend(refs_res["warnings"])
            if refs_res.get("error"):
                rec["errors"].append(refs_res["error"])
            rec["status"] = "processed"
            out.write(json.dumps(rec) + "\n")


def main():
    ap = argparse.ArgumentParser(description="Fetch from WebCenter and extract references to JSONL")
    ap.add_argument("--out", type=Path, default=Path("data/webcenter/extract.jsonl"), help="Output JSONL path")
    # Demo-only inputs while WebCenter adapter is stubbed
    ap.add_argument("--demo-dir", type=Path, default=None, help="Demo: read PDFs/DOCX from this directory")
    args = ap.parse_args()

    if args.demo_dir is None:
        raise SystemExit("Demo mode only for now. Provide --demo-dir <dir>")

    run_demo(args.demo_dir, args.out)
    print(f"Wrote staged extraction to {args.out}")


if __name__ == "__main__":
    main()
