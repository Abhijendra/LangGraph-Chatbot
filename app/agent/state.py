# LangGraph State & TypedDict definitions

from typing import TypedDict, Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages] 
    summary: str = ""
    blocked: bool 