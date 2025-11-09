"""LangChain agent creation and management."""
from sqlalchemy.orm import Session
from langchain.agents import create_agent
from app.core.llm import initialize_llm
from app.core.prompts import load_system_prompt
from app.tools import create_tools
import logging

logger = logging.getLogger(__name__)

def create_agent_executor(db: Session):
    """Create LangChain agent with tools using LangChain 1.0+ API."""
    try:
        llm = initialize_llm()
        tools = create_tools(db)
        system_prompt = load_system_prompt()
        
        # LangChain 1.0+ uses create_agent which returns a compiled graph
        agent = create_agent(
            model=llm,
            tools=tools,
            system_prompt=system_prompt,
            debug=True
        )
        
        return agent
    except Exception as e:
        logger.error(f"Error creating agent: {e}")
        raise

