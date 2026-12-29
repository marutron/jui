from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
ATTACH_DIR = BASE_DIR / "attachments"
DB_PATH = BASE_DIR / "jui.db"
STAMP_FMT = "%Y-%m-%d_%H-%M"
STR_FIELDS = (
    "doc_type", "prichina", "initiator", "osnovanie", "izv_req", "ispolnitel",
    "letter_to_pi", "approval", "approval_link", "izm_number_udl", "izm_number_doc",
    "udl_to_pi_req", "note"
)
BOOL_FIELDS = ("agreement_nic", "agreement_okb", "agreement_aep", "vab")
ALL_FIELDS = STR_FIELDS + BOOL_FIELDS


def clear_folder(path, max_backups):
    backups = sorted(path.glob("jui_*.db"))
    for old in backups[:-max_backups]:
        old.unlink()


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
