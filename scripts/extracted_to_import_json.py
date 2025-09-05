"""Convert regex-extracted references into importer-ready JSON.

This script reads per-file extraction results (from scripts.batch_extract_regex)
and constructs a minimal dataset compatible with app.services.importer:

- For each source PDF/DOCX file, add one report/version (doc_number = "PDF:<stem>")
  that references each extracted primary_id in that file.
- For each referenced primary_id, add a stub report/version so references can
  resolve. Version is set to "1.0" by default.

Note: This is a pragmatic mapping for visualization/testing. Real metadata will
vary and could be enriched by parsing.
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple, Set


def load_results(dir_path: Path) -> List[dict]:
    items: List[dict] = []
    for p in sorted(dir_path.glob("*.json")):
        if p.name == "summary.json":
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            items.extend(data)
        else:
            items.append(data)
    return items


def make_source_doc_number(file_path: str) -> str:
    stem = Path(file_path).stem
    return f"PDF:{stem}"


def build_dataset(results: List[dict]) -> List[dict]:
    records: List[dict] = []
    seen_keys: Set[Tuple[str, str]] = set()

    # First, create stubs for referenced docs as we discover them
    def add_record(doc: str, version: str, title: str = None, author: str = None, summary: str = None):
        key = (doc, version)
        if key in seen_keys:
            return
        seen_keys.add(key)
        records.append({
            "doc_number": doc,
            "title": title,
            "author": author,
            "issued_date": None,
            "version": version,
            "summary": summary,
            "references": [],
        })

    for entry in results:
        file_path = entry.get("file") or "unknown"
        refs = entry.get("references") or []
        src_doc = make_source_doc_number(file_path)
        src_title = f"Extracted References from {Path(file_path).name}"
        src_version = "1.0"

        # Ensure the source node exists
        add_record(src_doc, src_version, title=src_title, summary="Auto-generated from extraction")

        # Collect targets and add stubs
        targets: List[dict] = []
        for r in refs:
            pid = r.get("primary_id")
            if not pid:
                continue
            tgt_doc = str(pid)
            tgt_ver = "1.0"
            # use title when available
            ttitle = r.get("title")
            add_record(tgt_doc, tgt_ver, title=ttitle)
            targets.append({"doc_number": tgt_doc, "version": tgt_ver})

        # Attach the references to the source record
        for rec in records:
            if rec["doc_number"] == src_doc and rec["version"] == src_version:
                # De-duplicate targets per source
                seen = set()
                uniq = []
                for t in targets:
                    k = (t["doc_number"], t["version"])
                    if k in seen:
                        continue
                    seen.add(k)
                    uniq.append(t)
                rec["references"] = uniq
                break

    return records


def main():
    ap = argparse.ArgumentParser(description="Build importer JSON from extraction results")
    ap.add_argument("results_dir", type=Path, help="Directory with per-file extraction JSONs")
    ap.add_argument("--out", type=Path, default=Path("data/smr_import.json"), help="Output JSON file path")
    args = ap.parse_args()

    results = load_results(args.results_dir)
    dataset = build_dataset(results)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    print(f"Wrote {len(dataset)} records to {args.out}")


if __name__ == "__main__":
    main()

