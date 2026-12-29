import json
from pathlib import Path
from types import SimpleNamespace
from datetime import date, timedelta

from fastapi.testclient import TestClient
import pytest

import backend.main as main_module
import backend.db as db_module
import graph as graph_module
from backend.db import get_db, get_order_for_customer, init_db
from graph import build_graph

client = TestClient(main_module.app)


class FakeStructuredModel:
    def invoke(self, _messages):
        return {"intent": "question"}


class FakeModel:
    def with_structured_output(self, _schema):
        return FakeStructuredModel()

    def invoke(self, messages):
        assert "Delivery takes 3 to 5 days" in messages[0].content
        return SimpleNamespace(content="Normal delivery takes 3 to 5 days.")


class FakeOrderModel:
    def with_structured_output(self, _schema):
        return self

    def invoke(self, _messages):
        return {"intent": "order"}


@pytest.fixture(autouse=True)
def isolated_demo_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "toy_support.db")
    init_db(reset=True)


def test_login_still_works():
    response = client.post("/login", json={"customer_id": "C001"})
    assert response.status_code == 200
    assert response.json()["id"] == "C001"


def test_demo_data_uses_current_dates_and_keeps_old_orders():
    db = get_db()
    customer = db.execute("SELECT name, email FROM customers WHERE id='C001'").fetchone()
    customer_count = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    orders = {
        row["id"]: row["delivery_date"]
        for row in db.execute(
            "SELECT id, delivery_date FROM orders WHERE id IN ('101', '102', 'T1001')"
        ).fetchall()
    }
    demo_order_ids = [
        row["id"]
        for row in db.execute(
            "SELECT id FROM orders WHERE id BETWEEN '101' AND '108' ORDER BY id"
        ).fetchall()
    ]
    db.close()

    today = date.today()
    assert customer_count == 20
    assert demo_order_ids == [str(order_id) for order_id in range(101, 109)]
    assert customer["name"] == "Riya Sharma"
    assert customer["email"] == "riya@example.com"
    assert orders["101"] == (today + timedelta(days=2)).isoformat()
    assert orders["102"] == (today - timedelta(days=2)).isoformat()
    assert "T1001" in orders


def test_order_lookup_filters_by_customer_id():
    assert get_order_for_customer("C001", "101")["item"] == "Building Blocks Set"
    assert get_order_for_customer("C001", "102") is None


def test_chat_endpoint_displays_road_and_rule_titles_in_history(monkeypatch):
    monkeypatch.setattr(
        graph_module,
        "find_rules",
        lambda _box, _question, how_many=2: (["Delivery"], "Delivery takes 3 to 5 days."),
    )
    monkeypatch.setattr(
        main_module,
        "chat_graph",
        build_graph(model=FakeModel(), rule_box=object()),
    )
    response = client.post(
        "/chat",
        json={
            "customer_id": "C001",
            "session_id": "api-graph-test",
            "message": "How long is delivery?",
        },
    )

    assert response.status_code == 200
    assert response.json()["road"] == "question"
    assert response.json()["rule_titles"] == ["Delivery"]
    history = client.get("/chat/history/api-graph-test").json()
    assistant_reply = next(item for item in history if item["role"] == "assistant")
    assert assistant_reply["road"] == "question"
    assert assistant_reply["rule_titles"] == ["Delivery"]


def test_chat_order_road_uses_logged_in_customer_scope(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "chat_graph",
        build_graph(model=FakeOrderModel(), rule_box=object()),
    )
    own_order = client.post(
        "/chat",
        json={
            "customer_id": "C001",
            "session_id": "order-owner-test",
            "message": "Check order 101",
        },
    )
    other_customer_order = client.post(
        "/chat",
        json={
            "customer_id": "C001",
            "session_id": "order-owner-test",
            "message": "Check order 102",
        },
    )

    assert "Building Blocks Set" in own_order.json()["answer"]
    assert other_customer_order.json()["answer"] == "I can't find that order on your account."


def test_50_message_set_is_complete():
    path = Path(__file__).with_name("test_messages.json")
    messages = json.loads(path.read_text(encoding="utf-8"))
    assert len(messages) == 50
