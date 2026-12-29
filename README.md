# ResolveDesk

**An AI customer-support assistant that checks the shop's rules before it answers.**

[**Try the live demo**](https://resolve-desk-i3eyw2y6uphhyx9hzna78t.streamlit.app/) · Python · LangGraph · RAG · FastAPI · Streamlit · Docker

ResolveDesk is a support chatbot for a fictional online toy shop. It answers policy questions from a written rule book, looks up orders, and shows which rules it checked.

## The problem

A plain AI chatbot is risky in customer support. It can invent policies, and it can reveal one customer's order to another if access control lives only in the prompt.

ResolveDesk uses the language model for understanding and wording. Ordinary Python code controls data access.

## What it does

- **Sorts every message** into one of four routes: question, order, refund or human help.
- **Answers policy questions** using retrieval-augmented generation (RAG) over the shop's rule book, and names the rules it checked.
- **Looks up orders** with status and delivery date, limited to the logged-in customer.
- **Admits what it doesn't know.** The model is told to answer only from the retrieved rules, or say it doesn't know and offer a person.
- **Remembers the conversation** by saving chat history in SQLite.

## Try it in one minute

Open the demo, choose a customer and send these messages:

| Log in as | Ask | What it shows |
|---|---|---|
| C001 | `How long is delivery?` | A policy answer with the rules checked |
| C001 | `Where is my order T1002?` | An order lookup |
| C002 | `Where is my order T1002?` | Access control: this order belongs to C001, so the bot won't show it |
| C002 | `Where is my order?` | The bot lists that customer's orders and asks which one |

All customers and orders are made up. Please don't enter real personal details.

## How it works

```mermaid
flowchart TD
    A[Streamlit chat page] --> B[FastAPI backend]
    B --> C[LangGraph workflow]
    C --> D{Sort the message<br/>Groq LLM}
    D -->|question| E[Search the rule book<br/>Chroma]
    E --> F[Answer from those rules<br/>Groq LLM]
    D -->|order| G[Look up the order<br/>SQLite, no LLM]
    D -->|refund| H[Refund route<br/>in progress]
    D -->|human| I[Handoff route<br/>in progress]
```

## Design decisions

| Decision | Why |
|---|---|
| **Order access is enforced in code** | Every lookup is filtered by customer ID, so a cleverly worded message can't talk the bot into showing someone else's order. |
| **Order replies don't use the LLM** | Status and dates are filled in straight from the database, so the model can't invent them. |
| **The model returns a structured route** | Its choice is validated with Pydantic, so only the four known routes are accepted. |
| **Failed sorting goes to the human route** | If the model is down or returns something invalid, the bot doesn't guess. |
| **The model name is a setting** | It can be swapped through `GROQ_MODEL` without changing code. |

## Tech stack

| Part | Tool |
|---|---|
| Workflow | LangGraph, LangChain |
| Language model | `openai/gpt-oss-20b` on Groq |
| Rule search | Chroma with a local embedding model |
| Backend | FastAPI |
| Frontend | Streamlit |
| Database | SQLite |
| Tracing | LangSmith (optional) |
| Packaging | Docker, Docker Compose |

## Project status

| Feature | Status |
|---|---|
| Message sorting | Working |
| Policy answers with rule names | Working |
| Order lookup with access control | Working |
| Saved chat history | Working |
| Refund checks with manager approval | In progress |
| Handoff to a person with a support ticket | In progress |
| Measured accuracy on a 50-message test set | Planned |

The demo login is a customer picker with no password. A production version would need real authentication.

## Run it locally

You need Python 3.11 or newer and a [Groq API key](https://console.groq.com/keys).

**1. Install the project.** From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

**2. Add your key** to `.env` as `GROQ_API_KEY`.

**3. Start the backend and the chat page together:**

```bash
python run_dev.py
```

Then open http://localhost:8501.

### Or use Docker

Create `.env` as above, then run:

```bash
docker compose up --build
```

Docker Compose waits for the backend's health check to pass before it starts the chat page.

### Run the tests

```bash
pytest -q
```

## Main files

```text
app.py               Chat page
landing.py           Landing page
graph.py             LangGraph workflow and the four routes
rag.py               Rule book loading and search
backend/             FastAPI app and database access
policies/            The shop's rule book
docker-compose.yml   Runs the backend and chat page together
```