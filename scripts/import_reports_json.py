import argparse
import json
from datetime import date
from pathlib import Path
from typing import Dict, List

from sqlmodel import Session, select

from app.db import engine, init_db
from app.models import Report, ReportVersion, VersionReference
from app.services.importer import import_reports as import_reports_service


def parse_date(s: str) -> date:
    # Expect YYYY-MM-DD
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def load_reports(path: Path) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def import_reports(path: Path, truncate: bool = False) -> None:
    init_db()
    reports = load_reports(path)
    with Session(engine) as session:
        papers, refs = import_reports_service(reports, session=session, truncate=truncate)
        print(f"Imported {papers} versions and {refs} references from {path}")


def main():
    parser = argparse.ArgumentParser(description="Import EDNS reports JSON into the database")
    parser.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"), help="Input JSON file")
    parser.add_argument("--truncate", action="store_true", help="Delete all existing papers and references before import")
    args = parser.parse_args()

    import_reports(args.input, truncate=args.truncate)


if __name__ == "__main__":
    main()
