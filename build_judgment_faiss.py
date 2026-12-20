
import os
import numpy as np
import pandas as pd
import faiss

EMBEDDINGS_FILE = r"data set/processed/judgment_embeddings.npy"
METADATA_FILE = r"data set/processed/judgment_embeddings_metadata.csv"

INDEX_FILE = r"data set/processed/judgment_faiss.index"
INDEX_METADATA_FILE = r"data set/processed/judgment_faiss_metadata.csv"


def main():
    print("Loading embeddings...")

    embeddings = np.load(EMBEDDINGS_FILE)

    print("Loading metadata...")

    metadata = pd.read_csv(METADATA_FILE)

    print("Embeddings shape:", embeddings.shape)
    print("Metadata shape:", metadata.shape)

    if len(embeddings) != len(metadata):
        raise ValueError("Embeddings and metadata count do not match!")

    if embeddings.ndim != 2:
        raise ValueError("Invalid embeddings shape!")

    if not np.isfinite(embeddings).all():
        raise ValueError("Embeddings contain invalid values!")

    embeddings = np.ascontiguousarray(embeddings, dtype=np.float32)

    dimension = embeddings.shape[1]

    print("\nCreating FAISS index...")

    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    print("Total indexed chunks:", index.ntotal)

    os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)

    faiss.write_index(index, INDEX_FILE)

    metadata.to_csv(
        INDEX_METADATA_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nFAISS INDEX CREATED SUCCESSFULLY")
    print("Total vectors:", index.ntotal)
    print("Vector dimensions:", dimension)
    print("Index saved:", INDEX_FILE)
    print("Metadata saved:", INDEX_METADATA_FILE)


if __name__ == "__main__":
    main()
