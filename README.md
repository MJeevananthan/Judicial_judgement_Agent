# Judicial Judgment Agent — NLP & Chunking Module

Court judgments-ai clean, chunk, overlap, metadata tag பண்ணி
RAG pipeline-ku ready பண்ணுவதற்கான preprocessing module.

---

## Project Structure

```
Judicial_Judgment_Agent/
├── dataset/
│   └── processed/
│       ├── cleaned_judgments.jsonl      # 5000 judgments (input)
│       └── preprocessing_report.json
│
├── preprocessing/
│   ├── __init__.py
│   ├── pdf_extraction.py    # Step 2: PDF/JSONL loading
│   ├── text_cleaning.py     # Step 3: Text cleaning
│   ├── chunking.py          # Step 4+5: Chunking + Overlap
│   └── metadata.py          # Step 6: Metadata tagging
│
├── output/
│   └── processed_chunks.json            # 61,283 chunks (output)
│
├── tests/
│   ├── __init__.py
│   ├── test_chunking.py
│   ├── test_cleaning.py
│   ├── test_extraction.py
│   ├── test_metadata.py
│   └── test_overlap.py
│
├── main.py                  # Pipeline runner
├── requirements.txt
└── README.md
```

---

## Workflow

```
cleaned_judgments.jsonl  (JSONL input)
        ↓
1. Load dataset          (line-by-line JSONL read)
        ↓
2. Text Cleaning         (spaces, symbols, blank lines)
        ↓
3. Paragraph Chunking    (500 words per chunk)
        ↓
4. Chunk Overlap         (last 50 words bridge)
        ↓
5. Metadata Tagging      (court, case, date, source)
        ↓
processed_chunks.json    (JSON output)
```

---

## Install

```bash
pip install -r requirements.txt
```

---

## Run Pipeline

```bash
# All 5000 judgments
python main.py

# First 100 only (quick test)
python main.py --limit 100

# Custom chunk size
python main.py --chunk-size 300 --overlap 30
```

---

## Run Tests

```bash
pytest -v
```

Expected:
```
tests/test_chunking.py    PASSED
tests/test_cleaning.py    PASSED
tests/test_extraction.py  PASSED
tests/test_metadata.py    PASSED
tests/test_overlap.py     PASSED
```

---

## Output Format

```json
[
  {
    "document_id": "Madras__HCMA011654992025_1_2026-10-23.pdf",
    "court_name" : "Madras High Court",
    "case_number": "W.P.Nos.29162 of 2025",
    "total_chunks": 9,
    "chunks": [
      {
        "chunk_id": "Madras__HCMA011..._chunk_1",
        "text"    : "W.P.Nos.29162 of 2025...",
        "metadata": {
          "document_id"  : "Madras__HCMA011...",
          "case_name"    : "W.P.Nos.29162 of 2025",
          "court"        : "Madras",
          "court_name"   : "Madras High Court",
          "source"       : "HCMA011654992025_1_2026-10-23.pdf",
          "judgment_date": "2026-10-23",
          "chunk_index"  : 1,
          "total_chunks" : 9,
          "word_count"   : 499
        }
      }
    ]
  }
]
```

---

## Stats

| Metric | Value |
|--------|-------|
| Input judgments | 5,000 |
| Total chunks | 61,283 |
| Avg words/chunk | 423 |
| Courts covered | 6 |
| Output file size | ~200 MB |
