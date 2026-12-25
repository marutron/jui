from flask import Flask, jsonify, render_template, request, send_from_directory

from services.db import get_db, init_db, fill_db
from services.services import validate, ATTACH_DIR, DB_PATH, ALL_FIELDS, STAMP_FMT

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # лимит 50 МБ на запрос
ATTACH_DIR.mkdir(exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/api/records")
def list_records():
    conn = get_db(DB_PATH)
    rows = conn.execute("SELECT * FROM records ORDER BY id DESC").fetchall()
    conn.close()
    records = []
    for row in rows:
        rec = {k: row[k] for k in ALL_FIELDS}
        rec["id"] = row["id"]
        rec["updated_at"] = row["updated_at"]
        records.append(rec)
    res = jsonify(records)
    return res


# @app.get("/api/records/download")
# def download_records(records: list[dict]):
#     stamp = datetime.now().strftime(STAMP_FMT)
#     wb = load_workbook(f"extraction_{stamp}.xlsx")
#     ws = wb.active
#     init_db()
#     conn = get_db(DB_PATH)
#     try:
#         row = conn.execute("SELECT * FROM attachments WHERE id = ?", (att_id,)).fetchone()
#     finally:
#         conn.close()
#     if row is None:
#         return jsonify({"error": "файл не найден"}), 404
#     return send_from_directory(ATTACH_DIR, row["stored_name"],
#                                as_attachment=True, download_name=row["orig_name"])


@app.post("/api/records")
def create_record():
    data = request.get_json(silent=True) or {}
    card, error = validate(data)
    if error:
        return jsonify({"error": error}), 400

    conn = get_db(DB_PATH)
    placeholders = ", ".join(f'"{f}"' for f in ALL_FIELDS)
    conn.execute(
        f"INSERT INTO records ({placeholders}) VALUES ({', '.join(['?'] * len(ALL_FIELDS))})",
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
    row = conn.execute("SELECT id FROM records WHERE id = ?", (rec_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Запись не найдена"}), 404

    set_clause = ", ".join(f'"{f}" = ?' for f in ALL_FIELDS)
    conn.execute(
        f"""UPDATE records SET {set_clause},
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


init_db()
# start_backup_thread()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001, threaded=True, debug=True)
