import sqlite3

conn = sqlite3.connect('voting.db')
cursor = conn.cursor()

cursor.execute("INSERT INTO candidates (candidate_id, name) VALUES ('CPM', 'CPM')")
cursor.execute("INSERT INTO candidates (candidate_id, name) VALUES ('BJP', 'BJP')")
cursor.execute("INSERT INTO candidates (candidate_id, name) VALUES ('CPI', 'CPI')")

conn.commit()
conn.close()

print("Candidates inserted successfully.")
