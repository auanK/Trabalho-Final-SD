import os
import sqlite3
import logging

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), 'db', 'voip.db'))
DB_DIR = os.path.dirname(DB_PATH)

SQL_CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    nickname TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

SQL_CREATE_FRIENDSHIPS = """
CREATE TABLE IF NOT EXISTS friendships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_nickname_a TEXT NOT NULL,
    user_nickname_b TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending', 'accepted', 'rejected')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    FOREIGN KEY (user_nickname_a) REFERENCES users(nickname),
    FOREIGN KEY (user_nickname_b) REFERENCES users(nickname),
    UNIQUE(user_nickname_a, user_nickname_b)
);
"""

def setup_database():
    logging.basicConfig(level=logging.INFO)
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(SQL_CREATE_USERS)
    cursor.execute(SQL_CREATE_FRIENDSHIPS)
    conn.commit()
    conn.close()
    logging.info("Banco de dados verificado/criado com sucesso.")

if __name__ == "__main__":
    setup_database()