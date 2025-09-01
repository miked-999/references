import argparse
import json
import random
from pathlib import Path
from typing import List, Tuple, Optional

from scripts.generate_reports_json import random_doc_number, random_author, random_title, random_date


def load(path: Path) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save(path: Path, data: List[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def inject_missing(path: Path, count: int, seed: Optional[int] = None) -> Tuple[int, int]:
    if seed is not None:
        random.seed(seed)
    data = load(path)

    # Track existing doc_numbers so we can generate new (missing) ones
    existing_docs = {item.get("doc_number") for item in data if item.get("doc_number")}

    # Choose random source items to attach missing refs to
    sources = [i for i in range(len(data))]
    random.shuffle(sources)
    sources = sources[: max(1, min(count, len(sources)))]

    injected = 0
    for idx in sources:
        src = data[idx]
        refs = list(src.get("references") or [])
        # Add 1–2 missing refs per selected source
        for _ in range(random.randint(1, 2)):
            miss_doc = random_doc_number(existing_docs)
            # Pick mostly issued, sometimes draft
            major = random.randint(1, 3)
            if random.random() < 0.7:
                ver = f"{major}.0"
            else:
                ver = f"{major}.{random.randint(1,5)}"
            refs.append(
                {
                    "doc_number": miss_doc,
                    "version": ver,
                    "title": random_title(),
                    "author": random_author(),
                    "issued_date": random_date(),
                }
            )
            injected += 1
        src["references"] = refs

    save(path, data)
    return len(sources), injected


def main():
    ap = argparse.ArgumentParser(description="Inject missing (non-existent) reference entries into reports JSON")
    ap.add_argument("-i", "--input", type=Path, default=Path("data/reports.json"))
    ap.add_argument("-n", "--count", type=int, default=20, help="Number of source reports to augment")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    srcs, injected = inject_missing(args.input, args.count, args.seed)
    print(f"Injected {injected} missing references across {srcs} source reports in {args.input}")


if __name__ == "__main__":
    main()
