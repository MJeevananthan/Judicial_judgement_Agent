import pandas as pd
import faiss
import re
from sentence_transformers import SentenceTransformer

INDEX_FILE = r"data set/processed/judgment_faiss.index"
METADATA_FILE = r"data set/processed/judgment_faiss_metadata.csv"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("Loading retrieval system...")

model = SentenceTransformer(MODEL_NAME)
index = faiss.read_index(INDEX_FILE)
metadata = pd.read_csv(METADATA_FILE, low_memory=False)

print("Retrieval system ready!")


def normalize(value):
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-zA-Z0-9]", "", str(value)).lower()

def extract_case_number(text):
    if not isinstance(text, str):
        return "Not Available"

    patterns = [
        r'\bCRIMINAL\s+APPEAL\s+NO\.?\s*[\w/-]+(?:\s+OF\s+\d{4})?',
        r'\bCIVIL\s+APPEAL\s+NO\.?\s*[\w/-]+(?:\s+OF\s+\d{4})?',
        r'\bWRIT\s+PETITION\s*\([^)]*\)\s*NO\.?\s*[\w/-]+(?:\s+OF\s+\d{4})?',
        r'\bBAIL\s+APPL\.?\s+NO\.?\s*[\w/-]+(?:\s+OF\s+\d{4})?',
        r'\bSPECIAL\s+LEAVE\s+PETITION\s*\([^)]*\)\s*NO\.?\s*[\w/-]+(?:\s+OF\s+\d{4})?'
    ]

    for pattern in patterns:
        match = re.search(pattern, text[:10000], re.IGNORECASE)

        if match:
            return match.group(0).strip()

    return "Not Available"
def exact_search(query):
    search_value = normalize(query)

    case_values = metadata["case_number"].apply(normalize)
    text_values = metadata["chunk_text"].apply(normalize)

    matches = metadata[
        (case_values == search_value) |
        (text_values.str.contains(search_value, regex=False, na=False))
    ]

    matches = matches.drop_duplicates(subset=["doc_id"])

    if matches.empty:
        print("\nNo matching judgment found.")
        return

    print(f"\nFound {len(matches)} judgment(s).")

    for _, row in matches.iterrows():
        print("\n------------------------------")

        case_number = row["case_number"]

        if pd.isna(case_number) or str(case_number).strip() == "":
            case_number = extract_case_number(row["chunk_text"])

        print("Case:", case_number)
        print("Court:", row["court_name"])
        print("Date:", row["judgment_date"])
        print("Citation:", row["citation"])
        print("Judgment ID:", row["doc_id"])
        print("\nRelevant Text:")
        print(str(row["chunk_text"])[:1000])


def semantic_search(query):
    query_embedding = model.encode(
        [query],
        normalize_embeddings=True
    )

    scores, indices = index.search(query_embedding, 30)

    results = metadata.iloc[indices[0]].copy()
    results["similarity_score"] = scores[0]

    results = results.drop_duplicates(
        subset=["doc_id"]
    ).head(5)

    print("\nTop 5 Relevant Judgments:")

    for _, row in results.iterrows():
        print("\n------------------------------")

        case_number = row["case_number"]

        if pd.isna(case_number) or str(case_number).strip() == "":
            case_number = extract_case_number(row["chunk_text"])

        print("Case:", case_number)
        print("Court:", row["court_name"])
        print("Date:", row["judgment_date"])
        print("Similarity:", round(row["similarity_score"], 3))
        print("Judgment ID:", row["doc_id"])
        print("\nRelevant Text:")
        print(str(row["chunk_text"])[:1000])


def main():
    while True:
        print("\n===== JUDGMENT RETRIEVAL SYSTEM =====")
        print("1. Exact Case Search")
        print("2. Semantic Search")
        print("3. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":
            query = input("Enter case number: ").strip()
            if query:
                exact_search(query)

        elif choice == "2":
            query = input("Enter your legal question: ").strip()
            if query:
                semantic_search(query)

        elif choice == "3":
            print("Retrieval system stopped.")
            break

        else:
            print("Invalid option. Try again.")


if __name__ == "__main__":
    main()