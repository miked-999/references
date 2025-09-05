import argparse
import csv
import json
from pathlib import Path
from typing import List, Dict, Any


def export_csv(results_dir: Path, out_csv: Path) -> None:
    """Export all references in `results_dir` (JSON) to a CSV at `out_csv`."""
    rows: List[Dict[str, Any]] = []
    for p in sorted(results_dir.glob("*.json")):
        if p.name == "summary.json":
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            entries = data
        else:
            entries = [data]
        for entry in entries:
            file = entry.get("file") or p.stem
            method = entry.get("method")
            for r in entry.get("references", []) or []:
                rows.append({
                    "file": file,
                    "method": method,
                    "index": r.get("index"),
                    "primary_id": r.get("primary_id"),
                    "title": r.get("title"),
                    "version": r.get("version"),
                    "issue": r.get("issue"),
                    "date_text": r.get("date_text"),
                    "date_norm": r.get("date_norm"),
                })

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "file",
                "method",
                "index",
                "primary_id",
                "title",
                "version",
                "issue",
                "date_text",
                "date_norm",
            ],
        )
        w.writeheader()
        for row in rows:
            w.writerow(row)


def main():
    """CLI entry: parse args and export a combined CSV."""
    ap = argparse.ArgumentParser(description="Export references from per-file JSONs into a CSV")
    ap.add_argument("results_dir", type=Path, help="Directory containing per-file JSON results")
    ap.add_argument("--out", type=Path, default=Path("data/sample_reports/results/final/all_refs.csv"), help="Output CSV path")
    args = ap.parse_args()
    export_csv(args.results_dir, args.out)


"""Export references from per-file JSON results into a single CSV.

Reads all JSON result files in a directory (skipping summary.json) and writes a
flat CSV with one row per extracted reference across all inputs.
"""
if __name__ == "__main__":
    main()
