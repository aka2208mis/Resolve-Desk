import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "toy_support.db"


def get_db():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(reset=False):
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            item TEXT NOT NULL,
            price REAL NOT NULL,
            status TEXT NOT NULL,
            delivery_date TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            rule_titles TEXT NOT NULL DEFAULT '[]',
            road TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workflow_state (
            session_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            state TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS refunds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE,
            session_id TEXT,
            amount REAL NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL,
            decided_by TEXT,
            rule_result TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT NOT NULL,
            summary TEXT NOT NULL,
            chat_history TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT NOT NULL
        );
        """
    )
    chat_columns = {row[1] for row in db.execute("PRAGMA table_info(chat_messages)").fetchall()}
    if "rule_titles" not in chat_columns:
        db.execute("ALTER TABLE chat_messages ADD COLUMN rule_titles TEXT NOT NULL DEFAULT '[]'")
    if "road" not in chat_columns:
        db.execute("ALTER TABLE chat_messages ADD COLUMN road TEXT NOT NULL DEFAULT ''")
    refund_columns = {row[1] for row in db.execute("PRAGMA table_info(refunds)").fetchall()}
    if "session_id" not in refund_columns:
        db.execute("ALTER TABLE refunds ADD COLUMN session_id TEXT")
    if reset:
        db.execute("DELETE FROM tickets")
        db.execute("DELETE FROM refunds")
        db.execute("DELETE FROM chat_messages")
        db.execute("DELETE FROM workflow_state")
        db.execute("DELETE FROM orders")
        db.execute("DELETE FROM customers")
    customers = [
        ("C001", "Riya Sharma", "riya@example.com"),
        ("C002", "Aman Verma", "aman@example.com"),
        ("C003", "Priya Nair", "priya@example.com"),
        ("C004", "Rahul Gupta", "rahul@example.com"),
        ("C005", "Sneha Patil", "sneha@example.com"),
        ("C006", "Arjun Reddy", "arjun@example.com"),
        ("C007", "Kavya Iyer", "kavya@example.com"),
        ("C008", "Vikram Singh", "vikram@example.com"),
        ("C009", "Ananya Das", "ananya@example.com"),
        ("C010", "Rohan Mehta", "rohan@example.com"),
        ("C011", "Meera Joshi", "meera@example.com"),
        ("C012", "Karan Malhotra", "karan@example.com"),
        ("C013", "Pooja Kulkarni", "pooja@example.com"),
        ("C014", "Aditya Rao", "aditya@example.com"),
        ("C015", "Neha Kapoor", "neha@example.com"),
        ("C016", "Siddharth Jain", "siddharth@example.com"),
        ("C017", "Ishita Banerjee", "ishita@example.com"),
        ("C018", "Manish Yadav", "manish@example.com"),
        ("C019", "Divya Menon", "divya@example.com"),
        ("C020", "Farhan Khan", "farhan@example.com"),
    ]
    db.executemany(
        """
        INSERT INTO customers(id, name, email) VALUES (?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET name=excluded.name, email=excluded.email
        """,
        customers,
    )

    today = date.today()
    relative_orders = [
        ("101", "C001", "Building Blocks Set", 650, "shipped", None, 2),
        ("102", "C002", "Remote Control Car", 1200, "delivered", 2, None),
        ("103", "C003", "Soft Teddy Bear", 450, "processing", None, 5),
        ("104", "C004", "Wooden Puzzle", 350, "delivered", 12, None),
        ("105", "C001", "Robot Toy", 800, "delivered", 3, None),
        ("106", "C005", "Doll House", 1800, "shipped", None, 1),
        ("107", "C006", "Cricket Set", 950, "delivered", 7, None),
        ("108", "C007", "Art and Craft Kit", 550, "delivered", 8, None),
        ("T1001", "C001", "Robot Bear", 1299.00, "Delivered", 3, None),
        ("T1002", "C001", "Wooden Train", 899.00, "In transit", None, 2),
        ("T1003", "C002", "Space Rocket", 1499.00, "Delivered", 10, None),
        ("T1004", "C003", "Doll House", 2499.00, "Delivered", 5, None),
    ]
    orders = []
    for order_id, customer_id, item, price, status, delivered_days_ago, arrives_in_days in relative_orders:
        if delivered_days_ago is not None:
            delivery_date = today - timedelta(days=delivered_days_ago)
        else:
            delivery_date = today + timedelta(days=arrives_in_days)
        orders.append(
            (order_id, customer_id, item, price, status, delivery_date.isoformat())
        )
    db.executemany(
        """
        INSERT INTO orders(id, customer_id, item, price, status, delivery_date)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            customer_id=excluded.customer_id,
            item=excluded.item,
            price=excluded.price,
            status=excluded.status,
            delivery_date=excluded.delivery_date
        """,
        orders,
    )
    db.commit()
    db.close()


def save_chat(session_id, customer_id, role, message, rule_titles=None, road=""):
    db = get_db()
    db.execute(
        "INSERT INTO chat_messages(session_id, customer_id, role, message, rule_titles, road, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            session_id,
            customer_id,
            role,
            message,
            json.dumps(rule_titles or []),
            road,
            datetime.utcnow().isoformat(),
        ),
    )
    db.commit()
    db.close()


def get_order_for_customer(customer_id, order_id):
    db = get_db()
    row = db.execute(
        "SELECT id, customer_id, item, price, status, delivery_date "
        "FROM orders WHERE id=? AND customer_id=?",
        (str(order_id), customer_id),
    ).fetchone()
    db.close()
    return dict(row) if row else None


def list_orders_for_customer(customer_id):
    db = get_db()
    rows = db.execute(
        "SELECT id, customer_id, item, price, status, delivery_date "
        "FROM orders WHERE customer_id=? ORDER BY id",
        (customer_id,),
    ).fetchall()
    db.close()
    return [dict(row) for row in rows]


def get_chat(session_id):
    db = get_db()
    rows = db.execute(
        "SELECT role, message, rule_titles, road, created_at "
        "FROM chat_messages WHERE session_id=? ORDER BY id",
        (session_id,),
    ).fetchall()
    db.close()
    return [
        {**dict(row), "rule_titles": json.loads(row["rule_titles"])}
        for row in rows
    ]


def save_workflow_state(session_id, customer_id, state):
    db = get_db()
    db.execute(
        "INSERT INTO workflow_state(session_id, customer_id, state, updated_at) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(session_id) DO UPDATE SET customer_id=excluded.customer_id, "
        "state=excluded.state, updated_at=excluded.updated_at",
        (session_id, customer_id, json.dumps(state), datetime.utcnow().isoformat()),
    )
    db.commit()
    db.close()


def load_workflow_state(session_id):
    db = get_db()
    row = db.execute(
        "SELECT state FROM workflow_state WHERE session_id=?", (session_id,)
    ).fetchone()
    db.close()
    return json.loads(row["state"]) if row else {}

