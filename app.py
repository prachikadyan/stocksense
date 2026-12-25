import csv
import json
import streamlit as st
from agent import agent

st.title("StockSense")
state = st.session_state
state.setdefault("history", [])
state.setdefault("order", None)

question = st.chat_input("Ask about stock or reorders")
if question:
    state.order = None
    sent = state.history + [{"role": "user", "content": question}]
    result = agent.invoke({"messages": sent})
    state.history = result["messages"]

    calls = {}
    for m in result["messages"][len(sent) - 1:]:
        for call in getattr(m, "tool_calls", []):
            calls[call["id"]] = call["args"]
        if m.type == "tool" and m.name == "recommend_reorder":
            data = json.loads(m.content)
            if data.get("order_quantity", 0) > 0:
                args = calls[m.tool_call_id]
                state.order = [args["item_id"], args["store_id"],
                               data["order_quantity"]]

for m in state.history:
    if m.type in ("human", "ai") and m.text:
        st.chat_message(m.type).write(m.text)

if state.order:
    item, store, qty = state.order
    if st.button(f"Approve draft order: {qty} x {item} for {store}"):
        with open("orders.csv", "a", newline="") as f:
            csv.writer(f).writerow(state.order)
        state.order = None
        st.success("Saved to orders.csv")