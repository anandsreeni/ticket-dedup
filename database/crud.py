import pandas as pd
from datetime import datetime
from database.db import get_connection


def save_uploaded_csv(filename: str, dataframe: pd.DataFrame, uploaded_by: str):
    """
    Saves uploaded CSV metadata + content into database
    Stores: ticket_id, ticket_text, email, cluster_id, auto_response
    Returns upload_id
    """

    conn = get_connection()
    cursor = conn.cursor()

    uploaded_at = datetime.utcnow().isoformat()

    # ---------------------------
    # Insert upload metadata
    # ---------------------------
    cursor.execute("""
        INSERT INTO uploads (filename, uploaded_by, uploaded_at)
        VALUES (?, ?, ?)
    """, (filename, uploaded_by, uploaded_at))

    upload_id = cursor.lastrowid

    # ---------------------------
    # Insert ticket rows
    # ---------------------------
    records = dataframe.to_dict(orient="records")

    for row in records:
        cursor.execute("""
            INSERT INTO tickets 
            (upload_id, ticket_id, ticket_text, email, cluster_id, auto_response)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            upload_id,
            str(row.get("ticket_id")),
            str(row.get("ticket_text")),
            str(row.get("email", "")),
            int(row.get("cluster_id", -1)),
            str(row.get("auto_response", ""))
        ))

    conn.commit()
    conn.close()

    return upload_id

# ---------------------------------------------------
# Fetch uploads for a specific user
# ---------------------------------------------------
def fetch_uploads_for_user(username: str) -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql("""
        SELECT id, filename, uploaded_at
        FROM uploads
        WHERE uploaded_by = ?
        ORDER BY id DESC
    """, conn, params=(username,))
    conn.close()
    return df


# ---------------------------------------------------
# Fetch cluster IDs for a given upload (owned by user)
# ---------------------------------------------------
def fetch_clusters_for_upload(upload_id: int, username: str):
    conn = get_connection()
    rows = conn.execute("""
        SELECT DISTINCT t.cluster_id
        FROM tickets t
        JOIN uploads u ON u.id = t.upload_id
        WHERE t.upload_id = ?
          AND u.uploaded_by = ?
          AND t.cluster_id != -1
        ORDER BY t.cluster_id
    """, (upload_id, username)).fetchall()
    conn.close()

    return [r[0] for r in rows]


# ---------------------------------------------------
# Fetch tickets inside a specific cluster
# (secure: only for owner of upload)
# ---------------------------------------------------
def fetch_cluster_tickets(upload_id: int, cluster_id: int, username: str) -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql("""
        SELECT t.ticket_id, t.ticket_text, t.email, t.cluster_id
        FROM tickets t
        JOIN uploads u ON u.id = t.upload_id
        WHERE t.upload_id = ?
          AND t.cluster_id = ?
          AND u.uploaded_by = ?
        ORDER BY t.ticket_id
    """, conn, params=(upload_id, cluster_id, username))
    conn.close()
    return df

import pandas as pd
from database.db import get_connection

def fetch_unique_tickets(upload_id: int, username: str) -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql(
        """
        SELECT t.ticket_id, t.ticket_text, t.email, t.cluster_id, t.auto_response
        FROM tickets t
        JOIN uploads u ON u.id = t.upload_id
        WHERE t.upload_id = ?
          AND t.cluster_id = -1
          AND u.uploaded_by = ?
        ORDER BY t.ticket_id
        """,
        conn,
        params=(upload_id, username)
    )
    conn.close()
    return df