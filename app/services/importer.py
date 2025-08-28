from __future__ import annotations

from datetime import date
from typing import Dict, Iterable, List, Tuple

from sqlmodel import Session, select

from app.models import Paper, PaperReference


def _parse_date(s: str) -> date | None:
    if not s:
        return None
    try:
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))
    except Exception:
        return None


def import_reports(records: Iterable[dict], session: Session, truncate: bool = False) -> Tuple[int, int]:
    """
    Import EDNS-style reports and references.

    Returns (papers_count, references_count).
    """
    if truncate:
        session.query(PaperReference).delete()
        session.query(Paper).delete()
        session.commit()

    # First pass: upsert papers
    doc_to_paper: Dict[str, Paper] = {}
    for r in records:
        doc = r.get("doc_number")
        if not doc:
            continue
        title = r.get("title")
        author = r.get("author")
        issued = r.get("issued_date")
        version = r.get("version")
        summary = r.get("summary")

        issued_date_val = _parse_date(issued) if isinstance(issued, str) else None
        year = issued_date_val.year if issued_date_val else None

        existing = session.exec(select(Paper).where(Paper.doc_number == doc)).first()
        if existing:
            existing.title = title
            existing.authors = author
            existing.issued_date = issued_date_val
            existing.version = version
            existing.summary = summary
            existing.year = year
            session.add(existing)
            paper = existing
        else:
            paper = Paper(
                doc_number=doc,
                title=title,
                authors=author,
                issued_date=issued_date_val,
                version=version,
                summary=summary,
                year=year,
            )
            session.add(paper)
        session.commit()
        session.refresh(paper)
        doc_to_paper[doc] = paper

    # Second pass: references
    session.query(PaperReference).delete()
    session.commit()

    refs_added = 0
    for r in records:
        source_doc = r.get("doc_number")
        src_paper = doc_to_paper.get(source_doc)
        if not src_paper:
            continue
        for ref in r.get("references", []):
            if not isinstance(ref, str) or not ref.startswith("EDNS_"):
                continue
            tgt_paper = doc_to_paper.get(ref)
            if not tgt_paper or src_paper.id == tgt_paper.id:
                continue
            session.add(PaperReference(source_id=src_paper.id, target_id=tgt_paper.id))
            refs_added += 1
    session.commit()

    return len(doc_to_paper), refs_added

