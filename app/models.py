from typing import Optional
from datetime import date
from sqlmodel import Field, SQLModel


class Paper(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    # Business identifier (e.g., EDNS_XXXXXXXXXX)
    doc_number: Optional[str] = Field(default=None, index=True)
    title: str = Field(index=True)
    authors: Optional[str] = Field(default=None)
    issued_date: Optional[date] = Field(default=None, index=True)
    version: Optional[int] = Field(default=None)
    summary: Optional[str] = Field(default=None)
    # For legacy/demo data and quick color coding
    year: Optional[int] = Field(default=None, index=True)


class PaperReference(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: int = Field(foreign_key="paper.id", index=True)
    target_id: int = Field(foreign_key="paper.id", index=True)
