"""
convert_chunks.py — Chunk Output Adapter
-------------------------------------------
Bridges the preprocessing module output to the retrieval module input.

Input  : output/processed_chunks.json   (nested JSON: documents -> chunks)
Output : dataset/processed/judgment_chunks.jsonl (flat JSONL: one chunk per line)

Field mapping applied:
    document_id        -> doc_id
    metadata.chunk_index -> chunk_number
    metadata.source    -> pdf_filename
    metadata.case_name -> case_name
    doc.case_number    -> case_number
    chunk.text/chunk_text -> chunk_text

Run:
    python convert_chunks.py
    python convert_chunks.py --input custom.json --output custom.jsonl --limit 100
"""

import os
import json
import argparse

DEFAULT_INPUT  = os.path.join("output", "processed_chunks.json")
DEFAULT_OUTPUT = os.path.join("dataset", "processed", "judgment_chunks.jsonl")


def convert(input_file: str = DEFAULT_INPUT,
            output_file: str = DEFAULT_OUTPUT,
            limit: int = None) -> int:
    """
    Convert the nested chunk JSON into flat JSONL records.

    Returns the number of chunk records written.
    """
    if not os.path.exists(input_file):
        raise FileNotFoundError(
            f"Input not found: {input_file}\n"
            "Run the preprocessing pipeline first:  python main.py"
        )

    print(f"Reading: {input_file}")
    with open(input_file, "r", encoding="utf-8-sig") as f:
        documents = json.load(f)

    if limit:
        documents = documents[:limit]

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)

    total      = 0
    doc_count  = 0
    skipped    = 0

    with open(output_file, "w", encoding="utf-8") as out:
        for document in documents:
            doc_id = document.get("document_id") or document.get("doc_id") or f"doc_{doc_count + 1}"

            chunks = document.get("chunks", [])
            if not chunks:
                skipped += 1
                continue

            for chunk in chunks:
                metadata = chunk.get("metadata", {}) or {}

                record = {
                    "doc_id"         : doc_id,
                    "chunk_id"       : chunk.get("chunk_id", f"{doc_id}_chunk_{metadata.get('chunk_index', total + 1)}"),
                    "chunk_number"   : metadata.get("chunk_index"),
                    "case_number"    : metadata.get("case_number") or document.get("case_number"),
                    "case_name"      : metadata.get("case_name"),
                    "court"          : metadata.get("court") or document.get("court"),
                    "court_name"     : metadata.get("court_name") or document.get("court_name"),
                    "judgment_date"  : metadata.get("judgment_date"),
                    "pdf_filename"   : metadata.get("source") or metadata.get("pdf_filename"),
                    "citation"       : metadata.get("citation"),
                    "judges"         : metadata.get("judges"),
                    "disposal_nature": metadata.get("disposal_nature"),
                    "chunk_text"     : chunk.get("chunk_text") or chunk.get("text") or "",
                }

                if not record["chunk_text"].strip():
                    skipped += 1
                    continue

                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                total += 1

            doc_count += 1

    print(f"Documents converted : {doc_count:,}")
    print(f"Chunk records       : {total:,}")
    if skipped:
        print(f"Skipped (empty)     : {skipped:,}")
    print(f"Output written      : {output_file}")
    return total


def main():
    parser = argparse.ArgumentParser(description="Convert chunk JSON to flat JSONL")
    parser.add_argument("--input",  default=DEFAULT_INPUT,  help="Nested chunks JSON file")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Flat JSONL output file")
    parser.add_argument("--limit", type=int, default=None,  help="Convert only the first N documents")
    args = parser.parse_args()

    convert(args.input, args.output, args.limit)


if __name__ == "__main__":
    main()
