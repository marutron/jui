import shutil
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
import csv
import os.path

from flask import Flask, jsonify, render_template, request

DB_PATH = Path(__file__).parent / "jui.db"
LOCAL_BACKUP = Path(__file__).parent / "backup"
SHARED_BACKUP = Path.home() / ".rea" / "mounts" / "docum" / "Цеховые" / "ОЯБиНАрхив" / "ГРТД" / "ЖУИ_backup"

BACKUP_INTERVAL = 7 * 24 * 60 * 60  # раз в неделю, секунды
MAX_BACKUPS = 3  # сколько копий хранить
STAMP_FMT = "%Y-%m-%d_%H-%M"

STR_FIELDS = (
    "doc_type", "prichina", "osnovanie", "eb_number", "ispolnitel",
    "izv_number", "izv_date",
    "letter_to_pi_series", "letter_to_pi_number", "letter_to_pi_date",
    "letter_from_pi_req", "ol_date", "izm_number_udl", "izm_number_doc",
    "udl_to_pi_number", "udl_to_pi_date"
)
BOOL_FIELDS = ("remark_nic", "remark_okb", "remark_aep", "vab")
ALL_FIELDS = STR_FIELDS + BOOL_FIELDS

app = Flask(__name__)


def make_backup():

    """Создаёт согласованную копию базы и удаляет старые сверх лимита."""
    LOCAL_BACKUP.mkdir(exist_ok=True)
    stamp = datetime.now().strftime(STAMP_FMT)
    dst = LOCAL_BACKUP / f"jui_{stamp}.db"
    shared_dst = SHARED_BACKUP / f"jui_{stamp}.db"
    src = get_db(DB_PATH)

    try:
        dst_conn = get_db(dst)
        try:
            with dst_conn:
                src.backup(dst_conn)  # копия без риска попасть на середину записи
        finally:
            dst_conn.close()
    finally:
        src.close()

    print(f"[backup] Создан {dst.name}")

    try:
        shutil.copy2(dst, shared_dst)
        print("[backup] Файл БД скопирован в общую папку")
    except Exception as esc:
        print(esc)

    clear_folder(LOCAL_BACKUP, MAX_BACKUPS)
    clear_folder(SHARED_BACKUP, MAX_BACKUPS)


def clear_folder(path, max_backups):
    backups = sorted(path.glob("jui_*.db"))
    for old in backups[:-max_backups]:
        old.unlink()


def get_db(path: str):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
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
    conn.commit()
    conn.close()

def prepare_date_to_db(raw_date: str):
    date_lst = raw_date.strip().split(".")
    final_date = f"{date_lst[2]}-{date_lst[1]}-{date_lst[0]}"
    return final_date


def parse_csv(input_csv):
    data = []
    with open(input_csv, "r", encoding="utf-8") as file:
        reader = csv.reader(file, delimiter="|", quotechar="'")
        for row in reader:
            if "ТРЭ" in row[3]:
                doc_type = "ТРЭ"
                row[3] = row[3][4:]
            elif "ИЛА" in row[3]:
                doc_type = "ИЛА"
                row[3] = row[3][4:]
            elif "ИЭРУ" in row[3]:
                doc_type = "ИЭРУ"
                row[3] = row[3][5:]
            elif "РУЗА" in row[3]:
                doc_type = "РУЗА"
                row[3] = row[3][5:]
            else:
                doc_type = "ОУОБ"


            data.append({
                "doc_type": doc_type,
                "prichina": row[1],
                "osnovanie": row[2],
                "eb_number": row[3],
                "ispolnitel": row[6],
                "izv_number": row[4],
                "izv_date": prepare_date_to_db(row[5]),
                "letter_to_pi_series": row[7],
                "letter_to_pi_number": row[8],
                "letter_to_pi_date": prepare_date_to_db(row[9]),
                "letter_from_pi_req": row[10],
                "remark_nic": row[11],
                "remark_okb": row[12],
                "remark_aep": row[13],
                "ol_date": prepare_date_to_db(row[14]),
                "izm_number_udl": row[15],
                "izm_number_doc": row[16],
                "udl_to_pi_number": row[17],
                "udl_to_pi_date": prepare_date_to_db(row[18]),
                "vab": "" if len(row) <= 19 else row[19],
            })
        return data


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


def validate(data):
    """Проверяет и приводит данные карточки. Возвращает (dict, ошибка или None)."""
    card = {}
    for field in STR_FIELDS:
        value = data.get(field, "")
        if not isinstance(value, str):
            return None, f"Поле «{field}» должно быть строкой"
        card[field] = value.strip()
    for field in BOOL_FIELDS:
        value = data.get(field, False)
        if not isinstance(value, bool):
            return None, f"Поле «{field}» должно быть true/false"
        card[field] = value
    if not card["prichina"]:
        return None, "Поле «Причина внесения изменений» обязательно для заполнения"
    return card, None


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/api/records")
def list_records():
    conn = get_db(DB_PATH)
    rows = conn.execute("SELECT * FROM jui ORDER BY id DESC").fetchall()
    conn.close()
    records = []
    for row in rows:
        rec = {k: row[k] for k in ALL_FIELDS}
        rec["id"] = row["id"]
        rec["updated_at"] = row["updated_at"]
        records.append(rec)
    return jsonify(records)


@app.post("/api/records")
def create_record():
    data = request.get_json(silent=True) or {}
    card, error = validate(data)
    if error:
        return jsonify({"error": error}), 400

    conn = get_db(DB_PATH)
    placeholders = ", ".join(f'"{f}"' for f in ALL_FIELDS)
    conn.execute(
        f"INSERT INTO jui ({placeholders}) VALUES ({', '.join(['?'] * len(ALL_FIELDS))})",
        tuple(card[f] for f in ALL_FIELDS),
    )
    conn.commit()
    rec_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return jsonify({"id": rec_id, **card}), 201


@app.put("/api/records/<int:rec_id>")
def update_record(rec_id):
    data = request.get_json(silent=True) or {}
    card, error = validate(data)
    if error:
        return jsonify({"error": error}), 400

    conn = get_db(DB_PATH)
    row = conn.execute("SELECT id FROM jui WHERE id = ?", (rec_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Запись не найдена"}), 404

    set_clause = ", ".join(f'"{f}" = ?' for f in ALL_FIELDS)
    conn.execute(
        f"""UPDATE jui SET {set_clause},
            updated_at = datetime('now', 'localtime') WHERE id = ?""",
        tuple(card[f] for f in ALL_FIELDS) + (rec_id,),
    )
    conn.commit()
    conn.close()
    return jsonify({"id": rec_id, **card})


@app.delete("/api/records/<int:rec_id>")
def delete_record(rec_id):
    conn = get_db(DB_PATH)
    conn.execute("DELETE FROM jui WHERE id = ?", (rec_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


def backup_loop():
    """Цикл: сразу сделать копию при старте, дальше — раз в неделю."""
    while True:
        try:
            make_backup()
        except Exception as e:
            print(f"[backup] ошибка: {e}")
        time.sleep(BACKUP_INTERVAL)


# def start_backup_thread():
    # t = threading.Thread(target=backup_loop, daemon=True)
    # t.start()


init_db()
# start_backup_thread()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001, threaded=True, debug=True)
    # csv_data = parse_csv("jui-26.csv")
    # fill_db(csv_data)
