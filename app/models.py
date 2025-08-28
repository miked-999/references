from typing import Optional
from datetime import date
from sqlmodel import Field, SQLModel


class Report(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    # Business identifier (e.g., EDNS_XXXXXXXXXX) — unique per report, shared across versions
    doc_number: str = Field(index=True, unique=True)


class ReportVersion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    report_id: int = Field(foreign_key="report.id", index=True)
    version: int = Field(index=True)

    title: str = Field(index=True)
    authors: Optional[str] = Field(default=None)
    issued_date: Optional[date] = Field(default=None, index=True)
    summary: Optional[str] = Field(default=None)
    # For demo coloring
    year: Optional[int] = Field(default=None, index=True)


class VersionReference(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source_version_id: int = Field(foreign_key="reportversion.id", index=True)
    target_version_id: int = Field(foreign_key="reportversion.id", index=True)
