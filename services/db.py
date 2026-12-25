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
        f'"{field}" TEXT NOT NULL DEFAULT \'\'' for field in STR_FIELDS
    ) + ",\n" + ",\n".join(
        f'"{field}" INTEGER NOT NULL DEFAULT 0' for field in BOOL_FIELDS
    )
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            {cols},
            approval_link TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_by TEXT NOT NULL DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()


def fill_db(data: list[dict]):
    conn = get_db(DB_PATH)
    placeholders = ", ".join(f'"{f}"' for f in ALL_FIELDS)
    for card in data:
        conn.execute(
            f"INSERT INTO records ({placeholders}) VALUES ({', '.join(['?'] * len(ALL_FIELDS))})",
            tuple(card[f] for f in ALL_FIELDS),
        )
    conn.commit()
    conn.close()
