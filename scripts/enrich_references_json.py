import argparse
import json
from pathlib import Path
from typing import Dict, Tuple


def enrich(path: Path) -> int:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Build lookup map for title/author/issued_date by (doc_number, version)
    lookup: Dict[Tuple[str, str], dict] = {}
    for item in data:
        dn = item.get("doc_number")
        ver = str(item.get("version") or "1.0")
        if dn:
            lookup[(dn, ver)] = {
                "title": item.get("title"),
                "author": item.get("author"),
                "issued_date": item.get("issued_date"),
            }

    changed = 0
    for item in data:
        new_refs = []
        for ref in item.get("references") or []:
            if isinstance(ref, dict) and ref.get("external"):
                new_refs.append(ref)
                continue
            if isinstance(ref, dict):
                dn = ref.get("doc_number") or ref.get("doc")
                ver = str(ref.get("version") or "1.0")
            elif isinstance(ref, str):
                dn, ver = ref, None
            else:
                new_refs.append(ref)
                continue

            meta = lookup.get((dn, ver)) if (dn and ver) else None
            if meta:
                full = {"doc_number": dn, "version": ver,
                        "title": meta.get("title"),
                        "author": meta.get("author"),
                        "issued_date": meta.get("issued_date")}
                if ref != full:
                    changed += 1
                new_refs.append(full)
            else:
                # Keep minimal info if we cannot enrich
                base = {"doc_number": dn}
                if ver:
                    base["version"] = ver
                new_refs.append(base)
        item["references"] = new_refs

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return changed


def main():
    ap = argparse.ArgumentParser(description="Enrich references with title/author/issued_date in JSON dataset")
    ap.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"))
    args = ap.parse_args()
    changed = enrich(args.input)
    print(f"Enriched {changed} references in {args.input}")


if __name__ == "__main__":
    main()

