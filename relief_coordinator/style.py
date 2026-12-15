"""Colours and design for all pages. Used by the line:  import style; style.apply()"""
import streamlit as st

CSS = """
<style>
.block-container { padding-top: 2rem; max-width: 1250px; }

/* headings */
h1 { color: #1E2B1E; font-weight: 800; border-bottom: 4px solid #2E7D32;
     display: inline-block; padding-bottom: .25rem; }
h2, h3 { color: #1E2B1E; font-weight: 700; }
h3 { border-left: 5px solid #2E7D32; padding-left: .6rem; }

/* ---------- sidebar (like the EcoLoop screenshot) ---------- */
[data-testid="stSidebar"] { background: #E4EAC4; border-right: 1px solid #C5CDA0; }
[data-testid="stSidebarNav"]::before {
    content: "  Relief Coordinator";
    display: block; margin: 1rem 1rem 1rem; padding: .8rem 1rem;
    font-weight: 800; font-size: 1.1rem; color: #fff;
    background: #2E7D32; border-radius: 14px;
    box-shadow: 0 3px 8px rgba(46,125,50,.35);
}
[data-testid="stSidebarNav"] a,
[data-testid="stSidebarNavLink"] {
    border-radius: 12px !important; margin: 3px 12px !important; padding: .45rem .8rem !important;
}
[data-testid="stSidebarNav"] a:hover,
[data-testid="stSidebarNavLink"]:hover { background: #D3DDA8 !important; }
[data-testid="stSidebarNav"] a[aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"] {
    background: #2E7D32 !important; box-shadow: 0 2px 6px rgba(46,125,50,.35);
}
[data-testid="stSidebarNav"] a[aria-current="page"] *,
[data-testid="stSidebarNavLink"][aria-current="page"] * { color: #fff !important; font-weight: 700; }

/* ---------- tables with a clear border ---------- */
[data-testid="stDataFrame"] {
    border: 2px solid #C5CDA0; border-radius: 12px; overflow: hidden;
    box-shadow: 0 2px 8px rgba(0,0,0,.07);
}

/* ---------- forms and inputs ---------- */
[data-testid="stForm"] {
    background: #FBFAEF; border: 1px solid #C5CDA0; border-radius: 14px;
    padding: 1.2rem; box-shadow: 0 2px 8px rgba(0,0,0,.05);
}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
    border-radius: 10px !important;
}

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { background: #E4EAC4; border-radius: 10px 10px 0 0; padding: .5rem 1.1rem; }
.stTabs [aria-selected="true"] { background: #2E7D32; }
.stTabs [aria-selected="true"] p { color: #fff; font-weight: 700; }

/* ---------- buttons ---------- */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    background: #2E7D32; color: #fff; border: none; border-radius: 10px;
    font-weight: 600; padding: .5rem 1.3rem;
}
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
    background: #1B5E20; color: #fff;
}

/* ---------- messages ---------- */
[data-testid="stAlert"] { border-radius: 12px; }
</style>
"""


def apply():
    st.markdown(CSS, unsafe_allow_html=True)
