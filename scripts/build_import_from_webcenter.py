"""Build importer-ready JSON from WebCenter staged JSONL.

Consumes the JSONL written by scripts.pipeline_webcenter_extract and produces
an array suitable for scripts.import_reports_json / importer service.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


def read_jsonl(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def build(records: Iterable[dict]) -> List[dict]:
    out: List[dict] = []
    seen: Set[Tuple[str, str]] = set()

    def add_record(doc: str, version: str, title: Optional[str], issued_date: Optional[str], summary: Optional[str]) -> None:
        key = (doc, version)
        if key in seen:
            return
        seen.add(key)
        out.append({
            "doc_number": doc,
            "title": title,
            "author": None,
            "issued_date": issued_date,
            "version": version,
            "summary": summary,
            "references": [],
        })

    for row in records:
        meta = row.get("meta") or {}
        src_doc = meta.get("doc_number")
        if not src_doc:
            # Skip items without a clear doc number; option: derive from source.doc_id
            continue
        src_ver = meta.get("version") or "1.0"
        src_title = meta.get("title")
        src_issued = meta.get("issued_date")
        add_record(src_doc, src_ver, title=src_title, issued_date=src_issued, summary=None)

        # Targets from extracted references
        targets: List[dict] = []
        for r in row.get("references", []) or []:
            pid = r.get("primary_id")
            if not pid:
                continue
            tgt_doc = str(pid)
            tgt_ver = "1.0"
            targets.append({"doc_number": tgt_doc, "version": tgt_ver})
            # Ensure a stub for the target
            add_record(tgt_doc, tgt_ver, title=r.get("title"), issued_date=None, summary=None)

        # Attach refs to source
        for rec in out:
            if rec["doc_number"] == src_doc and rec["version"] == src_ver:
                seen_t = set()
                uniq = []
                for t in targets:
                    k = (t["doc_number"], t["version"])
                    if k in seen_t:
                        continue
                    seen_t.add(k)
                    uniq.append(t)
                rec["references"] = uniq
                break

    return out


def main():
    ap = argparse.ArgumentParser(description="Build importer JSON from WebCenter staged JSONL")
    ap.add_argument("-i", "--input", type=Path, required=True, help="Input JSONL from pipeline_webcenter_extract")
    ap.add_argument("-o", "--out", type=Path, default=Path("data/webcenter/import.json"), help="Output JSON path")
    args = ap.parse_args()

    dataset = build(read_jsonl(args.input))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    print(f"Wrote {len(dataset)} records to {args.out}")


if __name__ == "__main__":
    main()

