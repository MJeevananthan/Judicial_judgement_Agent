"""
rag_pipeline.py — Full RAG Pipeline
--------------------------------------
Connects chunking → embedding → retrieval → summarization
into one callable interface.

Flow:
    query
      ↓
    semantic_search (FAISS)
      ↓
    top-K relevant chunks retrieved
      ↓
    chunks joined → Gemini summarization
      ↓
    structured answer returned

Usage (after index is built):
    from modules.rag_pipeline import RAGPipeline

    rag = RAGPipeline()
    result = rag.query("What are the grounds for bail in NDPS cases?")
    print(result["answer"])
"""

import os
from modules.chunking      import chunk_all_judgments
from modules.embedding     import (
    build_faiss_index,
    load_faiss_index,
    semantic_search,
    exact_search,
)
from modules.summarization import generate_summary

DEFAULT_INDEX_FILE    = os.path.join("data", "judgment_faiss.index")
DEFAULT_METADATA_FILE = os.path.join("data", "judgment_faiss_metadata.csv")

MAX_CONTEXT_WORDS = 1500   # max words sent to Gemini per query


class RAGPipeline:
    """
    End-to-end RAG pipeline for Indian court judgments.

    Steps:
        1. Load (or build) FAISS index.
        2. Retrieve top-K relevant chunks for a query.
        3. Summarize the retrieved context using Gemini.
    """

    def __init__(
        self,
        index_file: str = DEFAULT_INDEX_FILE,
        metadata_file: str = DEFAULT_METADATA_FILE,
        top_k: int = 3,
    ):
        self.index_file    = index_file
        self.metadata_file = metadata_file
        self.top_k         = top_k
        self.index         = None
        self.metadata      = None

        self._load_index()

    # ──────────────────────────────────────────
    #  Index management
    # ──────────────────────────────────────────

    def _load_index(self):
        """Load index from disk if it exists."""
        if os.path.exists(self.index_file) and os.path.exists(self.metadata_file):
            print("Loading existing FAISS index...")
            self.index, self.metadata = load_faiss_index(
                self.index_file, self.metadata_file
            )
        else:
            print("No FAISS index found. Build one with rag.build_index(judgments).")

    def build_index(self, judgments: list, chunk_size: int = 500, overlap_words: int = 50):
        """
        Chunk a list of judgment dicts, embed them, and save the FAISS index.

        Args:
            judgments    : List of judgment dicts.
                           Each must have: doc_id, judgment_text (or cleaned_text),
                           court, court_name, case_number, judgment_date.
            chunk_size   : Max words per chunk.
            overlap_words: Overlap words between chunks.
        """
        print(f"Chunking {len(judgments):,} judgments...")
        chunks = chunk_all_judgments(judgments, chunk_size, overlap_words)
        print(f"Total chunks: {len(chunks):,}")

        self.index, self.metadata = build_faiss_index(
            chunks,
            index_file=self.index_file,
            metadata_file=self.metadata_file,
        )

    # ──────────────────────────────────────────
    #  Query
    # ──────────────────────────────────────────

    def query(self, question: str, search_type: str = "semantic") -> dict:
        """
        Answer a legal question using the RAG pipeline.

        Args:
            question    : Natural language legal question.
            search_type : "semantic" (default) or "exact".

        Returns:
            dict with keys:
                question    — original question
                results     — list of retrieved chunk dicts
                context     — combined text sent to Gemini
                answer      — Gemini-generated summary/answer
        """
        if self.index is None or self.metadata is None:
            raise RuntimeError(
                "FAISS index not loaded. Call build_index() first "
                "or place index files at:\n"
                f"  {self.index_file}\n"
                f"  {self.metadata_file}"
            )

        # Step 1 — Retrieve relevant chunks
        if search_type == "exact":
            results = exact_search(question, self.metadata)
        else:
            results = semantic_search(
                question, self.index, self.metadata, top_k=self.top_k
            )

        if not results:
            return {
                "question" : question,
                "results"  : [],
                "context"  : "",
                "answer"   : "No relevant judgments found for your query.",
            }

        # Step 2 — Build context (cap at MAX_CONTEXT_WORDS)
        context_parts = []
        word_count    = 0

        for i, r in enumerate(results, 1):
            header = (
                f"[Judgment {i}]\n"
                f"Case     : {r.get('case_number', 'N/A')}\n"
                f"Court    : {r.get('court_name', 'N/A')}\n"
                f"Date     : {r.get('judgment_date', 'N/A')}\n"
                f"Excerpt  :\n{r.get('chunk_text', '')}"
            )
            words = len(header.split())
            if word_count + words > MAX_CONTEXT_WORDS:
                break
            context_parts.append(header)
            word_count += words

        context = "\n\n---\n\n".join(context_parts)

        # Step 3 — Summarize / answer via Gemini
        prompt_text = (
            f"The user asked: {question}\n\n"
            f"The following are relevant excerpts from Indian court judgments:\n\n"
            f"{context}\n\n"
            "Answer the user's question in simple, clear English.\n"
            "If the excerpts contain the answer (including specific sections, acts, "
            "or legal principles the user asked about), base the answer on them and "
            "mention the case numbers or courts they come from.\n"
            "If the excerpts do not fully answer the question, still answer the "
            "question accurately from established Indian law, and clearly add this "
            "line at the end: 'Note: this part is general legal information, not "
            "from the retrieved judgments.'\n"
            "Never invent case citations or section numbers that do not exist."
        )

        answer = generate_summary(prompt_text)

        return {
            "question" : question,
            "results"  : results,
            "context"  : context,
            "answer"   : answer,
        }

    # ──────────────────────────────────────────
    #  Convenience: summarize a single judgment
    # ──────────────────────────────────────────

    def summarize_judgment(self, judgment_text: str) -> str:
        """
        Summarize a full judgment text directly (no retrieval step).

        Returns the Gemini-generated summary string.
        """
        return generate_summary(judgment_text)
