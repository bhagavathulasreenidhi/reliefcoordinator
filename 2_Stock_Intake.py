import datetime
import pandas as pd
import streamlit as st
import style; style.apply()
from db import query, execute, lookup

st.title("📦 Stock Intake")

donors = lookup("donors", "donor_id", "name")
items = lookup("items", "item_id", "name")
centres = lookup("relief_centres", "centre_id", "name")

if not (donors and items and centres):
    st.warning("Add at least one donor, item and relief centre on the Records page first.")
    st.stop()

st.subheader("Record incoming stock")
with st.form("stock_form", clear_on_submit=True):
    donor = st.selectbox("Donor", list(donors))
    item = st.selectbox("Item", list(items))
    centre = st.selectbox("Received at centre", list(centres))
    qty = st.number_input("Quantity", min_value=1, step=1)
    received = st.date_input("Date received", datetime.date.today())
    if st.form_submit_button("Save stock entry"):
        execute("INSERT INTO stock_entries (donor_id, item_id, centre_id, quantity, date_received) "
                "VALUES (%s, %s, %s, %s, %s)",
                (donors[donor], items[item], centres[centre], int(qty), received))
        st.success("Stock entry saved.")

st.subheader("Import from Excel")
st.caption("Columns needed: donor, item, centre, quantity, date_received. "
           "Names must match the Records page exactly.")
file = st.file_uploader("Upload .xlsx", type=["xlsx"])
if file is not None:
    df = pd.read_excel(file)
    needed = {"donor", "item", "centre", "quantity", "date_received"}
    if not needed.issubset(df.columns):
        st.error(f"Missing columns: {', '.join(needed - set(df.columns))}")
    else:
        # build name -> id maps (strip the "id - " prefix from the dropdown labels)
        d = {k.split(" - ", 1)[1]: v for k, v in donors.items()}
        i = {k.split(" - ", 1)[1]: v for k, v in items.items()}
        c = {k.split(" - ", 1)[1]: v for k, v in centres.items()}
        st.dataframe(df, use_container_width=True, hide_index=True)
        if st.button("Import these rows"):
            ok, bad = 0, []
            for n, row in df.iterrows():
                if row["donor"] in d and row["item"] in i and row["centre"] in c and row["quantity"] > 0:
                    execute("INSERT INTO stock_entries (donor_id, item_id, centre_id, quantity, date_received) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            (d[row["donor"]], i[row["item"]], c[row["centre"]],
                             int(row["quantity"]), pd.to_datetime(row["date_received"]).date()))
                    ok += 1
                else:
                    bad.append(n + 2)   # Excel row number (row 1 is the header)
            st.success(f"Imported {ok} rows.")
            if bad:
                st.warning(f"Skipped rows with unknown names or bad quantity: {bad}")

st.subheader("Recent stock entries")
st.dataframe(pd.DataFrame(query(
    """SELECT s.entry_id, d.name AS donor, i.name AS item, rc.name AS centre,
              s.quantity, s.date_received
       FROM stock_entries s
       JOIN donors d ON d.donor_id = s.donor_id
       JOIN items i ON i.item_id = s.item_id
       JOIN relief_centres rc ON rc.centre_id = s.centre_id
       ORDER BY s.entry_id DESC LIMIT 50""")),
    use_container_width=True, hide_index=True)
