import streamlit as st
import style; style.apply()
from db import lookup
import logic

st.title("🆘 Relief Requests")

locations = lookup("affected_locations", "location_id", "name")
items = lookup("items", "item_id", "name")

st.subheader("1. New request")
if not (locations and items):
    st.warning("Add affected locations and items on the Records page first.")
else:
    location = st.selectbox("Affected location", list(locations))
    urgency = st.selectbox("Urgency", ["Critical", "High", "Medium", "Low"], index=1)
    chosen = st.multiselect("Items needed", list(items))
    with st.form("request_form", clear_on_submit=True):
        quantities = {name: st.number_input(f"Quantity of {name}", min_value=1, step=1, key=f"q_{name}")
                      for name in chosen}
        if st.form_submit_button("Submit request"):
            if not chosen:
                st.error("Choose at least one item.")
            else:
                rid = logic.add_request(locations[location], urgency,
                                        [(items[n], int(q)) for n, q in quantities.items()])
                st.success(f"Request #{rid} created (Pending approval).")

st.subheader("2. Priority queue and approval")
st.caption("Score = urgency weight + population affected (max 30) + waiting time (max 20).")
queue = logic.priority_table()
if queue.empty:
    st.info("No pending or approved requests.")
else:
    st.dataframe(queue, use_container_width=True, hide_index=True)
    pending = queue[queue["status"] == "Pending"]["request_id"].tolist()
    if pending:
        rid = st.selectbox("Pending request", pending)
        col1, col2 = st.columns(2)
        if col1.button("✅ Approve"):
            logic.approve_request(int(rid))
            st.rerun()
        if col2.button("❌ Reject"):
            logic.reject_request(int(rid))
            st.rerun()
