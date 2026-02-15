import pandas as pd
from database.db import get_connection


# -------------------------------------------------
# ADMIN METRICS
# -------------------------------------------------
def fetch_admin_metrics():
    conn = get_connection()

    total_uploads = conn.execute(
        "SELECT COUNT(*) FROM uploads"
    ).fetchone()[0]

    total_tickets = conn.execute(
        "SELECT COUNT(*) FROM tickets"
    ).fetchone()[0]

    duplicate_tickets = conn.execute(
        "SELECT COUNT(*) FROM tickets WHERE cluster_id != -1"
    ).fetchone()[0]

    total_clusters = conn.execute(
        "SELECT COUNT(DISTINCT cluster_id) FROM tickets WHERE cluster_id != -1"
    ).fetchone()[0]

    conn.close()

    return {
        "total_uploads": total_uploads,
        "total_tickets": total_tickets,
        "duplicate_tickets": duplicate_tickets,
        "total_clusters": total_clusters
    }


# -------------------------------------------------
# CHART DATA
# -------------------------------------------------
def uploads_per_user():
    conn = get_connection()
    df = pd.read_sql("""
        SELECT uploaded_by, COUNT(*) AS uploads
        FROM uploads
        GROUP BY uploaded_by
    """, conn)
    conn.close()
    return df


def tickets_per_upload():
    conn = get_connection()
    df = pd.read_sql("""
        SELECT upload_id, COUNT(*) AS tickets
        FROM tickets
        GROUP BY upload_id
    """, conn)
    conn.close()
    return df


def duplicate_vs_unique():
    conn = get_connection()
    df = pd.read_sql("""
        SELECT 
            CASE 
                WHEN cluster_id = -1 THEN 'Unique'
                ELSE 'Duplicate'
            END AS type,
            COUNT(*) AS count
        FROM tickets
        GROUP BY type
    """, conn)
    conn.close()
    return df
