import sqlite3
import os

DB_DIR = "data"
DB_PATH = os.path.join(DB_DIR, "violations.db")

os.makedirs(DB_DIR, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    note TEXT,
    timestamp TEXT NOT NULL
)
""")

conn.commit()
conn.close()
print("Database initialized at", DB_PATH)
