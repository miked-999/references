"""Oracle WebCenter client stub.

This module defines a lightweight interface to list and fetch documents and
their metadata from Oracle WebCenter. It is intentionally implementation-
agnostic so you can drop in the actual API calls and auth later.

Intended usage:
    client = OracleWebCenterClient(base_url=..., auth=...)
    for doc in client.list_documents(since=..., limit=...):
        meta = client.get_metadata(doc.doc_id)
        content = client.get_file_bytes(doc.doc_id)

For local/demo runs, prefer using the pipeline's --demo-dir option.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional, Dict, Any


@dataclass
class DocMeta:
    doc_id: str
    title: Optional[str] = None
    version: Optional[str] = None
    issued_date: Optional[str] = None  # YYYY-MM-DD if known
    extra: Dict[str, Any] = None


class OracleWebCenterClient:
    """Stub client; replace the internals with real WebCenter API calls."""

    def __init__(self, base_url: str | None = None, auth: Any | None = None):
        self.base_url = base_url
        self.auth = auth

    def list_documents(self, since: Optional[datetime] = None, limit: Optional[int] = None) -> Iterable[DocMeta]:
        """Yield DocMeta entries. Replace with actual listing logic.

        For now, this is a stub that yields nothing. Use the pipeline's
        --demo-dir option to drive extraction from local files.
        """
        if False:  # pragma: no cover - placeholder to keep generator nature
            yield DocMeta(doc_id="")

    def get_metadata(self, doc_id: str) -> DocMeta:
        """Return metadata for the given document ID (stub)."""
        raise NotImplementedError("Implement get_metadata with WebCenter API")

    def get_file_bytes(self, doc_id: str) -> bytes:
        """Return raw file bytes for the given document ID (stub)."""
        raise NotImplementedError("Implement get_file_bytes with WebCenter API")

