import io
import pandas as pd
import streamlit as st
import style; style.apply()
import matplotlib.pyplot as plt
import seaborn as sns
from db import query
import logic

st.title("📊 Reports")

fulfil = logic.fulfilment_report()
stock = pd.DataFrame(query(
    """SELECT rc.name AS centre, i.name AS item, a.available
       FROM available_stock a
       JOIN relief_centres rc ON rc.centre_id = a.centre_id
       JOIN items i ON i.item_id = a.item_id"""))

st.subheader("Location-wise fulfilment")
if fulfil.empty:
    st.info("No approved requests yet, so there is nothing to report.")
else:
    by_location = fulfil.groupby("location")[["requested", "fulfilled"]].sum().reset_index()
    by_location["fulfilment_%"] = (by_location["fulfilled"] / by_location["requested"] * 100).round(1)
    st.dataframe(by_location, use_container_width=True, hide_index=True)

    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(data=by_location, x="location", y="fulfilment_%", ax=ax)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Fulfilled (%)")
    ax.set_title("Fulfilment by location")
    st.pyplot(fig)

    st.subheader("Shortage report")
    shortage = fulfil[fulfil["shortage"] > 0].sort_values("shortage", ascending=False)
    if shortage.empty:
        st.success("No shortages.")
    else:
        st.dataframe(shortage, use_container_width=True, hide_index=True)
        fig2, ax2 = plt.subplots(figsize=(7, 4))
        sns.barplot(data=shortage.groupby("item")["shortage"].sum().reset_index(),
                    x="item", y="shortage", ax=ax2)
        ax2.set_title("Total shortage by item")
        plt.setp(ax2.get_xticklabels(), rotation=30, ha="right")
        st.pyplot(fig2)

st.subheader("Available stock by centre")
if stock.empty:
    st.info("No stock recorded.")
else:
    stock["available"] = stock["available"].astype(int)
    st.dataframe(stock, use_container_width=True, hide_index=True)

# ---- Excel export ----
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    if not fulfil.empty:
        fulfil.to_excel(writer, sheet_name="Fulfilment", index=False)
    if not stock.empty:
        stock.to_excel(writer, sheet_name="Stock", index=False)
    if fulfil.empty and stock.empty:
        pd.DataFrame({"info": ["no data"]}).to_excel(writer, sheet_name="Empty", index=False)
st.download_button("⬇️ Download reports (Excel)", buffer.getvalue(),
                   file_name="relief_reports.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
