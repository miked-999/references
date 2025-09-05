"""CLI to extract references from PDFs/DOCX using regex/NLP heuristics.

Reads a file or directory, detects the References section (with TOC bounding
when available), groups items, extracts fields, and outputs JSON per input.
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List

from scripts.utils.text_extract import (
    find_references_section,
    iter_files,
    join_pages,
    load_docx_text,
    load_pdf_text,
    detect_toc_reference_pages,
)
from scripts.utils.ref_parse import parse_references


def extract_from_file(path: Path) -> Dict:
    """Extract references from a single PDF/DOCX file.

    Returns a result dict with keys: file, method, warnings, references (list),
    and error if any. The references list contains structured fields per item.
    """
    warnings: List[str] = []
    lines: List[str] = []
    method = "regex"

    if path.suffix.lower() == ".pdf":
        pages = load_pdf_text(path)
        # If TOC contains 'References' entry with page numbers, restrict to that range
        s_idx, e_idx, toc_warns = detect_toc_reference_pages(pages)
        warnings.extend(toc_warns)
        if s_idx is not None:
            sub = pages[s_idx : e_idx if e_idx is not None else None]
            lines = join_pages(sub)
        else:
            lines = join_pages(pages)
    elif path.suffix.lower() == ".docx":
        lines = load_docx_text(path)
    else:
        return {
            "file": str(path),
            "method": method,
            "error": f"Unsupported file type: {path.suffix}",
        }

    idx, tail, warns = find_references_section(lines)
    warnings.extend(warns)
    if idx is None:
        return {
            "file": str(path),
            "method": method,
            "warnings": warnings,
            "references": [],
        }

    refs = parse_references(tail)
    # Basic quality checks
    if not refs:
        warnings.append("No references parsed after heading")
    return {
        "file": str(path),
        "method": method,
        "warnings": warnings,
        "references": [r.to_dict() for r in refs],
    }


def main():
    """CLI entry point: parse args, iterate files, emit JSON results."""
    parser = argparse.ArgumentParser(description="Extract references using regex/NLP heuristics")
    parser.add_argument("input", type=Path, help="PDF/DOCX file or directory to scan")
    parser.add_argument("-o", "--out", type=Path, default=None, help="Write JSON to file")
    args = parser.parse_args()

    results: List[Dict] = []
    for p in iter_files(args.input):
        try:
            results.append(extract_from_file(p))
        except Exception as e:
            results.append({"file": str(p), "method": "regex", "error": str(e)})

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
    else:
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
