# Judicial Judgment Agent — RAG Summarization Module

RAG (Retrieval-Augmented Generation) pipeline for Indian court judgments.
Relevant judgment chunks are retrieved with FAISS semantic search, then answered
or summarized using the Gemini API.

## Pipeline Flow

```
judgments (doc_id, judgment_text, court_name, case_number, judgment_date)
        ↓  modules/chunking.py
overlapping chunks (500 words per chunk, 50-word overlap)
        ↓  modules/embedding.py
MiniLM embeddings + FAISS index + metadata CSV
        ↓  modules/rag_pipeline.py
top-K relevant chunks for a query
        ↓  modules/summarization.py
Gemini-generated structured answer / summary
```

## Project Structure

```
modules/
├── chunking.py        # paragraph chunking + overlap + metadata tagging
├── embedding.py       # embeddings, FAISS index build/load, semantic + exact search
├── summarization.py   # Gemini judgment summarizer with retry logic
└── rag_pipeline.py    # RAGPipeline class — connects all steps end to end

test_rag.py            # end-to-end pipeline test (index build → retrieval → answer)
test_summary.py        # summarizer test
requirements.txt       # dependencies
```

## Setup

```bash
python -m venv venv
venv\Scripts\activate            # Windows
pip install -r requirements.txt
```

Create a `.env` file in the project root (do not commit it):

```
GEMINI_API_KEY=your_api_key_here
```

## Usage

### Build the index from judgments

```python
from modules.rag_pipeline import RAGPipeline

judgments = [...]  # list of dicts with doc_id, judgment_text, court_name,
                   # case_number, judgment_date

rag = RAGPipeline()
rag.build_index(judgments)          # chunks → embeddings → FAISS index saved to data/
```

### Query the pipeline

```python
result = rag.query("What are the conditions for bail in NDPS cases?")

print(result["answer"])             # Gemini answer grounded in retrieved chunks
print(result["results"])            # retrieved judgments with similarity scores
```

### Summarize a single judgment directly

```python
summary = rag.summarize_judgment(judgment_text)
```

### Exact case-number search

```python
result = rag.query("Criminal Appeal No. 1234 of 2024", search_type="exact")
```

## Run Tests

```bash
python test_rag.py        # full pipeline: build index, semantic query, summarize
python test_summary.py    # summarizer only
```

`test_rag.py` uses sample judgment texts, so it runs without a real dataset.

## Notes

- FAISS index files and metadata CSVs are written to `data/` (gitignored).
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
- FAISS index type: `IndexFlatIP` with L2-normalized vectors (inner product = cosine similarity).
- Retrieval deduplicates results by `doc_id` so one query returns distinct judgments.
- The answer prompt instructs the model to use only the retrieved excerpts, reducing hallucination.
