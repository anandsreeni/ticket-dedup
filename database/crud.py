import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "ticket_dedup.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def save_uploaded_csv(filename: str, dataframe: pd.DataFrame, uploaded_by: str):
    """
    Saves uploaded CSV metadata + content into database
    Returns upload_id
    """
    conn = get_connection()
    cursor = conn.cursor()

    uploaded_at = datetime.utcnow().isoformat()

    # 1️⃣ Insert metadata
    cursor.execute("""
        INSERT INTO uploads (filename, uploaded_by, uploaded_at)
        VALUES (?, ?, ?)
    """, (filename, uploaded_by, uploaded_at))

    upload_id = cursor.lastrowid

    # 2️⃣ Insert ticket rows
    records = dataframe.to_dict(orient="records")

    for row in records:
        cursor.execute("""
            INSERT INTO tickets (upload_id, ticket_id, ticket_text)
            VALUES (?, ?, ?)
        """, (
            upload_id,
            row["ticket_id"],
            row["ticket_text"]
        ))

    conn.commit()
    conn.close()

    return upload_id
