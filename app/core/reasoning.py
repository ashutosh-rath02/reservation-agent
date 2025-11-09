"""Chain-of-thought reasoning extraction."""
import re
from typing import Optional, Tuple
from langchain_core.messages import AIMessage

def extract_reasoning_from_message(msg: AIMessage) -> Tuple[Optional[str], str]:
    """
    Extract reasoning from an AI message.
    
    Returns:
        Tuple of (reasoning_text, reply_text)
    """
    # Get content - handle both str and list formats
    content = msg.content
    if isinstance(content, str):
        full_content = content
    elif isinstance(content, list):
        text_parts = [str(c.get("text", c)) if isinstance(c, dict) else str(c) for c in content]
        full_content = " ".join(text_parts)
    else:
        full_content = str(content)
    
    reasoning_text = None
    reply = full_content
    
    # Check for explicit [THINKING] tags first
    thinking_match = re.search(r'\[THINKING\](.*?)\[/THINKING\]', full_content, re.DOTALL | re.IGNORECASE)
    if thinking_match:
        reasoning_text = thinking_match.group(1).strip()
        reply = re.sub(r'\[THINKING\].*?\[/THINKING\]', '', full_content, flags=re.DOTALL | re.IGNORECASE).strip()
        return reasoning_text, reply
    
    # Check if content contains reasoning patterns
    reasoning_indicators = [
        "let me think", "step by step", "first,", "i'll", "i need to", 
        "let's break", "thinking:", "reasoning:", "let me", "here's my"
    ]
    
    has_reasoning = any(indicator in full_content.lower()[:300] for indicator in reasoning_indicators)
    
    if has_reasoning and len(full_content) > 50:
        # Pattern 1: Numbered steps (1. 2. 3.)
        numbered_pattern = r'(\d+\.\s+[^\n]+(?:\n\d+\.\s+[^\n]+)+)'
        numbered_match = re.search(numbered_pattern, full_content, re.MULTILINE)
        
        # Pattern 2: "Let me/Let's/I'll" followed by explanation
        thinking_pattern = r'(?i)((?:let me|let\'s|i\'ll|i need to|first,|thinking:|reasoning:).*?)(?=\n\n|$)'
        thinking_match = re.search(thinking_pattern, full_content, re.DOTALL)
        
        if numbered_match:
            reasoning_text = numbered_match.group(1).strip()
            reply = full_content.replace(reasoning_text, "").strip()
        elif thinking_match:
            reasoning_text = thinking_match.group(1).strip()
            if full_content.startswith(reasoning_text):
                reply = full_content[len(reasoning_text):].strip()
            else:
                reply = full_content.replace(reasoning_text, "").strip()
        else:
            # Split on double newlines - first part might be reasoning
            parts = re.split(r'\n\n+', full_content)
            if len(parts) > 1:
                first_part = parts[0].strip()
                if any(ind in first_part.lower() for ind in reasoning_indicators) and len(first_part) > 20:
                    reasoning_text = first_part
                    reply = "\n\n".join(parts[1:]).strip()
    
    # Check for reasoning in metadata (if available)
    if not reasoning_text and hasattr(msg, 'response_metadata') and msg.response_metadata:
        usage_metadata = msg.response_metadata.get('usage_metadata', {})
        if usage_metadata and usage_metadata.get('output_token_details', {}).get('reasoning', 0) > 0:
            # Reasoning tokens were used - model did internal reasoning
            if isinstance(full_content, str) and len(full_content) > 100:
                first_para = full_content.split('\n\n')[0] if '\n\n' in full_content else full_content[:200]
                if len(first_para) > 30:
                    reasoning_text = first_para
                    reply = full_content[len(first_para):].strip()
    
    return reasoning_text, reply

