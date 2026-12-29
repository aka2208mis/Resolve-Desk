import os
import uuid
import requests
import streamlit as st

from landing import render_landing

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="ResolveDesk", layout="wide")

if "resolvedesk_view" not in st.session_state:
    st.session_state.resolvedesk_view = "home"


def open_chat():
    st.session_state.resolvedesk_view = "chat"
    st.rerun()


def open_home():
    st.session_state.resolvedesk_view = "home"
    st.rerun()


if st.session_state.resolvedesk_view == "home":
    render_landing(open_chat)
    st.stop()

if st.button("Back to home", key="rd-back-home"):
    open_home()

st.title("Toy Shop Support")

st.subheader("Demo customer")
customer_options = [f"C{number:03d}" for number in range(1, 21)]
current_customer = st.session_state.get("customer_id")
default_customer_index = (
    customer_options.index(current_customer) if current_customer in customer_options else 0
)
with st.form("demo-customer-login"):
    selected_customer_id = st.selectbox(
        "Choose a customer ID",
        customer_options,
        index=default_customer_index,
        help="Selecting a different demo customer and logging in starts a new chat.",
    )
    login_submitted = st.form_submit_button("Login / switch customer")

if login_submitted:
    try:
        response = requests.post(
            f"{API_URL}/login",
            json={"customer_id": selected_customer_id},
            timeout=10,
        )
        if response.ok:
            customer = response.json()
            previous_customer_id = st.session_state.get("customer_id") or st.query_params.get(
                "customer_id"
            )
            if previous_customer_id and previous_customer_id != customer["id"]:
                st.session_state.messages = []
            st.session_state.customer_id = customer["id"]
            st.session_state.customer_name = customer["name"]
            query_customer = st.query_params.get("customer_id")
            thread_id = st.query_params.get("thread_id")
            if query_customer != customer["id"] or not thread_id:
                thread_id = f"{customer['id']}-{uuid.uuid4().hex}"
            st.session_state.session_id = thread_id
            st.query_params["customer_id"] = customer["id"]
            st.query_params["thread_id"] = thread_id
            st.rerun()
        else:
            st.error(response.json().get("detail", "Login failed"))
    except requests.RequestException:
        st.error("Support service is unavailable.")

customer_id = st.session_state.get("customer_id")
if not customer_id:
    st.info("Enter a demo customer ID to start, from C001 to C020.")
    st.stop()

if not st.session_state.get("session_id") or st.session_state.session_id.endswith("-chat"):
    query_customer = st.query_params.get("customer_id")
    thread_id = st.query_params.get("thread_id")
    if query_customer != customer_id or not thread_id:
        thread_id = f"{customer_id}-{uuid.uuid4().hex}"
    st.session_state.session_id = thread_id
    st.query_params["customer_id"] = customer_id
    st.query_params["thread_id"] = thread_id

st.caption(f"Logged in as {st.session_state.get('customer_name', customer_id)}")

if "messages" not in st.session_state:
    st.session_state.messages = []
    session_id = st.session_state.get("session_id", f"{customer_id}-chat")
    st.session_state.session_id = session_id
    try:
        response = requests.get(
            f"{API_URL}/chat/history/{st.session_state.session_id}",
            timeout=10,
        )
        if response.ok:
            st.session_state.messages = [
                {
                    "role": "user" if row["role"] == "customer" else "assistant",
                    "content": row["message"],
                    "rule_titles": row.get("rule_titles", []),
                    "road": row.get("road", ""),
                }
                for row in response.json()
            ]
    except requests.RequestException:
        pass

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
        if message["role"] == "assistant":
            details = []
            if message.get("road"):
                details.append("Road: " + message["road"])
            if message.get("rule_titles"):
                details.append("Rules checked: " + ", ".join(message["rule_titles"]))
            if details:
                st.caption(" | ".join(details))

prompt = st.chat_input("How can we help?")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    with st.chat_message("assistant"):
        try:
            response = requests.post(
                f"{API_URL}/chat",
                json={
                    "customer_id": customer_id,
                    "session_id": st.session_state.session_id,
                    "message": prompt,
                },
                timeout=20,
            )
            if response.ok:
                result = response.json()
                answer = result["answer"]
                st.write(answer)
                road = result.get("road", "")
                rule_titles = result.get("rule_titles", [])
                details = []
                if road:
                    details.append("Road: " + road)
                if rule_titles:
                    details.append("Rules checked: " + ", ".join(rule_titles))
                if details:
                    st.caption(" | ".join(details))
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "rule_titles": rule_titles,
                        "road": road,
                    }
                )
            else:
                st.error(response.json().get("detail", "The support service failed."))
        except requests.RequestException:
            st.error("I'm having trouble. I can pass you to a person.")
