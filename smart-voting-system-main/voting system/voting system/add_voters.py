import sqlite3

# Connect to your database
conn = sqlite3.connect('voting.db')
cursor = conn.cursor()

# Insert voters
cursor.execute("INSERT INTO voters (user_id, password, role) VALUES ('sangeetha', '123', 'voter')")
cursor.execute("INSERT INTO voters (user_id, password, role) VALUES ('sheeba', '000', 'voter')")
cursor.execute("INSERT INTO voters (user_id, password, role) VALUES ('adminuser', 'admin', 'admin')")

# Save changes and close connection
conn.commit()
conn.close()

print("Voters inserted successfully.")
