import streamlit as st


st.set_page_config(
    page_title="Mall Parking Management",
    page_icon=":material/local_parking:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #17212b;
        --muted: #64748b;
        --surface: #ffffff;
        --canvas: #f3f6f8;
        --line: #e2e8ee;
        --accent: #167d77;
    }
    .stApp { background: var(--canvas); color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stSidebar"] {
        background: #17232c;
        border-right: 1px solid #25343e;
    }
    [data-testid="stSidebar"] * { color: #e7eef2; }
    .block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1440px; }
    h1, h2, h3 { letter-spacing: -0.035em; color: var(--ink); }
    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 1rem 1.1rem;
        box-shadow: 0 4px 18px rgba(23, 33, 43, 0.035);
    }
    [data-testid="stMetricLabel"] { color: var(--muted); font-weight: 600; }
    [data-testid="stMetricValue"] { color: var(--ink); }
    div[data-testid="stForm"], div[data-testid="stDataFrame"], div[data-testid="stPlotlyChart"] {
        border-radius: 16px;
    }
    div[data-testid="stForm"] {
        background: var(--surface);
        border: 1px solid var(--line);
        padding: 1.25rem;
    }
    .page-subtitle { color: var(--muted); margin-top: -0.7rem; margin-bottom: 1.5rem; }
    .slot-card {
        min-height: 82px;
        border: 1px solid;
        border-radius: 13px;
        padding: 12px 8px;
        margin-bottom: 10px;
        text-align: center;
        display: flex;
        flex-direction: column;
        justify-content: center;
        gap: 5px;
    }
    .slot-card strong { font-size: 0.95rem; }
    .slot-card span { font-size: 0.72rem; opacity: 0.85; }
    .slot-free { color: #166534; background: #eaf7ef; border-color: #b7e4c7; }
    .slot-occupied { color: #991b1b; background: #fff0ef; border-color: #f4c1bd; }
    .receipt {
        background: #ffffff;
        border: 1px solid #dfe7ea;
        border-radius: 16px;
        padding: 1.4rem 1.6rem;
        box-shadow: 0 8px 26px rgba(23, 33, 43, 0.06);
    }
    @media (max-width: 720px) {
        .block-container { padding: 1rem 1rem 2rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

pages = {
    "Operations": [
        st.Page("pages/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
        st.Page("pages/vehicle_entry.py", title="Vehicle entry", icon=":material/login:"),
        st.Page("pages/vehicle_exit.py", title="Vehicle exit", icon=":material/logout:"),
        st.Page("pages/parking_slots.py", title="Parking slots", icon=":material/local_parking:"),
        st.Page("pages/vehicle_search.py", title="Vehicle search", icon=":material/search:"),
    ],
    "Reports": [
        st.Page("pages/daily_collection.py", title="Daily collection", icon=":material/payments:"),
    ],
}

navigation = st.navigation(pages, position="sidebar")
navigation.run()
