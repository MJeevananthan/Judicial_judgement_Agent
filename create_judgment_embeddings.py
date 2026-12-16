
import json
import os
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

INPUT_FILE = r"data set/processed/judgment_chunks.jsonl"
OUTPUT_EMBEDDINGS = r"data set/processed/judgment_embeddings.npy"
OUTPUT_METADATA = r"data set/processed/judgment_embeddings_metadata.csv"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 32


def main():
    print("Loading Sentence Transformer model...")
    model = SentenceTransformer(MODEL_NAME)

    metadata = []
    all_embeddings = []

    print("Reading judgment chunks...")

    texts = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)
            chunk_text = record.get("chunk_text", "").strip()

            if not chunk_text:
                continue

            texts.append(chunk_text)

            metadata.append({
                "doc_id": record.get("doc_id"),
                "chunk_id": record.get("chunk_id"),
                "chunk_number": record.get("chunk_number"),
                "case_number": record.get("case_number"),
                "court_name": record.get("court_name"),
                "judgment_date": record.get("judgment_date"),
                "pdf_filename": record.get("pdf_filename"),
                "citation": record.get("citation"),
                "judges": record.get("judges"),
                "disposal_nature": record.get("disposal_nature")
            })

    total = len(texts)
    print("Total chunks:", total)

    print("Generating embeddings...")

    for start in range(0, total, BATCH_SIZE):
        batch = texts[start:start + BATCH_SIZE]

        embeddings = model.encode(
            batch,
            batch_size=BATCH_SIZE,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False
        )

        all_embeddings.append(embeddings.astype(np.float32))

        completed = min(start + BATCH_SIZE, total)

        if completed % 1000 == 0 or completed == total:
            print(f"Completed: {completed}/{total}")

    final_embeddings = np.concatenate(all_embeddings, axis=0)

    os.makedirs(os.path.dirname(OUTPUT_EMBEDDINGS), exist_ok=True)

    np.save(OUTPUT_EMBEDDINGS, final_embeddings)

    metadata_df = pd.DataFrame(metadata)
    metadata_df.to_csv(OUTPUT_METADATA, index=False, encoding="utf-8-sig")

    print("\nEMBEDDING COMPLETED")
    print("Total embeddings:", len(final_embeddings))
    print("Embedding dimensions:", final_embeddings.shape[1])
    print("Embeddings shape:", final_embeddings.shape)
    print("Embeddings saved:", OUTPUT_EMBEDDINGS)
    print("Metadata saved:", OUTPUT_METADATA)


if __name__ == "__main__":
    main()
