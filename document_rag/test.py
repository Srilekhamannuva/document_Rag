import sqlite3

conn = sqlite3.connect("users.db")
c = conn.cursor()
c.execute("SELECT username, role FROM users")
rows = c.fetchall()
for r in rows:
    print(r)
conn.close()
