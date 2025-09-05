import argparse
import json
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

from sqlmodel import Session

from app.db import init_db, get_engine_for
from app.models import Report, ReportVersion, VersionReference
from app.services.importer import import_reports as import_reports_service


def parse_date(s: str) -> date:
    # Expect YYYY-MM-DD
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def load_reports(path: Path) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def import_reports(path: Path, truncate: bool = False, db: Optional[str] = None) -> None:
    init_db(db=db)
    reports = load_reports(path)
    eng = get_engine_for(db)
    with Session(eng) as session:
        papers, refs = import_reports_service(reports, session=session, truncate=truncate)
        print(f"Imported {papers} versions and {refs} references from {path}")


def main():
    parser = argparse.ArgumentParser(description="Import EDNS reports JSON into the database")
    parser.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"), help="Input JSON file")
    parser.add_argument("--truncate", action="store_true", help="Delete all existing papers and references before import")
    parser.add_argument("--db", type=str, default=None, help="Target DB name (e.g., sample_data, smr_data)")
    args = parser.parse_args()

    import_reports(args.input, truncate=args.truncate, db=args.db)


if __name__ == "__main__":
    main()
