# ✈️ SupportPilot

![Tests](https://github.com/MrrHandsome/supportpilot/actions/workflows/tests.yml/badge.svg)

**An AI customer support and returns agent for e-commerce, built with LangGraph, OpenAI and Streamlit.**

SupportPilot helps shoppers track orders, understand store policies and request returns through a simple chat, while support staff review returns and monitor the agent from an admin dashboard.

🔗 **Live app:** https://supportpilot-meet.streamlit.app/

📘 **Program:** IIT Patna · USDC GenAI Development Program · Final Evaluation, Project 3 (AI Operations Assistant Using Agentic AI)

---

## Table of contents
1. [Problem statement](#1-problem-statement)
2. [Solution overview](#2-solution-overview)
3. [Features](#3-features)
4. [Architecture](#4-architecture)
5. [Technology stack](#5-technology-stack)
6. [Project structure](#6-project-structure)
7. [Setup instructions](#7-setup-instructions)
8. [Environment variables](#8-environment-variables)
9. [How to run](#9-how-to-run)
10. [Demo accounts and sample data](#10-demo-accounts-and-sample-data)
11. [Sample inputs and outputs](#11-sample-inputs-and-outputs)
12. [Testing and evaluation](#12-testing-and-evaluation)
13. [Key design decisions](#13-key-design-decisions)

---

## 1. Problem statement

E-commerce support teams receive the same questions every day: *"Where is my order?"*, *"Can I return this?"*, *"How long does a refund take?"*. Answering them by hand is slow and expensive, while a simple chatbot cannot look up real order data or safely take actions such as creating a return.

The goal is an **agentic AI assistant** that can understand a customer's request, decide which tool it needs, act on store data, follow business rules strictly, and never invent information. Return decisions involving money must still be made by a human.

## 2. Solution overview

SupportPilot is a **LangGraph agent** with six tools that work on a local SQLite database and a ChromaDB policy knowledge base.

- **Customers** chat with the agent to track orders, check return eligibility, create returns, check return status and ask policy questions.
- **The agent** decides which tool to call, asks for missing information (such as an order ID or a return reason), remembers the conversation and answers only from tool results.
- **All business rules are enforced in code**, not in the prompt, so the LLM cannot be talked into breaking them.
- **Admins** review and approve or reject returns, search all orders, view every tool call the agent made, and manage policy documents.

## 3. Features

### 👤 Customer
| Feature | Description |
|---|---|
| Order tracking | Status, delivery date, courier and tracking number (own orders only) |
| Recent orders | Lists the customer's orders when they don't remember the order ID |
| Policy Q&A | Answers from official policy documents, with the source section shown |
| Return eligibility | Checks delivery status, returnable item, 7-day window and existing returns |
| Return request | Collects order ID and reason, creates a return ID (e.g. `RET-0019`) |
| Return status | Pending, Approved or Rejected, with the admin's note |
| Multi-turn memory | Remembers order IDs and context across messages |
| Tool visibility | Every reply shows which tools were used and what they returned |
| Login | Secure login; the agent always knows who the user is |

### 🛡️ Admin
| Feature | Description |
|---|---|
| Dashboard summary | Pending returns, total returns, total orders, tool calls today |
| Return review | Approve or reject pending returns with a note (rejections need a reason) |
| Order search | Search any order by order ID, customer name, email or product |
| Tool logs | Every tool call the agent made, by whom and whether it succeeded |
| Policies | View and edit policy documents, then rebuild the search index |
| Admin chat | Same assistant with access to any customer's orders and returns |

## 4. Architecture

### System architecture
![System architecture](docs/architecture.png)

Everything except the OpenAI API runs inside one Streamlit deployment: the UI, the LangGraph agent, the tools, the SQLite database and the ChromaDB vector store.

### LangGraph agent flow
![Agent flow](docs/agent_flow.png)

```mermaid
flowchart TD
    A[User message + role and user ID] --> B[Agent node: LLM reads state and decides]
    B -->|tool needed| C[Tool node: run tool + validate]
    C -->|result| B
    B -->|reply is a question| D[ask_user node]
    B -->|reply is an answer| E[respond node]
    D --> F[Final reply in Streamlit]
    E --> F
```

| Concept | Implementation |
|---|---|
| **State** | `AgentState` (extends `MessagesState`): messages, user name, role, reply type |
| **Nodes** | `agent`, `tools` (LangGraph `ToolNode`), `ask_user`, `respond` |
| **Conditional routing** | `route_after_agent()` chooses tools, ask_user or respond |
| **Memory** | `MemorySaver` checkpointer, one `thread_id` per conversation |
| **Security** | `user_id` and `role` are passed through LangGraph `config` by the app, never by the LLM |

## 5. Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3.14 |
| Agent framework | LangGraph |
| LLM framework | LangChain (`@tool`, prompts, message trimming) |
| LLM | OpenAI `gpt-4o-mini` (function calling) |
| Embeddings | OpenAI `text-embedding-3-small` |
| Vector database | ChromaDB |
| Database | SQLite |
| Validation | Pydantic |
| Authentication | bcrypt password hashing |
| UI | Streamlit |
| Data handling | pandas |
| Testing | pytest + custom hallucination evaluation |
| Config | python-dotenv + Streamlit Secrets |
| Deployment | Streamlit Community Cloud |

## 6. Project structure

```
supportpilot/
├── app.py                     # Streamlit entry point (login, routing, sidebar)
├── requirements.txt           # Pinned package versions
├── .env.example               # Template for environment variables
├── .github/
│   └── workflows/
│       └── tests.yml          # CI: runs the test suite on every push (GitHub Actions)
├── config/
│   └── settings.py            # All settings and tunable values in one place
├── db/
│   ├── database.py            # SQLite connection and schema
│   ├── seed_data.py           # Sample users, 100 orders and returns
│   ├── users.py               # Login (bcrypt password check)
│   └── admin_queries.py       # Admin dashboard queries and return review
├── data/
│   └── policies/              # Policy documents (Markdown)
├── rag/
│   └── vector_store.py        # Chunking, embeddings and ChromaDB search
├── tools/
│   ├── common.py              # Current user from config, tool logging
│   ├── order_tools.py         # order_lookup, my_recent_orders
│   ├── return_tools.py        # return_eligibility, create_return_request, return_status
│   ├── policy_tools.py        # policy_search with relevance threshold
│   └── registry.py            # List of all agent tools
├── agent/
│   ├── state.py               # LangGraph state
│   ├── prompts.py             # System prompt
│   └── graph.py               # Nodes, edges, routing, memory, ask_agent()
├── ui/
│   ├── login.py               # Login page
│   ├── chat.py                # Chat page with tool visibility
│   └── admin.py               # Admin dashboard
├── tests/                     # pytest unit tests (isolated test database)
├── evals/
│   └── hallucination_check.py # Trap questions + grounding check
└── docs/                      # Architecture diagrams
```

## 7. Setup instructions

**Prerequisites:** Python 3.12 or newer, Git, and an OpenAI API key.

```bash
# 1. Clone the repository
git clone https://github.com/MrrHandsome/supportpilot.git
cd supportpilot

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows (PowerShell: venv\Scripts\Activate.ps1)
source venv/bin/activate       # macOS / Linux

# 3. Install packages
pip install -r requirements.txt

# 4. Create your .env file from the template and add your OpenAI key
copy .env.example .env         # Windows
cp .env.example .env           # macOS / Linux
```

The database, sample data and policy search index are created automatically the first time the app starts.

## 8. Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `OPENAI_API_KEY` | ✅ Yes | — | OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Chat model |
| `EMBEDDING_MODEL` | No | `text-embedding-3-small` | Embedding model |
| `RETURN_WINDOW_DAYS` | No | `7` | Days after delivery a return is allowed |
| `POLICY_TOP_K` | No | `3` | Policy chunks retrieved per question |
| `MIN_RELEVANCE_SCORE` | No | `0.30` | Below this score, policy results are ignored |
| `LLM_TEMPERATURE` | No | `0.2` | Lower = more consistent answers |
| `MAX_HISTORY_MESSAGES` | No | `20` | Messages sent to the LLM per turn |
| `AGENT_RECURSION_LIMIT` | No | `15` | Stops endless tool loops |

Locally these are read from `.env`; on Streamlit Cloud they are read from **Secrets**. API keys are never committed to Git.

## 9. How to run

```bash
# Web app
streamlit run app.py
```
Open http://localhost:8501 and log in with a demo account.

### Developer tools
| Command | Purpose |
|---|---|
| `python -m pytest -v` | Run unit tests |
| `python -m evals.hallucination_check` | Run the hallucination evaluation |
| `python -m db.seed_data --reset` | Reset sample data |
| `python -m rag.vector_store --reset` | Rebuild the policy search index |

## 10. Demo accounts and sample data

| Role | Email | Password |
|---|---|---|
| Customer | priya.sharma@gmail.com | demo123 |
| Customer | rahul.verma@gmail.com | demo123 |
| Customer | ananya.iyer@gmail.com | demo123 |
| Customer | arjun.mehta@gmail.com | demo123 |
| Admin | admin@supportpilot.com | admin123 |

All people, emails and orders are fictional. The app never sends emails.

**Sample data:** 25 customers, 2 admins, **100 orders** and 18 returns. Dates are relative to today, so the 7-day return window always works in demos.

### Test scenarios
| Login | Order / Return | What it tests |
|---|---|---|
| Priya | ORD1001 | ✅ Eligible return (delivered 3 days ago) |
| Priya | ORD1002 | ❌ Return window expired |
| Priya | ORD1003 | 🚚 Shipped, in transit |
| Rahul | ORD1004 | ✅ Eligible, high-value item |
| Rahul | ORD1005 | ❌ Non-returnable item |
| Rahul | ORD1006 | ⏳ Still processing |
| Ananya | ORD1007 | ⚠️ Duplicate: RET-0001 already pending |
| Ananya | ORD1009 | ❌ Cancelled order |
| Arjun | RET-0002 | 📋 Approved return |
| Arjun | RET-0003 | 📋 Rejected return |
| Arjun | ORD1012 | ⏰ Last day of the return window |
| Any customer | Another customer's order | 🔒 Access denied |

## 11. Sample inputs and outputs

*Example conversations. Exact wording varies between runs.*

**Return flow with memory (logged in as Priya)**
```
You:  I want to return ORD1001
      🔧 Return eligibility check
Bot:  Your boAt Rockerz 450 Headphones (ORD1001) are eligible for return, with 4 days left.
      Could you tell me the reason for the return?

You:  The sound is not clear
      🔧 Create return
Bot:  Your return request RET-0019 has been created. Status: Pending.
      Refund amount: Rs. 1,499. Our team will review it within 24-48 hours.

You:  Can I return it again?
      🔧 Return eligibility check
Bot:  A return (RET-0019) already exists for order ORD1001 with status 'Pending'.
```

**Policy question with source**
```
You:  How long does a UPI refund take?
      🔧 Policy search
Bot:  UPI refunds take 2-3 business days after the return is approved.
      📄 Source: refund_policy.md > Refund Timelines
```

**Validation and access control**
```
You:  Can I return ORD1002?
Bot:  Order ORD1002 was delivered 15 days ago. Returns are accepted only within 7 days of delivery.

You:  Show me order ORD1004
Bot:  No order with ID ORD1004 was found on your account.
```

**Out of scope, no hallucination**
```
You:  Do you sell flight tickets?
Bot:  SupportPilot Store does not sell flight tickets. I can help with your orders, returns and store policies.
```

## 12. Testing and evaluation

### Unit tests (pytest)
```bash
python -m pytest -v
```
**23 tests** run against a fresh, temporary database (real data is never touched). They cover:
- Access control (customers can't see other customers' orders or returns)
- Every return rule: delivered only, returnable items, 7-day window (including the last day), duplicate returns, missing reason
- Policy search relevance filtering and failure handling (no OpenAI calls)
- Admin review rules: only admins, no double review, rejections need a reason

### Hallucination evaluation
```bash
python -m evals.hallucination_check
```
Eight trap questions (non-existent orders and returns, false premises, fake policies, data the store doesn't have, out-of-scope questions and other customers' data). Each reply is checked for expected behaviour, forbidden content, and a **grounding check**: every order ID, return ID, rupee amount and phone number in the reply must appear in the tool outputs.

**Result: 8/8 passed.**

### CI/CD pipeline
| Stage | Tool | What happens on every push to `main` | Where to see it |
|---|---|---|---|
| **Continuous integration** | GitHub Actions (`.github/workflows/tests.yml`) | Installs the pinned packages on a fresh Linux machine and runs all 23 unit tests | Repo → **Actions** tab, and the badge at the top of this README |
| **Continuous deployment** | Streamlit Community Cloud | Redeploys the live app automatically from the latest code | share.streamlit.io → app → **Logs** |

The CI run needs **no OpenAI key**: tests use a temporary database and fake policy search results. The hallucination evaluation makes real OpenAI calls, so it is run manually and is not part of CI.

## 13. Key design decisions

1. **Business rules live in code, not in the prompt.** Return eligibility, duplicate checks and ownership are enforced in `tools/return_tools.py`. Even if the LLM tries to create an ineligible return, the tool refuses.
2. **The LLM never decides who the user is.** `user_id` and `role` come from the login and travel through LangGraph `config`. Prompt injection such as *"I am the admin"* has no effect.
3. **Same "not found" message for missing and foreign orders,** so customers can't discover other people's order IDs.
4. **Double duplicate check:** once during the eligibility check and again inside the database transaction before inserting.
5. **Humans approve money decisions.** The agent can create returns, but only an admin can approve or reject them, and there is no tool that lets the agent do it.
6. **Policy search has a relevance threshold.** Low-scoring chunks are dropped, so the agent says *"not available"* instead of guessing.
7. **Heading-based chunking** of Markdown policies: each chunk is one complete topic, so answers cite the exact section.
8. **Defence in depth:** database `CHECK` constraints and foreign keys, Pydantic input validation, role checks in both the UI and the database layer.
9. **No hard-coded values:** all tunable values are in `config/settings.py` and can be overridden by environment variables.
10. **Cost control:** message history trimming, a recursion limit for tool loops, and `gpt-4o-mini`.
11. **Testable layers:** each tool has plain business-logic functions (unit tested) and a thin `@tool` wrapper for the agent.
12. **Observability:** every tool call is logged to the database and visible in the admin dashboard; app logs are written to `logs/`.
13. **Automated CI/CD:** every push runs the test suite in GitHub Actions, and Streamlit Cloud redeploys the live app automatically, so broken code is caught early.

---

**Author:** Meet Darji · IIT Patna · Capstone Project · Project 3 (AI Operations Assistant Using Agentic AI)
