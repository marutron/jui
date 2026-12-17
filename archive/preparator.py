import datetime

from openpyxl import load_workbook

from services.db import init_db, fill_db

DATE_FORMAT = "%d.%m.%y"


def unmerge_and_fill(work_sheet):
    for merged_range in reversed(list(work_sheet.merged_cells.ranges)):
        min_col, min_row, max_col, max_row = merged_range.bounds
        value = work_sheet.cell(row=min_row, column=min_col).value

        work_sheet.unmerge_cells(str(merged_range))

        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                if isinstance(value, datetime.datetime):
                    str_value = value.strftime(DATE_FORMAT)
                    work_sheet.cell(row=row, column=col).value = str_value
                else:
                    work_sheet.cell(row=row, column=col).value = value


def select_doc_type(work_sheet, mode="ouob"):
    eb_col = 5
    doc_type_col = 1

    if mode == "ouob":
        for row in range(1, work_sheet.max_row + 1):
            work_sheet.cell(row=row, column=doc_type_col).value = "ОУОБ"
        return

    for row in range(1, work_sheet.max_row + 1):
        value = work_sheet.cell(row=row, column=eb_col).value
        str_val = str(value)
        if "ТРЭ" in str_val or "трэ" in str_val:
            doc_type = "ТРЭ"
        elif "ИЛА" in str_val or "ила" in str_val:
            doc_type = "ИЛА"
        elif "ИЭРУ" in str_val or "ИЭ РУ" in str_val or "иэру" in str_val or "иэ ру" in str_val:
            doc_type = "ИЭРУ"
        elif "РУЗА" in str_val or "руза" in str_val:
            doc_type = "РУЗА"
        else:
            doc_type = "Не указан"
        work_sheet.cell(row=row, column=doc_type_col).value = doc_type


def prepare_jui():
    wb = load_workbook("jui.xlsx")
    ws = wb["2021-2024 ТРЭ, ИЛА, ИЭРУ, РУЗА"]
    unmerge_and_fill(ws)
    select_doc_type(ws, "tre")

    ws = wb["2020-2024 ОУОБ"]
    unmerge_and_fill(ws)
    select_doc_type(ws, "ouob")

    ws = wb["2025 ТРЭ, ИЛА, ИЭРУ, РУЗА"]
    unmerge_and_fill(ws)
    select_doc_type(ws, "tre")

    ws = wb["2025 ОУОБ"]
    unmerge_and_fill(ws)
    select_doc_type(ws, "ouob")

    ws = wb["2026 ТРЭ, ИЛА, ИЭРУ, РУЗА"]
    unmerge_and_fill(ws)
    select_doc_type(ws, "tre")

    ws = wb["2026 ОУОБ"]
    unmerge_and_fill(ws)
    select_doc_type(ws, "ouob")

    wb.save("jui-changed.xlsx")


def prepare_date_to_db(raw_date: str):
    date_lst = raw_date.strip().split(".")
    final_date = f"{date_lst[2]}-{date_lst[1]}-{date_lst[0]}"
    return final_date


def parse_xlsx(work_sheet):
    data = []
    for row in range(1, work_sheet.max_row + 1):
        izv_date = work_sheet.cell(row=row, column=7).value
        letter_to_pi_date = work_sheet.cell(row=row, column=11).value
        ol_date = work_sheet.cell(row=row, column=16).value
        udl_to_pi_date = work_sheet.cell(row=row, column=20).value

        data.append({
            "doc_type": str(work_sheet.cell(row=row, column=1).value),
            "prichina": str(work_sheet.cell(row=row, column=3).value),
            "osnovanie": str(work_sheet.cell(row=row, column=4).value),
            "eb_number": str(work_sheet.cell(row=row, column=5).value),
            "izv_number": str(work_sheet.cell(row=row, column=6).value),
            "izv_date": prepare_date_to_db(str(izv_date)),
            "ispolnitel": str(work_sheet.cell(row=row, column=8).value),
            "letter_to_pi_series": str(work_sheet.cell(row=row, column=9).value),
            "letter_to_pi_number": str(work_sheet.cell(row=row, column=10).value),
            "letter_to_pi_date": prepare_date_to_db(str(letter_to_pi_date)),
            "letter_from_pi_req": str(work_sheet.cell(row=row, column=12).value),
            "remark_nic": str(work_sheet.cell(row=row, column=13).value),
            "remark_okb": str(work_sheet.cell(row=row, column=14).value),
            "remark_aep": str(work_sheet.cell(row=row, column=15).value),
            "ol_date": prepare_date_to_db(str(ol_date)),
            "izm_number_udl": str(work_sheet.cell(row=row, column=17).value),
            "izm_number_doc": str(work_sheet.cell(row=row, column=18).value),
            "udl_to_pi_number": str(work_sheet.cell(row=row, column=19).value),
            "udl_to_pi_date": prepare_date_to_db(str(udl_to_pi_date)),
            "vab": "+" if str(work_sheet.cell(row=row, column=21).value) else "",
            "note": str(work_sheet.cell(row=row, column=22).value)
        })
        return data


wb = load_workbook("jui-prepared.xlsx")
ws = wb.active
parsed_data = parse_xlsx(ws)
init_db()
fill_db(parsed_data)
