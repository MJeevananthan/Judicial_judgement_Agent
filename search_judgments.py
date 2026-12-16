
import numpy as np
import pandas as pd
import faiss
from sentence_transformers import SentenceTransformer

INDEX_FILE = r"data set/processed/judgment_faiss.index"
METADATA_FILE = r"data set/processed/judgment_faiss_metadata.csv"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

TOP_K = 5
SEARCH_K = 30


def main():
    print("Loading FAISS index...")
    index = faiss.read_index(INDEX_FILE)

    print("Loading metadata...")
    metadata = pd.read_csv(METADATA_FILE, low_memory=False)

    print("Loading Sentence Transformer...")
    model = SentenceTransformer(MODEL_NAME)

    if index.ntotal != len(metadata):
        raise ValueError("FAISS index and metadata count mismatch!")

    print("\nJudgment Search System Ready!")
    print("Type 'exit' to stop.")

    while True:
        query = input("\nEnter your legal question: ").strip()

        if query.lower() == "exit":
            print("Search stopped.")
            break

        if not query:
            print("Please enter a question.")
            continue

        query_embedding = model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True
        )

        query_embedding = np.ascontiguousarray(
            query_embedding,
            dtype=np.float32
        )

        scores, indices = index.search(query_embedding, SEARCH_K)

        print("\nTOP MATCHING JUDGMENTS")
        print("=" * 50)

        seen_judgments = set()
        result_count = 0

        for score, idx in zip(scores[0], indices[0]):

            if idx < 0:
                continue

            result = metadata.iloc[idx]
            judgment_id = result.get("doc_id")

            if judgment_id in seen_judgments:
                continue

            seen_judgments.add(judgment_id)
            result_count += 1

            print(f"\nResult {result_count}")
            print("Case Number:", result.get("case_number"))
            print("Court:", result.get("court_name"))
            print("Date:", result.get("judgment_date"))
            print("Citation:", result.get("citation"))
            print("Chunk:", result.get("chunk_number"))
            print("Similarity Score:", round(float(score), 4))
            print("Judgment ID:", judgment_id)

            print("\nRelevant Text:")
            print(str(result.get("chunk_text", ""))[:1000])
            print("-" * 50)

            if result_count == TOP_K:
                break

        if result_count == 0:
            print("No matching judgments found.")


if __name__ == "__main__":
    main()
