

# app/streamlit_app.py
import sys
from pathlib import Path

# -------------------------------
# PATH FIX (MUST BE FIRST)
# -------------------------------
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# -------------------------------
# Imports
# -------------------------------
import os
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from backend.config import AppConfig
from backend.data_loader import load_csv, normalize_columns
from backend.pipeline import TicketDedupPipeline
from backend.responder import generate_response
from backend.email_sender import send_email

from database.crud import (
    save_uploaded_csv,
    fetch_uploads_for_user,
    fetch_clusters_for_upload,
    fetch_cluster_tickets,
    fetch_unique_tickets,   # ✅ NEW (Step 2)
)

from database.dashboard import (
    fetch_admin_metrics,
    uploads_per_user,
    tickets_per_upload,
    duplicate_vs_unique
)

# -------------------------------
# PAGE CONFIG
# -------------------------------
st.set_page_config(page_title="Ticket Deduplication System", layout="wide")

# -------------------------------
# USERS
# -------------------------------
USERS = {
    "admin": {"password": "admin123", "role": "admin"},
    "jio": {"password": "jio123", "role": "user"},
    "airtel": {"password": "airtel123", "role": "user"},
    "bsnl": {"password": "bsnl123", "role": "user"},
}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None


def logout():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = None
    st.rerun()


# -------------------------------
# LOGIN
# -------------------------------
def login_page():
    st.title("Ticket Deduplication System")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        if username in USERS and USERS[username]["password"] == password:
            st.session_state.logged_in = True
            st.session_state.username = username
            st.session_state.role = USERS[username]["role"]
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

    # ---------------- Sidebar ----------------
    with st.sidebar:
        st.write(f"Logged in as: **{st.session_state.username}**")
        if st.button("Logout"):
            logout()

        st.divider()
        st.header("⚙️ Settings")

        # -------------------------------
        # Persist slider values in session_state
        # -------------------------------
        if "similarity_threshold" not in st.session_state:
            st.session_state.similarity_threshold = cfg.similarity_threshold

        if "dbscan_eps" not in st.session_state:
            st.session_state.dbscan_eps = cfg.dbscan_eps

        if "dbscan_min_samples" not in st.session_state:
            st.session_state.dbscan_min_samples = cfg.dbscan_min_samples

        # -------------------------------
        # Adjustable sliders (persistent)
        # -------------------------------
        st.session_state.similarity_threshold = st.slider(
            "Similarity threshold",
            min_value=0.50,
            max_value=0.99,
            value=float(st.session_state.similarity_threshold),
            step=0.01
        )

        st.session_state.dbscan_eps = st.slider(
            "DBSCAN eps (cosine distance)",
            min_value=0.05,
            max_value=0.80,
            value=float(st.session_state.dbscan_eps),
            step=0.01
        )

        st.session_state.dbscan_min_samples = st.slider(
            "DBSCAN min samples",
            min_value=2,
            max_value=10,
            value=int(st.session_state.dbscan_min_samples),
            step=1
        )

        # Apply to config object so pipeline uses latest values
        cfg.similarity_threshold = float(st.session_state.similarity_threshold)
        cfg.dbscan_eps = float(st.session_state.dbscan_eps)
        cfg.dbscan_min_samples = int(st.session_state.dbscan_min_samples)

        st.divider()
        st.header("🔐 SMTP Debug")
        st.write("SMTP_SENDER:", os.environ.get("SMTP_SENDER"))
        st.write("SMTP_PASSWORD set?:", bool(os.environ.get("SMTP_PASSWORD")))

    # ---------------- Upload ----------------
    file = st.file_uploader("Upload tickets CSV", type=["csv"])

    if file:
        df = normalize_columns(load_csv(file), cfg.text_col, cfg.id_col)

        with st.spinner("Clustering tickets..."):
            clustered = pipe.cluster_within_dataset(df)

        clustered["auto_response"] = clustered.apply(
            lambda r: generate_response(str(r[cfg.id_col]), r[cfg.text_col], int(r["cluster_id"])),
            axis=1
        )

        upload_id = save_uploaded_csv(file.name, clustered, st.session_state.username)

        st.success(f"Saved (Upload ID: {upload_id})")

        dup_only = clustered[clustered["cluster_id"] != -1]
        unique_df = clustered[clustered["cluster_id"] == -1]

        col1, col2 = st.columns(2)
        col1.metric("Duplicate Tickets", len(dup_only))
        col2.metric("Unique Tickets", len(unique_df))

        st.subheader("Duplicate Clusters")
        st.dataframe(dup_only, use_container_width=True)

        st.subheader("Unique Tickets")
        st.dataframe(unique_df, use_container_width=True)

    # ---------------- Send Replies ----------------
    st.markdown("---")
    st.subheader("📤 Send Replies")

    uploads_df = fetch_uploads_for_user(st.session_state.username)
    if uploads_df.empty:
        st.info("Upload a dataset first.")
        return

    upload_options = {
        f"Upload {row['id']} - {row['filename']}": row["id"]
        for _, row in uploads_df.iterrows()
    }

    selected_upload = st.selectbox("Select Upload", list(upload_options.keys()))
    selected_upload_id = upload_options[selected_upload]

    # ✅ NEW: Tabs (Duplicate clusters + Unique tickets)
    tab1, tab2 = st.tabs(["🧩 Duplicate Clusters", "🟢 Unique Tickets"])

    # =========================================================
    # TAB 1: DUPLICATE CLUSTERS (your existing flow)
    # =========================================================
    with tab1:
        cluster_ids = fetch_clusters_for_upload(selected_upload_id, st.session_state.username)

        if not cluster_ids:
            st.info("No duplicate clusters found.")
        else:
            selected_cluster_id = st.selectbox("Select Cluster", cluster_ids, key="dup_cluster_select")

            cluster_df = fetch_cluster_tickets(
                selected_upload_id,
                selected_cluster_id,
                st.session_state.username
            )

            st.subheader("Tickets in this cluster")
            st.dataframe(cluster_df, use_container_width=True)

            message = st.text_area(
                "Email Message",
                "Dear Customer,\n\nWe are working on your issue.\n\nRegards,\nSupport",
                key="dup_message"
            )
            subject = st.text_input("Email Subject", f"Update on Cluster {selected_cluster_id}", key="dup_subject")

           

            # ---------- Send to Cluster ----------
            st.markdown("### 🚀 Send to Cluster")
            confirm = st.checkbox("I confirm sending to ALL recipients in this cluster", key="dup_confirm")

            if st.button("Send Email to Cluster", key="dup_send_cluster"):
                if not confirm:
                    st.warning("Please confirm before sending.")
                else:
                    sent, failed = 0, 0
                    errors = []

                    for _, row in cluster_df.iterrows():
                        email = str(row.get("email", "")).strip()
                        if not email or "@" not in email:
                            failed += 1
                            errors.append(f"Invalid/missing email: {email}")
                            continue

                        try:
                            send_email(email, subject, message)
                            sent += 1
                        except Exception as e:
                            failed += 1
                            errors.append(f"{email} -> {repr(e)}")

                    st.success(f"Sent: {sent}")
                    if failed:
                        st.warning(f"Failed/Skipped: {failed}")
                    if errors:
                        st.error("Errors (first 10):")
                        st.code("\n".join(errors[:10]))

    # =========================================================
    # TAB 2: UNIQUE TICKETS (NEW FEATURE)
    # =========================================================
    with tab2:
        st.subheader("🟢 Send replies to Unique Tickets (cluster_id = -1)")

        unique_df = fetch_unique_tickets(selected_upload_id, st.session_state.username)

        if unique_df.empty:
            st.info("No unique tickets found for this upload.")
        else:
            st.dataframe(unique_df, use_container_width=True)

            ticket_ids = unique_df["ticket_id"].astype(str).tolist()
            selected_ids = st.multiselect("Select ticket_id(s) to reply", ticket_ids, key="unique_select_ids")

            use_auto = st.checkbox("Use saved auto_response for each ticket", value=True, key="unique_use_auto")

            default_unique_msg = (
                "Dear Customer,\n\n"
                "Thank you for contacting us. Your ticket has been received and is being reviewed.\n\n"
                "Regards,\nCustomer Care"
            )

            unique_subject = st.text_input("Email subject", value="Update on your ticket", key="unique_subject")
            unique_message = st.text_area(
                "Custom message (used if auto_response is OFF or empty)",
                value=default_unique_msg,
                height=160,
                key="unique_message"
            )

            confirm_unique = st.checkbox("I confirm sending to selected unique tickets", key="unique_confirm")

            if st.button("📨 Send emails to selected unique tickets", key="unique_send_btn"):
                if not confirm_unique:
                    st.warning("Please confirm before sending.")
                elif not selected_ids:
                    st.warning("Please select at least one ticket.")
                else:
                    sent, failed = 0, 0
                    errors = []

                    subset = unique_df[unique_df["ticket_id"].astype(str).isin(selected_ids)]

                    for _, r in subset.iterrows():
                        to_addr = str(r.get("email", "")).strip()
                        if not to_addr or "@" not in to_addr:
                            failed += 1
                            errors.append(f"{r.get('ticket_id')} -> invalid email: {to_addr}")
                            continue

                        body = str(r.get("auto_response", "")).strip() if use_auto else unique_message
                        if not body:
                            body = unique_message

                        try:
                            send_email(to_addr, unique_subject, body)
                            sent += 1
                        except Exception as e:
                            failed += 1
                            errors.append(f"{to_addr} -> {repr(e)}")

                    st.success(f"Sent: {sent}")
                    if failed:
                        st.warning(f"Failed/Skipped: {failed}")
                    if errors:
                        st.error("Errors (first 10):")
                        st.code("\n".join(errors[:10]))


# -------------------------------
# ADMIN DASHBOARD
# -------------------------------
def render_admin_dashboard():
    # ---------------------------
    # Top Navbar
    # ---------------------------
    nav_left, nav_right = st.columns([6, 1])

    with nav_left:
        st.markdown("## 🛡️ Admin Dashboard")

    with nav_right:
        st.write(f"👤 {st.session_state.username}")
        if st.button("Logout", key="admin_logout"):
            logout()

    st.divider()
    st.caption("System analytics • uploads • tickets • duplicates")

    metrics = fetch_admin_metrics()

    # ---------------------------
    # Sleek metric cards (CSS)
    # ---------------------------
    st.markdown(
        """
        <style>
        .metric-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 10px; }
        .card {
            background: #ffffff;
            border: 1px solid rgba(0,0,0,0.06);
            border-radius: 16px;
            padding: 16px 16px;
            box-shadow: 0 10px 24px rgba(0,0,0,0.06);
        }
        .card .label { color: #6b7280; font-size: 13px; }
        .card .value { font-size: 30px; font-weight: 800; margin-top: 6px; }
        .card .hint { color: #9ca3af; font-size: 12px; margin-top: 2px; }

        /* Make tables look cleaner */
        .stDataFrame { border-radius: 12px; overflow: hidden; }
        </style>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class="metric-grid">
            <div class="card">
                <div class="label">Total Uploads</div>
                <div class="value">{metrics["total_uploads"]}</div>
                <div class="hint">CSV uploads stored</div>
            </div>
            <div class="card">
                <div class="label">Total Tickets</div>
                <div class="value">{metrics["total_tickets"]}</div>
                <div class="hint">All rows ingested</div>
            </div>
            <div class="card">
                <div class="label">Duplicate Tickets</div>
                <div class="value">{metrics["duplicate_tickets"]}</div>
                <div class="hint">cluster_id != -1</div>
            </div>
            <div class="card">
                <div class="label">Clusters Found</div>
                <div class="value">{metrics["total_clusters"]}</div>
                <div class="hint">Unique cluster groups</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("##")

    # ---------------------------
    # Charts row
    # ---------------------------
    left, right = st.columns([2, 1], gap="large")

    # 1) Uploads per user (bar) with variant colors
    with left:
        st.subheader("📊 Uploads per User")

        up_df = uploads_per_user()
        if up_df.empty:
            st.info("No uploads yet.")
        else:
            # Matplotlib bar chart for custom colors
            fig, ax = plt.subplots(figsize=(8, 3.6))
            x = up_df["uploaded_by"].astype(str).tolist()
            y = up_df["uploads"].astype(int).tolist()

            # variant colors (cycle)
            colors = ["#eb2525", "#d0fe05", "#0bf561", "#ef4444", "#00bfff", "#b405ff"]
            bar_colors = [colors[i % len(colors)] for i in range(len(x))]

            ax.bar(x, y, color=bar_colors)
            ax.set_xlabel("User")
            ax.set_ylabel("Uploads")
            ax.set_title("Uploads by user")
            ax.grid(axis="y", alpha=0.25)
            st.pyplot(fig)

    # 2) Duplicate vs Unique (donut) with variant colors
    with right:
        st.subheader("🟠 Duplicate vs Unique")

        pie_df = duplicate_vs_unique()
        if pie_df.empty:
            st.info("No tickets yet.")
        else:
            pie_df = pie_df.set_index("type")
            counts = pie_df["count"].tolist()
            labels = pie_df.index.tolist()

            fig, ax = plt.subplots(figsize=(4.2, 4.2))
            donut_colors = ["#ff00ee", "#00ffff"]  # Unique (green), Duplicate (red)

            wedges, texts, autotexts = ax.pie(
                counts,
                labels=labels,
                autopct="%1.0f%%",
                startangle=90,
                colors=donut_colors,
                wedgeprops=dict(width=0.45, edgecolor="white")
            )
            ax.set_title("Ticket type split")
            ax.axis("equal")
            st.pyplot(fig)

    st.markdown("##")

    # ---------------------------
    # Table row
    # ---------------------------
    st.subheader("📁 Tickets per Upload")

    tpu = tickets_per_upload()
    if tpu.empty:
        st.info("No uploads/tickets yet.")
    else:
        # Optional: sort descending so latest uploads show top
        if "upload_id" in tpu.columns:
            tpu = tpu.sort_values(by="upload_id", ascending=False)

        st.dataframe(tpu, use_container_width=True, hide_index=True)

# -------------------------------
# ROUTER
# -------------------------------
if not st.session_state.logged_in:
    login_page()
elif st.session_state.role == "admin":
    render_admin_dashboard()
else:
    main_app()