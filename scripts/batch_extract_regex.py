import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict

from scripts.extract_references_regex import extract_from_file
from scripts.utils.text_extract import iter_files


def run_batch(input_dir: Path, out_dir: Path, summary_path: Path, log_path: Path | None = None) -> None:
    """Run extraction for all files under `input_dir` and write results.

    - out_dir: directory for per-file JSONs (one per input file)
    - summary_path: path to write a list of {file, references_count, warnings, error}
    - log_path: optional log file; when set, errors and warnings are appended with timestamps
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    log_f = None
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_f = open(log_path, "a", encoding="utf-8")

    def log(line: str) -> None:
        if log_f is None:
            return
        ts = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        log_f.write(f"[{ts}] {line}\n")
        log_f.flush()
    results: List[Dict] = []
    for p in sorted(iter_files(input_dir)):
        if p.suffix.lower() not in {".pdf", ".docx"}:
            continue
        try:
            res = extract_from_file(p)
        except Exception as e:
            err = str(e)
            log(f"ERROR reading {p}: {err}")
            res = {"file": str(p), "method": "regex", "error": err, "references": []}
        if res.get("error"):
            log(f"ERROR in {p}: {res.get('error')}")
        warns = res.get("warnings") or []
        if warns:
            log(f"WARN in {p}: {' | '.join(warns)}")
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
    if log_f is not None:
        log_f.close()


def main():
    """CLI entry: parse arguments and run the batch extraction."""
    parser = argparse.ArgumentParser(description="Batch run regex reference extractor over a directory")
    parser.add_argument("input", type=Path, help="Directory containing PDFs/DOCX")
    parser.add_argument("--outdir", type=Path, default=Path("data/sample_reports/results"), help="Output directory for per-file JSON")
    parser.add_argument("--summary", type=Path, default=Path("data/sample_reports/results/summary.json"), help="Path for summary JSON")
    parser.add_argument("--log", type=Path, default=None, help="Optional log file path (errors/warnings)")
"""Batch runner for the regex/NLP references extractor.

Scans a directory of PDFs/DOCX, extracts references for each file, writes
per-file JSON outputs and a summary JSON, and optionally logs warnings/errors
to a log file while continuing past failures.
"""
    args = parser.parse_args()

    run_batch(args.input, args.outdir, args.summary, log_path=args.log)


if __name__ == "__main__":
    main()
