# init_db.py

import sqlite3

conn = sqlite3.connect('voting.db')  # Use the exact DB path your app uses
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS votes_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    candidate_id TEXT NOT NULL,
    vote_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
''')

conn.commit()
conn.close()

print("Database initialized successfully.")
