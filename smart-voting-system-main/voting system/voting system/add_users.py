import sqlite3

conn = sqlite3.connect('db/voting.db')
cursor = conn.cursor()

# Add admin user
cursor.execute("""
    INSERT INTO voters (user_id, password, role) VALUES (?, ?, ?)
""", ('adminuser', 'adminpass', 'admin'))

# Add normal voter
cursor.execute("""
    INSERT INTO voters (user_id, password, role) VALUES (?, ?, ?)
""", ('voter1', 'voterpass', 'voter'))

conn.commit()
conn.close()

print("Users added successfully.")
