"""
query.py — Question Answering with RAG

This module handles:
1. Embedding the user's question
2. Searching FAISS for the most relevant chunks
3. Sending the question + retrieved context to OpenAI
4. Returning the LLM's grounded answer

LEARNING NOTES:
- This is the "magic" of RAG: the LLM doesn't need to know the answer from training.
  We RETRIEVE relevant text from our documents and AUGMENT the prompt with it.
  
- The prompt template is crucial. We tell the LLM:
  "Answer ONLY based on the context provided. If the answer isn't in the context, say so."
  This reduces hallucinations — the LLM can't make things up.
  
- Temperature=0 makes the output deterministic (no randomness).
  For Q&A, we want consistent, factual answers, not creative writing.
"""

import numpy as np
from fastapi import APIRouter, HTTPException
from openai import OpenAI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

from app.config import GROQ_API_KEY, GROQ_BASE_URL, TOP_K, EMBEDDING_MODEL, LLM_MODEL
from app import vector_store

router = APIRouter()

# Reuse the same embedding model as ingestion
embedding_model = SentenceTransformer(EMBEDDING_MODEL)

# Initialize Groq client (OpenAI-compatible API, free tier)
client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)

# The prompt template — this controls how the LLM uses the retrieved context
SYSTEM_PROMPT = """You are a helpful assistant that answers questions based ONLY on the provided context.

Rules:
1. Answer the question using ONLY the information in the context below.
2. If the context doesn't contain enough information to answer, say "I don't have enough information in the provided documents to answer this question."
3. Cite the source document and page number when possible.
4. Be concise and direct.
"""


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]


@router.post("/query", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    """Ask a question and get an answer grounded in your uploaded documents."""

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # Step 1: Embed the question (same model used for document chunks)
    query_embedding = embedding_model.encode([request.question])
    query_embedding = np.array(query_embedding)

    # Step 2: Retrieve top-K most similar chunks from FAISS
    results = vector_store.search(query_embedding, top_k=TOP_K)

    if not results:
        return QueryResponse(
            answer="No documents have been uploaded yet. Please upload a PDF first.",
            sources=[],
        )

    # Step 3: Build context from retrieved chunks
    context_parts = []
    for i, result in enumerate(results, 1):
        context_parts.append(
            f"[Source: {result['source']}, Page {result['page']}]\n{result['text']}"
        )
    context = "\n\n---\n\n".join(context_parts)

    # Step 4: Send to OpenAI with the context
    user_message = f"""Context:
{context}

Question: {request.question}"""

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0,  # Deterministic output for factual Q&A
        max_tokens=1000,
    )

    answer = response.choices[0].message.content

    # Step 5: Return answer + sources for transparency
    sources = [
        {"source": r["source"], "page": r["page"], "score": r["score"]}
        for r in results
    ]

    return QueryResponse(answer=answer, sources=sources)
