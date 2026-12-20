"""
main.py — Judicial Judgment Agent Pipeline
--------------------------------------------
Connects all preprocessing modules into a single pipeline:

  Step 1 : Load dataset          (pdf_extraction.py)
  Step 2 : Clean text            (text_cleaning.py)
  Step 3 : Paragraph chunking    (chunking.py)
  Step 4 : Add chunk overlap     (chunking.py)
  Step 5 : Attach metadata       (metadata.py)
  Step 6 : Save JSON output

Input  : dataset/processed/cleaned_judgments.jsonl
Output : output/processed_chunks.json

Usage:
  python main.py
  python main.py --limit 100       # Process only the first 100 judgments
  python main.py --chunk-size 300  # Use a custom chunk size
  python main.py --overlap 30      # Use a custom overlap size
"""

import os
import sys
import json
import argparse
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preprocessing.pdf_extraction import load_extracted_judgments
from preprocessing.text_cleaning  import clean_text
from preprocessing.chunking       import paragraph_chunking, add_overlap
from preprocessing.metadata       import create_metadata

# ─────────────────────────────────────────────
#  Configuration
# ─────────────────────────────────────────────
INPUT_FILE  = r"dataset\processed\cleaned_judgments.jsonl"
OUTPUT_DIR  = "output"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "processed_chunks.json")

CHUNK_SIZE    = 500   # maximum words per chunk
OVERLAP_WORDS = 50    # words carried over from the previous chunk


# ─────────────────────────────────────────────
#  Pipeline
# ─────────────────────────────────────────────

def process_judgments(limit: int = None,
                      chunk_size: int = CHUNK_SIZE,
                      overlap_words: int = OVERLAP_WORDS) -> list[dict]:
    """
    Run the full preprocessing pipeline and save the output.

    Steps: load -> clean -> chunk -> overlap -> metadata -> save.

    Args:
        limit        : Number of judgments to process. None processes all.
        chunk_size   : Maximum words per chunk.
        overlap_words: Words to carry over from the previous chunk.

    Returns:
        List of processed document dicts (also written to OUTPUT_FILE).
    """
    start_time = time.time()

    # Step 1: Load dataset
    print(f"\n{'=' * 55}")
    print("  JUDICIAL JUDGMENT AGENT — PIPELINE")
    print(f"{'=' * 55}")
    print(f"\n[1] Loading dataset...")
    print(f"    Source : {INPUT_FILE}")

    judgments = load_extracted_judgments(INPUT_FILE, limit=limit)
    total     = len(judgments)
    print(f"    Loaded : {total:,} judgments")

    final_output = []
    total_chunks = 0

    print(f"\n[2] Processing {total:,} judgments...\n")

    for idx, document in enumerate(judgments, start=1):
        doc_id = document.get("doc_id", f"doc_{idx}")
        print(f"    Processing: {doc_id}")

        # Print a progress summary every 500 records.
        if idx % 500 == 0:
            pct = idx / total * 100
            print(f"\n    [{idx:>5} / {total}]  {pct:.1f}%  —  chunks so far: {total_chunks:,}\n")

        # Step 2: Clean text
        raw_text     = document.get("judgment_text", "")
        cleaned_text = clean_text(raw_text)

        # Step 3: Paragraph chunking
        chunks = paragraph_chunking(cleaned_text, chunk_size=chunk_size)
        if not chunks:
            continue   # Skip documents with no extractable text.

        # Step 4: Add overlap
        chunks = add_overlap(chunks, overlap_words=overlap_words)

        # Step 5: Attach metadata
        document_chunks = []
        for index, chunk_text in enumerate(chunks, start=1):
            chunk_id = f"{document.get('doc_id', f'doc_{idx}')}_chunk_{index}"
            metadata = create_metadata(
                document     = document,
                chunk_id     = chunk_id,
                chunk_index  = index,
                total_chunks = len(chunks),
                word_count   = len(chunk_text.split()),
            )
            document_chunks.append({
                "chunk_id"  : chunk_id,
                "chunk_text": chunk_text,
                "metadata"  : metadata,
            })

        total_chunks += len(document_chunks)

        final_output.append({
            "document_id" : document.get("doc_id"),
            "court"       : document.get("court"),
            "court_name"  : document.get("court_name"),
            "case_number" : document.get("case_number"),
            "total_chunks": len(document_chunks),
            "chunks"      : document_chunks,
        })

    # Step 6: Save output
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"\n[3] Saving output...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(final_output, f, indent=2, ensure_ascii=False)

    elapsed = time.time() - start_time

    print(f"\n{'=' * 55}")
    print("  PIPELINE COMPLETE")
    print(f"{'=' * 55}")
    print(f"  Judgments processed : {len(final_output):,}")
    print(f"  Total chunks        : {total_chunks:,}")
    if final_output:
        print(f"  Avg chunks/judgment : {total_chunks / len(final_output):.1f}")
    print(f"  Output file         : {OUTPUT_FILE}")
    print(f"  Time taken          : {elapsed:.1f}s")
    print(f"{'=' * 55}\n")

    return final_output


# ─────────────────────────────────────────────
#  CLI entry point
# ─────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="Judicial Judgment Agent — NLP and Chunking pipeline"
    )
    parser.add_argument(
        "--limit", type=int, default=None,
        help="Process only the first N judgments (default: all)"
    )
    parser.add_argument(
        "--chunk-size", type=int, default=CHUNK_SIZE,
        help=f"Maximum words per chunk (default: {CHUNK_SIZE})"
    )
    parser.add_argument(
        "--overlap", type=int, default=OVERLAP_WORDS,
        help=f"Overlap words between chunks (default: {OVERLAP_WORDS})"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    process_judgments(
        limit         = args.limit,
        chunk_size    = args.chunk_size,
        overlap_words = args.overlap,
    )
