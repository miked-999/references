import argparse
import json
from datetime import date
from pathlib import Path
from typing import Dict, List

from sqlmodel import Session, select

from app.db import engine, init_db
from app.models import Paper, PaperReference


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
        if truncate:
            # Simple truncation order for FK constraints
            session.exec(select(PaperReference))
            session.query(PaperReference).delete()
            session.query(Paper).delete()
            session.commit()

        # First pass: upsert papers
        doc_to_paper: Dict[str, Paper] = {}
        for r in reports:
            doc = r.get("doc_number")
            title = r.get("title")
            author = r.get("author")
            issued = r.get("issued_date")
            version = r.get("version")
            year = None
            issued_date_val = None
            if issued:
                try:
                    issued_date_val = parse_date(issued)
                    year = issued_date_val.year
                except Exception:
                    # Fallback: try first 4 chars
                    try:
                        year = int(str(issued)[:4])
                    except Exception:
                        year = None

            existing = session.exec(select(Paper).where(Paper.doc_number == doc)).first()
            if existing:
                existing.title = title
                existing.authors = author
                existing.issued_date = issued_date_val
                existing.version = version
                existing.year = year
                session.add(existing)
                paper = existing
            else:
                paper = Paper(
                    doc_number=doc,
                    title=title,
                    authors=author,
                    issued_date=issued_date_val,
                    version=version,
                    year=year,
                )
                session.add(paper)
            session.commit()
            session.refresh(paper)
            doc_to_paper[doc] = paper

        # Second pass: references
        # Clean existing references to avoid duplicates (optional)
        session.query(PaperReference).delete()
        session.commit()

        refs_added = 0
        for r in reports:
            source_doc = r.get("doc_number")
            src_paper = doc_to_paper.get(source_doc)
            if not src_paper:
                continue
            for ref in r.get("references", []):
                # Skip external refs (non-EDNS_ pattern) by default
                if not isinstance(ref, str) or not ref.startswith("EDNS_"):
                    continue
                tgt_paper = doc_to_paper.get(ref)
                if not tgt_paper:
                    # Reference to unknown doc; skip
                    continue
                if src_paper.id == tgt_paper.id:
                    continue
                session.add(PaperReference(source_id=src_paper.id, target_id=tgt_paper.id))
                refs_added += 1
        session.commit()
        print(f"Imported {len(doc_to_paper)} papers and {refs_added} references from {path}")


def main():
    parser = argparse.ArgumentParser(description="Import EDNS reports JSON into the database")
    parser.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"), help="Input JSON file")
    parser.add_argument("--truncate", action="store_true", help="Delete all existing papers and references before import")
    args = parser.parse_args()

    import_reports(args.input, truncate=args.truncate)


if __name__ == "__main__":
    main()

