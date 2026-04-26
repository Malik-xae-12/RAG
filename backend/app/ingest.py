"""
ingest.py — PDF Upload & Processing Pipeline

This module handles:
1. Saving uploaded PDF files
2. Extracting text from PDFs (using PyMuPDF)
3. Splitting text into overlapping chunks (using LangChain)
4. Generating embeddings for each chunk (using sentence-transformers)
5. Storing embeddings + metadata in FAISS

LEARNING NOTES:
- WHY CHUNK? LLMs have token limits. We can't feed a 100-page PDF as context.
  Instead, we split it into ~1000 char pieces and only retrieve the relevant ones.
  
- WHY OVERLAP? If a sentence spans two chunks, overlap ensures it appears fully
  in at least one chunk, so we don't lose meaning at boundaries.
  
- WHY EMBEDDINGS? Text can't be compared mathematically. Embeddings convert text
  into 384-dimensional vectors where similar meanings are close together.
  "What is the refund policy?" and "How do I get my money back?" will have 
  similar vectors even though they share few words.
"""

import os

import fitz  # PyMuPDF
import numpy as np
from fastapi import APIRouter, UploadFile, File, HTTPException
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

from app.config import UPLOAD_DIR, CHUNK_SIZE, CHUNK_OVERLAP, EMBEDDING_MODEL
from app import vector_store

router = APIRouter()

# Load embedding model (downloads ~90MB on first run, then cached)
embedding_model = SentenceTransformer(EMBEDDING_MODEL)


def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    """Extract text from each page of a PDF.
    
    Returns list of {text, page} dicts — one per page.
    """
    doc = fitz.open(pdf_path)
    pages = []
    for page_num in range(len(doc)):
        text = doc[page_num].get_text()
        if text.strip():
            pages.append({"text": text, "page": page_num + 1})
    doc.close()
    return pages


def chunk_text(pages: list[dict], source: str) -> list[dict]:
    """Split page texts into overlapping chunks.
    
    RecursiveCharacterTextSplitter tries to split on paragraphs first,
    then sentences, then words — preserving natural text boundaries.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
    )

    chunks = []
    for page in pages:
        splits = splitter.split_text(page["text"])
        for split in splits:
            chunks.append({
                "text": split,
                "source": source,
                "page": page["page"],
            })
    return chunks


def embed_chunks(chunks: list[dict]) -> np.ndarray:
    """Convert text chunks into vector embeddings.
    
    Each chunk's text → 384-dimensional vector.
    Returns numpy array of shape (n_chunks, 384).
    """
    texts = [chunk["text"] for chunk in chunks]
    embeddings = embedding_model.encode(texts, show_progress_bar=True)
    return np.array(embeddings)


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF, process it, and store in the vector database.
    
    Full pipeline: Upload → Extract text → Chunk → Embed → Store
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    # 1. Save the uploaded file
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # 2. Extract text from PDF
    pages = extract_text_from_pdf(file_path)
    if not pages:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    # 3. Split into chunks
    chunks = chunk_text(pages, source=file.filename)

    # 4. Generate embeddings
    embeddings = embed_chunks(chunks)

    # 5. Store in FAISS
    num_stored = vector_store.add_documents(embeddings, chunks)

    return {
        "message": f"Successfully processed {file.filename}",
        "pages_extracted": len(pages),
        "chunks_created": len(chunks),
        "chunks_stored": num_stored,
    }
