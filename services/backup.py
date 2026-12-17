"""Управляет процессом бэкапа"""
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path

from services import clear_folder, BASE_DIR, STAMP_FMT, DB_PATH
from services.db import get_db

BACKUP_INTERVAL = 7 * 24 * 60 * 60  # раз в неделю, секунды
MAX_BACKUPS = 3  # сколько копий хранить
LOCAL_BACKUP = BASE_DIR / "backup"
SHARED_BACKUP = Path.home() / ".rea" / "mounts" / "docum" / "Цеховые" / "ОЯБиНАрхив" / "ГРТД" / "ЖУИ_backup"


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


def backup_loop():
    """Запускает цикл бэкапа"""
    while True:
        try:
            make_backup()
        except Exception as e:
            print(f"[backup] ошибка: {e}")
        time.sleep(BACKUP_INTERVAL)


def start_backup_thread():
    t = threading.Thread(target=backup_loop, daemon=True)
    t.start()
