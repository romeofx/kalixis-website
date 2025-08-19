import sqlite3

# Connect to database (or create if missing)
conn = sqlite3.connect("kalixis.db")
cur = conn.cursor()

# Drop old tables
cur.execute("DROP TABLE IF EXISTS contacts;")
cur.execute("DROP TABLE IF EXISTS chat_logs;")

# Create contacts table
cur.execute("""
CREATE TABLE contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    message TEXT NOT NULL,
    ip TEXT,
    source TEXT DEFAULT 'contact',          -- chatbot / form
    status TEXT DEFAULT 'new',              -- new / read / replied
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
""")

# Create chat_logs table
cur.execute("""
CREATE TABLE chat_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_text TEXT NOT NULL,
    bot_text TEXT NOT NULL,
    state TEXT,
    ip TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
""")

# Save and close
conn.commit()
conn.close()

print("Database initialized successfully.")
