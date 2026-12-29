# Toy Shop Support Bot

A portfolio customer-support chatbot for a pretend toy shop. It uses FastAPI,
LangGraph, Groq, Chroma, SQLite, and Streamlit. Refunds require a manager
decision; the bot never approves or records a refund itself.

## Start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn backend.main:app --reload --port 8000
```

In another terminal:

```bash
streamlit run app.py
```

Open Streamlit at `http://localhost:8501`. Demo customers:

| Customer ID | Name |
|---|---|
| C001 | Maya |
| C002 | Leo |
| C003 | Priya |

Use the Streamlit sidebar to log in. Manager and ticket pages are separate
Streamlit pages under `pages/`.

## Tests

```bash
pytest -q
```

The test set in `tests/test_messages.json` contains 50 messages covering policy,
order, refund, human, and trick cases.

## Architecture

- Streamlit pages call only the FastAPI backend.
- FastAPI authenticates customer IDs and applies order access checks.
- LangGraph routes every message to exactly one road.
- SQLite persists chat, state, refunds, and tickets.
- Chroma stores policy passages with rule names.
- Groq sorts and rephrases messages; deterministic code and database rules make
  the actual refund decision.
