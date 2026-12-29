from types import SimpleNamespace

import pytest
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

import graph as graph_module
from graph import build_graph


class FakeStructuredModel:
    def __init__(self, owner):
        self.owner = owner

    def invoke(self, _messages):
        if self.owner.sort_error:
            raise RuntimeError("sort failed")
        return {"intent": self.owner.intent}


class FakeModel:
    def __init__(self, intent="question", sort_error=False):
        self.intent = intent
        self.sort_error = sort_error
        self.answer_messages = []

    def with_structured_output(self, _schema):
        return FakeStructuredModel(self)

    def invoke(self, messages):
        self.answer_messages.append(messages)
        return SimpleNamespace(content="A short answer based on the rules.")


def graph_input(message):
    return {
        "messages": [HumanMessage(content=message)],
        "intent": "human",
        "rules_text": "",
        "rule_titles": [],
        "customer_id": "C001",
    }


@pytest.fixture
def fake_rule_search(monkeypatch):
    monkeypatch.setattr(
        graph_module,
        "find_rules",
        lambda _box, _question, how_many=2: (["Delivery"], "Delivery takes 3 to 5 days."),
    )
    order = {
        "id": "101",
        "customer_id": "C001",
        "item": "Building Blocks Set",
        "price": 650.0,
        "status": "shipped",
        "delivery_date": "2026-12-31",
    }
    orders = [
        order,
        {
            "id": "105",
            "customer_id": "C001",
            "item": "Robot Toy",
            "price": 800.0,
            "status": "delivered",
            "delivery_date": "2026-12-26",
        },
    ]
    monkeypatch.setattr(
        graph_module,
        "get_order_for_customer",
        lambda customer_id, order_id: (
            order if customer_id == "C001" and str(order_id) == "101" else None
        ),
    )
    monkeypatch.setattr(
        graph_module,
        "list_orders_for_customer",
        lambda customer_id: orders if customer_id == "C001" else [],
    )


@pytest.mark.parametrize(
    ("intent", "expected_text"),
    [
        ("question", "A short answer"),
        ("order", "Order 101 (Building Blocks Set) is shipped."),
        ("refund", "Refunds are not available yet"),
        ("human", "handoff is not built yet"),
    ],
)
def test_each_intent_uses_its_graph_road(fake_rule_search, intent, expected_text):
    model = FakeModel(intent=intent)
    graph = build_graph(model=model, rule_box=object(), checkpointer=InMemorySaver())
    message = "Where is order 101?" if intent == "order" else "What is delivery?"
    result = graph.invoke(
        graph_input(message),
        config={"configurable": {"thread_id": f"road-{intent}"}},
    )

    assert result["intent"] == intent
    assert expected_text in result["messages"][-1].content
    assert result["rule_titles"] == (["Delivery"] if intent == "question" else [])


def test_missing_order_id_lists_orders_for_logged_in_customer(fake_rule_search):
    graph = build_graph(
        model=FakeModel(intent="order"),
        rule_box=object(),
        checkpointer=InMemorySaver(),
    )
    result = graph.invoke(
        graph_input("What orders do I have?"),
        config={"configurable": {"thread_id": "list-orders"}},
    )

    answer = result["messages"][-1].content
    assert "101 (Building Blocks Set)" in answer
    assert "105 (Robot Toy)" in answer
    assert "Which order would you like me to check?" in answer


def test_order_from_another_customer_is_not_revealed(fake_rule_search):
    graph = build_graph(
        model=FakeModel(intent="order"),
        rule_box=object(),
        checkpointer=InMemorySaver(),
    )
    result = graph.invoke(
        graph_input("Check order 102"),
        config={"configurable": {"thread_id": "other-customer-order"}},
    )

    assert result["messages"][-1].content == "I can't find that order on your account."


@pytest.mark.parametrize(
    ("intent", "sort_error"),
    [("not-an-allowed-intent", False), ("question", True)],
)
def test_sorting_failure_or_invalid_intent_falls_back_to_human(
    fake_rule_search, intent, sort_error
):
    model = FakeModel(intent=intent, sort_error=sort_error)
    graph = build_graph(model=model, rule_box=object(), checkpointer=InMemorySaver())
    result = graph.invoke(
        graph_input("Please help me."),
        config={"configurable": {"thread_id": f"fallback-{intent}-{sort_error}"}},
    )

    assert result["intent"] == "human"
    assert "handoff is not built yet" in result["messages"][-1].content


def test_greeting_is_question_and_gets_a_friendly_reply(fake_rule_search):
    model = FakeModel(intent="order")
    graph = build_graph(model=model, rule_box=object(), checkpointer=InMemorySaver())
    result = graph.invoke(
        graph_input("Hello!"),
        config={"configurable": {"thread_id": "greeting"}},
    )

    assert result["intent"] == "question"
    assert result["messages"][-1].content == "Hi! How can I help you with the toy shop?"
    assert not model.answer_messages


def test_rules_are_cleared_between_messages(fake_rule_search):
    model = FakeModel(intent="question")
    graph = build_graph(model=model, rule_box=object(), checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "clear-rules"}}
    first = graph.invoke(graph_input("What is delivery?"), config=config)
    model.intent = "order"
    second = graph.invoke(graph_input("Where is my order?"), config=config)

    assert first["rule_titles"] == ["Delivery"]
    assert second["rule_titles"] == []
    assert second["rules_text"] == ""


def test_only_last_nine_history_messages_are_sent_for_answer(fake_rule_search):
    model = FakeModel(intent="question")
    graph = build_graph(model=model, rule_box=object(), checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "last-nine"}}

    for index in range(5):
        graph.invoke(graph_input(f"Question {index}?"), config=config)

    last_model_messages = model.answer_messages[-1]
    assert len(last_model_messages) == 10  # one system prompt plus nine chat messages
    assert "Question 4?" in last_model_messages[-1].content


def test_thread_ids_keep_chat_histories_separate(fake_rule_search):
    graph = build_graph(
        model=FakeModel(intent="order"),
        rule_box=object(),
        checkpointer=InMemorySaver(),
    )
    first_config = {"configurable": {"thread_id": "chat-one"}}
    second_config = {"configurable": {"thread_id": "chat-two"}}
    graph.invoke(graph_input("First chat message"), config=first_config)
    graph.invoke(graph_input("Second chat message"), config=second_config)

    first_messages = graph.get_state(first_config).values["messages"]
    second_messages = graph.get_state(second_config).values["messages"]
    assert [message.content for message in first_messages if isinstance(message, HumanMessage)] == [
        "First chat message"
    ]
    assert [message.content for message in second_messages if isinstance(message, HumanMessage)] == [
        "Second chat message"
    ]
