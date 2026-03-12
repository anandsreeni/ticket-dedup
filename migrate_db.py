import sqlite3
from pathlib import Path

DB_PATH = Path("ticket_dedup.db")  # adjust if your db is in a different location

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Add columns if they don't exist
try:
    cur.execute("ALTER TABLE tickets ADD COLUMN email TEXT;")
    print("Added column: email")
except sqlite3.OperationalError as e:
    print("email column:", e)

try:
    cur.execute("ALTER TABLE tickets ADD COLUMN auto_response TEXT;")
    print("Added column: auto_response")
except sqlite3.OperationalError as e:
    print("auto_response column:", e)

conn.commit()
conn.close()
print("Migration done.")