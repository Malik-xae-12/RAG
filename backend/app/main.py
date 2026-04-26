from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ingest import router as ingest_router
from app.query import router as query_router

app = FastAPI(
    title="RAG Knowledge Base",
    description="Upload PDFs and ask questions — answers grounded in your documents.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(ingest_router, prefix="/api", tags=["Ingestion"])
app.include_router(query_router, prefix="/api", tags=["Query"])


@app.get("/")
def health_check():
    return {"status": "ok", "message": "RAG API is running"}
