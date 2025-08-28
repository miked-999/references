import argparse
import json
from pathlib import Path
from typing import List, Optional

from scripts.generate_reports_json import make_exec_summary


def update(path: Path, inplace: bool = True, out: Optional[Path] = None) -> int:
    data: List[dict]
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data:
        title = item.get("title") or "Untitled"
        author = item.get("author") or "Unknown"
        issued = item.get("issued_date") or "Unknown date"
        version = item.get("version") or 1
        item["summary"] = make_exec_summary(title, author, issued, version)

    target = path if inplace or not out else out
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return len(data)


def main():
    ap = argparse.ArgumentParser(description="Regenerate executive-style summaries for an existing reports.json")
    ap.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"))
    ap.add_argument("-o", "--out", type=Path, default=None)
    args = ap.parse_args()
    count = update(args.input, inplace=(args.out is None), out=args.out)
    print(f"Updated summaries for {count} reports in {args.out or args.input}")


if __name__ == "__main__":
    main()
