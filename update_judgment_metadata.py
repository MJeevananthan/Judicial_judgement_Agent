import json
import pandas as pd

INPUT_FILE = r"data set/processed/judgment_chunks.jsonl"
OUTPUT_FILE = r"data set/processed/judgment_faiss_metadata.csv"

records = []

print("Reading judgment chunks...")

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    for line in file:
        if line.strip():
            item = json.loads(line)

            records.append({
                "doc_id": item.get("doc_id"),
                "chunk_id": item.get("chunk_id"),
                "chunk_number": item.get("chunk_number"),
                "case_number": item.get("case_number"),
                "court_name": item.get("court_name"),
                "judgment_date": item.get("judgment_date"),
                "pdf_filename": item.get("pdf_filename"),
                "citation": item.get("citation"),
                "judges": item.get("judges"),
                "disposal_nature": item.get("disposal_nature"),
                "chunk_text": item.get("chunk_text")
            })

print("Saving updated metadata...")

df = pd.DataFrame(records)

df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\nMETADATA UPDATED SUCCESSFULLY!")
print("Total chunks:", len(df))
print("Columns:", list(df.columns))
print("Output:", OUTPUT_FILE)