"""
Policy (knowledge base) search tool for SupportPilot.
Returns relevant policy sections with their source, or 'not found' when nothing
is relevant enough - so the agent says "I don't know" instead of guessing.
"""

import logging

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from rag.vector_store import search_policies
from tools.common import get_current_user, log_tool_call, to_json
from config.settings import MIN_RELEVANCE_SCORE, POLICY_TOP_K

logger = logging.getLogger(__name__)


# ---------------- Business logic ----------------
def find_policy_answer(question: str) -> dict:
    """Search the policy documents and keep only relevant sections."""
    question = (question or "").strip()
    if len(question) < 3:
        return {"found": False, "error": "Please ask a more specific policy question."}

    try:
        hits = search_policies(question, k=POLICY_TOP_K)
    except Exception:
        logger.exception("Policy search failed")
        return {
            "found": False,
            "error": "The policy knowledge base is temporarily unavailable.",
        }

    relevant = [h for h in hits if h["score"] >= MIN_RELEVANCE_SCORE]
    if not relevant:
        return {
            "found": False,
            "error": "This information is not available in our policy documents.",
        }

    return {
        "found": True,
        "results": relevant,
        "sources": sorted({f"{h['source']} > {h['section']}" for h in relevant}),
    }


# ---------------- Agent tool ----------------
@tool
def policy_search(question: str, config: RunnableConfig) -> str:
    """Search the store's official policies: returns, refunds, shipping, cancellation and FAQs.
    Use this for ANY general policy question (e.g. 'Can I return socks?', 'How long do refunds take?').
    Answer ONLY from the returned text and mention the source. If found is false, say the
    information is not available - do not guess.
    """
    user_id, _ = get_current_user(config)
    result = find_policy_answer(question)
    log_tool_call(
        user_id,
        "policy_search",
        {"question": question},
        {"found": result["found"], "sources": result.get("sources")},
        result["found"],
    )
    return to_json(result)
