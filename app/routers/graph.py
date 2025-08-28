from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlmodel import select
from sqlmodel import Session

from app.db import get_session
from app.models import Paper, PaperReference


router = APIRouter(prefix="/api", tags=["graph"])


@router.get("/graph")
def get_graph(session: Session = Depends(get_session)) -> Dict[str, List[Dict[str, Any]]]:
    papers = session.exec(select(Paper)).all()
    id_to_doc = {p.id: (p.doc_number or str(p.id)) for p in papers}
    nodes = [
        {
            "id": p.doc_number or str(p.id),
            "pk": p.id,
            "title": p.title,
            "authors": p.authors,
            "year": p.year,
            "version": p.version,
            "issued_date": p.issued_date.isoformat() if p.issued_date else None,
            "summary": p.summary,
        }
        for p in papers
    ]
    links = [
        {"source": id_to_doc.get(r.source_id, str(r.source_id)), "target": id_to_doc.get(r.target_id, str(r.target_id))}
        for r in session.exec(select(PaperReference)).all()
    ]
    return {"nodes": nodes, "links": links}
