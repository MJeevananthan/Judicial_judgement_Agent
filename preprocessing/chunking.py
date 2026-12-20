"""
Paragraph Chunking and Chunk Overlap
--------------------------------------
Splits large judgment text into smaller, meaningful chunks
based on paragraph boundaries.

Each chunk from the second onward carries the last N words
of the previous chunk as a context overlap.

Chunk size   : 500 words (default)
Overlap size : 50 words  (default)
"""

import re


# ─────────────────────────────────────────────
#  Paragraph Chunking
# ─────────────────────────────────────────────

def paragraph_chunking(text: str, chunk_size: int = 500) -> list[str]:
    """
    Split text into chunks at paragraph boundaries.
    Each chunk contains at most chunk_size words.

    If a single paragraph exceeds chunk_size, it is split
    further at sentence boundaries.

    Args:
        text      : Cleaned judgment text.
        chunk_size: Maximum words per chunk (default 500).

    Returns:
        List of text chunk strings.
    """
    if not text or not isinstance(text, str):
        return []

    paragraphs    = text.split("\n\n")
    chunks        = []
    current_chunk = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        current_words   = len(current_chunk.split())
        paragraph_words = len(paragraph.split())

        if current_words + paragraph_words <= chunk_size:
            # Paragraph fits in the current chunk.
            current_chunk += paragraph + "\n\n"
        else:
            # Save the current chunk and start a new one.
            if current_chunk.strip():
                chunks.append(current_chunk.strip())

            if paragraph_words > chunk_size:
                # Paragraph is too large — split at sentence level.
                sub_chunks = _split_large_paragraph(paragraph, chunk_size)
                for sc in sub_chunks[:-1]:
                    chunks.append(sc)
                current_chunk = sub_chunks[-1] + "\n\n" if sub_chunks else ""
            else:
                current_chunk = paragraph + "\n\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def _split_large_paragraph(paragraph: str, chunk_size: int) -> list[str]:
    """
    Split an oversized paragraph into smaller chunks at sentence boundaries.

    Args:
        paragraph : Text of the oversized paragraph.
        chunk_size: Maximum words per chunk.

    Returns:
        List of sub-chunk strings.
    """
    sentences  = re.split(r'(?<=[.!?])\s+', paragraph)
    sub_chunks = []
    current    = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(current.split()) + len(sentence.split()) <= chunk_size:
            current += sentence + " "
        else:
            if current.strip():
                sub_chunks.append(current.strip())
            current = sentence + " "

    if current.strip():
        sub_chunks.append(current.strip())

    return sub_chunks if sub_chunks else [paragraph]


# ─────────────────────────────────────────────
#  Chunk Overlap
# ─────────────────────────────────────────────

def add_overlap(chunks: list[str], overlap_words: int = 50) -> list[str]:
    """
    Prepend the last N words of each chunk to the following chunk.
    This preserves context across chunk boundaries.

    The first chunk is returned unchanged.
    When overlap_words is 0, all chunks are returned unchanged.

    Args:
        chunks       : List of plain text chunk strings.
        overlap_words: Number of words to carry over (default 50).

    Returns:
        List of overlapped text chunk strings (same length as input).
    """
    if not chunks:
        return []

    overlapped     = []
    previous_words: list[str] = []

    for chunk in chunks:
        current_words  = chunk.split()
        combined_words = previous_words + current_words
        overlapped.append(" ".join(combined_words))

        # Carry forward the last N words of this chunk.
        previous_words = current_words[-overlap_words:] if overlap_words > 0 else []

    return overlapped


# ─────────────────────────────────────────────
#  Judgment-level helpers
# ─────────────────────────────────────────────

def chunk_judgment(
    judgment: dict,
    chunk_size: int = 500,
    overlap_words: int = 50
) -> list[dict]:
    """
    Split a single judgment into overlapping chunks with metadata.

    Args:
        judgment     : Cleaned judgment dict.
        chunk_size   : Maximum words per chunk (default 500).
        overlap_words: Words to carry over from the previous chunk (default 50).

    Returns:
        List of chunk dicts, each containing:
        chunk_id, doc_id, court, court_name, case_number,
        judgment_date, chunk_index, total_chunks, chunk_text, word_count.
    """
    text = judgment.get("cleaned_text") or judgment.get("judgment_text", "")

    raw_chunks = paragraph_chunking(text, chunk_size)
    overlapped = add_overlap(raw_chunks, overlap_words)

    result = []
    for i, chunk_text in enumerate(overlapped):
        result.append({
            "chunk_id"      : f"{judgment.get('doc_id', 'unknown')}_chunk_{i + 1}",
            "doc_id"        : judgment.get("doc_id", ""),
            "court"         : judgment.get("court", ""),
            "court_name"    : judgment.get("court_name", ""),
            "case_number"   : judgment.get("case_number", ""),
            "judgment_date" : judgment.get("judgment_date", ""),
            "chunk_index"   : i + 1,
            "total_chunks"  : len(overlapped),
            "chunk_text"    : chunk_text,
            "word_count"    : len(chunk_text.split()),
        })

    return result


def chunk_all_judgments(
    judgments: list[dict],
    chunk_size: int = 500,
    overlap_words: int = 50
) -> list[dict]:
    """
    Split every judgment in a list into overlapping chunks.

    Args:
        judgments    : List of judgment dicts.
        chunk_size   : Maximum words per chunk.
        overlap_words: Words to carry over from the previous chunk.

    Returns:
        Flat list of all chunk dicts across all judgments.
    """
    all_chunks = []
    for j in judgments:
        all_chunks.extend(chunk_judgment(j, chunk_size, overlap_words))
    return all_chunks


# ─────────────────────────────────────────────
if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from preprocessing.pdf_extraction import load_extracted_judgments
    from preprocessing.text_cleaning  import clean_all_judgments

    print("=" * 55)
    print("  chunking.py — DEMO RUN")
    print("=" * 55)

    print("\n[1] paragraph_chunking — 3 paragraphs:")
    text = (
        "The petitioner filed a case before the Supreme Court.\n\n"
        "The court examined all the evidence and reviewed the arguments carefully.\n\n"
        "The court delivered its final judgment in favour of the petitioner."
    )
    chunks = paragraph_chunking(text, chunk_size=500)
    print(f"    Input  : 3 paragraphs")
    print(f"    Output : {len(chunks)} chunk(s)")
    for i, c in enumerate(chunks, 1):
        print(f"    Chunk {i} ({len(c.split())} words): {c[:70]}...")

    print("\n[2] Large paragraph split (>500 words):")
    big = " ".join([f"This is sentence number {i} in a very long paragraph." for i in range(1, 101)])
    big_chunks = paragraph_chunking(big, chunk_size=500)
    print(f"    Input words  : {len(big.split())}")
    print(f"    Chunks made  : {len(big_chunks)}")
    for i, c in enumerate(big_chunks, 1):
        print(f"    Chunk {i}: {len(c.split())} words")

    print("\n[3] add_overlap — overlap_words=5:")
    raw = [
        "The court examined the evidence and reviewed the case carefully.",
        "The final judgment was delivered by the bench.",
        "The petitioner was granted relief by the court.",
    ]
    ov = add_overlap(raw, overlap_words=5)
    for i, (before, after) in enumerate(zip(raw, ov), 1):
        print(f"\n    Chunk {i} BEFORE : {before}")
        print(f"    Chunk {i} AFTER  : {after}")

    print("\n[4] Empty text — should return []:")
    empty = paragraph_chunking("", chunk_size=500)
    print(f"    Result : {empty}  {'OK' if empty == [] else 'FAIL'}")

    print("\n[5] Real judgment chunking (3 records):")
    judgments = load_extracted_judgments(r"dataset\processed\cleaned_judgments.jsonl", limit=3)
    cleaned   = clean_all_judgments(judgments)
    for j in cleaned:
        chunks_j  = chunk_judgment(j, chunk_size=500, overlap_words=50)
        wcs       = [c["word_count"] for c in chunks_j]
        oversized = [w for w in wcs if w > 560]
        status    = "OK" if not oversized else "WARN"
        print(f"    [{status}] {j['doc_id'][-40:]}")
        print(f"           Chunks: {len(chunks_j)}  |  avg: {sum(wcs) // len(wcs)} words  |  max: {max(wcs)} words")
        print(f"           First chunk_id : {chunks_j[0]['chunk_id']}")

    print("\n[6] Zero overlap test:")
    zo = add_overlap(["chunk one text here.", "chunk two text here."], overlap_words=0)
    print(f"    Chunk 1 : {zo[0]}")
    print(f"    Chunk 2 : {zo[1]}")
    ok = zo[1] == "chunk two text here."
    print(f"    Chunk 2 unchanged? : {'OK' if ok else 'FAIL'}")

    print("\n" + "=" * 55)
    print("  chunking.py — DONE")
    print("=" * 55)
