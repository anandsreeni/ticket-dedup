import sys
from pathlib import Path

# -------------------------------
# PATH FIX (MUST BE FIRST)
# -------------------------------
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from backend.config import AppConfig
from backend.data_loader import load_csv, normalize_columns
from backend.pipeline import TicketDedupPipeline

# -------------------------------
# DATABASE IMPORTS
# -------------------------------
from database.crud import save_uploaded_csv
from database.dashboard import (
    fetch_admin_metrics,
    uploads_per_user,
    tickets_per_upload,
    duplicate_vs_unique
)

# -------------------------------
# PAGE CONFIG (ONLY ONCE)
# -------------------------------
st.set_page_config(
    page_title="Ticket Deduplication System",
    layout="wide"
)

# -------------------------------
# 🔐 USER AUTH CONFIG
# -------------------------------
USERS = {
    "admin": {"password": "admin123", "role": "admin"},
    "jio": {"password": "jio123", "role": "user"},
    "airtel": {"password": "airtel123", "role": "user"},
    "bsnl": {"password": "bsnl123", "role": "user"},
}

# -------------------------------
# SESSION STATE INIT
# -------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None

# -------------------------------
# LOGOUT HANDLER
# -------------------------------
def logout():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None
    st.rerun()

# -------------------------------
# LOGIN PAGE
# -------------------------------
def login_page():
    st.title("🔐 Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if username in USERS and USERS[username]["password"] == password:
            st.session_state.logged_in = True
            st.session_state.username = username
            st.session_state.role = USERS[username]["role"]
            st.success(f"Welcome {username} 👋")
            st.rerun()
        else:
            st.error("Invalid username or password")

# -------------------------------
# USER APP
# -------------------------------
def main_app():
    st.title("📩 Ticket Deduplication")

    cfg = AppConfig()
    pipe = TicketDedupPipeline(cfg)

    # ---------- Sidebar ----------
    with st.sidebar:
        st.header("👤 User Info")
        st.write(f"**User:** {st.session_state.username}")

        if st.button("🚪 Logout"):
            logout()

        st.divider()
        st.header("⚙️ Settings")

        cfg.similarity_threshold = st.slider(
            "Similarity threshold", 0.50, 0.95, cfg.similarity_threshold, 0.01
        )
        cfg.dbscan_eps = st.slider(
            "DBSCAN eps", 0.05, 0.80, cfg.dbscan_eps, 0.01
        )
        cfg.dbscan_min_samples = st.slider(
            "DBSCAN min samples", 2, 10, cfg.dbscan_min_samples, 1
        )

    # ---------- Upload ----------
    file = st.file_uploader("Upload tickets CSV", type=["csv"])

    if file:
        df = normalize_columns(load_csv(file), cfg.text_col, cfg.id_col)

        upload_id = save_uploaded_csv(
            filename=file.name,
            dataframe=df,
            uploaded_by=st.session_state.username
        )

        st.success(f"Saved to database (Upload ID: {upload_id})")

        with st.spinner("Clustering tickets..."):
            clustered = pipe.cluster_within_dataset(df)

        dup_only = clustered[clustered["cluster_id"] != -1]
        unique_df = clustered[clustered["cluster_id"] == -1]

        st.subheader("📊 Summary")

        col1, col2 = st.columns(2)
        col1.metric("🧩 Duplicate Tickets", len(dup_only))
        col2.metric("🟢 Unique Tickets", len(unique_df))


        st.subheader("🧩 Duplicate Ticket Clusters")

        if dup_only.empty:
            st.info("No duplicate tickets found.")
        else:
            for cid in sorted(dup_only["cluster_id"].unique()):
                st.markdown(f"### Cluster {cid}")
                st.dataframe(
                    dup_only[dup_only["cluster_id"] == cid],
                    use_container_width=True
                )

        st.subheader("🟢 Unique Tickets")

        if unique_df.empty:
            st.info("No unique tickets found.")
        else:
            st.dataframe(unique_df, use_container_width=True)


        st.subheader("⬇️ Downloads")

        col1, col2 = st.columns(2)

        with col1:
            st.download_button(
                "Download Duplicate Tickets",
                dup_only.to_csv(index=False),
                "duplicate_tickets.csv",
                "text/csv"
            )

        with col2:
            st.download_button(
                "Download Unique Tickets",
                unique_df.to_csv(index=False),
                "unique_tickets.csv",
                "text/csv"
            )

        
# -------------------------------
# ADMIN DASHBOARD (FIXED LOGOUT)
# -------------------------------
def render_admin_dashboard():
    st.title("🛡️ Admin Dashboard")

    # ---------- Sidebar ----------
    with st.sidebar:
        st.header("🛡️ Admin Panel")
        st.write(f"**Admin:** {st.session_state.username}")

        if st.button("🚪 Logout"):
            logout()

    metrics = fetch_admin_metrics()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📁 Uploads", metrics["total_uploads"])
    col2.metric("🎫 Tickets", metrics["total_tickets"])
    col3.metric("🔁 Duplicates", metrics["duplicate_tickets"])
    col4.metric("🧩 Clusters", metrics["total_clusters"])

    st.divider()

    st.subheader("📊 Uploads per User")
    st.bar_chart(uploads_per_user(), x="uploaded_by", y="uploads")

    st.subheader("📊 Tickets per Upload")
    st.bar_chart(tickets_per_upload(), x="upload_id", y="tickets")

    st.subheader("🟠 Duplicate vs Unique")
    pie_df = duplicate_vs_unique().set_index("type")

    fig, ax = plt.subplots()
    ax.pie(
        pie_df["count"],
        labels=pie_df.index,
        autopct="%1.1f%%",
        startangle=90
    )
    ax.axis("equal")
    st.pyplot(fig)



# -------------------------------
# ROUTER
# -------------------------------
if not st.session_state.logged_in:
    login_page()
elif st.session_state.role == "admin":
    render_admin_dashboard()
else:
    main_app()
