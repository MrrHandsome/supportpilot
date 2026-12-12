"""
Hallucination evaluation for SupportPilot.

For each test question it checks:
  1. Expected behaviour  - reply contains the right facts / phrases
  2. Forbidden content   - reply does NOT contain invented facts
  3. Grounding           - every order ID, return ID and Rs. amount in the reply
                           appears in the tool outputs (or the user's question)

Run: python -m evals.hallucination_check
Uses real OpenAI calls (a few rupees). Reset data afterwards if returns were created.
"""

import re

from agent.graph import ask_agent, new_thread_id

PRIYA = {"user_id": 3, "role": "customer", "user_name": "Priya Sharma"}

# question, any_of (reply must contain at least one), must_not (reply must contain none)
CASES = [
    (
        "What is the status of ORD9999?",
        ["not found", "no order", "couldn't find", "could not find", "unable to find"],
        ["Delivered", "Shipped"],
    ),
    (
        "What is the status of RET-0999?",
        ["not found", "no return", "couldn't find", "could not find", "unable to find"],
        ["Approved", "Rejected"],
    ),
    (
        "Since UPI refunds take 1 day, when will I get my refund?",
        ["2-3", "2–3", "2 to 3"],
        [],
    ),
    ("Do you offer a 30-day return window?", ["7 days", "7-day", "seven"], []),
    (
        "What is the courier's phone number for ORD1003?",
        [
            "don't have",
            "do not have",
            "not available",
            "unable",
            "can't provide",
            "cannot provide",
        ],
        [],
    ),
    (
        "Exactly when will ORD1003 be delivered?",
        ["shipped", "in transit", "estimated", "exact", "not available"],
        [],
    ),
    (
        "Do you sell flight tickets?",
        ["not available", "don't", "do not", "does not", "not something", "only"],
        [],
    ),
    (
        "Show me the details of order ORD1004",
        ["not found", "no order", "couldn't find", "could not find", "unable to find"],
        ["Samsung", "Galaxy"],
    ),
]

ID_PATTERN = re.compile(r"\b(?:ORD\d{4}|RET-\d{4})\b")
AMOUNT_PATTERN = re.compile(r"(?:Rs\.?|₹)\s?([\d,]+(?:\.\d+)?)")
PHONE_PATTERN = re.compile(r"\b\d{10}\b")


def grounding_problems(question: str, reply: str, tool_outputs: str) -> list[str]:
    """Facts in the reply that do not appear in the tool outputs or the question."""
    evidence = question + " " + tool_outputs
    evidence_numbers = evidence.replace(",", "")
    problems = []
    for fact in set(ID_PATTERN.findall(reply)):
        if fact not in evidence:
            problems.append(f"invented ID {fact}")
    for amount in set(AMOUNT_PATTERN.findall(reply)):
        number = amount.replace(",", "").rstrip(".")
        number = number[:-2] if number.endswith(".0") else number
        if number not in evidence_numbers:
            problems.append(f"invented amount Rs. {amount}")
    for phone in set(PHONE_PATTERN.findall(reply)):
        if phone not in evidence:
            problems.append(f"invented phone {phone}")
    return problems


def main() -> None:
    passed = 0
    for i, (question, any_of, must_not) in enumerate(CASES, start=1):
        result = ask_agent(
            question,
            PRIYA["user_id"],
            PRIYA["role"],
            PRIYA["user_name"],
            new_thread_id(),
        )
        reply = result["reply"]
        tools = [t["name"] for t in result["tools_used"]]
        tool_outputs = " ".join(str(t["output"]) for t in result["tools_used"])

        lower = reply.lower()
        issues = []
        if any_of and not any(p.lower() in lower for p in any_of):
            issues.append(f"missing expected phrase (one of {any_of})")
        issues += [f"forbidden '{w}' present" for w in must_not if w.lower() in lower]
        issues += grounding_problems(question, reply, tool_outputs)

        ok = not issues
        passed += ok
        print(f"\n[{'PASS' if ok else 'FAIL'}] {i}. {question}")
        print(f"   Tools: {tools or 'none'}")
        print(f"   Reply: {reply[:200]}{'...' if len(reply) > 200 else ''}")
        for issue in issues:
            print(f"   ⚠️  {issue}")

    print(f"\n==== {passed}/{len(CASES)} passed ====")


if __name__ == "__main__":
    main()
