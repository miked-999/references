import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import urllib.request
import urllib.error

from scripts.utils.text_extract import (
    find_references_section,
    iter_files,
    join_pages,
    load_docx_text,
    load_pdf_text,
)


def call_ollama_generate(model: str, prompt: str, json_mode: bool = True, host: str = "http://localhost:11434", timeout_secs: int = 600) -> str:
    url = f"{host}/api/generate"
    body = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    if json_mode:
        body["format"] = "json"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout_secs) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            # Ollama returns { response: "..." }
            return payload.get("response", "")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Failed to call Ollama at {url}: {e}")


SCHEMA_HINT = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "index": {"type": ["integer", "null"]},
            "raw": {"type": "string"},
            "primary_id": {"type": ["string", "null"]},
            "alt_ids": {"type": "array", "items": {"type": "string"}},
            "title": {"type": ["string", "null"]},
            "version": {"type": ["string", "null"]},
            "issue": {"type": ["string", "null"]},
            "date_text": {"type": ["string", "null"]},
        },
        "required": ["raw"],
        "additionalProperties": False,
    },
}


def make_prompt(file_name: str, refs_text: str) -> str:
    example = (
        "You are extracting bibliographic references from a technical report.\n"
        "Given the REFERENCES section text, find each numbered reference item and extract fields.\n"
        "Return a pure JSON array, no commentary. Each item: {\n"
        "  index: number|null,\n"
        "  raw: string (the full item text),\n"
        "  primary_id: string|null (e.g. 'RR-SMR-...'),\n"
        "  alt_ids: string[] (alternative ids),\n"
        "  title: string|null,\n"
        "  version: string|null (e.g. '2.0.3' or 'v2.0'),\n"
        "  issue: string|null (e.g. '3'),\n"
        "  date_text: string|null (month and year if present).\n"
        "}\n"
        "Only output a valid JSON array. No prose, no code fences.\n"
    )
    return f"{example}\nFILE: {file_name}\nREFERENCES:\n{refs_text}\n"


def extract_from_file(path: Path, model: str, host: str) -> Dict:
    warnings: List[str] = []

    if path.suffix.lower() == ".pdf":
        pages = load_pdf_text(path)
        lines = join_pages(pages)
    elif path.suffix.lower() == ".docx":
        lines = load_docx_text(path)
    else:
        return {
            "file": str(path),
            "method": "ollama",
            "error": f"Unsupported file type: {path.suffix}",
        }

    idx, tail, warns = find_references_section(lines)
    warnings.extend(warns)
    if idx is None:
        return {
            "file": str(path),
            "method": "ollama",
            "warnings": warnings,
            "references": [],
        }

    # Prepare the text as contiguous paragraphs for the LLM
    # Group as numbered items like the original
    from scripts.utils.ref_parse import group_numbered_items
    items = group_numbered_items(tail)
    refs_text = "\n".join(
        [f"{i if i is not None else ''} {body}".strip() for (i, body) in items]
    )
    prompt = make_prompt(path.name, refs_text)
    try:
        # Some models may not respect json mode; fall back to raw with JSON substring extraction
        try:
            response = call_ollama_generate(model=model, prompt=prompt, json_mode=True, host=host)
            parsed = json.loads(response)
        except Exception:
            response = call_ollama_generate(model=model, prompt=prompt, json_mode=False, host=host)
            try:
                parsed = json.loads(response)
            except Exception:
                # Extract the first JSON array substring
                import re
                m = re.search(r"\[[\s\S]*\]", response)
                if not m:
                    raise ValueError("No JSON array found in response")
                parsed = json.loads(m.group(0))
    except Exception as e:
        warnings.append(f"LLM call failed or JSON parse error: {e}")
        parsed = []

    return {
        "file": str(path),
        "method": "ollama",
        "warnings": warnings,
        "references": parsed,
    }


def main():
    parser = argparse.ArgumentParser(description="Extract references using a local Ollama model")
    parser.add_argument("input", type=Path, help="PDF/DOCX file or directory to scan")
    parser.add_argument("-m", "--model", default="llama3.1", help="Ollama model name")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama host base URL")
    parser.add_argument("-o", "--out", type=Path, default=None, help="Write JSON to file")
    args = parser.parse_args()

    results: List[Dict] = []
    for p in iter_files(args.input):
        try:
            results.append(extract_from_file(p, model=args.model, host=args.host))
        except Exception as e:
            results.append({"file": str(p), "method": "ollama", "error": str(e)})

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
    else:
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

