"""Text extraction utilities for reference parsing.

This module provides helpers to extract and normalize text from PDFs/DOCX,
strip common headers/footers, detect the References section (with flexible
heading patterns, including alphanumeric sections), and optionally bound the
search using a Table of Contents.

Key entry points:
- load_pdf_text: extract per-page text from a PDF.
- load_docx_text: extract paragraph text from a DOCX file.
- find_references_section: locate the last References heading and return tail.
- detect_toc_reference_pages: bound a PDF page range using TOC when present.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


@dataclass
class PageText:
    """Container for one page of text.

    Attributes:
        index: Zero-based page index within the document.
        lines: List of raw text lines as extracted for this page.
    """
    index: int
    lines: List[str]


HEADER_FOOTER_SAMPLE_PAGES = 10


def _clean_lines(blob: str) -> List[str]:
    """Split a text blob into lines and strip trailing whitespace."""
    return [ln.rstrip() for ln in blob.splitlines()]


def _most_common(items: Iterable[str], min_fraction: float, total_pages: int) -> set[str]:
    """Return strings occurring in at least `min_fraction` of `total_pages`.

    Used to detect repeated header/footer lines across pages.
    """
    from collections import Counter
    c = Counter(items)
    threshold = max(2, int(total_pages * min_fraction))
    return {k for k, v in c.items() if v >= threshold and k.strip()}


def _remove_headers_footers(pages: List[PageText]) -> List[PageText]:
    """Remove common header/footer lines repeated across early pages.

    Heuristic: sample the first `HEADER_FOOTER_SAMPLE_PAGES` and collect first/
    second and last/penultimate lines. Lines repeated in ≥60% of sampled pages
    are stripped from all pages.
    """
    if not pages:
        return pages
    sample = pages[:HEADER_FOOTER_SAMPLE_PAGES]
    first_lines: list[str] = []
    second_lines: list[str] = []
    last_lines: list[str] = []
    penult_lines: list[str] = []
    for p in sample:
        if p.lines:
            first_lines.append(p.lines[0])
        if len(p.lines) > 1:
            second_lines.append(p.lines[1])
        if p.lines:
            last_lines.append(p.lines[-1])
        if len(p.lines) > 1:
            penult_lines.append(p.lines[-2])

    total = len(sample)
    common_headers = _most_common(first_lines + second_lines, min_fraction=0.6, total_pages=total)
    common_footers = _most_common(last_lines + penult_lines, min_fraction=0.6, total_pages=total)

    cleaned: List[PageText] = []
    for p in pages:
        new_lines = [ln for ln in p.lines if ln not in common_headers and ln not in common_footers]
        cleaned.append(PageText(index=p.index, lines=new_lines))
    return cleaned


def load_pdf_text(path: Path, remove_headers_footers: bool = True) -> List[PageText]:
    """Extract per-page text from a PDF as `PageText` objects.

    Attempts PyPDF first, falls back to pdfminer.six, then to the `pdftotext`
    CLI if available. Optionally strips common headers/footers.
    """
    # Try PyPDF
    try:
        from pypdf import PdfReader  # type: ignore
        reader = PdfReader(str(path))
        pages = []
        for i, page in enumerate(reader.pages):
            txt = page.extract_text() or ""
            pages.append(PageText(index=i, lines=_clean_lines(txt)))
        return _remove_headers_footers(pages) if remove_headers_footers else pages
    except Exception:
        pass

    # Fallback to pdfminer.six
    try:
        from pdfminer.high_level import extract_text  # type: ignore
        text = extract_text(str(path)) or ""
        # pdfminer doesn't give pages easily here; split on form feed if present
        raw_pages = text.split("\f") if "\f" in text else [text]
        pages = [PageText(index=i, lines=_clean_lines(p)) for i, p in enumerate(raw_pages)]
        return _remove_headers_footers(pages) if remove_headers_footers else pages
    except Exception as e:
        last_err = e

    # Fallback to `pdftotext` CLI if available
    try:
        import shutil, subprocess
        if shutil.which("pdftotext") is None:
            raise FileNotFoundError("pdftotext not found in PATH")
        # -q quiet, -enc UTF-8, output to stdout ('-')
        res = subprocess.run(
            ["pdftotext", "-q", "-enc", "UTF-8", str(path), "-"],
            check=True,
            capture_output=True,
        )
        text = res.stdout.decode("utf-8", errors="replace")
        raw_pages = text.split("\f") if "\f" in text else [text]
        pages = [PageText(index=i, lines=_clean_lines(p)) for i, p in enumerate(raw_pages)]
        return _remove_headers_footers(pages) if remove_headers_footers else pages
    except Exception as e2:
        raise RuntimeError(
            f"Unable to extract PDF text from {path}: {last_err}; pdftotext fallback also failed: {e2}"
        )


def _extract_trailing_page_number(s: str) -> Optional[int]:
    """Parse a trailing integer page number from a TOC line suffix, if any."""
    # Allow dotted leaders and whitespace before the page number
    m = re.search(r"(\d+)\s*$", s)
    if not m:
        return None
    try:
        return int(m.group(1))
    except Exception:
        return None


def detect_toc_reference_pages(pages: List[PageText]) -> Tuple[Optional[int], Optional[int], List[str]]:
    """Bound the References page range using Table of Contents entries.

    Searches the first few pages for a TOC line like "1.9 References .... 49"
    (including alphanumeric sections). Interprets the next non-empty TOC line
    as the following chapter to determine the end page. Returns 0-based page
    indices [start, end) and any warnings.
    """
    warnings: List[str] = []
    if not pages:
        return None, None, warnings

    toc_pages = pages[: min(8, len(pages))]
    toc_line_pat = re.compile(r"^\s*[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*\s+References(.*)$")

    for pi, p in enumerate(toc_pages):
        for li, ln in enumerate(p.lines):
            m = toc_line_pat.match(ln)
            if not m:
                continue
            # Found a TOC-style references line; try to get start page
            start_page = _extract_trailing_page_number(m.group(1))
            # Next non-empty line assumed to be the next chapter in TOC per user note
            next_line = None
            for ln2 in p.lines[li + 1 :]:
                if ln2.strip():
                    next_line = ln2
                    break
            end_page = None
            if next_line:
                end_page = _extract_trailing_page_number(next_line)
            if start_page is None:
                warnings.append("TOC 'References' found but no page number parsed")
                continue
            # Convert 1-based page numbers to 0-based indices
            start_idx = max(0, start_page - 1)
            end_idx = None
            if end_page is not None:
                end_idx = max(0, end_page - 1)
            else:
                warnings.append("TOC 'next chapter' page number not found; using document end")
            return start_idx, end_idx, warnings

    return None, None, warnings


def load_docx_text(path: Path) -> List[str]:
    """Extract DOCX paragraph text as a list of lines."""
    try:
        import docx  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "python-docx not installed. Install with 'pip install python-docx'"
        ) from e
    doc = docx.Document(str(path))
    lines: List[str] = []
    for p in doc.paragraphs:
        if p.text:
            lines.append(p.text)
    return lines


def join_pages(pages: List[PageText]) -> List[str]:
    """Concatenate page line lists into a single list of lines."""
    lines: List[str] = []
    for p in pages:
        lines.extend(p.lines)
    return lines


def find_references_section(lines: List[str]) -> Tuple[Optional[int], List[str], List[str]]:
    """Find the last References heading and return the tail lines after it.

    Recognizes headings like "1.9 References" and alphanumeric forms like
    "9A.11 References", with uppercase and synonym fallbacks. Also trims the
    tail at common sentinels (Appendix, Abbreviations, Acronyms, Glossary).

    Returns:
        (heading_index, references_lines, warnings)
    """
    warnings: List[str] = []
    heading_idxs: List[int] = []
    # Preferred: number (including decimals) + 'References' (exact case)
    pats: list[tuple[re.Pattern[str], Optional[str]]] = [
        (re.compile(r"^\s*[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*\s+References\s*$"), None),
        (re.compile(r"^\s*[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*\s+REFERENCES\s*$"), "Heading case differs (REFERENCES)"),
        # Synonyms (less preferred); still require heading-like placement
        (re.compile(r"^\s*[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*\s+(Reference List|Bibliography|Citations)\s*$"), "Fallback to synonym heading"),
        # Fallbacks without leading number
        (re.compile(r"^\s*References\s*$"), "Fallback to unnumbered 'References' heading"),
        (re.compile(r"^\s*REFERENCES\s*$"), "Fallback to unnumbered 'REFERENCES' heading"),
        (re.compile(r"^\s*(Reference List|Bibliography|Citations)\s*$"), "Fallback to unnumbered synonym heading"),
    ]

    for pat, warn in pats:
        tmp: List[int] = []
        for i, ln in enumerate(lines):
            if pat.match(ln):
                tmp.append(i)
        if tmp:
            heading_idxs = tmp
            if warn:
                warnings.append(warn)
            break
    if not heading_idxs:
        warnings.append("References heading not found")
        return None, [], warnings
    idx = heading_idxs[-1]
    tail = lines[idx + 1 :]
    # Stop at common sentinels that indicate the end of references
    sentinel = re.compile(r"^\s*(Appendix|Abbreviations|Acronyms|Glossary)\b")
    cut_at: Optional[int] = None
    for j, ln in enumerate(tail):
        if sentinel.match(ln):
            cut_at = j
            break
    if cut_at is not None:
        tail = tail[:cut_at]
    return idx, tail, warnings


def iter_files(input_path: Path) -> Iterable[Path]:
    if input_path.is_file():
        yield input_path
        return
    for ext in (".pdf", ".docx"):
        for p in input_path.rglob(f"*{ext}"):
            if p.is_file():
                yield p
