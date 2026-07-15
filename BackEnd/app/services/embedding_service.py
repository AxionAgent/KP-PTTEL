"""
services/embedding_service.py
------------------------------------------------------------------
Wrapper untuk fastembed — model embedding yang jalan LOKAL di CPU
(tidak butuh API key, tidak ada biaya per-request), dipakai untuk RAG
di Tel AI (app/services/rag_service.py).

Model di-load SEKALI (singleton) karena loading model ke memori makan
waktu beberapa detik — jangan bikin instance baru tiap request.

Kolom `embedding` di tabel `master_assets` (lihat scripts/schema.sql)
HARUS diisi setiap kali baris dibuat/diubah — itu dilakukan otomatis
oleh app/routers/assets.py lewat `build_search_text()` + `embed_text()`
di bawah. Untuk baris LAMA yang sudah ada sebelum fitur ini aktif,
jalankan `python scripts/backfill_embeddings.py` sekali saja.
------------------------------------------------------------------
"""
from functools import lru_cache
from typing import Any

from app.core.config import settings


@lru_cache
def _get_model():
    # Import di dalam fungsi (bukan di top-level) supaya proses start
    # server tidak ikut menunggu fastembed selesai load model kalau
    # modul ini di-import tapi belum tentu dipakai (mis. saat testing).
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=settings.embedding_model)


def embed_text(text: str) -> list[float]:
    """Ubah 1 string jadi vector embedding (list of float)."""
    if not text or not text.strip():
        text = " "  # fastembed tidak suka string kosong total
    model = _get_model()
    # fastembed.embed() adalah generator; ambil hasil pertama.
    vector = next(model.embed([text]))
    return vector.tolist()


# Kolom master_assets yang dipakai untuk membangun "teks pencarian" per
# baris aset — gabungan kolom-kolom yang paling relevan untuk dicari
# lewat bahasa natural ("SSD Samsung yang rusak di divisi END", dst).
# Pakai nama KOLOM ASLI (snake_case) karena dipanggil dari assets.py
# tepat sebelum INSERT/UPDATE, saat row masih berbentuk dict kolom DB.
_SEARCH_COLUMNS = (
    "entity_id",
    "serial_number",
    "category",
    "sub_category",
    "sub_sub",
    "brand",
    "manufacture",
    "type",
    "size",
    "capacity",
    "speed",
    "condition",
    "action",
    "health",
    "dept",
    "location",
    "device_type",
    "assign_to",
    "pc_name",
    "employed_name",
    "pic",
    "notes",
)


def build_search_text(resource: str, db_row: dict[str, Any]) -> str:
    """Gabungkan kolom-kolom relevan dari 1 baris master_assets (format
    kolom DB asli, snake_case) jadi 1 string, siap di-embed."""
    from app.utils.resources import RESOURCE_LABELS

    parts = [RESOURCE_LABELS.get(resource, resource)]
    for column in _SEARCH_COLUMNS:
        value = db_row.get(column)
        if value not in (None, ""):
            parts.append(str(value))
    return " | ".join(parts)


def safe_embed_row(resource: str, db_row: dict[str, Any]) -> list[float] | None:
    """Sama seperti embed_text(build_search_text(...)), tapi tidak
    pernah raise exception — kalau fastembed gagal (mis. model belum
    ke-download / tidak ada disk space), CRUD aset tetap jalan tanpa
    embedding (best-effort), bukan malah gagal total."""
    try:
        return embed_text(build_search_text(resource, db_row))
    except Exception:  # noqa: BLE001 — sengaja luas, ini best-effort
        return None
