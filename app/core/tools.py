"""Tool call extraction utilities."""
from typing import Optional, Dict, List
from langchain_core.messages import AIMessage, ToolMessage
import json

def extract_tool_calls_from_messages(messages: List) -> Optional[Dict]:
    """Extract tool call information from LangChain 1.0 messages."""
    # Look for tool calls in messages
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and hasattr(msg, 'tool_calls') and msg.tool_calls:
            tool_call = msg.tool_calls[0]
            # Handle both dict and object formats
            if isinstance(tool_call, dict):
                tool_name = tool_call.get("name")
                tool_args = tool_call.get("args", {})
            else:
                tool_name = getattr(tool_call, "name", None)
                tool_args = getattr(tool_call, "args", {})
            
            if tool_name:
                return {
                    "tool": tool_name,
                    "args": tool_args,
                    "result": None  # Will be filled from tool result message
                }
    
    return None

def extract_tool_result_from_messages(messages: List, tool_info: Dict) -> Dict:
    """Extract tool result from ToolMessage."""
    if not tool_info:
        return tool_info
    
    # Look for ToolMessage with matching tool_call_id
    for msg in messages:
        if isinstance(msg, ToolMessage):
            tool_call_id = getattr(msg, "tool_call_id", None)
            if tool_call_id:
                # Try to parse tool result
                try:
                    tool_result = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    tool_info["result"] = tool_result
                except:
                    tool_info["result"] = {"raw_output": str(msg.content)}
                break
    
    return tool_info

