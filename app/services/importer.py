from __future__ import annotations

"""Import service for EDNS-style JSON into the versioned schema.

Usage:
    import_reports(records, session, truncate=False) -> (versions_count, refs_count)

Input format (per record):
- doc_number, title, author, issued_date (YYYY-MM-DD), version, summary
- references: list of either {doc_number, version} or {external: 'URL:...' | ...}
"""

from datetime import date
from typing import Dict, Iterable, List, Tuple

from sqlmodel import Session, select

from app.models import Report, ReportVersion, VersionReference


def _parse_date(s: str) -> date | None:
    if not s:
        return None
    try:
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))
    except Exception:
        return None


def import_reports(records: Iterable[dict], session: Session, truncate: bool = False) -> Tuple[int, int]:
    """Import EDNS-style reports and references.

    Returns (versions_count, references_count).
    """
    if truncate:
        session.query(VersionReference).delete()
        session.query(ReportVersion).delete()
        session.query(Report).delete()
        session.commit()

    # First pass: upsert papers
    doc_to_report: Dict[str, Report] = {}
    key_to_version: Dict[tuple, ReportVersion] = {}
    for r in records:
        doc = r.get("doc_number")
        if not doc:
            continue
        title = r.get("title")
        author = r.get("author")
        issued = r.get("issued_date")
        version = r.get("version") or 1
        summary = r.get("summary")

        issued_date_val = _parse_date(issued) if isinstance(issued, str) else None
        year = issued_date_val.year if issued_date_val else None

        report = session.exec(select(Report).where(Report.doc_number == doc)).first()
        if not report:
            report = Report(doc_number=doc)
            session.add(report)
            session.commit()
            session.refresh(report)
        else:
            # ensure mapping cache
            pass
        doc_to_report[doc] = report

        rv = session.exec(
            select(ReportVersion).where(
                (ReportVersion.report_id == report.id) & (ReportVersion.version == version)
            )
        ).first()
        if rv:
            rv.title = title
            rv.authors = author
            rv.issued_date = issued_date_val
            rv.summary = summary
            rv.year = year
            session.add(rv)
        else:
            rv = ReportVersion(
                report_id=report.id,
                version=version,
                title=title,
                authors=author,
                issued_date=issued_date_val,
                summary=summary,
                year=year,
            )
            session.add(rv)
        session.commit()
        session.refresh(rv)
        key_to_version[(doc, version)] = rv

    # Second pass: references
    session.query(VersionReference).delete()
    session.commit()

    refs_added = 0
    for r in records:
        source_doc = r.get("doc_number")
        source_version = r.get("version") or 1
        src_ver = key_to_version.get((source_doc, source_version))
        if not src_ver:
            continue
        for ref in r.get("references", []):
            # Support old string format (doc only) by resolving to latest known version for that doc
            ref_doc = None
            ref_ver = None
            if isinstance(ref, dict):
                ref_doc = ref.get("doc_number") or ref.get("doc")
                ref_ver = ref.get("version") or 1
            elif isinstance(ref, str):
                ref_doc = ref if ref.startswith("EDNS_") else None
                # choose highest version we have for that doc
                if ref_doc:
                    candidates = [k for k in key_to_version.keys() if k[0] == ref_doc]
                    if candidates:
                        ref_ver = max(v for _, v in candidates)
            if not ref_doc or ref_ver is None:
                continue
            tgt_ver = key_to_version.get((ref_doc, ref_ver))
            if not tgt_ver or src_ver.id == tgt_ver.id:
                continue
            session.add(VersionReference(source_version_id=src_ver.id, target_version_id=tgt_ver.id))
            refs_added += 1
    session.commit()

    return len(key_to_version), refs_added
