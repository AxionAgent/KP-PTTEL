"""
utils/activity.py
------------------------------------------------------------------
Helper untuk menulis baris ke tabel `activities` — nama & kolom ini
sudah dikonfirmasi PERSIS sesuai yang beneran ada di database (lewat
query information_schema.columns), dipakai oleh router assets setiap
kali ada aksi Created/Updated/Deleted, supaya feed "Recent Activity"
di Dashboard selalu ter-update.

Kolom asli: id, type, title, description, user_name, resource, created_at.
------------------------------------------------------------------
"""
from typing import Optional

from app.core.supabase_client import get_supabase

ACTIVITY_TABLE = "activities"


def log_activity(
    *,
    type: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    user_name: Optional[str] = None,
    resource: Optional[str] = None,
) -> None:
    supabase = get_supabase()
    supabase.table(ACTIVITY_TABLE).insert(
        {
            "resource": resource,
            "type": type,
            "title": title,
            "description": description,
            "user_name": user_name,
        }
    ).execute()
