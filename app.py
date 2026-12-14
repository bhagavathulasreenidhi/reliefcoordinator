"""Home page / dashboard. Run with:  streamlit run app.py"""
import datetime
import html

import pandas as pd
import streamlit as st

import logic
from db import query

st.set_page_config(page_title="Relief Coordinator", page_icon="🚚", layout="wide")
import style; style.apply()

LOW_STOCK = 50   # items at or below this quantity are flagged as low

STAGES = [("Pending", "#F59E0B", "🕒"), ("Approved", "#3B82F6", "✅"),
          ("Reserved", "#8B5CF6", "📦"), ("Dispatched", "#0EA5E9", "🚚"),
          ("Delivered", "#2E7D32", "🎯")]
URGENCY_COLOR = {"Critical": "#DC2626", "High": "#EA580C", "Medium": "#CA8A04", "Low": "#16A34A"}
STATUS_COLOR = {s: c for s, c, _ in STAGES}

st.markdown("""
<style>
.block-container{padding-top:1.5rem;max-width:1250px}
.hero{background:linear-gradient(120deg,#14532D,#2E7D32 55%,#0F766E);color:#fff;border-radius:18px;
      padding:1.6rem 2rem;margin-bottom:1.2rem;box-shadow:0 6px 18px rgba(20,83,45,.25)}
.hero h1{color:#fff!important;margin:0;font-size:2rem;border:none!important;padding:0!important}
.hero p{margin:.3rem 0 0;opacity:.9}
.chips{margin-top:.8rem}
.chip{display:inline-block;background:rgba(255,255,255,.16);border-radius:20px;padding:.2rem .8rem;
      margin:0 .4rem .3rem 0;font-size:.82rem}
.kpi{background:#fff;border:1px solid #C5CDA0;border-radius:14px;padding:1rem 1.1rem;
     box-shadow:0 2px 8px rgba(0,0,0,.06);border-top:5px solid var(--c)}
.kpi .l{font-size:.78rem;color:#5b6b5b;text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.kpi .v{font-size:1.9rem;font-weight:800;color:var(--c);line-height:1.2}
.kpi .s{font-size:.78rem;color:#6b7a6b}
.sec{font-size:1.15rem;font-weight:700;color:#1E2B1E;margin:1.4rem 0 .6rem;
     border-left:5px solid #2E7D32;padding-left:.6rem}
.pipe{display:flex;gap:.5rem;align-items:stretch;flex-wrap:wrap}
.stage{flex:1;min-width:130px;background:#fff;border:1px solid #C5CDA0;border-radius:14px;
       padding:.8rem 1rem;text-align:center;border-bottom:5px solid var(--c);
       box-shadow:0 2px 8px rgba(0,0,0,.05)}
.stage .n{font-size:1.8rem;font-weight:800;color:var(--c)}
.stage .t{font-size:.85rem;color:#3d4b3d;font-weight:600}
.arrow{align-self:center;color:#8a9a6a;font-size:1.4rem}
table.t{width:100%;border-collapse:separate;border-spacing:0;background:#fff;border:2px solid #C5CDA0;
        border-radius:12px;overflow:hidden;font-size:.9rem}
table.t th{background:#E4EAC4;color:#1E2B1E;text-align:left;padding:.6rem .8rem;border-bottom:2px solid #C5CDA0}
table.t td{padding:.55rem .8rem;border-bottom:1px solid #E3E8CC;color:#1E2B1E}
table.t tr:last-child td{border-bottom:none}
table.t tr:nth-child(even) td{background:#FAFBF1}
.badge{display:inline-block;color:#fff;border-radius:12px;padding:.1rem .65rem;font-size:.78rem;font-weight:600}
.bar{background:#E4EAC4;border-radius:6px;height:10px;width:100%;min-width:90px}
.bar>div{background:#2E7D32;height:10px;border-radius:6px}
.alert{background:#FEF2F2;border:1px solid #FCA5A5;border-left:6px solid #DC2626;border-radius:10px;
       padding:.5rem .8rem;margin-bottom:.45rem;color:#7F1D1D;font-size:.88rem}
.ok{background:#F0FDF4;border:1px solid #86EFAC;border-left:6px solid #16A34A;border-radius:10px;
    padding:.6rem .8rem;color:#14532D;font-size:.9rem}
</style>
""", unsafe_allow_html=True)


def e(x):
    return html.escape(str(x))


def kpi(label, value, sub, color):
    return (f'<div class="kpi" style="--c:{color}"><div class="l">{label}</div>'
            f'<div class="v">{value}</div><div class="s">{sub}</div></div>')


def table(headers, rows):
    """rows = list of lists of ready-made HTML strings."""
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def badge(text, color):
    return f'<span class="badge" style="background:{color}">{e(text)}</span>'


# ---------------- data ----------------
try:
    received = int(query("SELECT COALESCE(SUM(quantity),0) AS n FROM stock_entries")[0]["n"])
    available = int(query("SELECT COALESCE(SUM(available),0) AS n FROM available_stock")[0]["n"])
    reserved = int(query("SELECT COALESCE(SUM(qty_reserved),0) AS n FROM reservations")[0]["n"])
    status_counts = {r["status"]: r["n"] for r in
                     query("SELECT status, COUNT(*) AS n FROM requests GROUP BY status")}
    people = int(query(
        """SELECT COALESCE(SUM(population_affected),0) AS n FROM affected_locations
           WHERE location_id IN (SELECT location_id FROM requests
                                 WHERE status IN ('Pending','Approved','Reserved','Dispatched'))""")[0]["n"])
    by_category = pd.DataFrame(query(
        """SELECT i.category, SUM(a.available) AS available
           FROM available_stock a JOIN items i ON i.item_id = a.item_id
           GROUP BY i.category ORDER BY i.category"""))
    stock_rows = query(
        """SELECT rc.name AS centre, i.name AS item, a.available
           FROM available_stock a
           JOIN relief_centres rc ON rc.centre_id = a.centre_id
           JOIN items i ON i.item_id = a.item_id
           ORDER BY rc.name, i.name""")
    recent = query(
        """SELECT s.date_received, d.name AS donor, i.name AS item, rc.name AS centre, s.quantity
           FROM stock_entries s
           JOIN donors d ON d.donor_id = s.donor_id
           JOIN items i ON i.item_id = s.item_id
           JOIN relief_centres rc ON rc.centre_id = s.centre_id
           ORDER BY s.entry_id DESC LIMIT 6""")
    priority = logic.priority_table()
except Exception as ex:
    st.error(f"Cannot reach the database. Did you run `python db.py` and set the password in db.py?\n\n{ex}")
    st.stop()

open_requests = sum(status_counts.get(s, 0) for s in ("Pending", "Approved", "Reserved", "Dispatched"))

# ---------------- hero ----------------
today = datetime.date.today().strftime("%A, %d %B %Y")
st.markdown(f"""
<div class="hero">
<h1>🚚 Emergency Relief Stock &amp; Distribution Coordinator</h1>
<p>Live overview of supplies, requests and deliveries &middot; {today}</p>
<div class="chips"><span class="chip">📦 Supply intake</span><span class="chip">🆘 Relief request</span>
<span class="chip">🧮 Stock allocation</span><span class="chip">🚚 Dispatch</span>
<span class="chip">🎯 Fulfilment</span></div>
</div>
""", unsafe_allow_html=True)

# ---------------- KPIs ----------------
cols = st.columns(5)
cards = [
    ("Stock received", f"{received:,}", "units from all donors", "#2E7D32"),
    ("Available now", f"{available:,}", "unreserved units", "#0F766E"),
    ("Reserved", f"{reserved:,}", "units set aside for requests", "#8B5CF6"),
    ("Open requests", open_requests, "pending to dispatched", "#EA580C"),
    ("People awaiting aid", f"{people:,}", "in locations with open requests", "#DC2626"),
]
for col, (l, v, s, c) in zip(cols, cards):
    col.markdown(kpi(l, v, s, c), unsafe_allow_html=True)

# ---------------- pipeline ----------------
st.markdown('<div class="sec">Request pipeline</div>', unsafe_allow_html=True)
parts = []
for i, (name, color, icon) in enumerate(STAGES):
    parts.append(f'<div class="stage" style="--c:{color}"><div class="n">{status_counts.get(name, 0)}</div>'
                 f'<div class="t">{icon} {name}</div></div>')
    if i < len(STAGES) - 1:
        parts.append('<div class="arrow">➜</div>')
st.markdown(f'<div class="pipe">{"".join(parts)}</div>', unsafe_allow_html=True)
if status_counts.get("Rejected"):
    st.caption(f"{status_counts['Rejected']} request(s) rejected.")

# ---------------- priority queue + alerts ----------------
left, right = st.columns([3, 2])
with left:
    st.markdown('<div class="sec">🔥 Top priority requests</div>', unsafe_allow_html=True)
    if priority.empty:
        st.markdown('<div class="ok">No pending or approved requests right now.</div>', unsafe_allow_html=True)
    else:
        rows = [[f"#{r.request_id}", e(r.location), badge(r.urgency, URGENCY_COLOR.get(r.urgency, "#555")),
                 badge(r.status, STATUS_COLOR.get(r.status, "#555")), f"{r.total_qty:,}", f"<b>{r.score}</b>"]
                for r in priority.head(6).itertuples()]
        st.markdown(table(["Request", "Location", "Urgency", "Status", "Units", "Score"], rows),
                    unsafe_allow_html=True)
with right:
    st.markdown('<div class="sec">⚠️ Low stock alerts</div>', unsafe_allow_html=True)
    low = [r for r in stock_rows if int(r["available"]) <= LOW_STOCK]
    if not low:
        st.markdown(f'<div class="ok">All stock is above {LOW_STOCK} units.</div>', unsafe_allow_html=True)
    else:
        for r in low[:8]:
            st.markdown(f'<div class="alert"><b>{e(r["item"])}</b> at {e(r["centre"])} &mdash; '
                        f'only {int(r["available"])} left</div>', unsafe_allow_html=True)

# ---------------- charts ----------------
c1, c2 = st.columns(2)
with c1:
    st.markdown('<div class="sec">Available stock by category</div>', unsafe_allow_html=True)
    if by_category.empty:
        st.info("No stock yet. Add stock on the Stock Intake page.")
    else:
        by_category["available"] = by_category["available"].astype(int)
        st.bar_chart(by_category.set_index("category"), color="#2E7D32", height=280)
with c2:
    st.markdown('<div class="sec">Requests by status</div>', unsafe_allow_html=True)
    if not status_counts:
        st.info("No requests yet.")
    else:
        order = [s for s, _, _ in STAGES] + ["Rejected"]
        ser = pd.Series({s: status_counts.get(s, 0) for s in order})
        st.bar_chart(ser, color="#0F766E", height=280)

# ---------------- stock by centre + recent intake ----------------
c3, c4 = st.columns([3, 2])
with c3:
    st.markdown('<div class="sec">Available stock by centre</div>', unsafe_allow_html=True)
    if not stock_rows:
        st.info("No stock recorded.")
    else:
        top = max(int(r["available"]) for r in stock_rows) or 1
        rows = [[e(r["centre"]), e(r["item"]), f'<b>{int(r["available"]):,}</b>',
                 f'<div class="bar"><div style="width:{max(2, int(r["available"]) / top * 100):.0f}%"></div></div>']
                for r in stock_rows]
        st.markdown(table(["Centre", "Item", "Available", "Level"], rows), unsafe_allow_html=True)
with c4:
    st.markdown('<div class="sec">Recent donations</div>', unsafe_allow_html=True)
    if not recent:
        st.info("No stock entries yet.")
    else:
        rows = [[str(r["date_received"]), e(r["donor"]), e(r["item"]), f'<b>{r["quantity"]:,}</b>']
                for r in recent]
        st.markdown(table(["Date", "Donor", "Item", "Qty"], rows), unsafe_allow_html=True)
