# import sqlite3
# import bcrypt

# def init_db():
#     conn = sqlite3.connect("users.db")
#     c = conn.cursor()
#     c.execute('''CREATE TABLE IF NOT EXISTS users (
#                     username TEXT PRIMARY KEY,
#                     password_hash BLOB NOT NULL
#                 )''')
#     conn.commit()
#     conn.close()

# def register_user(username, password):
#     conn = sqlite3.connect("users.db")
#     c = conn.cursor()
#     c.execute("SELECT username FROM users WHERE username=?", (username,))
#     if c.fetchone():
#         conn.close()
#         return False  # user already exists

#     hashed_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
#     c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed_pw))
#     conn.commit()
#     conn.close()
#     return True

# def verify_user(username, password):
#     conn = sqlite3.connect("users.db")
#     c = conn.cursor()
#     c.execute("SELECT password_hash FROM users WHERE username=?", (username,))
#     result = c.fetchone()
#     conn.close()

#     if result:
#         stored_hash = result[0]
#         return bcrypt.checkpw(password.encode(), stored_hash)
#     return False


import sqlite3
import bcrypt

DB_PATH = "users.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def register_user(username, password, role="user"):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        return False  # username already exists

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                   (username, hashed, role))
    conn.commit()
    conn.close()
    return True


def verify_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return False

    stored_hash = row[0]
    return bcrypt.checkpw(password.encode(), stored_hash)


def get_user_role(username):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return row[0]
    return "user"


import sqlite3

def save_prompt_history(username, document, question, answer):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            document TEXT,
            question TEXT,
            answer TEXT
        )
    """)
    c.execute("INSERT INTO history (username, document, question, answer) VALUES (?, ?, ?, ?)",
              (username, document, question, answer))
    conn.commit()
    conn.close()


def get_prompt_history(username):
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            document TEXT,
            question TEXT,
            answer TEXT
        )
    """)
    c.execute("SELECT document, question, answer FROM history WHERE username=? ORDER BY id DESC", (username,))
    rows = c.fetchall()
    conn.close()
    return rows
