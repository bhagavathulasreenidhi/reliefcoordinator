import pandas as pd
import streamlit as st
import style; style.apply()
from db import query
import logic

st.title("🚚 Allocation & Dispatch")

item_names = {r["item_id"]: r["name"] for r in query("SELECT item_id, name FROM items")}

# ---- Step 1: reserve ----
st.subheader("1. Reserve stock (Approved requests, highest priority first)")
queue = logic.priority_table(statuses=("Approved",))
if queue.empty:
    st.info("No approved requests waiting for stock.")
else:
    st.dataframe(queue, use_container_width=True, hide_index=True)
    rid = st.selectbox("Request to reserve", queue["request_id"].tolist())
    if st.button("Reserve stock"):
        try:
            result = logic.reserve_stock(int(rid))
            if result["reserved"] == 0:
                st.error("No stock available for this request.")
            else:
                st.success(f"Reserved {result['reserved']} units for request #{rid}.")
            for item_id, short in result["shortages"].items():
                st.warning(f"Shortage: {short} units of {item_names[item_id]} could not be covered.")
        except ValueError as e:
            st.error(str(e))

# ---- Step 2: dispatch ----
st.subheader("2. Dispatch (Reserved requests)")
reserved = query(
    """SELECT r.request_id, al.name AS location, r.urgency
       FROM requests r JOIN affected_locations al ON al.location_id = r.location_id
       WHERE r.status = 'Reserved' ORDER BY r.request_id""")
if not reserved:
    st.info("Nothing reserved yet.")
else:
    st.dataframe(pd.DataFrame(reserved), use_container_width=True, hide_index=True)
    rid2 = st.selectbox("Request to dispatch", [r["request_id"] for r in reserved])
    if st.button("Dispatch"):
        try:
            n = logic.dispatch_request(int(rid2))
            st.success(f"Dispatched from {n} centre(s).")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

# ---- Step 3: delivery confirmation ----
st.subheader("3. Confirm delivery")
transit = query(
    """SELECT d.dispatch_id, d.request_id, rc.name AS from_centre, d.dispatched_at
       FROM dispatches d JOIN relief_centres rc ON rc.centre_id = d.centre_id
       WHERE d.status = 'In Transit' ORDER BY d.dispatch_id""")
if not transit:
    st.info("No dispatches in transit.")
else:
    st.dataframe(pd.DataFrame(transit), use_container_width=True, hide_index=True)
    did = st.selectbox("Dispatch to confirm", [t["dispatch_id"] for t in transit])
    if st.button("Mark delivered"):
        try:
            logic.confirm_delivery(int(did))
            st.success("Delivery confirmed.")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

# ---- Packing list ----
st.subheader("Packing list")
packing = pd.DataFrame(query(
    """SELECT rs.request_id, rc.name AS from_centre, i.name AS item, rs.qty_reserved
       FROM reservations rs
       JOIN relief_centres rc ON rc.centre_id = rs.centre_id
       JOIN items i ON i.item_id = rs.item_id
       ORDER BY rs.request_id, rc.name"""))
st.dataframe(packing, use_container_width=True, hide_index=True)
