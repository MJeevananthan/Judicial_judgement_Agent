# Preprocessing package
# ---------------------
# Public API — import directly from the package:
#
#   from preprocessing import clean_text, paragraph_chunking, add_overlap
#   from preprocessing import load_extracted_judgments, create_metadata

from preprocessing.text_cleaning  import clean_text, clean_judgment
from preprocessing.chunking       import paragraph_chunking, add_overlap, chunk_judgment
from preprocessing.pdf_extraction import load_extracted_judgments
from preprocessing.metadata       import create_metadata, attach_metadata_to_chunks

__all__ = [
    "clean_text",
    "clean_judgment",
    "paragraph_chunking",
    "add_overlap",
    "chunk_judgment",
    "load_extracted_judgments",
    "create_metadata",
    "attach_metadata_to_chunks",
]
