import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="Support Tickets", page_icon="🎫")
st.title("Support tickets")

try:
    response = requests.get(f"{API_URL}/tickets", timeout=10)
    tickets = response.json() if response.ok else []
except requests.RequestException:
    tickets = []
    st.error("The support service is unavailable.")

if not tickets:
    st.success("No open tickets.")

for ticket in tickets:
    with st.expander(f"#{ticket['id']} — {ticket['customer_name']}"):
        st.write(ticket["summary"])
        st.caption(f"Status: {ticket['status']}")
        for message in ticket["chat_history"]:
            st.write(f"**{message['role'].title()}:** {message['message']}")
