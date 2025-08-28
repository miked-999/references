"""Admin endpoints (bulk import via JSON upload)."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from app.db import get_session
from app.services.importer import import_reports
import json


router = APIRouter(prefix="/api", tags=["admin"])


@router.post("/import")
async def import_reports_api(
    file: UploadFile = File(...),
    truncate: bool = False,
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    if not file.filename or not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Please upload a .json file")
    try:
        raw = await file.read()
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON must be a list of report objects")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")

    papers, refs = import_reports(data, session=session, truncate=truncate)
    return {"imported_papers": papers, "imported_references": refs}
