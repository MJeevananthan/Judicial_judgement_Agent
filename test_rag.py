"""
test_rag.py — RAG Pipeline Test
---------------------------------
Tests the full pipeline with sample judgment data
without needing a real dataset.

Run:
    python test_rag.py
"""

from modules.rag_pipeline import RAGPipeline

# ── Sample judgments (simulating real data) ───────────────────────────────────

SAMPLE_JUDGMENTS = [
    {
        "doc_id"        : "SC_BAIL_001",
        "court"         : "Supreme",
        "court_name"    : "Supreme Court of India",
        "case_number"   : "Criminal Appeal No. 1234 of 2024",
        "judgment_date" : "2024-03-15",
        "judgment_text" : """
The Supreme Court of India examined the bail application filed under Section 439 CrPC.
The petitioner was accused under NDPS Act for possession of commercial quantity of narcotics.

The court considered the following factors for bail in NDPS cases:
First, the nature and gravity of the accusation. Second, the antecedents of the applicant.
Third, the possibility of the applicant fleeing justice. Fourth, the likelihood of the
offence being repeated if bail is granted.

The court held that in NDPS cases involving commercial quantity, bail should be granted
only in exceptional circumstances. The twin conditions under Section 37 of the NDPS Act
must be satisfied — the court must be satisfied that there are reasonable grounds for
believing that the accused is not guilty, and that he is not likely to commit any offence
while on bail.

The court dismissed the bail application finding that the petitioner failed to satisfy
the twin conditions. The judgment reinforced strict interpretation of NDPS bail provisions.
""",
    },
    {
        "doc_id"        : "HC_PROPERTY_002",
        "court"         : "Madras",
        "court_name"    : "Madras High Court",
        "case_number"   : "W.P. No. 5678 of 2023",
        "judgment_date" : "2023-11-20",
        "judgment_text" : """
The Madras High Court heard a writ petition challenging the acquisition of agricultural land
by the state government under the Land Acquisition Act.

The petitioner argued that the compensation awarded was inadequate and did not reflect
the true market value of the land. The court examined the provisions of the Right to Fair
Compensation and Transparency in Land Acquisition Act, 2013.

The court held that the compensation must include the market value of the land,
solatium of 100 percent on the market value, and interest at 12 percent per annum
from the date of notification to the date of award.

The court directed the state government to revise the compensation amount within
three months from the date of the judgment. The court allowed the writ petition
in favour of the petitioner.
""",
    },
    {
        "doc_id"        : "SC_RTI_003",
        "court"         : "Supreme",
        "court_name"    : "Supreme Court of India",
        "case_number"   : "Civil Appeal No. 9012 of 2024",
        "judgment_date" : "2024-01-10",
        "judgment_text" : """
The Supreme Court of India decided a matter concerning the Right to Information Act, 2005.
The appellant sought information from a public authority regarding government contracts.

The public authority denied the information citing exemptions under Section 8 of the RTI Act.
The court examined whether the information sought was protected by the exemption clauses.

The court held that public interest in disclosure outweighs the harm in this case.
The right to information is a fundamental right flowing from Article 19(1)(a) of the Constitution.
Exemptions under the RTI Act must be construed narrowly.

The court directed the public authority to furnish the information within thirty days.
The court allowed the appeal and upheld the order of the Central Information Commission.
""",
    },
]


def run_test():
    print("=" * 60)
    print("  RAG PIPELINE TEST")
    print("=" * 60)

    # Step 1: Build index from sample data
    print("\n[1] Building FAISS index from sample judgments...")
    rag = RAGPipeline(
        index_file="data/test_faiss.index",
        metadata_file="data/test_faiss_metadata.csv",
        top_k=2,
    )
    rag.build_index(SAMPLE_JUDGMENTS, chunk_size=200, overlap_words=30)

    # Step 2: Semantic search query
    print("\n[2] Running semantic query...")
    print("-" * 60)

    question = "What are the conditions for bail in NDPS cases?"
    result   = rag.query(question)

    print(f"Question : {result['question']}")
    print(f"\nRetrieved {len(result['results'])} judgment(s):")
    for r in result["results"]:
        print(f"  - {r['case_number']} | {r['court_name']} | score: {r['similarity']}")

    print(f"\nGemini Answer:")
    print("-" * 60)
    print(result["answer"])

    # Step 3: Direct summarization (no retrieval)
    print("\n" + "=" * 60)
    print("[3] Direct judgment summarization (no retrieval)...")
    print("-" * 60)

    summary = rag.summarize_judgment(SAMPLE_JUDGMENTS[1]["judgment_text"])
    print(summary)

    print("\n" + "=" * 60)
    print("  ALL TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    run_test()
