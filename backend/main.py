import json
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from backend.db import get_chat, get_db, init_db, save_chat
from graph import build_graph

init_db()
chat_graph = build_graph()

app = FastAPI(title="Toy Shop Support Bot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    customer_id: str


class ChatRequest(BaseModel):
    customer_id: str
    session_id: str
    message: str


class DecisionRequest(BaseModel):
    decision: str
    decided_by: str = "Manager"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/login")
def login(request: LoginRequest):
    db = get_db()
    customer = db.execute(
        "SELECT id, name, email FROM customers WHERE id=?", (request.customer_id.strip().upper(),)
    ).fetchone()
    db.close()
    if not customer:
        raise HTTPException(status_code=401, detail="Unknown pretend customer ID")
    return dict(customer)


@app.post("/chat")
def chat(request: ChatRequest):
    db = get_db()
    customer = db.execute(
        "SELECT id FROM customers WHERE id=?", (request.customer_id.strip().upper(),)
    ).fetchone()
    db.close()
    if not customer:
        raise HTTPException(status_code=401, detail="Login required")
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    customer_id = customer["id"]
    save_chat(request.session_id, customer_id, "customer", request.message)
    try:
        result = chat_graph.invoke(
            {
                "messages": [HumanMessage(content=request.message)],
                "intent": "human",
                "rules_text": "",
                "rule_titles": [],
                "customer_id": customer_id,
            },
            config={"configurable": {"thread_id": request.session_id}},
        )
        answer = str(result["messages"][-1].content)
        road = result["intent"]
        rule_titles = result["rule_titles"]
    except Exception:
        answer = "I'm having trouble. You need help from a person, but handoff is not built yet."
        road = "human"
        rule_titles = []
    save_chat(
        request.session_id,
        customer_id,
        "assistant",
        answer,
        rule_titles,
        road,
    )
    return {"answer": answer, "road": road, "rule_titles": rule_titles}


@app.get("/orders")
def orders(customer_id: str):
    db = get_db()
    rows = db.execute(
        "SELECT id, item, price, status, delivery_date FROM orders WHERE customer_id=?",
        (customer_id,),
    ).fetchall()
    db.close()
    return [dict(row) for row in rows]


@app.get("/chat/history/{session_id}")
def chat_history(session_id: str):
    return get_chat(session_id)


@app.get("/manager/refunds")
def pending_refunds():
    db = get_db()
    rows = db.execute(
        """
        SELECT r.id, r.order_id, r.amount, r.reason, r.rule_result,
               o.item, o.customer_id, c.name AS customer_name
        FROM refunds r
        JOIN orders o ON o.id=r.order_id
        JOIN customers c ON c.id=o.customer_id
        WHERE r.status='pending'
        ORDER BY r.created_at DESC
        """
    ).fetchall()
    db.close()
    return [dict(row) for row in rows]


@app.post("/manager/refunds/{refund_id}")
def decide_refund(refund_id: int, request: DecisionRequest):
    if request.decision not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Decision must be approved or rejected")
    db = get_db()
    refund = db.execute("SELECT id, order_id, session_id, status FROM refunds WHERE id=?", (refund_id,)).fetchone()
    if not refund:
        db.close()
        raise HTTPException(status_code=404, detail="Refund request not found")
    if refund["status"] == "pending":
        db.execute(
            "UPDATE refunds SET status=?, decided_by=?, updated_at=? WHERE id=?",
            (request.decision, request.decided_by, datetime.utcnow().isoformat(), refund_id),
        )
        db.commit()
    db.close()
    if refund["status"] == "pending" and refund["session_id"]:
        message = (
            f"Manager {request.decision} the refund for order {refund['order_id']}."
            if request.decision == "approved"
            else f"Manager rejected the refund request for order {refund['order_id']}."
        )
        save_chat(refund["session_id"], "", "assistant", message)
    return {"id": refund_id, "order_id": refund["order_id"], "status": request.decision}


@app.get("/tickets")
def tickets():
    db = get_db()
    rows = db.execute(
        """
        SELECT t.id, t.customer_id, t.summary, t.chat_history, t.status, t.created_at,
               c.name AS customer_name
        FROM tickets t
        JOIN customers c ON c.id=t.customer_id
        WHERE t.status='open'
        ORDER BY t.id DESC
        """
    ).fetchall()
    db.close()
    return [
        {
            **dict(row),
            "chat_history": json.loads(row["chat_history"]),
        }
        for row in rows
    ]
