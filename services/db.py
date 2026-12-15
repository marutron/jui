"""Управляет взаимодействием с базой данных"""
import sqlite3

from services.services import DB_PATH, STR_FIELDS, BOOL_FIELDS, ALL_FIELDS


def get_db(path: str):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    cols = ",\n".join(
        f'"{f}" TEXT NOT NULL DEFAULT \'\'' for f in STR_FIELDS
    ) + ",\n" + ",\n".join(
        f'"{f}" INTEGER NOT NULL DEFAULT 0' for f in BOOL_FIELDS
    )
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS jui (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            {cols},
            updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_id INTEGER NOT NULL REFERENCES jui(id) ON DELETE CASCADE,
            orig_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            size INTEGER NOT NULL,
            mime TEXT,
            uploaded_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """)
    conn.execute(f"""
        CREATE INDEX IF NOT EXISTS idx_att_record ON attachments(record_id);
    """)
    conn.commit()
    conn.close()


def fill_db(data: list[dict]):
    conn = get_db(DB_PATH)
    placeholders = ", ".join(f'"{f}"' for f in ALL_FIELDS)
    for card in data:
        conn.execute(
            f"INSERT INTO jui ({placeholders}) VALUES ({', '.join(['?'] * len(ALL_FIELDS))})",
            tuple(card[f] for f in ALL_FIELDS),
        )
    conn.commit()
    conn.close()
