import sqlite3

# Connect to your database
conn = sqlite3.connect('voting.db')
cursor = conn.cursor()

# Create the votes_log table
cursor.execute('''
CREATE TABLE IF NOT EXISTS votes_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    voted_to TEXT,
    voted_at TEXT
)
''')

conn.commit()
conn.close()

print("✅ votes_log table created successfully.")
