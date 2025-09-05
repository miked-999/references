import argparse
import json
from pathlib import Path
from typing import List, Dict

from scripts.extract_references_regex import extract_from_file
from scripts.utils.text_extract import iter_files


def run_batch(input_dir: Path, out_dir: Path, summary_path: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict] = []
    for p in sorted(iter_files(input_dir)):
        if p.suffix.lower() not in {".pdf", ".docx"}:
            continue
        try:
            res = extract_from_file(p)
        except Exception as e:
            res = {"file": str(p), "method": "regex", "error": str(e), "references": []}
        # write per-file json
        out_file = out_dir / (p.stem + ".json")
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
        results.append(res)

    # summary
    summary_items = [
        {
            "file": r.get("file"),
            "references_count": len(r.get("references", [])),
            "warnings": r.get("warnings", []),
            "error": r.get("error"),
        }
        for r in results
    ]
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary_items, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Batch run regex reference extractor over a directory")
    parser.add_argument("input", type=Path, help="Directory containing PDFs/DOCX")
    parser.add_argument("--outdir", type=Path, default=Path("data/sample_reports/results"), help="Output directory for per-file JSON")
    parser.add_argument("--summary", type=Path, default=Path("data/sample_reports/results/summary.json"), help="Path for summary JSON")
    args = parser.parse_args()

    run_batch(args.input, args.outdir, args.summary)


if __name__ == "__main__":
    main()

