"""Graph endpoint returning nodes (report versions) and directed links.

Each node includes:
- id: "<doc_number>#v<version>"
- doc_number, version, title, authors, issued_date, summary, year, pk, report_id

Links are directed version→version and returned as `{ source, target }` ids.
"""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlmodel import select
from sqlmodel import Session

from app.db import get_session
from app.models import Report, ReportVersion, VersionReference


router = APIRouter(prefix="/api", tags=["graph"])


@router.get("/graph")
def get_graph(session: Session = Depends(get_session)) -> Dict[str, List[Dict[str, Any]]]:
    # Build mapping report_id -> doc_number
    reports = session.exec(select(Report)).all()
    rep_map = {r.id: r.doc_number for r in reports}
    versions = session.exec(select(ReportVersion)).all()
    def node_id(v: ReportVersion) -> str:
        return f"{rep_map.get(v.report_id, v.report_id)}#v{v.version}"

    nodes = [
        {
            "id": node_id(v),
            "pk": v.id,
            "report_id": v.report_id,
            "doc_number": rep_map.get(v.report_id),
            "title": v.title,
            "authors": v.authors,
            "year": v.year,
            "version": v.version,
            "issued_date": v.issued_date.isoformat() if v.issued_date else None,
            "summary": v.summary,
        }
        for v in versions
    ]
    id_map = {v.id: node_id(v) for v in versions}
    links = [
        {"source": id_map.get(r.source_version_id, str(r.source_version_id)), "target": id_map.get(r.target_version_id, str(r.target_version_id))}
        for r in session.exec(select(VersionReference)).all()
    ]
    return {"nodes": nodes, "links": links}
