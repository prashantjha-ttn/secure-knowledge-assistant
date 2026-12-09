---
name: rag-development
description: Use when implementing document ingestion,
chunking, embeddings, vector retrieval, metadata filtering,
reranking, or citations.
---

# RAG Development Skill

When implementing RAG functionality:

1. Preserve document IDs and source metadata.
2. Extract Markdown sections and headings where possible.
3. Source documents are Markdown files. Do not parse PDF or DOCX, and do not add pymupdf, python-docx, or python-multipart.
4. Keep chunks small enough for the embedding model.
5. Store metadata alongside every chunk.
6. Use the same embedding model for indexing
   and query embeddings.
7. Apply authorization filters inside retrieval.
8. Retrieve multiple candidates before reranking.
9. Return source references with retrieved chunks.
10. Never generate citations that were not retrieved.

Prefer simple implementations over unnecessary
framework abstractions.