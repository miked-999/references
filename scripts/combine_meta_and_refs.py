"""Combine extracted report metadata with extracted references into importer JSON.

Inputs:
- Meta JSON (from scripts.extract_report_meta): array of { file, doc_number, title, version, date_norm, ... }
- References results directory (from scripts.batch_extract_regex): per-file JSONs, each with
  { file, references: [{ primary_id, title, ... }, ...] }

Output:
- JSON array suitable for scripts.import_reports_json / app importer service, with fields per record:
  { doc_number, title, author, issued_date (YYYY-MM-DD or null), version, summary, references: [{doc_number, version}] }

Notes:
- If a source doc_number is missing, falls back to "PDF:<stem>".
- For dates, if only YYYY-MM is available, uses the first day of month (YYYY-MM-01).
- Target references use version "1.0" unless a version can be parsed (rare in extracted refs).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple, Set


def load_meta(path: Path) -> List[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Meta JSON must be a list")
    return data


def load_refs_dir(dir_path: Path) -> Dict[str, dict]:
    """Return mapping file path -> refs result object (expects per-file JSONs)."""
    out: Dict[str, dict] = {}
    for p in dir_path.glob("*.json"):
        if p.name == "summary.json":
            continue
        blob = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(blob, list):
            for entry in blob:
                if isinstance(entry, dict) and entry.get("file"):
                    out[entry["file"]] = entry
        elif isinstance(blob, dict) and blob.get("file"):
            out[blob["file"]] = blob
    return out


def to_doc_number_fallback(file_path: str) -> str:
    return f"PDF:{Path(file_path).stem}"


def to_issued_date(date_norm: Optional[str]) -> Optional[str]:
    if not date_norm:
        return None
    # date_norm is YYYY-MM; use first day of month
    try:
        y, m = date_norm.split("-")
        int(y); int(m)
        return f"{y}-{m}-01"
    except Exception:
        return None


def combine(meta_items: List[dict], refs_map: Dict[str, dict]) -> List[dict]:
    records: List[dict] = []
    seen: Set[Tuple[str, str]] = set()

    def add_record(doc: str, version: str, title: Optional[str], issued_date: Optional[str], summary: Optional[str]) -> None:
        key = (doc, version)
        if key in seen:
            return
        seen.add(key)
        records.append({
            "doc_number": doc,
            "title": title,
            "author": None,
            "issued_date": issued_date,
            "version": version,
            "summary": summary,
            "references": [],
        })

    # Build sources
    for m in meta_items:
        file_path = m.get("file")
        doc = m.get("doc_number") or (to_doc_number_fallback(file_path) if file_path else None)
        if not doc:
            # Skip entries without a file
            continue
        version = m.get("version") or "1.0"
        title = m.get("title")
        issued = to_issued_date(m.get("date_norm"))
        add_record(doc, version, title=title, issued_date=issued, summary="Extracted from document front matter")

        # Attach references for this source if available
        refs_entry = refs_map.get(file_path)
        targets: List[dict] = []
        if refs_entry:
            for r in refs_entry.get("references", []) or []:
                pid = r.get("primary_id")
                if not pid:
                    continue
                tgt_doc = str(pid)
                tgt_ver = "1.0"
                targets.append({"doc_number": tgt_doc, "version": tgt_ver})
                # Ensure stub for target exists
                add_record(tgt_doc, tgt_ver, title=r.get("title"), issued_date=None, summary=None)

        # Write references into the source record
        for rec in records:
            if rec["doc_number"] == doc and rec["version"] == version:
                # De-duplicate targets
                seen_t = set()
                uniq: List[dict] = []
                for t in targets:
                    k = (t["doc_number"], t["version"])
                    if k in seen_t:
                        continue
                    seen_t.add(k)
                    uniq.append(t)
                rec["references"] = uniq
                break

    return records


def main():
    ap = argparse.ArgumentParser(description="Combine meta.json and extracted refs into importer JSON")
    ap.add_argument("-m", "--meta", type=Path, required=True, help="Path to metadata JSON (from extract_report_meta)")
    ap.add_argument("-r", "--refs", type=Path, required=True, help="Directory with per-file refs JSON (from batch_extract_regex)")
    ap.add_argument("-o", "--out", type=Path, default=Path("data/combined_import.json"), help="Output JSON path")
    args = ap.parse_args()

    meta_items = load_meta(args.meta)
    refs_map = load_refs_dir(args.refs)
    dataset = combine(meta_items, refs_map)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    print(f"Wrote {len(dataset)} records to {args.out}")


if __name__ == "__main__":
    main()

