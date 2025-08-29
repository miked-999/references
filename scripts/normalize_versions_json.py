import argparse
import json
from pathlib import Path
from typing import Optional, Tuple


def normalize_version(v: Optional[object]) -> str:
    if v is None:
        return "1.0"
    if isinstance(v, int):
        return f"{v}.0"
    if isinstance(v, float):
        return f"{v:.1f}"
    s = str(v).strip()
    if s.isdigit():
        return f"{s}.0"
    try:
        major, minor = s.split(".")
        return f"{int(major)}.{int(minor)}"
    except Exception:
        return "1.0"


def normalize_file(path: Path) -> int:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    changed = 0
    for item in data:
        nv = normalize_version(item.get("version"))
        if item.get("version") != nv:
            item["version"] = nv
            changed += 1
        refs = item.get("references") or []
        for ref in refs:
            if isinstance(ref, dict) and "version" in ref:
                rv = normalize_version(ref.get("version"))
                if ref.get("version") != rv:
                    ref["version"] = rv
                    changed += 1
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return changed


def main():
    ap = argparse.ArgumentParser(description="Normalize report versions in JSON to 'X.Y' strings")
    ap.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"))
    args = ap.parse_args()
    changed = normalize_file(args.input)
    print(f"Normalized {changed} version fields in {args.input}")


if __name__ == "__main__":
    main()

