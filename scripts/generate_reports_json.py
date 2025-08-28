import argparse
import json
import os
import random
import string
from datetime import date, timedelta
from pathlib import Path


WORDS = [
    "Systems", "Scaling", "Indexing", "Search", "Analytics", "Pipeline",
    "Architecture", "Design", "Monitoring", "Security", "Privacy", "Metrics",
    "Optimization", "Inference", "Catalog", "Knowledge", "Graph", "Storage",
    "Distributed", "Service", "Gateway", "Resolver", "Ingestion", "Quality",
]

FIRST_NAMES = [
    "Alex", "Bailey", "Casey", "Dana", "Emery", "Flynn", "Gray", "Harper",
    "Indra", "Jules", "Kai", "Logan", "Morgan", "Noa", "Owen", "Parker",
    "Quinn", "Riley", "Sawyer", "Taylor", "Uma", "Val", "Winter", "Xen",
    "Yuri", "Zee",
]

LAST_NAMES = [
    "Smith", "Lee", "Patel", "García", "Johnson", "Chen", "Nguyen", "Khan",
    "Kim", "Brown", "Williams", "Martinez", "Davis", "Lopez", "Wilson",
    "Anderson", "Thomas", "Jackson", "White", "Harris",
]


def random_doc_number(existing: set[str]) -> str:
    while True:
        digits = ''.join(random.choices(string.digits, k=10))
        doc = f"EDNS_{digits}"
        if doc not in existing:
            existing.add(doc)
            return doc


def random_title() -> str:
    parts = random.sample(WORDS, k=random.randint(2, 4))
    return " ".join(parts)


def random_author() -> str:
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def random_date(start_year: int = 2015, end_year: int = date.today().year) -> str:
    start = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    delta_days = (end - start).days
    dt = start + timedelta(days=random.randint(0, delta_days))
    return dt.isoformat()


def build_dataset(n: int, external_ref_ratio: float = 0.0) -> list[dict]:
    """Generate n reports as a DAG: later docs may cite earlier ones.

    references are strings referencing other `doc_number`s. Optionally inject a
    small number of external refs (non-EDNS) by ratio, but default is 0.
    """
    rng_docs: list[dict] = []
    seen_docs: set[str] = set()

    for i in range(n):
        doc_number = random_doc_number(seen_docs)
        report = {
            "doc_number": doc_number,
            "title": random_title(),
            "author": random_author(),
            "issued_date": random_date(),
            "version": random.randint(1, 5),
            "references": [],  # filled after creation
        }

        # Choose references only from prior docs to avoid cycles
        prior = [d["doc_number"] for d in rng_docs]
        if prior:
            k = random.randint(0, min(5, len(prior)))
            report["references"] = random.sample(prior, k=k)

        # Optionally sprinkle in a few external refs
        if external_ref_ratio > 0 and random.random() < external_ref_ratio:
            ext_count = random.randint(1, 2)
            for _ in range(ext_count):
                report["references"].append(
                    random.choice([
                        f"URL:https://example.com/{random.randint(1000,9999)}",
                        f"STD:ISO-{random.choice([9001, 27001, 25010])}",
                        f"DOI:10.1000/{random.randint(100000,999999)}",
                    ])
                )

        rng_docs.append(report)

    return rng_docs


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic EDNS report JSON")
    parser.add_argument("-n", "--count", type=int, default=30, help="Number of reports")
    parser.add_argument("-o", "--out", type=Path, default=Path("data/reports.json"), help="Output file path")
    parser.add_argument("--external-ratio", type=float, default=0.0, help="Ratio [0..1] to include external refs")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    reports = build_dataset(args.count, external_ref_ratio=args.external_ratio)

    # Ensure directory exists
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2)

    print(f"Wrote {len(reports)} reports to {args.out}")


if __name__ == "__main__":
    main()

