# init_db.py
from database.models import create_tables

create_tables()
print("Database initialized")
