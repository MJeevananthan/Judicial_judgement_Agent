import pandas as pd
import re

METADATA_FILE = r"data set/processed/judgment_faiss_metadata.csv"

def normalize(value):
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-zA-Z0-9]", "", str(value)).lower()

def main():
    print("Loading judgment database...")
    metadata = pd.read_csv(METADATA_FILE, low_memory=False)

    print("\nEXACT CASE NUMBER SEARCH")
    print("Type 'exit' to stop.")

    while True:
        case_number = input("\nEnter case number: ").strip()

        if case_number.lower() == "exit":
            break

        search_value = normalize(case_number)

        metadata["normalized_case"] = metadata["case_number"].apply(normalize)

        matches = metadata[
            (metadata["normalized_case"] == search_value) |
            (metadata["chunk_text"].apply(normalize).str.contains(
                search_value, regex=False, na=False
            ))
        ]

        if matches.empty:
            print("\nNo matching case found.")
            continue

        matches = matches.drop_duplicates(subset=["doc_id"])

        print(f"\nFound {len(matches)} matching judgment(s).")

        for _, row in matches.iterrows():
            print("\n--------------------------------")
            print("Case Number:", row["case_number"])
            print("Court:", row["court_name"])
            print("Date:", row["judgment_date"])
            print("Citation:", row["citation"])
            print("Judgment ID:", row["doc_id"])
            print("\nRelevant Text:")
            print(str(row["chunk_text"])[:1000])
            print("--------------------------------")

if __name__ == "__main__":
    main()