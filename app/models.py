"""SQLModel table definitions for reports and references.

Tables:
- Report: one row per unique doc_number
- ReportVersion: one row per version of a report
- VersionReference: directed edge from a source version to a target version
"""

from typing import Optional
from datetime import date
from sqlmodel import Field, SQLModel


class Report(SQLModel, table=True):
    """Unique report identified by business key `doc_number`."""
    id: Optional[int] = Field(default=None, primary_key=True)
    # Business identifier (e.g., EDNS_XXXXXXXXXX) — unique per report, shared across versions
    doc_number: str = Field(index=True, unique=True)


class ReportVersion(SQLModel, table=True):
    """A specific version of a report and its metadata."""
    id: Optional[int] = Field(default=None, primary_key=True)
    report_id: int = Field(foreign_key="report.id", index=True)
    # Version string like "1.0", "2.3"; issued versions typically X.0
    version: str = Field(index=True)

    title: str = Field(index=True)
    authors: Optional[str] = Field(default=None)
    issued_date: Optional[date] = Field(default=None, index=True)
    summary: Optional[str] = Field(default=None)
    # For demo coloring
    year: Optional[int] = Field(default=None, index=True)


class VersionReference(SQLModel, table=True):
    """Directed reference from one report version to another."""
    id: Optional[int] = Field(default=None, primary_key=True)
    source_version_id: int = Field(foreign_key="reportversion.id", index=True)
    target_version_id: int = Field(foreign_key="reportversion.id", index=True)


class ReferenceDetail(SQLModel, table=True):
    """Denormalized reference metadata captured during import.

    Stores outbound references for a source ReportVersion, including basic
    fields for the referenced item even if it does not exist as a ReportVersion
    in the database.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    source_version_id: int = Field(foreign_key="reportversion.id", index=True)
    ref_doc_number: Optional[str] = Field(default=None, index=True)
    ref_version: Optional[str] = Field(default=None, index=True)
    ref_title: Optional[str] = Field(default=None)
    ref_author: Optional[str] = Field(default=None)
    ref_issued_date: Optional[date] = Field(default=None)
    is_external: bool = Field(default=False, index=True)
