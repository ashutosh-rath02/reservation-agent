"""LLM initialization and configuration."""
import os
from langchain_google_genai import ChatGoogleGenerativeAI
import logging

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))

def initialize_llm() -> ChatGoogleGenerativeAI:
    """Initialize the Gemini LLM with chain-of-thought reasoning enabled."""
    if not GEMINI_API_KEY:
        logger.warning("No GEMINI_API_KEY found. Set GOOGLE_API_KEY or GEMINI_API_KEY in .env")
        raise ValueError("GEMINI_API_KEY not configured. Please set GOOGLE_API_KEY in your .env file.")
    
    # Enable reasoning mode for chain-of-thought (Gemini 2.5+ supports this)
    return ChatGoogleGenerativeAI(
        model=LLM_MODEL,
        temperature=LLM_TEMPERATURE,
        google_api_key=GEMINI_API_KEY,
        # Enable reasoning for better chain-of-thought
        model_kwargs={
            "reasoning_effort": "medium",  # Options: "low", "medium", "high" (for reasoning models)
        } if "flash" not in LLM_MODEL.lower() else {}
    )

