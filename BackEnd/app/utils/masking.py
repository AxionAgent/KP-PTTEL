"""
utils/masking.py
------------------------------------------------------------------
Masking data sensitif SEBELUM apa pun dikirim ke Groq API (pihak
ketiga, dipakai oleh Tel AI — lihat app/services/rag_service.py).

Yang di-mask:
  - Alamat IPv4          -> [IP-REDACTED]
  - Alamat MAC            -> [MAC-REDACTED]
  - Alamat email          -> [EMAIL-REDACTED]
  - Nama lengkap karyawan (diambil dari tabel `users`) -> [NAME-REDACTED]

Fungsi ini dipakai dua arah:
  1. Sebelum prompt/konteks dikirim ke Groq (mask_text / mask_payload).
  2. (Opsional, jaga-jaga) pada balasan Groq sebelum ditampilkan ke user,
     agar tidak ada kebocoran meski model "mengulang" sesuatu dari konteks.
------------------------------------------------------------------
"""
import re
from typing import Any

_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def mask_text(text: str, employee_names: list[str] | None = None) -> str:
    if not text:
        return text
    masked = _IP_RE.sub("[IP-REDACTED]", text)
    masked = _MAC_RE.sub("[MAC-REDACTED]", masked)
    masked = _EMAIL_RE.sub("[EMAIL-REDACTED]", masked)
    for name in employee_names or []:
        if name and len(name.strip()) >= 3:
            masked = re.sub(re.escape(name), "[NAME-REDACTED]", masked, flags=re.IGNORECASE)
    return masked


def mask_payload(value: Any, employee_names: list[str] | None = None) -> Any:
    """Mask secara rekursif untuk dict/list/str apa pun (dipakai untuk
    konteks inventaris yang diambil dari database sebelum masuk prompt)."""
    if isinstance(value, str):
        return mask_text(value, employee_names)
    if isinstance(value, dict):
        return {k: mask_payload(v, employee_names) for k, v in value.items()}
    if isinstance(value, list):
        return [mask_payload(v, employee_names) for v in value]
    return value
