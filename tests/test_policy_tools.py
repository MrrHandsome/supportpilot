"""Tests for the policy tool's relevance filtering (no OpenAI calls)."""

import tools.policy_tools as policy_tools


def fake_hits(*scores):
    return [
        {
            "content": "text",
            "source": "return_policy.md",
            "section": f"Section {i}",
            "score": s,
        }
        for i, s in enumerate(scores)
    ]


def test_relevant_results_are_returned(monkeypatch):
    monkeypatch.setattr(
        policy_tools, "search_policies", lambda q, k: fake_hits(0.8, 0.5, 0.1)
    )
    result = policy_tools.find_policy_answer("Can I return socks?")
    assert result["found"] is True
    assert len(result["results"]) == 2  # the 0.1 chunk is filtered out


def test_nothing_relevant_means_not_found(monkeypatch):
    monkeypatch.setattr(
        policy_tools, "search_policies", lambda q, k: fake_hits(0.2, 0.1)
    )
    result = policy_tools.find_policy_answer("Do you sell cars?")
    assert result["found"] is False


def test_search_failure_is_handled(monkeypatch):
    def broken(q, k):
        raise RuntimeError("ChromaDB down")

    monkeypatch.setattr(policy_tools, "search_policies", broken)
    result = policy_tools.find_policy_answer("Refund time?")
    assert result["found"] is False
    assert "temporarily unavailable" in result["error"]


def test_empty_question_rejected():
    assert policy_tools.find_policy_answer("  ")["found"] is False
