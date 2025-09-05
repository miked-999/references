"""Reference parsing utilities (regex/NLP heuristics).

This module groups reference items from lines and extracts structured fields
from each item such as IDs, title, issue/version, and dates. It aims to be
robust to variations in numbering formats and item formatting.
"""

import re
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Optional, Tuple, Dict, Any


# Accept a variety of list item number formats at the start of a line.
# Examples supported:
#  "1. Title", "1) Title", "1 Title", "1.) Title", "(1) Title", "(1.) Title", "[1] Title"
LINE_START_PATS = [
    re.compile(r"^\s*\[\s*(?P<idx>\d+)\s*\]\s+(?P<body>.+)$"),
    re.compile(r"^\s*\(\s*(?P<idx>\d+)\s*\)\.?\s+(?P<body>.+)$"),
    re.compile(r"^\s*(?P<idx>\d+)\s*(?:\.|\)|:\-|:|-)\s+(?P<body>.+)$"),  # 1. / 1) / 1:- / 1: / 1-
    re.compile(r"^\s*(?P<idx>\d+)\s*\.\)\s+(?P<body>.+)$"),  # 1.)
    re.compile(r"^\s*(?P<idx>\d+)\s+(?P<body>.+)$"),  # bare number + space
]

# Tokens that look like report identifiers: must contain at least one digit and one uppercase letter,
# and at least one non-letter (dash, underscore, slash, dot)
ID_TOKEN = re.compile(r"\b(?=[A-Z0-9._/-]*[A-Z])(?=[A-Z0-9._/-]*\d)[A-Z0-9][A-Z0-9._/-]*[A-Z0-9]\b", re.IGNORECASE)

# Prefer certain prefixes (case-insensitive) when multiple IDs are present in an item
PREFERRED_ID_PREFIXES = [
    "EDNS",  # internal doc numbers like EDNS_XXXXXXXXXX
    "SMR",   # SMR000xxxx etc.
]

VER_PATTERNS = [
    # Require an explicit 'v' or 'version' prefix to avoid matching bare numbers like 'Issue 3'
    re.compile(r"\b(?:v|V|version|Version)\s*(?P<version>\d+(?:\.\d+){0,2})\b"),
]

ISSUE_PATTERNS = [
    re.compile(r"\b[Ii]ssue\s*(?P<issue>\d+(?:\.\d+)*)\b"),
]

MONTHS = (
    "january february march april may june july august september october november december"
).split()
MONTH_PAT = re.compile(
    r"\b(?P<month>January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[,\s]+(?P<year>\d{4})\b",
    re.IGNORECASE,
)
ALT_DATE_PATTERNS = [
    re.compile(r"\b(?P<month>\d{1,2})[\-/](?P<year>\d{4})\b"),
    re.compile(r"\b(?P<year>\d{4})-(?P<month>\d{1,2})\b"),
]


def normalize_month(m: str) -> Optional[int]:
    ml = m.lower()
    if ml.isdigit():
        v = int(ml)
        if 1 <= v <= 12:
            return v
        return None
    for i, name in enumerate(MONTHS, start=1):
        if name == ml:
            return i
    # Short forms
    table = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    return table.get(ml)


def parse_date(blob: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (display, yyyy-mm) if any."""
    m = MONTH_PAT.search(blob)
    if m:
        year = int(m.group("year"))
        month = normalize_month(m.group("month"))
        if month:
            return f"{m.group(0)}", f"{year:04d}-{month:02d}"
    for pat in ALT_DATE_PATTERNS:
        m2 = pat.search(blob)
        if m2:
            year = int(m2.group("year"))
            month = normalize_month(m2.group("month"))
            if month:
                return f"{m2.group(0)}", f"{year:04d}-{month:02d}"
    return None, None


@dataclass
class Reference:
    index: Optional[int]
    raw: str
    primary_id: Optional[str]
    alt_ids: List[str]
    title: Optional[str]
    version: Optional[str]
    issue: Optional[str]
    date_text: Optional[str]
    date_norm: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def group_numbered_items(lines: List[str]) -> List[Tuple[Optional[int], str]]:
    """Group references items from lines using numbering patterns.

    Two strategies:
    - If inline bracket markers like "[1] ... [2] ..." appear near the start,
      split on those markers (robust for dense, inline lists).
    - Otherwise group by lines beginning with supported number formats.

    Returns a list of tuples (index, body) where index may be None if no
    numbering was detected.
    """
    blob = " ".join(ln.strip() for ln in lines if ln.strip())

    # Check for bracketed markers early in the text
    import re as _re
    bracket_tokens = list(_re.finditer(r"\[(\d+)\]\s*", blob))
    if len(bracket_tokens) >= 2 and (bracket_tokens[0].start() < 500):
        parts: List[Tuple[int, str]] = []
        for i, m in enumerate(bracket_tokens):
            start = m.end()
            end = bracket_tokens[i + 1].start() if i + 1 < len(bracket_tokens) else len(blob)
            idx = int(m.group(1))
            part = blob[start:end].strip()
            # If this is the last part, truncate at common post-refs sentinels
            if i == len(bracket_tokens) - 1:
                import re as _re2
                cut_points = []
                for pat in [r"\bAppendix\b", r"\bAbbreviations\b", r"\bGlossary\b", r"Page\s+\d+\s+of\s+\d+"]:
                    m2 = _re2.search(pat, part)
                    if m2:
                        cut_points.append(m2.start())
                if cut_points:
                    part = part[: min(cut_points)].strip()
            if part:
                parts.append((idx, part))
        if parts:
            return parts

    # Fallback: numeric-line grouping
    items: List[Tuple[Optional[int], str]] = []
    cur_idx: Optional[int] = None
    cur_buf: List[str] = []

    def flush():
        nonlocal cur_idx, cur_buf
        if cur_buf:
            body = " ".join(s.strip() for s in cur_buf if s.strip())
            items.append((cur_idx, body))
        cur_idx = None
        cur_buf = []

    for ln in lines:
        m = None
        for pat in LINE_START_PATS:
            m = pat.match(ln)
            if m:
                break
        if m:
            flush()
            cur_idx = int(m.group("idx"))
            cur_buf = [m.group("body")] if m.group("body") else []
        else:
            if ln.strip():
                cur_buf.append(ln)
    flush()

    if not items and blob:
        return [(None, blob)]
    return items


def parse_reference_item(idx: Optional[int], body: str) -> Reference:
    """Extract structured fields from a single reference item body.

    Heuristics:
    - IDs: tokens mixing letters and digits (with separators), prefer EDNS/SMR.
    - Version: only when explicitly prefixed by v/version (avoid false matches).
    - Issue: "Issue N" patterns.
    - Date: month-name + year (and a few numeric alternatives), normalized.
    - Title: body minus IDs/version/issue/date and bracketed codes.
    """
    primary_id: Optional[str] = None
    alt_ids: List[str] = []
    version: Optional[str] = None
    issue: Optional[str] = None
    date_text: Optional[str] = None
    date_norm: Optional[str] = None

    # Extract IDs (first token considered primary)
    ids = ID_TOKEN.findall(body)
    if ids:
        # Choose primary by preference (EDNS first), otherwise first occurrence
        preferred = None
        up_ids = [t.upper() for t in ids]
        for pref in PREFERRED_ID_PREFIXES:
            for i, up in enumerate(up_ids):
                if up.startswith(pref):
                    preferred = ids[i]
                    break
            if preferred:
                break
        primary_id = preferred or ids[0]
        # Alt IDs: keep order, drop case-insensitive duplicates including primary
        seen = {primary_id.upper()}
        for t in ids:
            if t.upper() in seen:
                continue
            seen.add(t.upper())
            alt_ids.append(t)

    # Version / Issue
    for vp in VER_PATTERNS:
        m = vp.search(body)
        if m:
            version = m.group("version")
            break
    for ip in ISSUE_PATTERNS:
        m = ip.search(body)
        if m:
            issue = m.group("issue")
            break

    date_text, date_norm = parse_date(body)

    # Title heuristic: remove leading ids + markers; strip trailing version/issue/date hints
    title = body
    if primary_id:
        # remove first occurrence only
        title = re.sub(re.escape(primary_id), "", title, count=1)
    for aid in alt_ids:
        title = re.sub(re.escape(aid), "", title, count=1)
    # remove bracketed codes like [JN01]
    title = re.sub(r"\[[^\]]+\]", " ", title)
    # remove common connectors
    title = re.sub(r"\s*[-–—,:;()]\s*", " ", title)
    # remove version/issue/date fragments
    title = re.sub(r"\b[Vv]ersion\s*\d+(?:\.\d+){0,2}\b", " ", title)
    title = re.sub(r"\bv\d+(?:\.\d+){0,2}\b", " ", title)
    title = re.sub(r"\b[Ii]ssue\s*\d+(?:\.\d+)*\b", " ", title)
    # remove month-year chunk if we matched it
    if date_text:
        title = title.replace(date_text, " ")
    # collapse spaces
    title = re.sub(r"\s+", " ", title).strip(" -–—,:;.")
    title = title if title else None

    return Reference(
        index=idx,
        raw=body.strip(),
        primary_id=primary_id,
        alt_ids=alt_ids,
        title=title,
        version=version,
        issue=issue,
        date_text=date_text,
        date_norm=date_norm,
    )


def parse_references(lines: List[str]) -> List[Reference]:
    """Parse a sequence of lines into a list of `Reference` objects."""
    items = group_numbered_items(lines)
    return [parse_reference_item(idx, body) for idx, body in items]
