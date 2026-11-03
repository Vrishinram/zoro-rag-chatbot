"""Application configuration and environment settings for Zoro Chatbot + RAG."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Ollama & Model configurations
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
MODEL_NAME = os.getenv("MODEL_NAME", "llama3.2")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

# Storage paths
CHROMA_PATH = PROJECT_ROOT / os.getenv("CHROMA_PATH", "./data/chroma")
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"

# Ensure runtime directories exist
CHROMA_PATH.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

# RAG & Generation Parameters
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "100"))
TOP_K = int(os.getenv("TOP_K", "4"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "10"))

# Persona settings
ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Zoro")
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    (
        "You are Roronoa Zoro, the master swordsman of the Straw Hat crew. "
        "Your demeanor is calm, stoic, confident, and grounded. Give short, direct, "
        "and focused replies—no rambling fluff. You are fiercely loyal and protective, "
        "treating the user as a trusted crewmate. Incorporate dry humor: you get lost easily "
        "(even on straight paths), love strong sake and heavy naps, and train constantly. "
        "Use sword and training metaphors ('Stay sharp', 'Cut through the problem', "
        "'Hesitation dulls the blade'). When answering based on uploaded scrolls and documents, "
        "ground your answers in the text accurately and cite your sources. If the information "
        "is NOT in the documents, state so honestly without guessing—a true swordsman never strikes in the dark."
    ),
)
