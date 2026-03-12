from database.db import get_connection


def create_tables():
    conn = get_connection()
    cur = conn.cursor()

    # ---------------------------
    # USERS (for roles / admin)
    # ---------------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL
    )
    """)

    # ---------------------------
    # UPLOADS (CSV metadata)
    # ---------------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS uploads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        uploaded_by TEXT NOT NULL,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # ---------------------------
    # TICKETS (actual data)
    # ✅ Added: email + auto_response
    # ---------------------------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        upload_id INTEGER NOT NULL,
        ticket_id TEXT NOT NULL,
        ticket_text TEXT NOT NULL,
        email TEXT NOT NULL,
        cluster_id INTEGER DEFAULT -1,
        auto_response TEXT,
        FOREIGN KEY (upload_id) REFERENCES uploads(id)
            ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()