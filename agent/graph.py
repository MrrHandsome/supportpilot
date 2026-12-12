"""
SupportPilot LangGraph agent.

Graph:
    START -> agent --(tool calls)--> tools -> agent
                   --(question)----> ask_user -> END
                   --(answer)------> respond  -> END
"""

import logging
import uuid
from functools import lru_cache

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    trim_messages,
)
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from agent.prompts import build_system_prompt
from agent.state import AgentState
from config.settings import (
    AGENT_RECURSION_LIMIT,
    LLM_TEMPERATURE,
    MAX_HISTORY_MESSAGES,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from tools.registry import ALL_TOOLS

logger = logging.getLogger(__name__)


def _get_llm():
    """OpenAI chat model with our tools attached (function calling)."""
    llm = ChatOpenAI(
        model=OPENAI_MODEL, temperature=LLM_TEMPERATURE, api_key=OPENAI_API_KEY
    )
    return llm.bind_tools(ALL_TOOLS)


# ---------------- Nodes ----------------
def agent_node(state: AgentState) -> dict:
    """The brain: reads the conversation and either replies or requests a tool."""
    # Keep only recent messages so long chats stay fast and cheap.
    recent = trim_messages(
        state.get("messages", []),
        strategy="last",
        token_counter=len,  # count messages, not tokens
        max_tokens=MAX_HISTORY_MESSAGES,
        start_on="human",  # never start mid tool-call
    )
    system = SystemMessage(
        content=build_system_prompt(
            state.get("user_name", "Customer"), state.get("role", "customer")
        )
    )
    response = _get_llm().invoke([system, *recent])
    return {"messages": [response]}


def ask_user_node(state: AgentState) -> dict:
    """The agent is asking the user for missing information."""
    return {"reply_type": "question"}


def respond_node(state: AgentState) -> dict:
    """The agent gave a final answer."""
    return {"reply_type": "answer"}


# ---------------- Conditional routing ----------------
def route_after_agent(state: AgentState) -> str:
    """Decide where to go after the agent node."""
    messages = state.get("messages", [])
    if not messages:
        return "respond"
    last = messages[-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    text = (last.content or "").strip() if isinstance(last.content, str) else ""
    return "ask_user" if text.endswith("?") else "respond"


# ---------------- Build the graph ----------------
def build_graph(checkpointer=None):
    graph = StateGraph(AgentState)

    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.add_node("ask_user", ask_user_node)
    graph.add_node("respond", respond_node)

    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent",
        route_after_agent,
        {"tools": "tools", "ask_user": "ask_user", "respond": "respond"},
    )
    graph.add_edge("tools", "agent")  # tool results always go back to the brain
    graph.add_edge("ask_user", END)
    graph.add_edge("respond", END)

    return graph.compile(checkpointer=checkpointer or MemorySaver())


@lru_cache(maxsize=1)
def get_agent():
    """One shared agent (with memory) for the whole app."""
    return build_graph()


def new_thread_id() -> str:
    """A fresh conversation ID (used for 'Clear chat')."""
    return str(uuid.uuid4())


# ---------------- Helper used by the UI / CLI ----------------
def ask_agent(
    message: str, user_id: int, role: str, user_name: str, thread_id: str
) -> dict:
    """Send one user message and return the reply plus the tools that were used."""
    agent = get_agent()
    config = {
        "configurable": {"thread_id": thread_id, "user_id": user_id, "role": role},
        "recursion_limit": AGENT_RECURSION_LIMIT,
    }
    before = len(agent.get_state(config).values.get("messages", []))

    try:
        result = agent.invoke(
            {
                "messages": [HumanMessage(content=message)],
                "user_name": user_name,
                "role": role,
            },
            config=config,
        )
    except GraphRecursionError:
        logger.warning("Recursion limit hit for thread %s", thread_id)
        return {
            "reply": "Sorry, that took too many steps. Could you rephrase your request?",
            "tools_used": [],
            "reply_type": "answer",
            "error": True,
        }
    except Exception:
        logger.exception("Agent failed")
        return {
            "reply": "Sorry, I'm having trouble right now. Please try again in a moment.",
            "tools_used": [],
            "reply_type": "answer",
            "error": True,
        }

    new_messages = result["messages"][before:]
    tools_used = []
    for msg in new_messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for call in msg.tool_calls:
                tools_used.append(
                    {"name": call["name"], "args": call["args"], "output": None}
                )
        elif isinstance(msg, ToolMessage):
            for item in tools_used:
                if item["output"] is None and item["name"] == msg.name:
                    item["output"] = msg.content
                    break

    return {
        "reply": result["messages"][-1].content,
        "tools_used": tools_used,
        "reply_type": result.get("reply_type", "answer"),
        "error": False,
    }
