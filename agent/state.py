"""
LangGraph state for SupportPilot.
The state is the agent's memory for one conversation.
"""

from langgraph.graph import MessagesState


class AgentState(MessagesState):
    # 'messages' comes from MessagesState: the full chat history.
    # Its built-in add_messages reducer APPENDS new messages instead of replacing the list.

    # Who is chatting (set by our app from the login, never by the LLM)
    user_name: str
    role: str
    # How the last turn ended: "question" (asked for info) or "answer"
    reply_type: str
