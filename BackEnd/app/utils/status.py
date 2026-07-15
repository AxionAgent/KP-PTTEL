"""
utils/status.py
------------------------------------------------------------------
Helper terpusat untuk membaca "status" sebuah aset dengan TOLERAN
terhadap variasi penulisan, dipakai bareng oleh dashboard.py dan
reports.py supaya kartu ringkasan (Low Stock / Device in Use / PC &
Workstation) dan filter laporan PDF selalu konsisten dan tidak
gampang meleset hanya karena beda huruf besar/kecil atau spasi.

Kenapa ini penting: mayoritas kategori aset menyimpan status di field
`status` dengan nilai baku "IN USE" / "IN STORE" / "BROKEN" (lihat
mis. src/services/ramAssetService.js), TAPI:
  - PC & Workstation menyimpan kondisinya di field `condition`
    ("Good" / "Broken" / "Null"), bukan `status`.
  - Data hasil import CSV bisa saja punya variasi penulisan
    ("in use", "In Use", " IN USE ", dst) tergantung file sumbernya.

Fungsi di sini menormalkan (trim + uppercase) dan mengecek beberapa
field & beberapa sinonim sekaligus, supaya penghitungan tetap akurat
walau ada variasi seperti itu.
------------------------------------------------------------------
"""
from typing import Any, Optional

IN_USE_SYNONYMS = {"IN USE", "IN-USE", "INUSE", "IN_USE", "ACTIVE", "USED"}
IN_STORE_SYNONYMS = {"IN STORE", "IN-STORE", "INSTORE", "IN_STORE", "STORED", "STOCK"}
BROKEN_SYNONYMS = {
    "BROKEN",
    "BAD",
    "VERY BAD",
    "BAAD",  # typo yang memang ada di data ("Bad" salah ketik jadi "Baad")
    "RUSAK",
    "DAMAGED",
    "FAULTY",
    "DEFECT",
    "DEFECTIVE",
    "NULL",
    "N/A",
    "NA",
    "-",
    "",
}


def _norm(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().upper()


def get_status_value(payload: dict) -> Optional[str]:
    """Ambil nilai status "utama" sebuah aset, cek field `status` dulu,
    baru `condition`, baru `action` (nama lama/legacy)."""
    for key in ("status", "condition", "action"):
        raw = payload.get(key)
        if raw not in (None, ""):
            return _norm(raw)
    return None


def is_in_use(payload: dict) -> bool:
    """Khusus cek field `status` (bukan `condition`), karena konsep
    "sedang dipakai" hanya berlaku untuk kategori yang punya field
    status pemakaian (RAM, SSD, Keyboard, dst). PC & Workstation
    pakai `condition` (Good/Broken) yang artinya beda — kondisi fisik,
    bukan status pemakaian — jadi sengaja TIDAK dihitung di sini."""
    return _norm(payload.get("status")) in IN_USE_SYNONYMS


def is_in_store(payload: dict) -> bool:
    return _norm(payload.get("status")) in IN_STORE_SYNONYMS


def is_broken(payload: dict) -> bool:
    """Cek `status`, `condition`, ATAU `action` — rusak tetap rusak
    apa pun nama field-nya (PC pakai `condition`, kategori lain pakai
    `status`)."""
    for key in ("status", "condition", "action"):
        raw = payload.get(key)
        if raw not in (None, "") and _norm(raw) in BROKEN_SYNONYMS:
            return True
    return False


def matches_filter(payload: dict, filter_value: Optional[str]) -> bool:
    """Dipakai reports.py: apakah aset ini cocok dengan filter status
    yang dipilih user (mis. "BROKEN", "IN USE"), longgar terhadap
    field & huruf besar/kecil."""
    if not filter_value:
        return True
    target = _norm(filter_value)
    for key in ("status", "condition", "action"):
        raw = payload.get(key)
        if raw not in (None, "") and _norm(raw) == target:
            return True
    return False
