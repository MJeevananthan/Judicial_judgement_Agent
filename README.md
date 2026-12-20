# Judicial Judgment Agent — LEXORA AI

RAG-powered legal AI assistant for Indian court judgments.
Judgments are preprocessed into overlapping chunks, embedded into a FAISS
index, retrieved semantically, and answered or summarized with the Gemini API,
behind a Gradio web UI with user/admin login.

## Full Pipeline

```
cleaned_judgments.jsonl
        ↓  preprocessing/            (NLP & Chunking module)
clean text → paragraph chunks (500 words) → 50-word overlap → metadata tags
        ↓  processed_chunks.json → judgment_chunks.jsonl   (convert_chunks.py)
        ↓  create_judgment_embeddings.py → build_judgment_faiss.py
MiniLM embeddings + FAISS index + metadata CSV
        ↓  modules/rag_pipeline.py
top-K relevant chunks for a query
        ↓  modules/summarization.py
Gemini-generated structured answer / summary
        ↓  app.py
LEXORA AI web UI (login, chatbot, summarize, case search, comparison, analytics)
```

## Project Structure

```
├── app.py                     # Gradio UI shell (login ↔ main layout)
├── main.py                    # Preprocessing pipeline runner
├── convert_chunks.py          # processed_chunks.json → judgment_chunks.jsonl adapter
│
├── preprocessing/             # NLP & chunking module
│   ├── pdf_extraction.py      # JSONL/PDF loading
│   ├── text_cleaning.py       # cleaning
│   ├── chunking.py            # chunking + overlap
│   └── metadata.py            # metadata tagging
│
├── create_judgment_embeddings.py   # chunks → MiniLM embeddings
├── build_judgment_faiss.py         # embeddings → FAISS index
├── update_judgment_metadata.py     # chunks → metadata CSV
├── search_judgments.py             # semantic search CLI
├── exact_search.py                 # exact case-number search CLI
├── combined_retrieval.py           # menu-driven retrieval CLI
│
├── modules/                   # RAG summarization module
│   ├── chunking.py            # chunking (in-process, for direct builds)
│   ├── embedding.py           # embeddings + FAISS build/load/search
│   ├── summarization.py       # Gemini summarizer with retry
│   ├── comparison.py          # two-judgment comparison via Gemini
│   └── rag_pipeline.py        # RAGPipeline — end-to-end query interface
│
├── components/  pages/  services/  config/  styles/   # LEXORA UI
├── tests/                    # preprocessing unit tests
├── test_rag.py  test_summary.py                     # RAG tests
└── requirements.txt
```

## Setup

```bash
python -m venv venv
venv\Scripts\activate            # Windows
pip install -r requirements.txt
```

Create a `.env` file in the project root (never commit it):

```
GEMINI_API_KEY=your_api_key_here
```

## Run Order

```bash
# 1. Preprocess judgments into chunks
python main.py                     # or: --limit 100 --chunk-size 300 --overlap 30

# 2. Convert chunk output to the flat JSONL the retrieval stage expects
python convert_chunks.py

# 3. Build embeddings + FAISS index
python create_judgment_embeddings.py
python build_judgment_faiss.py
python update_judgment_metadata.py

# 4. Train the court classifier (TF-IDF + Random Forest, ~100% test accuracy
#    on the 4,925-judgment dataset; artifacts are written to dataset/processed/)
python train_court_model.py

# 5. Run the web UI
python app.py                      # http://127.0.0.1:7860
```

## Using the RAG Pipeline Directly

```python
from modules.rag_pipeline import RAGPipeline

rag = RAGPipeline()
rag.build_index(judgments)                    # chunks → embeddings → FAISS index in data/

result = rag.query("What are the conditions for bail in NDPS cases?")
print(result["answer"])                       # Gemini answer grounded in retrieved chunks

summary = rag.summarize_judgment(text)        # direct single-judgment summary
```

## Web UI

- User login: `http://127.0.0.1:7860/`
- Admin login: `http://127.0.0.1:7860/?gateway=admin`

First run creates one admin (`admin` / `Admin@123`) — change it immediately
under Admin Panel → Change My Password. Accounts live in `data/accounts.json`
(hashed with PBKDF2-SHA256, gitignored).

Backend wiring:
- Chatbot → `modules.rag_pipeline.RAGPipeline.query`
- Summarize → `modules.summarization.generate_summary` (PDF text via pypdf)
- Case Search → FAISS semantic/exact search over metadata
- Comparison → `modules.comparison.compare_judgments`

## Run Tests

```bash
pytest -v                       # preprocessing unit tests
python test_rag.py              # RAG pipeline end to end (sample data)
python test_summary.py          # summarizer only
```

## Notes

- Chunking: 500 words per chunk, 50-word overlap, sentence-level fallback.
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
- FAISS index: `IndexFlatIP` with L2-normalized vectors (inner product = cosine similarity).
- Retrieval deduplicates results by `doc_id`.
- Index files, embeddings, accounts and datasets are gitignored (`data/`, `dataset/`, `output/`).
