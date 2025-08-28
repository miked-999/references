from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel import Session

from app.db import get_session
from app.models import Paper, PaperReference


router = APIRouter(prefix="/api/papers", tags=["papers"])


class PaperCreate(BaseModel):
    title: str
    authors: Optional[str] = None
    year: Optional[int] = None
    reference_ids: Optional[List[int]] = None


class PaperOut(BaseModel):
    id: int
    title: str
    authors: Optional[str] = None
    year: Optional[int] = None
    references: List[int]

    class Config:
        from_attributes = True


@router.post("", response_model=PaperOut)
def create_paper(payload: PaperCreate, session: Session = Depends(get_session)):
    paper = Paper(title=payload.title, authors=payload.authors, year=payload.year)
    session.add(paper)
    session.commit()
    session.refresh(paper)

    ref_ids = payload.reference_ids or []
    for rid in ref_ids:
        # don't allow self-reference; ignore unknown ids silently for now
        if rid == paper.id:
            continue
        if session.get(Paper, rid) is None:
            continue
        session.add(PaperReference(source_id=paper.id, target_id=rid))
    session.commit()

    refs = session.exec(
        select(PaperReference.target_id).where(PaperReference.source_id == paper.id)
    ).all()

    return PaperOut(
        id=paper.id,
        title=paper.title,
        authors=paper.authors,
        year=paper.year,
        references=refs,
    )


@router.get("", response_model=List[PaperOut])
def list_papers(session: Session = Depends(get_session)):
    papers = session.exec(select(Paper)).all()
    results: List[PaperOut] = []
    for p in papers:
        refs = session.exec(
            select(PaperReference.target_id).where(PaperReference.source_id == p.id)
        ).all()
        results.append(
            PaperOut(id=p.id, title=p.title, authors=p.authors, year=p.year, references=refs)
        )
    return results


@router.get("/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: int, session: Session = Depends(get_session)):
    paper = session.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    refs = session.exec(
        select(PaperReference.target_id).where(PaperReference.source_id == paper.id)
    ).all()
    return PaperOut(id=paper.id, title=paper.title, authors=paper.authors, year=paper.year, references=refs)

