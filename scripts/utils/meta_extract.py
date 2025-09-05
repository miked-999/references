"""Heuristics to extract top-level report metadata from PDFs/DOCX.

Extracts fields from the front matter (first few pages):
- doc_number: e.g., SMR0004502, EDNS_XXXXXXXXXX, etc.
- title: best-effort long title line (e.g., chapter title)
- version: e.g., v2.0.3 or Version 2
- issue: e.g., Issue 3
- date_text: e.g., May 2024; date_norm: YYYY-MM if parsed
- chapter: optional chapter token like "Chapter 11: Management of ..."

This is separate from references extraction so each piece can be validated
independently.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from scripts.utils.text_extract import load_pdf_text, load_docx_text, join_pages, PageText
from scripts.utils.ref_parse import ID_TOKEN, VER_PATTERNS, ISSUE_PATTERNS, parse_date


@dataclass
class ReportMeta:
    file: str
    doc_number: Optional[str]
    title: Optional[str]
    version: Optional[str]
    date_text: Optional[str]
    date_norm: Optional[str]
    chapter: Optional[str]
    warnings: List[str]

    def to_dict(self) -> Dict:
        return asdict(self)


BAD_TITLE_PAT = re.compile(
    r"^(Retention Category|Public\s+\u2013|Public\s+-|Page\s+\d+\s+of\s+\d+|Table of Contents|Contents)\b",
    re.IGNORECASE,
)
CHAPTER_PAT = re.compile(r"\bChapter\s+[0-9A-Za-z]+\s*:\s*.+")


def _pick_first(tokens: List[Tuple[int, str]]) -> Optional[str]:
    if not tokens:
        return None
    tokens.sort(key=lambda t: t[0])
    return tokens[0][1]


def _window(lines: List[str], n_pages: int = 3, approx_lines_per_page: int = 60) -> List[str]:
    """Return a slice of the first N pages worth of lines for scanning."""
    limit = max(100, n_pages * approx_lines_per_page)
    return lines[: min(len(lines), limit)]


def extract_metadata_from_lines(lines: List[str]) -> Tuple[ReportMeta, List[str]]:
    """Extract metadata from a sequence of lines (first pages recommended)."""
    warnings: List[str] = []

    # Find candidate tokens with their earliest index
    doc_candidates: List[Tuple[int, str]] = []
    issue_candidates: List[Tuple[int, str]] = []
    version_candidates: List[Tuple[int, str]] = []
    date_candidates: List[Tuple[int, Tuple[str, str]]] = []  # (idx, (text, norm))
    chapter_line: Optional[str] = None

    # Preferred doc number patterns
    P_SMR = re.compile(r"\bSMR\d{4,}(?:/\d+)?\b", re.IGNORECASE)
    P_EDNS = re.compile(r"\bEDNS[_-]?\d{6,}\b", re.IGNORECASE)

    for i, ln in enumerate(lines):
        # doc ids
        for m in P_SMR.finditer(ln):
            doc_candidates.append((i, m.group(0)))
        for m in P_EDNS.finditer(ln):
            doc_candidates.append((i, m.group(0)))
        # Fallback generic ID tokens
        if not doc_candidates:
            for m in ID_TOKEN.finditer(ln):
                tok = m.group(0)
                if tok.upper().startswith(("SMR", "EDNS")):
                    doc_candidates.append((i, tok))
        # issue
        for ip in ISSUE_PATTERNS:
            mi = ip.search(ln)
            if mi:
                issue_candidates.append((i, mi.group("issue")))
                break
        # version
        for vp in VER_PATTERNS:
            mv = vp.search(ln)
            if mv:
                version_candidates.append((i, mv.group("version")))
                break
        # dates
        dt_text, dt_norm = parse_date(ln)
        if dt_text:
            date_candidates.append((i, (dt_text, dt_norm)))
        # chapter
        if not chapter_line and CHAPTER_PAT.search(ln):
            chapter_line = ln.strip()

    doc_number = _pick_first(doc_candidates)
    issue = _pick_first(issue_candidates)
    version = _pick_first(version_candidates)
    date_text = None
    date_norm = None
    if date_candidates:
        date_candidates.sort(key=lambda t: t[0])
        date_text, date_norm = date_candidates[0][1]

    # Title heuristic: choose the longest non-bad line near top 50 lines
    top = lines[: min(len(lines), 120)]
    good_lines = [
        ln.strip()
        for ln in top
        if ln.strip() and not BAD_TITLE_PAT.match(ln)
    ]
    title = None
    if good_lines:
        # Prefer a chapter line if present
        cand = chapter_line
        if not cand:
            # pick the longest line between 20 and 200 chars, otherwise the longest
            filtered = [ln for ln in good_lines if 20 <= len(ln) <= 200]
            src = filtered or good_lines
            cand = max(src, key=len)
        title = cand

    # Choose a single version string per schema: prefer Issue N (as N.0), else explicit Version
    chosen_version: Optional[str] = None
    if issue:
        chosen_version = issue if ("." in issue) else f"{issue}.0"
    elif version:
        chosen_version = version

    meta = ReportMeta(
        file="",
        doc_number=doc_number,
        title=title,
        version=chosen_version,
        date_text=date_text,
        date_norm=date_norm,
        chapter=chapter_line,
        warnings=warnings,
    )
    return meta, warnings


def extract_report_meta(path: Path) -> ReportMeta:
    """Extract ReportMeta from a single file (PDF/DOCX)."""
    if path.suffix.lower() == ".pdf":
        # Keep headers/footers for metadata, as doc number and issue often live there
        pages: List[PageText] = load_pdf_text(path, remove_headers_footers=False)
        lines = join_pages(pages)
    elif path.suffix.lower() == ".docx":
        lines = load_docx_text(path)
    else:
        return ReportMeta(
            file=str(path),
            doc_number=None,
            title=None,
            version=None,
            date_text=None,
            date_norm=None,
            chapter=None,
            warnings=[f"Unsupported file type: {path.suffix}"],
        )

    meta, warns = extract_metadata_from_lines(_window(lines, n_pages=3))
    meta.file = str(path)
    meta.warnings.extend(warns)
    return meta
