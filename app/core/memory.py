"""Conversation memory management."""
from typing import Dict
from langchain_core.messages import HumanMessage, AIMessage

try:
    from langchain.memory import ConversationBufferMemory
except ImportError:
    try:
        from langchain_core.chat_history import InMemoryChatMessageHistory
    except ImportError:
        InMemoryChatMessageHistory = None
    
    # Create a simple memory wrapper compatible with both versions
    class ConversationBufferMemory:
        def __init__(self, memory_key="chat_history", return_messages=True, output_key="output"):
            self.memory_key = memory_key
            self.return_messages = return_messages
            self.output_key = output_key
            if InMemoryChatMessageHistory:
                self.chat_memory = InMemoryChatMessageHistory()
            else:
                class SimpleMemory:
                    def __init__(self):
                        self.messages = []
                self.chat_memory = SimpleMemory()

# In-memory conversation storage
conversation_memories: Dict[str, ConversationBufferMemory] = {}

def get_or_create_memory(session_id: str) -> ConversationBufferMemory:
    """Get or create conversation memory for a session."""
    if session_id not in conversation_memories:
        conversation_memories[session_id] = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="output"
        )
    return conversation_memories[session_id]

def get_messages_from_memory(memory: ConversationBufferMemory):
    """Extract messages from memory in LangChain format."""
    if hasattr(memory, 'chat_memory'):
        if hasattr(memory.chat_memory, 'messages'):
            return memory.chat_memory.messages
    return []

def save_messages_to_memory(memory: ConversationBufferMemory, messages):
    """Save messages to memory."""
    if hasattr(memory, 'chat_memory'):
        if hasattr(memory.chat_memory, 'add_message'):
            memory.chat_memory.messages = messages
        elif hasattr(memory.chat_memory, 'messages'):
            memory.chat_memory.messages = messages

