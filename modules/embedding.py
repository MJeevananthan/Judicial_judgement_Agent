"""
embedding.py — Judgment Embedding and FAISS Index Module
----------------------------------------------------------
Generates sentence embeddings for judgment chunks and builds
a FAISS index for fast similarity search.

Model  : sentence-transformers/all-MiniLM-L6-v2
Index  : FAISS IndexFlatIP (inner product = cosine on normalised vectors)

Based on: feature/embedding-retrieval branch
"""

import os
import json
import numpy as np
import pandas as pd
import faiss
from sentence_transformers import SentenceTransformer

MODEL_NAME  = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE  = 32

# Default paths — override by passing arguments to each function
DEFAULT_INDEX_FILE    = os.path.join("data", "judgment_faiss.index")
DEFAULT_METADATA_FILE = os.path.join("data", "judgment_faiss_metadata.csv")


# ──────────────────────────────────────────────
#  Model loader (singleton so we don't reload)
# ──────────────────────────────────────────────

_model = None

def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print("Loading embedding model...")
        _model = SentenceTransformer(MODEL_NAME)
        print("Model ready.")
    return _model


# ──────────────────────────────────────────────
#  Build index from chunk list
# ──────────────────────────────────────────────

def build_faiss_index(
    chunks: list,
    index_file: str = DEFAULT_INDEX_FILE,
    metadata_file: str = DEFAULT_METADATA_FILE,
) -> tuple:
    """
    Generate embeddings for a list of chunk dicts and save a FAISS index.

    Args:
        chunks        : List of chunk dicts (must contain 'chunk_text').
        index_file    : Path to save the FAISS index.
        metadata_file : Path to save chunk metadata CSV.

    Returns:
        (faiss.Index, pd.DataFrame) — the in-memory index and metadata.
    """
    model = get_model()

    texts    = [c.get("chunk_text", "") for c in chunks]
    metadata = [
        {
            "doc_id"        : c.get("doc_id", ""),
            "chunk_id"      : c.get("chunk_id", ""),
            "chunk_number"  : c.get("chunk_index", ""),
            "case_number"   : c.get("case_number", ""),
            "court_name"    : c.get("court_name", ""),
            "judgment_date" : c.get("judgment_date", ""),
            "chunk_text"    : c.get("chunk_text", ""),
        }
        for c in chunks
    ]

    print(f"Generating embeddings for {len(texts):,} chunks...")

    all_embeddings = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        emb   = model.encode(
            batch,
            batch_size=BATCH_SIZE,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        all_embeddings.append(emb.astype(np.float32))

        done = min(start + BATCH_SIZE, len(texts))
        if done % 1000 == 0 or done == len(texts):
            print(f"  Embedded: {done:,} / {len(texts):,}")

    final_embeddings = np.concatenate(all_embeddings, axis=0)
    final_embeddings = np.ascontiguousarray(final_embeddings, dtype=np.float32)

    dimension = final_embeddings.shape[1]
    index     = faiss.IndexFlatIP(dimension)
    index.add(final_embeddings)

    os.makedirs(os.path.dirname(index_file) or ".", exist_ok=True)

    faiss.write_index(index, index_file)

    metadata_df = pd.DataFrame(metadata)
    metadata_df.to_csv(metadata_file, index=False, encoding="utf-8-sig")

    print(f"FAISS index saved  : {index_file}")
    print(f"Metadata saved     : {metadata_file}")
    print(f"Total vectors      : {index.ntotal:,}")
    print(f"Vector dimensions  : {dimension}")

    return index, metadata_df


# ──────────────────────────────────────────────
#  Load existing index
# ──────────────────────────────────────────────

def load_faiss_index(
    index_file: str = DEFAULT_INDEX_FILE,
    metadata_file: str = DEFAULT_METADATA_FILE,
) -> tuple:
    """
    Load a saved FAISS index and its metadata CSV from disk.

    Returns:
        (faiss.Index, pd.DataFrame)
    """
    if not os.path.exists(index_file):
        raise FileNotFoundError(f"FAISS index not found: {index_file}")
    if not os.path.exists(metadata_file):
        raise FileNotFoundError(f"Metadata file not found: {metadata_file}")

    index    = faiss.read_index(index_file)
    metadata = pd.read_csv(metadata_file, low_memory=False)

    if index.ntotal != len(metadata):
        raise ValueError(
            f"Index has {index.ntotal} vectors but metadata has {len(metadata)} rows."
        )

    print(f"Index loaded  : {index.ntotal:,} vectors")
    return index, metadata


# ──────────────────────────────────────────────
#  Semantic search
# ──────────────────────────────────────────────

def semantic_search(
    query: str,
    index: "faiss.Index",
    metadata: pd.DataFrame,
    top_k: int = 5,
    search_k: int = 30,
) -> list:
    """
    Run a semantic search against the FAISS index.

    Args:
        query    : Natural language question.
        index    : Loaded FAISS index.
        metadata : Corresponding metadata DataFrame.
        top_k    : Number of unique judgments to return.
        search_k : Number of raw FAISS results to retrieve before dedup.

    Returns:
        List of result dicts ordered by similarity score.
    """
    model = get_model()

    query_embedding = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    query_embedding = np.ascontiguousarray(query_embedding, dtype=np.float32)

    scores, indices = index.search(query_embedding, search_k)

    results      = []
    seen_doc_ids = set()

    for score, idx in zip(scores[0], indices[0]):
        if idx < 0:
            continue

        row    = metadata.iloc[idx]
        doc_id = row.get("doc_id", "")

        if doc_id in seen_doc_ids:
            continue
        seen_doc_ids.add(doc_id)

        results.append({
            "doc_id"        : doc_id,
            "case_number"   : row.get("case_number", ""),
            "court_name"    : row.get("court_name", ""),
            "judgment_date" : row.get("judgment_date", ""),
            "chunk_text"    : str(row.get("chunk_text", "")),
            "similarity"    : round(float(score), 4),
        })

        if len(results) == top_k:
            break

    return results


# ──────────────────────────────────────────────
#  Exact case-number search
# ──────────────────────────────────────────────

def exact_search(query: str, metadata: pd.DataFrame) -> list:
    """
    Search metadata for an exact case number or keyword match.

    Returns list of unique judgment dicts.
    """
    import re

    def normalize(val):
        if pd.isna(val):
            return ""
        return re.sub(r"[^a-zA-Z0-9]", "", str(val)).lower()

    search_val   = normalize(query)
    case_vals    = metadata["case_number"].apply(normalize)
    text_vals    = metadata["chunk_text"].apply(normalize)

    matches = metadata[
        (case_vals == search_val) |
        (text_vals.str.contains(search_val, regex=False, na=False))
    ].drop_duplicates(subset=["doc_id"])

    results = []
    for _, row in matches.iterrows():
        results.append({
            "doc_id"        : row.get("doc_id", ""),
            "case_number"   : row.get("case_number", ""),
            "court_name"    : row.get("court_name", ""),
            "judgment_date" : row.get("judgment_date", ""),
            "chunk_text"    : str(row.get("chunk_text", "")),
            "similarity"    : None,
        })

    return results
