"""CLI to extract report-level metadata (not references) from PDFs/DOCX.

Writes a JSON array of objects with keys: file, doc_number, title, version,
issue, date_text, date_norm, chapter, warnings.
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List

from scripts.utils.text_extract import iter_files
from scripts.utils.meta_extract import extract_report_meta


def main():
    ap = argparse.ArgumentParser(description="Extract report metadata from PDFs/DOCX")
    ap.add_argument("input", type=Path, help="File or directory to scan")
    ap.add_argument("-o", "--out", type=Path, default=None, help="Output JSON path (defaults to stdout)")
    args = ap.parse_args()

    results: List[Dict] = []
    for p in iter_files(args.input):
        meta = extract_report_meta(p)
        results.append(meta.to_dict())

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
    else:
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

