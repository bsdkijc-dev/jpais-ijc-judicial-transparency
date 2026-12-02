"""Local Streamlit prototype for JPAIS-IJC Judicial Transparency (read-only public view)."""

import json
from pathlib import Path
import streamlit as st

from src.catalogue.manager import list_public_catalogue, search_public_records
from src.core.config import PACKAGE_ROOT
from src.dashboard.data_service import (
    get_data_dictionary_entries,
    get_overview_metrics,
    get_public_ai_disclosures,
    get_public_evaluation_scorecards,
    get_publication_history,
)
from src.database.connection import get_connection


DB_PATH = PACKAGE_ROOT / "database" / "transparency.db"

st.set_page_config(page_title="JPAIS-IJC Judicial Transparency", layout="wide")
st.title("JPAIS-IJC Judicial Transparency Portal (Local Prototype)")
st.info(
    "Disclaimer: JPAIS-IJC adalah infrastruktur riset independen, bukan juru bicara resmi "
    "Mahkamah Agung RI atau lembaga peradilan mana pun. Semua catatan sintetis diberi label SYNTHETIC."
)

if not DB_PATH.exists():
    st.warning("Database not initialised. Run `python scripts/initialise_db.py` first.")
    st.stop()

with get_connection(DB_PATH) as conn:
    tabs = st.tabs([
        "A. Transparency Overview",
        "B. Public Source Explorer",
        "C. Methodology Explorer",
        "D. AI Transparency",
        "E. Publication History",
        "F. Data Dictionary",
    ])

    with tabs[0]:
        st.subheader("Approved Public Metrics")
        metrics = get_overview_metrics(conn)
        cols = st.columns(3)
        cols[0].metric("Approved Public Products", metrics["approved_public_products"])
        cols[1].metric("Public Datasets", metrics["public_datasets"])
        cols[2].metric("Source Records", metrics["source_records"])
        cols2 = st.columns(3)
        cols2[0].metric("Methodology Documents", metrics["methodology_documents"])
        cols2[1].metric("Published Evaluation Reports", metrics["published_evaluation_reports"])
        cols2[2].metric("Outstanding Correction Reports", metrics["outstanding_correction_reports"])
        st.subheader("Public Information Catalogue")
        st.dataframe(list_public_catalogue(conn), use_container_width=True)

    with tabs[1]:
        st.subheader("Judgment Source Explorer (Approved Records Only)")
        c1, c2, c3 = st.columns(3)
        court = c1.text_input("Court")
        domain = c2.text_input("Legal Domain")
        kw = c3.text_input("Keyword")
        results = search_public_records(conn, court_name=court or None, legal_domain=domain or None, keyword=kw or None)
        st.dataframe(results, use_container_width=True)

    with tabs[2]:
        st.subheader("Methodology Documentation")
        meth_dir = PACKAGE_ROOT / "methodology"
        for md_file in sorted(meth_dir.glob("*.md")):
            with st.expander(md_file.name):
                st.markdown(md_file.read_text(encoding="utf-8"))

    with tabs[3]:
        st.subheader("AI-Assisted Component Disclosures")
        st.dataframe(get_public_ai_disclosures(conn), use_container_width=True)
        st.subheader("Agent 009 Approved Evaluation Scorecards")
        for sc in get_public_evaluation_scorecards(conn):
            st.markdown(f"**{sc['scorecard_domain']}** — Benchmark Type: `{sc['benchmark_type']}` ({sc['benchmark_version']})")
            st.json(json.loads(sc["metrics_json"]))
            st.caption(f"Limitations: {sc['limitations']}")

    with tabs[4]:
        st.subheader("Publication Lifecycle & History")
        st.dataframe(get_publication_history(conn), use_container_width=True)

    with tabs[5]:
        st.subheader("Judicial Data Dictionary (ID / EN)")
        st.dataframe(get_data_dictionary_entries(conn), use_container_width=True)
