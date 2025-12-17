import os
import sqlite3
import logging
import hashlib

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), 'db', 'voip.db'))

def get_conn():
    return sqlite3.connect(DB_PATH)

def register_user(nickname, name, password):
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    try:
        with get_conn() as conn:
            conn.execute("INSERT INTO users (nickname, name, password_hash) VALUES (?, ?, ?)", 
                         (nickname, name, password_hash))
        return True, "Registro concluído!"
    except sqlite3.IntegrityError:
        return False, "Nickname já existe."
    except Exception as e:
        return False, str(e)

def check_login(nickname, password):
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    with get_conn() as conn:
        cursor = conn.execute("SELECT nickname FROM users WHERE nickname = ? AND password_hash = ?", 
                              (nickname, password_hash))
        return cursor.fetchone() is not None

def search_users_db(query, current_user):
    with get_conn() as conn:
        cursor = conn.execute("SELECT nickname, name FROM users WHERE nickname LIKE ? AND nickname != ?", 
                              (f'{query}%', current_user))
        return [{'nickname': r[0], 'name': r[1]} for r in cursor.fetchall()]

def add_friend_request_db(requester, target):
    try:
        with get_conn() as conn:
            cursor = conn.execute("SELECT 1 FROM friendships WHERE (user_nickname_a=? AND user_nickname_b=?) OR (user_nickname_a=? AND user_nickname_b=?)", (requester, target, target, requester))
            if cursor.fetchone(): return False, "Relação já existe."
            
            conn.execute("INSERT INTO friendships (user_nickname_a, user_nickname_b, status) VALUES (?, ?, 'pending')", (requester, target))
        return True, "Pedido enviado."
    except Exception as e:
        return False, str(e)

def update_friend_request_db(requester, acceptor, new_status):
    with get_conn() as conn:
        cursor = conn.execute("UPDATE friendships SET status=?, updated_at=CURRENT_TIMESTAMP WHERE user_nickname_a=? AND user_nickname_b=? AND status='pending'", (new_status, requester, acceptor))
        return cursor.rowcount > 0

def get_friends_list_db(nickname):
    with get_conn() as conn:
        friends = []
        c1 = conn.execute("SELECT user_nickname_b FROM friendships WHERE user_nickname_a=? AND status='accepted'", (nickname,))
        friends.extend([r[0] for r in c1])
        c2 = conn.execute("SELECT user_nickname_a FROM friendships WHERE user_nickname_b=? AND status='accepted'", (nickname,))
        friends.extend([r[0] for r in c2])
        return list(set(friends))

def get_pending_friend_requests_db(target):
    with get_conn() as conn:
        cursor = conn.execute("SELECT user_nickname_a FROM friendships WHERE user_nickname_b=? AND status='pending'", (target,))
        return [r[0] for r in cursor.fetchall()]