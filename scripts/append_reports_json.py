import argparse
import json
import random
from pathlib import Path
from typing import List, Tuple, Optional

from scripts.generate_reports_json import (
    random_doc_number,
    random_title,
    random_author,
    random_date,
    make_exec_summary,
)


def load(path: Path) -> List[dict]:
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def append_reports(path: Path, count: int, external_ratio: float = 0.0, seed: Optional[int] = None) -> int:
    if seed is not None:
        random.seed(seed)
    data = load(path)

    # Track existing doc_numbers to avoid collisions
    existing_docs = {item.get("doc_number") for item in data if item.get("doc_number")}

    # Pool of available (doc_number, version) for references, growing as we add
    # Also build a lookup to enrich reference metadata
    prior: List[Tuple[str, str]] = []
    lookup = {}
    for item in data:
        dn = item.get("doc_number")
        ver = str(item.get("version") or "1.0")
        if dn:
            prior.append((dn, ver))
            lookup[(dn, ver)] = {
                "title": item.get("title"),
                "author": item.get("author"),
                "issued_date": item.get("issued_date"),
            }

    new_items: List[dict] = []
    for _ in range(count):
        dn = random_doc_number(existing_docs)
        title = random_title()
        author = random_author()
        issued = random_date()
        # Versions: mostly issued X.0, some drafts X.Y
        major = random.randint(1, 3)
        if random.random() < 0.8:
            version = f"{major}.0"
        else:
            minor = random.randint(1, 5)
            version = f"{major}.{minor}"
        refs: List[dict] = []
        if prior:
            k = random.randint(0, min(5, len(prior)))
            picks = random.sample(prior, k=k)
            for d, v in picks:
                meta = lookup.get((d, v), {})
                refs.append({
                    "doc_number": d,
                    "version": v,
                    "title": meta.get("title"),
                    "author": meta.get("author"),
                    "issued_date": meta.get("issued_date"),
                })
        # optionally add a couple external refs
        if external_ratio > 0 and random.random() < external_ratio:
            for _ in range(random.randint(1, 2)):
                refs.append({"external": f"URL:https://example.com/{random.randint(1000,9999)}"})

        item = {
            "doc_number": dn,
            "title": title,
            "author": author,
            "issued_date": issued,
            "version": version,
            "summary": make_exec_summary(title, author, issued, version),
            "references": refs,
        }
        new_items.append(item)
        prior.append((dn, version))
        lookup[(dn, version)] = {
            "title": title,
            "author": author,
            "issued_date": issued,
        }

    data.extend(new_items)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return len(new_items)


def main():
    ap = argparse.ArgumentParser(description="Append synthetic reports to an existing JSON dataset")
    ap.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"))
    ap.add_argument("-n", "--count", type=int, default=50)
    ap.add_argument("--external-ratio", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    added = append_reports(args.input, args.count, args.external_ratio, args.seed)
    print(f"Appended {added} reports to {args.input}")


if __name__ == "__main__":
    main()
