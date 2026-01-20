import sqlite3

conn = sqlite3.connect('db/voting.db')
cursor = conn.cursor()

# Create voters table
cursor.execute("""
CREATE TABLE IF NOT EXISTS voters (
    user_id TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    role TEXT NOT NULL
)
""")

conn.commit()
conn.close()

print("Table 'voters' created successfully.")
