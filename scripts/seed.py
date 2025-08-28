from app.db import engine, init_db
from app.models import Paper, PaperReference
from sqlmodel import Session, select


def seed():
    init_db()
    with Session(engine) as session:
        # Avoid duplicate seeding
        count = session.exec(select(Paper)).all()
        if count:
            print("Database already has data; skipping seed.")
            return

        p1 = Paper(title="Foundations of Internal Search", authors="A. Smith", year=2020)
        p2 = Paper(title="Indexing Strategies", authors="B. Lee", year=2021)
        p3 = Paper(title="Entity Resolution at Scale", authors="C. Patel", year=2019)
        p4 = Paper(title="Relevance Feedback Systems", authors="D. Chen", year=2022)

        session.add_all([p1, p2, p3, p4])
        session.commit()
        session.refresh(p1); session.refresh(p2); session.refresh(p3); session.refresh(p4)

        refs = [
            PaperReference(source_id=p2.id, target_id=p1.id),
            PaperReference(source_id=p3.id, target_id=p1.id),
            PaperReference(source_id=p4.id, target_id=p2.id),
            PaperReference(source_id=p4.id, target_id=p3.id),
        ]
        session.add_all(refs)
        session.commit()

        print("Seeded sample papers and references.")


if __name__ == "__main__":
    seed()

