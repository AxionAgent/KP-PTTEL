"""
Menjalankan scripts/schema.sql langsung ke database Supabase memakai
DATABASE_URL (connection string Postgres biasa). Alternatif dari
copy-paste manual ke Supabase SQL Editor.

Cara pakai:
    pip install -r requirements.txt
    python scripts/init_db.py
"""
import pathlib
import sys

import psycopg2

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from app.core.config import settings  # noqa: E402


def main() -> None:
    if not settings.database_url:
        print("DATABASE_URL belum diisi di file .env. Lihat .env.example.")
        sys.exit(1)

    schema_path = pathlib.Path(__file__).parent / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")

    print("Menghubungkan ke database...")
    conn = psycopg2.connect(settings.database_url)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            print("Menjalankan schema.sql ...")
            cur.execute(sql)
        print("Selesai! Tabel users, assets, activities, tel_ai_messages siap dipakai.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
