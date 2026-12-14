import pandas as pd
import streamlit as st
import style; style.apply()
from db import query, execute

st.title("📋 Records")
st.caption("Relief centres, affected locations, donors and items.")

DONOR_TYPES = ["Individual", "NGO", "Company", "Government"]
CATEGORIES = ["Food", "Water", "Medical", "Shelter", "Hygiene", "Clothing"]


def section(tab, table, fields):
    """Add-form + table for one master-data table.
    fields = [(column, label, 'text' | 'number' | [choices])]"""
    with tab:
        with st.form(f"add_{table}", clear_on_submit=True):
            values = {}
            for col, label, kind in fields:
                if kind == "text":
                    values[col] = st.text_input(label)
                elif kind == "number":
                    values[col] = st.number_input(label, min_value=0, step=1)
                else:
                    values[col] = st.selectbox(label, kind)
            if st.form_submit_button("Add"):
                first = fields[0][0]
                if not str(values[first]).strip():
                    st.error(f"{fields[0][1]} is required.")
                else:
                    cols = ", ".join(values)
                    marks = ", ".join(["%s"] * len(values))
                    execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})",
                            list(values.values()))
                    st.success("Added.")
        st.dataframe(pd.DataFrame(query(f"SELECT * FROM {table}")),
                     use_container_width=True, hide_index=True)


t1, t2, t3, t4 = st.tabs(["Relief centres", "Affected locations", "Donors", "Items"])
section(t1, "relief_centres", [("name", "Centre name", "text"),
                               ("location", "Location", "text"),
                               ("contact", "Contact", "text")])
section(t2, "affected_locations", [("name", "Location name", "text"),
                                   ("district", "District", "text"),
                                   ("population_affected", "Population affected", "number")])
section(t3, "donors", [("name", "Donor name", "text"),
                       ("donor_type", "Type", DONOR_TYPES),
                       ("contact", "Contact", "text")])
section(t4, "items", [("name", "Item name", "text"),
                      ("category", "Category", CATEGORIES),
                      ("unit", "Unit (bag, kit, piece...)", "text")])
