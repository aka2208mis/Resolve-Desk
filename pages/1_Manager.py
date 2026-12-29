import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="Refund Approval", page_icon="✅")
st.title("Refund approval")

try:
    response = requests.get(f"{API_URL}/manager/refunds", timeout=10)
    refunds = response.json() if response.ok else []
except requests.RequestException:
    refunds = []
    st.error("The support service is unavailable.")

if not refunds:
    st.success("No refund requests are waiting.")

for refund in refunds:
    with st.container(border=True):
        st.subheader(f"Order {refund['order_id']}")
        st.write(f"Customer: {refund['customer_name']} ({refund['customer_id']})")
        st.write(f"Item: {refund['item']} — ₹{refund['amount']:.2f}")
        st.write(f"Reason: {refund['reason']}")
        st.write(f"Rule check: {refund['rule_result']}")
        col1, col2 = st.columns(2)
        if col1.button("Approve", key=f"approve-{refund['id']}"):
            requests.post(
                f"{API_URL}/manager/refunds/{refund['id']}",
                json={"decision": "approved", "decided_by": "Manager"},
                timeout=10,
            )
            st.rerun()
        if col2.button("Reject", key=f"reject-{refund['id']}"):
            requests.post(
                f"{API_URL}/manager/refunds/{refund['id']}",
                json={"decision": "rejected", "decided_by": "Manager"},
                timeout=10,
            )
            st.rerun()
