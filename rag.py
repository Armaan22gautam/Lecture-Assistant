"""
RAG module — ChromaDB vector store + Mistral AI for lecture Q&A.
"""

from __future__ import annotations

import uuid
from typing import Any

import chromadb
from langchain_mistralai import ChatMistralAI, MistralAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

import config


# ═══════════════════════════════════════════════════════════════════════════════
#  Module-level cache for vector stores
# ═══════════════════════════════════════════════════════════════════════════════

_vector_stores: dict[str, Chroma] = {}


def _get_embeddings() -> MistralAIEmbeddings:
    return MistralAIEmbeddings(
        model=config.MISTRAL_EMBED_MODEL,
        api_key=config.MISTRAL_API_KEY,
    )


def _get_llm() -> ChatMistralAI:
    return ChatMistralAI(
        model=config.MISTRAL_MODEL,
        api_key=config.MISTRAL_API_KEY,
        temperature=0.2,
        max_tokens=2048,
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Build / retrieve vector store
# ═══════════════════════════════════════════════════════════════════════════════

def build_vector_store(lecture_id: str, chunks: list[str], metadata: dict[str, Any] | None = None) -> None:
    """
    Create a ChromaDB collection for a lecture's text chunks.
    Stores the vector store reference in the module cache.
    """
    documents = []
    for i, chunk in enumerate(chunks):
        doc_metadata = {
            "lecture_id": lecture_id,
            "chunk_index": i,
            **(metadata or {}),
        }
        documents.append(Document(page_content=chunk, metadata=doc_metadata))

    collection_name = f"lecture_{lecture_id.replace('-', '_')[:50]}"

    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=_get_embeddings(),
        collection_name=collection_name,
        persist_directory=str(config.CHROMA_PERSIST_DIR),
    )

    _vector_stores[lecture_id] = vector_store


def _get_vector_store(lecture_id: str) -> Chroma | None:
    """Retrieve or reconstruct a vector store for a lecture."""
    if lecture_id in _vector_stores:
        return _vector_stores[lecture_id]

    # Try to load from persisted storage
    collection_name = f"lecture_{lecture_id.replace('-', '_')[:50]}"
    try:
        client = chromadb.PersistentClient(path=str(config.CHROMA_PERSIST_DIR))
        existing = [c.name for c in client.list_collections()]
        if collection_name in existing:
            vector_store = Chroma(
                collection_name=collection_name,
                embedding_function=_get_embeddings(),
                persist_directory=str(config.CHROMA_PERSIST_DIR),
            )
            _vector_stores[lecture_id] = vector_store
            return vector_store
    except Exception:
        pass

    return None


# ═══════════════════════════════════════════════════════════════════════════════
#  Query
# ═══════════════════════════════════════════════════════════════════════════════

def query_lecture(lecture_id: str, question: str) -> dict[str, Any]:
    """
    Retrieve relevant chunks and answer a question about the lecture.
    Returns {"answer": str, "sources": list[str]}.
    """
    vs = _get_vector_store(lecture_id)
    if vs is None:
        return {
            "answer": "No vector store found for this lecture. Please process the lecture first.",
            "sources": [],
        }

    # Retrieve top-k relevant chunks
    retriever = vs.as_retriever(search_kwargs={"k": config.RAG_TOP_K})
    docs = retriever.invoke(question)

    if not docs:
        return {
            "answer": "I couldn't find relevant content in the lecture to answer your question.",
            "sources": [],
        }

    context = "\n\n---\n\n".join(doc.page_content for doc in docs)
    sources = [doc.page_content[:150] + "..." for doc in docs]

    prompt = f"""You are a knowledgeable teaching assistant. Answer the following question 
based ONLY on the provided lecture content. If the answer is not in the content, 
say so clearly. Be thorough and helpful.

Lecture Content:
{context}

Question: {question}

Answer:"""

    llm = _get_llm()
    response = llm.invoke(prompt)

    return {
        "answer": response.content.strip(),
        "sources": sources,
    }


def delete_vector_store(lecture_id: str) -> None:
    """Remove a lecture's vector store from cache and storage."""
    _vector_stores.pop(lecture_id, None)
    collection_name = f"lecture_{lecture_id.replace('-', '_')[:50]}"
    try:
        client = chromadb.PersistentClient(path=str(config.CHROMA_PERSIST_DIR))
        client.delete_collection(collection_name)
    except Exception:
        pass
