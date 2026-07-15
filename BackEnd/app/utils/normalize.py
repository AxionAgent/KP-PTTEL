"""
utils/normalize.py
------------------------------------------------------------------
Helper kecil untuk menyamakan bentuk payload asset sebelum disimpan.

Frontend punya dua "dialek" penamaan untuk field yang sama:
  - CSV import/restock (CsvToolsBar.jsx) & CRUD form biasa -> camelCase
    (`entityId`, `serialNumber`).
  - Quick restock dari dashboard (dashboardService.restockItem) ->
    snake_case (`entity_id`).

`normalize_item()` menerima keduanya dan selalu mengeluarkan bentuk
camelCase yang konsisten untuk disimpan di kolom `payload` (JSONB).
------------------------------------------------------------------
"""
from typing import Any


def normalize_item(raw: dict[str, Any]) -> dict[str, Any]:
    item = dict(raw)

    if "entity_id" in item and not item.get("entityId"):
        item["entityId"] = item.pop("entity_id")
    else:
        item.pop("entity_id", None)

    if "serial_number" in item and not item.get("serialNumber"):
        item["serialNumber"] = item.pop("serial_number")
    else:
        item.pop("serial_number", None)

    item.pop("id", None)
    return item


def extract_entity_id(item: dict[str, Any]) -> str | None:
    value = item.get("entityId") or item.get("entity_id")
    return str(value).strip() if value else None


def extract_serial_number(item: dict[str, Any]) -> str | None:
    value = item.get("serialNumber") or item.get("serial_number")
    return str(value).strip() if value else None
