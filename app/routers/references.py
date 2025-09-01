"""References API: returns outbound and inbound references for a report version.

Outbound (out): from the given version to referenced items. Includes detail even
if the target is not a stored ReportVersion (using ReferenceDetail).

Inbound (in): from stored ReportVersions that reference the given version.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.db import get_session
from app.models import Report, ReportVersion, VersionReference, ReferenceDetail


router = APIRouter(prefix="/api", tags=["references"])


def _find_version(session: Session, doc_number: str, version: str) -> Optional[ReportVersion]:
    rep = session.exec(select(Report).where(Report.doc_number == doc_number)).first()
    if not rep:
        return None
    return session.exec(
        select(ReportVersion).where((ReportVersion.report_id == rep.id) & (ReportVersion.version == version))
    ).first()


@router.get("/references")
def get_references(
    doc: str = Query(..., description="doc_number"),
    version: str = Query(..., description="version string X.Y"),
    session: Session = Depends(get_session),
) -> Dict[str, List[Dict[str, Any]]]:
    rv = _find_version(session, doc, version)
    if not rv:
        # If not found, return empty; caller may still want details from ReferenceDetail inbound
        out = []
    else:
        # Outbound details from ReferenceDetail
        out_rows = session.exec(
            select(ReferenceDetail).where(ReferenceDetail.source_version_id == rv.id)
        ).all()
        out = [
            {
                "doc_number": r.ref_doc_number,
                "version": r.ref_version,
                "title": r.ref_title,
                "author": r.ref_author,
                "issued_date": r.ref_issued_date.isoformat() if r.ref_issued_date else None,
                "external": r.is_external,
            }
            for r in out_rows
        ]

    # Inbound: find ReportVersions that reference doc/version
    rep = session.exec(select(Report).where(Report.doc_number == doc)).first()
    inbound: List[Dict[str, Any]] = []
    if rep:
        target_rv = session.exec(
            select(ReportVersion).where((ReportVersion.report_id == rep.id) & (ReportVersion.version == version))
        ).first()
        if target_rv:
            edges = session.exec(
                select(VersionReference).where(VersionReference.target_version_id == target_rv.id)
            ).all()
            src_ids = [e.source_version_id for e in edges]
            if src_ids:
                src_vers = session.exec(
                    select(ReportVersion).where(ReportVersion.id.in_(src_ids))
                ).all()
                # Map report_id -> doc_number
                reps = session.exec(select(Report)).all()
                rep_map = {r.id: r.doc_number for r in reps}
                for sv in src_vers:
                    inbound.append(
                        {
                            "doc_number": rep_map.get(sv.report_id),
                            "version": sv.version,
                            "title": sv.title,
                            "author": sv.authors,
                            "issued_date": sv.issued_date.isoformat() if sv.issued_date else None,
                            "external": False,
                        }
                    )

    return {"out": out, "in": inbound}

