import os
from dotenv import load_dotenv

load_dotenv()

# Groq (free tier — uses Llama 3.3 70B)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# Paths
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "uploads")
CHROMA_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "faiss_index")

# Chunking settings
CHUNK_SIZE = 1000       # characters per chunk
CHUNK_OVERLAP = 200     # overlap between chunks

# Retrieval settings
TOP_K = 5               # number of chunks to retrieve

# Embedding model (runs locally, free)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# LLM model
LLM_MODEL = "llama-3.3-70b-versatile"

# Ensure directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHROMA_DB_DIR, exist_ok=True)
