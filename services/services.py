import csv
from pathlib import Path

BASE_DIR = Path(__file__).parent
ATTACH_DIR = BASE_DIR / "attachments"
DB_PATH = BASE_DIR / "jui.db"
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


def clear_folder(path, max_backups):
    backups = sorted(path.glob("jui_*.db"))
    for old in backups[:-max_backups]:
        old.unlink()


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
