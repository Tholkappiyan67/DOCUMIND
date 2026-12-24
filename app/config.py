import os                          # read environment variables

from dotenv import load_dotenv     # reads a .env file into the environment

load_dotenv()                      # does nothing if there is no .env file

# Environment variables are always strings, so convert to int. Default: 10.
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "150"))        # words per chunk
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "30"))   # words repeated


EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_DIR = os.getenv("CHROMA_DIR", "data/chroma")


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:1b")


DB_PATH = os.getenv("DB_PATH", "data/documind.db")