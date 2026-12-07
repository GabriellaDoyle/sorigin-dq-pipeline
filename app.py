"""
S.Origin Customer Data Quality Dashboard
-----------------------------------------
Streamlit serving layer for the medallion data quality pipeline.

Presents the Gold/Quarantine split, quality-dimension breakdown and record-level
drill-down for the customer registration data collected at SAP NOW events.

Run locally:
    streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline.ingest import ingest_raw
from pipeline.quality import assess, summarise
from pipeline.clean import to_silver
from pipeline.publish import to_gold, to_quarantine

# --- SAP Clean Minimal palette (light mode) -------------------------------
SAP_BLUE = "#1B90FF"
SAP_LINK = "#0070F2"
SAP_LIGHT_BLUE = "#89D1FF"
SAP_LIGHT_SKY = "#D1EFFF"
DARK_GRAY = "#666666"
MED_GRAY = "#999999"
LIGHT_GRAY = "#EAECEE"
BLACK = "#000000"
WHITE = "#FFFFFF"

st.set_page_config(
    page_title="S.Origin | Customer Data Quality",
    page_icon="■",
    layout="wide",
)

# --- Styling --------------------------------------------------------------
st.markdown(
    f"""
    <style>
    .stApp {{ background-color: {WHITE}; }}
    h1, h2, h3 {{ color: {BLACK}; font-family: '72 Brand', Arial, sans-serif; }}
    .metric-caption {{ color: {DARK_GRAY}; font-size: 0.9rem; }}
    [data-testid="stMetricValue"] {{ color: {SAP_BLUE}; }}
    </style>
    """,
    unsafe_allow_html=True,
)

DATA_PATH = "data/raw_customer_data.csv"


@st.cache_data
def run_pipeline(path: str):
    bronze = ingest_raw(path)
    assessed = assess(bronze)
    summary = summarise(assessed)
    silver = to_silver(assessed)
    gold = to_gold(silver)
    quarantine = to_quarantine(silver)
    return assessed, summary, silver, gold, quarantine


# --- Header ---------------------------------------------------------------
st.title("S.Origin Customer Data Quality")
st.markdown(
    f"<p class='metric-caption'>Medallion pipeline (Bronze &rarr; Silver &rarr; Gold) "
    f"for free-text customer registration data collected at SAP NOW. "
    f"Built on SAP BTP. <b>SAP Internal</b></p>",
    unsafe_allow_html=True,
)

assessed, summary, silver, gold, quarantine = run_pipeline(DATA_PATH)

# --- Headline metrics -----------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Records ingested", summary["total_records"])
c2.metric("Clean on arrival", f"{summary['clean_rate_pct']}%")
c3.metric("Recovered to Gold", f"{summary['recovery_rate_pct']}%")
c4.metric("Quarantined", summary["quarantined_records"])

st.divider()

# --- Two-column: pipeline outcome + issue breakdown -----------------------
left, right = st.columns(2)

with left:
    st.subheader("Pipeline outcome")
    funnel = go.Figure(
        go.Funnel(
            y=["Ingested (Bronze)", "Recovered (Gold)", "Quarantined"],
            x=[
                summary["total_records"],
                summary["auto_remediable_records"],
                summary["quarantined_records"],
            ],
            marker={"color": [SAP_LIGHT_BLUE, SAP_BLUE, MED_GRAY]},
            textinfo="value",
        )
    )
    funnel.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        font=dict(color=BLACK),
        height=320,
    )
    st.plotly_chart(funnel, use_container_width=True)

with right:
    st.subheader("Issues by quality dimension")
    issues = summary["issues_by_type"]
    issue_df = pd.DataFrame(
        {"dimension": list(issues.keys()), "count": list(issues.values())}
    ).sort_values("count", ascending=True)
    bar = px.bar(
        issue_df,
        x="count",
        y="dimension",
        orientation="h",
        text="count",
    )
    bar.update_traces(marker_color=SAP_BLUE)
    bar.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        font=dict(color=BLACK),
        xaxis_title=None,
        yaxis_title=None,
        height=320,
    )
    st.plotly_chart(bar, use_container_width=True)

st.divider()

# --- Tabs: Gold / Quarantine / Raw ---------------------------------------
tab_gold, tab_quar, tab_raw = st.tabs(
    ["Gold (business-ready)", "Quarantine (manual review)", "Bronze (raw)"]
)

with tab_gold:
    st.markdown("**Conformed records** - standardised and ready for downstream use.")
    st.dataframe(gold, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Gold CSV",
        gold.to_csv(index=False),
        "gold_customers.csv",
        "text/csv",
    )

with tab_quar:
    st.markdown(
        "**Quarantined records** - blocked by validity or completeness errors "
        "the pipeline will not guess at. Flags show which rule failed."
    )
    st.dataframe(quarantine, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Quarantine CSV",
        quarantine.to_csv(index=False),
        "quarantine_customers.csv",
        "text/csv",
    )

with tab_raw:
    st.markdown("**Raw ingested data** - exactly as collected on the iPad form.")
    st.dataframe(
        assessed[["record_id", "name", "telephone", "address", "issue_count"]],
        use_container_width=True,
        hide_index=True,
    )

st.divider()
st.markdown(
    f"<p class='metric-caption'>DT502 Data Solutions Architecture &middot; "
    f"Proof of Concept &middot; Quality rules aligned to DAMA-DMBOK dimensions "
    f"(Henderson and Earley, 2017).</p>",
    unsafe_allow_html=True,
)
