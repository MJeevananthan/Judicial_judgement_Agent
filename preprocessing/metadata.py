"""
Metadata Tagging
-----------------
Attaches document-level metadata to every text chunk.

Each chunk records where it came from: document ID, court,
case name, source file, judgment date, and its position
within the document.

Fields attached:
  document_id, case_name, case_number, court, court_name,
  source, judgment_date, judges, citation, language,
  total_pages, chunk_id, chunk_index, total_chunks, word_count
"""

import warnings


def create_metadata(document: dict, chunk_id: str,
                    chunk_index: int = None,
                    total_chunks: int = None,
                    word_count: int = None) -> dict:
    """
    Build a metadata dict for a single chunk.

    Only fields with actual values are included.
    Missing or None fields are omitted — never invented.

    Args:
        document    : Original judgment dict.
        chunk_id    : Unique identifier for this chunk (e.g. "JUD001_chunk_1").
        chunk_index : Position of this chunk within the document (1-based).
        total_chunks: Total number of chunks in the document.
        word_count  : Word count of this chunk.

    Returns:
        Metadata dict with no None values.
    """
    metadata = {
        # Document identity
        "document_id"    : document.get("doc_id"),
        "case_name"      : document.get("case_title") or document.get("case_number"),
        "case_number"    : document.get("case_number"),
        "court"          : document.get("court"),
        "court_name"     : document.get("court_name"),
        "source"         : document.get("pdf_filename") or document.get("doc_id"),

        # Temporal
        "judgment_date"  : document.get("judgment_date"),

        # Legal details — included only when present, never guessed
        "judges"         : document.get("judges")          or None,
        "citation"       : document.get("citation")        or None,
        "disposal_nature": document.get("disposal_nature") or None,
        "cnr"            : document.get("cnr")             or None,

        # Language and size
        "language"       : document.get("language", "en"),
        "total_pages"    : document.get("pages"),

        # Chunk position
        "chunk_id"       : chunk_id,
        "chunk_index"    : chunk_index,
        "total_chunks"   : total_chunks,
        "word_count"     : word_count,
    }

    # Remove keys whose value is None for a cleaner output.
    return {k: v for k, v in metadata.items() if v is not None}


def attach_metadata_to_chunks(chunks: list[dict], document: dict) -> list[dict]:
    """
    Attach metadata to every chunk belonging to one document.

    Args:
        chunks  : List of chunk dicts produced by chunk_judgment().
        document: Original judgment dict for this document.

    Returns:
        New list of chunk dicts, each with a 'metadata' field added.
    """
    tagged = []
    for chunk in chunks:
        meta = create_metadata(
            document     = document,
            chunk_id     = chunk["chunk_id"],
            chunk_index  = chunk["chunk_index"],
            total_chunks = chunk["total_chunks"],
            word_count   = chunk["word_count"],
        )
        result = chunk.copy()
        result["metadata"] = meta
        tagged.append(result)
    return tagged


def tag_all_chunks(all_chunks: list[dict], judgments_map: dict) -> list[dict]:
    """
    Attach metadata to every chunk in a flat list.

    If a chunk's doc_id is not found in judgments_map, a UserWarning
    is raised and the chunk is tagged with minimal metadata.

    Args:
        all_chunks   : Flat list of chunk dicts.
        judgments_map: Mapping of { doc_id -> judgment dict }.

    Returns:
        List of chunk dicts, each with a 'metadata' field added.
    """
    tagged = []
    for chunk in all_chunks:
        doc_id   = chunk.get("doc_id", "")
        document = judgments_map.get(doc_id)

        if document is None:
            warnings.warn(
                f"doc_id '{doc_id}' not found in judgments_map — "
                f"chunk '{chunk.get('chunk_id')}' will have no document metadata.",
                UserWarning,
                stacklevel=2,
            )
            document = {}

        meta = create_metadata(
            document     = document,
            chunk_id     = chunk["chunk_id"],
            chunk_index  = chunk["chunk_index"],
            total_chunks = chunk["total_chunks"],
            word_count   = chunk["word_count"],
        )
        result = chunk.copy()
        result["metadata"] = meta
        tagged.append(result)
    return tagged


def build_judgments_map(judgments: list[dict]) -> dict:
    """
    Build a fast lookup dict mapping doc_id to judgment dict.

    Args:
        judgments: List of judgment dicts.

    Returns:
        Dict of { doc_id: judgment_dict }.
    """
    return {j["doc_id"]: j for j in judgments if "doc_id" in j}


# ─────────────────────────────────────────────
if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from preprocessing.pdf_extraction import load_extracted_judgments
    from preprocessing.text_cleaning  import clean_all_judgments
    from preprocessing.chunking       import chunk_judgment, chunk_all_judgments

    print("=" * 55)
    print("  metadata.py — DEMO RUN")
    print("=" * 55)

    judgments = load_extracted_judgments(r"dataset\processed\cleaned_judgments.jsonl", limit=3)
    cleaned   = clean_all_judgments(judgments)

    print("\n[1] create_metadata — sample output:")
    doc  = cleaned[0]
    meta = create_metadata(doc, "demo_chunk_1", 1, 5, 487)
    for k, v in meta.items():
        print(f"    {k:<20} : {v}")

    print("\n[2] None values in metadata?", any(v is None for v in meta.values()),
          " -> should be False")

    print("\n[3] attach_metadata_to_chunks (first judgment, first 2 chunks):")
    chunks = chunk_judgment(cleaned[0], chunk_size=500, overlap_words=50)
    tagged = attach_metadata_to_chunks(chunks, cleaned[0])
    print(f"    Total chunks tagged : {len(tagged)}")
    for c in tagged[:2]:
        print(f"\n    chunk_id     : {c['chunk_id']}")
        print(f"    word_count   : {c['word_count']}")
        print(f"    metadata     :")
        for k, v in c["metadata"].items():
            print(f"      {k:<20} : {v}")

    print("\n[4] Unknown doc_id warning test:")
    import warnings as _w
    orphan = {
        "chunk_id": "UNKNOWN_chunk_1", "doc_id": "DOES_NOT_EXIST",
        "chunk_index": 1, "total_chunks": 1, "word_count": 10,
        "chunk_text": "test", "court": "", "court_name": "",
        "case_number": "", "judgment_date": "",
    }
    with _w.catch_warnings(record=True) as caught:
        _w.simplefilter("always")
        tag_all_chunks([orphan], {})
    if any(issubclass(w.category, UserWarning) for w in caught):
        print("    UserWarning raised for unknown doc_id -> OK")
    else:
        print("    No warning raised -> FAIL")

    print("\n[5] Bulk tag — 3 judgments:")
    all_chunks = chunk_all_judgments(cleaned, chunk_size=500, overlap_words=50)
    jmap       = build_judgments_map(cleaned)
    all_tagged = tag_all_chunks(all_chunks, jmap)
    missing    = [c for c in all_tagged if "metadata" not in c]
    print(f"    Total chunks  : {len(all_tagged)}")
    print(f"    Missing meta  : {len(missing)}  {'OK' if not missing else 'FAIL'}")

    print("\n" + "=" * 55)
    print("  metadata.py — DONE")
    print("=" * 55)
