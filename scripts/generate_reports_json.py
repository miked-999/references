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


def make_exec_summary(title: str, author: str, issued: str, version: str) -> str:
    topics = [
        "scalability and reliability",
        "cost efficiency and throughput",
        "governance, privacy, and security",
        "developer productivity and operability",
        "data quality and lineage",
        "latency, availability, and SLAs",
        "architecture trade-offs and best practices",
        "risk mitigation and compliance considerations",
        "adoption strategy and roadmap",
        "performance tuning and benchmarking",
    ]
    aims = [
        "summarizes the business context and technical motivations",
        "defines clear objectives and success metrics",
        "outlines constraints, assumptions, and scope",
        "highlights key stakeholder needs and risks",
        "maps dependencies and integration points",
    ]
    methods = [
        "a literature and prior-art review",
        "experiments and controlled benchmarks",
        "pilot deployments and A/B tests",
        "architecture spikes and design prototypes",
        "subject-matter interviews and surveys",
    ]
    findings = [
        "demonstrates measurable improvements with trade-offs",
        "identifies bottlenecks and proposes mitigations",
        "compares alternatives and recommends a path forward",
        "quantifies impact on reliability, cost, and time-to-delivery",
        "details residual risks and gating criteria",
    ]
    recs = [
        "phased rollout with guardrails",
        "targeted optimizations and monitoring",
        "reference implementation and enablement plan",
        "governance updates and clear ownership",
        "budgeting, resourcing, and milestone tracking",
    ]

    import random
    t1, t2 = random.sample(topics, 2)
    a1 = random.choice(aims)
    m1 = random.choice(methods)
    f1 = random.choice(findings)
    r1 = random.choice(recs)

    s1 = f"This executive summary provides an overview of '{title}', authored by {author} and issued on {issued} (version {version})."
    s2 = f"It focuses on {t1} and {t2}, and {a1}."
    s3 = f"The analysis draws on {m1}, presenting evidence and rationale relevant to our environment."
    s4 = f"The evaluation {f1}, with implications for teams across the organization."
    s5 = f"We recommend {r1}, accompanied by clear next steps and success metrics."
    return " ".join([s1, s2, s3, s4, s5])


def build_dataset(n: int, external_ref_ratio: float = 0.0) -> list[dict]:
    """Generate n reports as a DAG: later docs may cite earlier ones.

    references are strings referencing other `doc_number`s. Optionally inject a
    small number of external refs (non-EDNS) by ratio, but default is 0.
    """
    rng_docs: list[dict] = []
    seen_docs: set[str] = set()

    for i in range(n):
        doc_number = random_doc_number(seen_docs)
        # Build core fields first so the summary can reference them
        title = random_title()
        author = random_author()
        issued = random_date()
        # Versions: mostly issued (X.0), some draft (X.Y)
        major = random.randint(1, 3)
        if random.random() < 0.8:
            version = f"{major}.0"
        else:
            minor = random.randint(1, 5)
            version = f"{major}.{minor}"

        report = {
            "doc_number": doc_number,
            "title": title,
            "author": author,
            "issued_date": issued,
            "version": version,
            "summary": make_exec_summary(title, author, issued, version),
            "references": [],  # filled after creation
        }

        # Choose references only from prior docs to avoid cycles
        prior = [(d["doc_number"], d["version"]) for d in rng_docs]
        if prior:
            k = random.randint(0, min(5, len(prior)))
            picked = random.sample(prior, k=k)
            # Build rich reference objects including key metadata
            lookup = {(d["doc_number"], d["version"]): d for d in rng_docs}
            rich_refs = []
            for (dn, ver) in picked:
                target = lookup.get((dn, ver))
                if not target:
                    continue
                rich_refs.append({
                    "doc_number": dn,
                    "version": ver,
                    "title": target.get("title"),
                    "author": target.get("author"),
                    "issued_date": target.get("issued_date"),
                })
            report["references"] = rich_refs

        # Optionally sprinkle in a few external refs
        if external_ref_ratio > 0 and random.random() < external_ref_ratio:
            ext_count = random.randint(1, 2)
            for _ in range(ext_count):
                report["references"].append(
                    random.choice([
                        {"external": f"URL:https://example.com/{random.randint(1000,9999)}"},
                        {"external": f"STD:ISO-{random.choice([9001, 27001, 25010])}"},
                        {"external": f"DOI:10.1000/{random.randint(100000,999999)}"},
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
