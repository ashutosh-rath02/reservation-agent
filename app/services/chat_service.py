"""Chat service - handles chat logic and orchestration."""
from typing import Dict, Optional
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage
from app.core.agent import create_agent_executor
from app.core.memory import get_or_create_memory, get_messages_from_memory, save_messages_to_memory
from app.core.reasoning import extract_reasoning_from_message
from app.core.tools import extract_tool_calls_from_messages, extract_tool_result_from_messages
from app.models.schema import LLMLog
from app.core.prompts import load_system_prompt
import json
import logging

logger = logging.getLogger(__name__)

def process_chat_message(session_id: str, user_msg: str, db: Session) -> Dict:
    """
    Process a chat message and return response.
    
    Returns:
        Dict with keys: reply, reasoning, tool_result, tool_called, error
    """
    try:
        # Get or create memory for this session
        memory = get_or_create_memory(session_id)
        
        # Create agent executor
        executor = create_agent_executor(db)
        
        # Get chat history
        existing_messages = get_messages_from_memory(memory)
        messages = list(existing_messages) if existing_messages else []
        messages.append(HumanMessage(content=user_msg))
        
        # Run agent
        result = executor.invoke({"messages": messages})
        
        # Extract response
        reply = "I'm sorry, I couldn't process that request."
        reasoning_text = None
        tool_info = None
        
        if "messages" in result:
            messages_result = result["messages"]
            
            # Find last AI message and extract reasoning
            all_ai_messages = [msg for msg in messages_result if isinstance(msg, AIMessage)]
            
            for msg in reversed(all_ai_messages):
                if isinstance(msg, AIMessage):
                    reasoning_text, reply = extract_reasoning_from_message(msg)
                    if reply and reply != "I'm sorry, I couldn't process that request.":
                        break
            
            # Extract tool call information
            tool_info = extract_tool_calls_from_messages(messages_result)
            if tool_info:
                tool_info = extract_tool_result_from_messages(messages_result, tool_info)
        
        # Update messages list with new messages from result
        updated_messages = result.get("messages", messages)
        save_messages_to_memory(memory, updated_messages)
        
        # Log to database
        try:
            log_entry = LLMLog(
                session_id=session_id,
                user_msg=user_msg,
                system_prompt=load_system_prompt(),
                llm_response=reply,
                tool_call=json.dumps(tool_info) if tool_info else None,
                tool_result=json.dumps(tool_info.get("result")) if tool_info and tool_info.get("result") else None
            )
            db.add(log_entry)
            db.commit()
        except Exception as e:
            logger.error(f"Error logging to database: {e}")
            db.rollback()
        
        # Extract tool result for response
        tool_result = tool_info.get("result") if tool_info else None
        tool_called = tool_info.get("tool") if tool_info else None
        
        return {
            "reply": reply,
            "reasoning": reasoning_text,
            "tool_result": tool_result,
            "tool_called": tool_called,
            "error": None
        }
        
    except ValueError as e:
        error_msg = str(e)
        logger.error(f"Configuration error: {error_msg}")
        return {
            "reply": "I'm having trouble connecting to my AI service. Please check the configuration.",
            "reasoning": None,
            "tool_result": None,
            "tool_called": None,
            "error": error_msg
        }
    except Exception as e:
        error_msg = f"An error occurred: {str(e)}"
        logger.error(f"Error in chat service: {e}", exc_info=True)
        
        # Log error to database
        try:
            log_entry = LLMLog(
                session_id=session_id,
                user_msg=user_msg,
                system_prompt="",
                llm_response=error_msg,
                tool_call=None,
                tool_result=None
            )
            db.add(log_entry)
            db.commit()
        except:
            pass
        
        return {
            "reply": "I'm sorry, I encountered an error processing your request. Please try again.",
            "reasoning": None,
            "tool_result": None,
            "tool_called": None,
            "error": error_msg
        }

