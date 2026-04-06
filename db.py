import sqlite3
from datetime import datetime

import config


def get_db():
    db = sqlite3.connect(config.DATABASE)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            balance REAL DEFAULT 0,
            is_admin INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_user INTEGER,
            to_user INTEGER,
            amount REAL,
            memo TEXT,
            timestamp TEXT,
            FOREIGN KEY (from_user) REFERENCES users(id),
            FOREIGN KEY (to_user) REFERENCES users(id)
        );
    """)

    cursor = db.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        db.execute(
            "INSERT INTO users (username, password, balance, is_admin) VALUES (?, ?, ?, ?)",
            ("alice", "alice123", 1000.0, 0),
        )
        db.execute(
            "INSERT INTO users (username, password, balance, is_admin) VALUES (?, ?, ?, ?)",
            ("bob", "bob123", 500.0, 0),
        )
        db.commit()
    db.close()


def authenticate_user(username, password):
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username = ? AND password = ?",
        (username, password),
    ).fetchone()
    db.close()
    return user


def create_user(username, password):
    db = get_db()
    try:
        db.execute(
            "INSERT INTO users (username, password, balance) VALUES (?, ?, ?)",
            (username, password, 0.0),
        )
        db.commit()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        db.close()
        return user
    except sqlite3.IntegrityError:
        db.close()
        return None


def get_account(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    db.close()
    return user


def get_transactions_for_user(user_id):
    db = get_db()
    rows = db.execute(
        "SELECT t.*, u1.username as from_username, u2.username as to_username "
        "FROM transactions t "
        "LEFT JOIN users u1 ON t.from_user = u1.id "
        "LEFT JOIN users u2 ON t.to_user = u2.id "
        "WHERE t.from_user = ? OR t.to_user = ? "
        "ORDER BY t.id DESC",
        (user_id, user_id),
    ).fetchall()
    db.close()
    return rows


def search_transactions(user_id, term):
    db = get_db()
    query = (
        "SELECT t.*, u1.username as from_username, u2.username as to_username "
        "FROM transactions t "
        "LEFT JOIN users u1 ON t.from_user = u1.id "
        "LEFT JOIN users u2 ON t.to_user = u2.id "
        "WHERE (t.from_user = %d OR t.to_user = %d) AND t.memo LIKE '%%%s%%' "
        "ORDER BY t.id DESC" % (user_id, user_id, term)
    )
    try:
        rows = db.execute(query).fetchall()
    except Exception as e:
        db.close()
        raise e
    db.close()
    return rows


def execute_transfer(from_id, to_id, amount, memo):
    db = get_db()
    db.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (amount, from_id))
    db.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (amount, to_id))
    db.execute(
        "INSERT INTO transactions (from_user, to_user, amount, memo, timestamp) VALUES (?, ?, ?, ?, ?)",
        (from_id, to_id, amount, memo, datetime.now().isoformat()),
    )
    db.commit()
    db.close()


def update_user_profile(user_id, fields):
    db = get_db()
    for key, value in fields.items():
        db.execute(f"UPDATE users SET {key} = ? WHERE id = ?", (value, user_id))
    db.commit()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    db.close()
    return user


def get_user_by_username(username):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    db.close()
    return user
