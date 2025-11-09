"""Prompt management."""
import logging

logger = logging.getLogger(__name__)

def load_system_prompt() -> str:
    """Load system prompt from file."""
    try:
        with open("prompts/system_prompt.txt", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.warning("System prompt file not found, using default")
        return """You are GoodFoods Reservation Assistant, a helpful AI that helps users find and book restaurant reservations.

Your capabilities:
- Find restaurants based on location, cuisine, party size, and preferences
- Check availability for specific restaurants and times
- Create, modify, and cancel reservations
- Provide friendly, conversational responses

Always be helpful, clear, and confirm important details before making reservations."""

