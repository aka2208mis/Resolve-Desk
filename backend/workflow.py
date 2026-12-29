import os
import re
from datetime import date

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END

from backend.db import get_chat, get_db, load_workflow_state, save_workflow_state
from rag import find_rules, load_rule_book

load_dotenv()

SHOP_RULES_PROMPT = """You are the customer support assistant for a toy shop.
Answer shop questions using ONLY the shop rules provided below.
If the answer is not in the rules, say you don't know and offer a person.
You cannot see orders yet. Never make up an answer.
Use short, simple sentences.

Shop rules:
{rules}
"""


class SupportWorkflow:
    def __init__(self):
        self.rule_book = load_rule_book()
        self.model = None

    def get_model(self):
        if self.model is None:
            from langchain_groq import ChatGroq

            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                raise RuntimeError("GROQ_API_KEY is not configured")
            self.model = ChatGroq(
                api_key=api_key,
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                temperature=0,
            )
        return self.model

    def answer_policy_question(self, session_id: str, rules_text: str) -> str:
        history = get_chat(session_id)
        messages = [SystemMessage(content=SHOP_RULES_PROMPT.format(rules=rules_text))]
        for item in history:
            if item["role"] == "customer":
                messages.append(HumanMessage(content=item["message"]))
            elif item["role"] == "assistant":
                messages.append(AIMessage(content=item["message"]))
        result = self.get_model().invoke(messages)
        if not isinstance(result.content, str) or not result.content.strip():
            raise RuntimeError("Groq returned an empty answer")
        return result.content.strip()

    def classify(self, message: str, state: dict) -> str:
        text = message.lower()
        human_words = ("person", "human", "agent", "support", "speak to", "talk to")
        if any(word in text for word in human_words):
            return "human"
        asks_about_rules = any(
            phrase in text
            for phrase in ("policy", "shop rules", "rule book", "eligibility")
        )
        if asks_about_rules:
            return "policy"
        if any(word in text for word in ("refund", "damaged", "faulty", "broken", "return")):
            return "refund"
        if re.search(r"\bt\d{4}\b", text) or any(
            word in text for word in ("order", "delivery", "tracking", "arrived", "where is")
        ):
            return "order"
        api_key = os.getenv("GROQ_API_KEY")
        if api_key:
            try:
                prompt = (
                    "Return exactly one label: policy, order, refund, or human. "
                    f"Message: {message}"
                )
                label = self.get_model().invoke(prompt).content.strip().lower()
                if label in {"policy", "order", "refund", "human"}:
                    return label
            except Exception:
                pass
        return "policy"

    def refund_result(self, customer_id: str, order_id: str):
        db = get_db()
        order = db.execute(
            "SELECT * FROM orders WHERE id=? AND customer_id=?", (order_id, customer_id)
        ).fetchone()
        existing = db.execute("SELECT status FROM refunds WHERE order_id=?", (order_id,)).fetchone()
        db.close()
        if not order:
            return {"allowed": False, "reason": "The order was not found for this customer.", "rule_result": "Order access check failed"}
        delivery = date.fromisoformat(order["delivery_date"])
        days = (date.today() - delivery).days
        if existing:
            return {"allowed": False, "reason": "This order has already been refunded or has a refund request.", "rule_result": "Existing refund check failed"}
        if days > 7:
            return {"allowed": False, "reason": "The request is outside the 7-day delivery window.", "rule_result": "7-day window check failed"}
        return {
            "allowed": True,
            "reason": "Damaged or faulty item reported within 7 days.",
            "order": dict(order),
            "rule_result": "Damaged/faulty, within 7 days, and no existing refund: passed",
        }

    def run(self, customer_id: str, session_id: str, message: str):
        rule_titles, rules_text = find_rules(self.rule_book, message, how_many=2)
        state = load_workflow_state(session_id)
        state.update({"customer_id": customer_id, "session_id": session_id, "message": message})
        state["road"] = self.classify(message, state)

        if state["road"] == "human":
            answer = "I'll pass this to a person so they can help. A support ticket has been created."
            ticket_id = self.create_ticket(customer_id, session_id, message)
            state["ticket_id"] = ticket_id

        elif state["road"] == "policy":
            if rules_text.strip():
                answer = self.answer_policy_question(session_id, rules_text)
            else:
                answer = "I couldn't look up the shop rules right now. I can pass you to a person."
                state["ticket_id"] = self.create_ticket(customer_id, session_id, message)

        elif state["road"] == "order":
            order_match = re.search(r"\bt\d{4}\b", message, re.I)
            db = get_db()
            if order_match:
                order_id = order_match.group(0).upper()
                row = db.execute(
                    "SELECT id, item, status, delivery_date FROM orders WHERE id=? AND customer_id=?",
                    (order_id, customer_id),
                ).fetchone()
            else:
                row = None
                order_id = None
            db.close()
            if row:
                answer = (
                    f"Order {row['id']} ({row['item']}) is {row['status']} "
                    f"with delivery date {row['delivery_date']}."
                )
                state["order_fail_count"] = 0
            else:
                previous = state.get("order_fail_count", 0)
                state["order_fail_count"] = previous + 1
                if state["order_fail_count"] >= 2:
                    answer = "I couldn't find that order after two attempts. I'll pass you to a person."
                    state["ticket_id"] = self.create_ticket(customer_id, session_id, message)
                else:
                    answer = "Please check the order number (for example, T1001) and send it again."

        else:
            order_match = re.search(r"\bt\d{4}\b", message, re.I)
            if not order_match:
                answer = "Please send the order number (for example, T1001) for the damaged or faulty item."
                state["refund_fail_count"] = state.get("refund_fail_count", 0) + 1
            else:
                order_id = order_match.group(0).upper()
                damaged = any(word in message.lower() for word in ("damaged", "faulty", "broken"))
                result = self.refund_result(customer_id, order_id)
                if not damaged:
                    answer = "I can request a refund only for a toy that arrived damaged or faulty."
                    state["refund_result"] = "Damaged/faulty check failed"
                elif not result["allowed"]:
                    answer = f"I can't request this refund. {result['reason']}"
                    state["refund_result"] = result["rule_result"]
                else:
                    db = get_db()
                    now = date.today().isoformat()
                    db.execute(
                        "INSERT OR IGNORE INTO refunds "
                        "(order_id, session_id, amount, reason, status, decided_by, rule_result, created_at, updated_at) "
                        "VALUES (?, ?, ?, ?, 'pending', NULL, ?, ?, ?)",
                        (
                            order_id,
                            session_id,
                            result["order"]["price"],
                            result["reason"],
                            result["rule_result"],
                            now,
                            now,
                        ),
                    )
                    db.commit()
                    db.close()
                    answer = (
                        "Your refund request has been sent to a manager. "
                        "No refund has been recorded as approved."
                    )
                    state["refund_status"] = "pending"

        save_workflow_state(session_id, customer_id, state)
        return {
            "answer": answer,
            "road": state["road"],
            "state": state,
            "rule_titles": rule_titles,
        }

    def create_ticket(self, customer_id: str, session_id: str, summary: str):
        from backend.db import get_chat

        db = get_db()
        history = get_chat(session_id)
        cursor = db.execute(
            "INSERT INTO tickets(customer_id, summary, chat_history, status, created_at) "
            "VALUES (?, ?, ?, 'open', ?)",
            (customer_id, summary, __import__("json").dumps(history), date.today().isoformat()),
        )
        db.commit()
        ticket_id = cursor.lastrowid
        db.close()
        return ticket_id
