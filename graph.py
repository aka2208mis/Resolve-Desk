import os
import re
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv

load_dotenv()

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel

from backend.db import get_order_for_customer, list_orders_for_customer
from rag import find_rules, load_rule_book


Intent = Literal["question", "order", "refund", "human"]


class IntentResult(BaseModel):
    intent: Intent


class ChatState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    intent: Intent
    rules_text: str
    rule_titles: list[str]
    customer_id: str


QUESTION_SYSTEM_PROMPT = """You are a friendly toy shop support assistant.
Answer using ONLY the shop rules provided below.
If the answer is not in those rules, say you don't know and offer a person.
Never make up order details or other shop facts.
Use short, simple sentences.

Shop rules:
{rules_text}
"""

SORT_SYSTEM_PROMPT = """Classify the latest customer message as exactly one intent:
question, order, refund, or human.
Greetings and small talk are question.
Requests to speak to a person are human.
Order numbers and requests about order status or delivery are order.
Return the result in the required structured format.
"""

GREETING_PATTERN = re.compile(
    r"^(?:hi|hello|hey|good morning|good afternoon|good evening|"
    r"thanks|thank you|how are you|who are you|what can you do)[!.? ]*$",
    re.IGNORECASE,
)


def _last_customer_message(messages: list[AnyMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def _is_small_talk(message: str) -> bool:
    return bool(GREETING_PATTERN.fullmatch(message.strip()))


def build_graph(model=None, rule_box=None, checkpointer=None):
    """Build the support graph, loading the rule book once for this app run."""
    box = rule_box if rule_box is not None else load_rule_book()
    model_instance = model

    def get_model():
        nonlocal model_instance
        if model_instance is None:
            from langchain_groq import ChatGroq

            model_instance = ChatGroq(
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                temperature=0,
            )
        return model_instance

    def sort_message(state: ChatState):
        message = _last_customer_message(state["messages"])
        intent: Intent = "human"
        try:
            structured_model = get_model().with_structured_output(IntentResult)
            result = structured_model.invoke(
                [
                    SystemMessage(content=SORT_SYSTEM_PROMPT),
                    HumanMessage(content=message),
                ]
            )
            intent = IntentResult.model_validate(result).intent
            if _is_small_talk(message):
                intent = "question"
        except Exception:
            intent = "human"
        return {
            "intent": intent,
            "rules_text": "",
            "rule_titles": [],
        }

    def search_rules(state: ChatState):
        message = _last_customer_message(state["messages"])
        titles, rules_text = find_rules(box, message, how_many=2)
        return {"rule_titles": titles, "rules_text": rules_text}

    def answer_question(state: ChatState):
        message = _last_customer_message(state["messages"])
        if _is_small_talk(message):
            answer = "Hi! How can I help you with the toy shop?"
        elif not state["rules_text"].strip():
            answer = "I don't know that from the shop rules. I can connect you with a person."
        else:
            prompt = SystemMessage(
                content=QUESTION_SYSTEM_PROMPT.format(rules_text=state["rules_text"])
            )
            response = get_model().invoke([prompt, *state["messages"][-9:]])
            content = response.content
            if not isinstance(content, str) or not content.strip():
                answer = "I don't know that from the shop rules. I can connect you with a person."
            else:
                answer = content.strip()
        return {"messages": [AIMessage(content=answer)]}

    def order_lookup(state: ChatState):
        message = _last_customer_message(state["messages"])
        customer_id = state["customer_id"]
        order_match = re.search(r"\b(?:T\d+|\d{3})\b", message, re.IGNORECASE)

        if order_match:
            order = get_order_for_customer(customer_id, order_match.group(0).upper())
            if not order:
                answer = "I can't find that order on your account."
            else:
                date_label = (
                    "Delivered on"
                    if order["status"].lower() == "delivered"
                    else "Estimated delivery date"
                )
                answer = (
                    f"Order {order['id']} ({order['item']}) is {order['status']}. "
                    f"{date_label}: {order['delivery_date']}."
                )
        else:
            orders = list_orders_for_customer(customer_id)
            if not orders:
                answer = "I can't find any orders on your account."
            elif len(orders) > 1:
                order_list = ", ".join(
                    f"{order['id']} ({order['item']})" for order in orders
                )
                answer = (
                    f"I found these orders on your account: {order_list}. "
                    "Which order would you like me to check?"
                )
            else:
                order = orders[0]
                date_label = (
                    "Delivered on"
                    if order["status"].lower() == "delivered"
                    else "Estimated delivery date"
                )
                answer = (
                    f"Order {order['id']} ({order['item']}) is {order['status']}. "
                    f"{date_label}: {order['delivery_date']}."
                )
        return {"messages": [AIMessage(content=answer)]}

    def refund_placeholder(_state: ChatState):
        return {
            "messages": [
                AIMessage(content="Refunds are not available yet. I can connect you with a person.")
            ]
        }

    def human_placeholder(_state: ChatState):
        return {
            "messages": [
                AIMessage(content="You need help from a person, but handoff is not built yet.")
            ]
        }

    def choose_road(state: ChatState):
        return state["intent"]

    builder = StateGraph(ChatState)
    builder.add_node("sort_message", sort_message)
    builder.add_node("search_rules", search_rules)
    builder.add_node("answer_question", answer_question)
    builder.add_node("order_lookup", order_lookup)
    builder.add_node("refund_placeholder", refund_placeholder)
    builder.add_node("human_placeholder", human_placeholder)
    builder.add_edge(START, "sort_message")
    builder.add_conditional_edges(
        "sort_message",
        choose_road,
        {
            "question": "search_rules",
            "order": "order_lookup",
            "refund": "refund_placeholder",
            "human": "human_placeholder",
        },
    )
    builder.add_edge("search_rules", "answer_question")
    builder.add_edge("answer_question", END)
    builder.add_edge("order_lookup", END)
    builder.add_edge("refund_placeholder", END)
    builder.add_edge("human_placeholder", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())
