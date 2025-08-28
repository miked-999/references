from app.db import engine, init_db
from sqlmodel import Session
from scripts.generate_reports_json import build_dataset
from app.services.importer import import_reports


def seed(count: int = 20) -> None:
    init_db()
    data = build_dataset(count)
    with Session(engine) as session:
        papers, refs = import_reports(data, session=session, truncate=True)
        print(f"Seeded {papers} versions and {refs} references.")


if __name__ == "__main__":
    seed()
