"""FastAPI route handlers."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, Dict
from sqlalchemy.orm import Session
from app.models import get_db
from app.services.chat_service import process_chat_message
from app.core.llm import initialize_llm, GEMINI_API_KEY, LLM_MODEL
from app.core.memory import conversation_memories
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatRequest(BaseModel):
    session_id: str
    user_msg: str

class ChatResponse(BaseModel):
    reply: str
    reasoning: Optional[str] = None
    tool_result: Optional[Dict] = None
    tool_called: Optional[str] = None
    error: Optional[str] = None

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """Main chat endpoint that orchestrates LLM tool-calling."""
    result = process_chat_message(request.session_id, request.user_msg, db)
    return ChatResponse(**result)

@router.get("/health")
async def health():
    """Health check endpoint."""
    try:
        if GEMINI_API_KEY:
            llm = initialize_llm()
            return {
                "status": "ok",
                "llm_configured": True,
                "model": LLM_MODEL
            }
        else:
            return {
                "status": "ok",
                "llm_configured": False,
                "message": "GEMINI_API_KEY not set"
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

@router.get("/sessions/{session_id}/history")
async def get_session_history(session_id: str):
    """Get conversation history for a session."""
    if session_id in conversation_memories:
        memory = conversation_memories[session_id]
        if hasattr(memory, 'chat_memory') and hasattr(memory.chat_memory, 'messages'):
            messages = memory.chat_memory.messages
        else:
            messages = []
        return {
            "session_id": session_id,
            "messages": [
                {"type": msg.__class__.__name__, "content": msg.content}
                for msg in messages
            ]
        }
    return {"session_id": session_id, "messages": []}

@router.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """Clear conversation history for a session."""
    if session_id in conversation_memories:
        del conversation_memories[session_id]
        return {"status": "cleared", "session_id": session_id}
    return {"status": "not_found", "session_id": session_id}

