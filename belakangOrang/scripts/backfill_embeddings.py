"""
Jalankan SEKALI setelah migrasi pgvector (scripts/schema.sql) untuk
mengisi kolom `embedding` pada baris-baris master_assets yang SUDAH
ADA sebelum fitur RAG ini aktif (baris baru otomatis dapat embedding
lewat app/routers/assets.py, jadi tidak perlu dijalankan berulang).

Cara pakai:
    pip install -r requirements.txt
    python scripts/backfill_embeddings.py
"""
import pathlib
import sys

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent))

from app.core.supabase_client import get_supabase  # noqa: E402
from app.services import embedding_service  # noqa: E402
from app.utils.resources import resource_from_table_location  # noqa: E402

BATCH_SIZE = 200


def main() -> None:
    supabase = get_supabase()

    print("Mengambil baris master_assets yang belum punya embedding...")
    res = (
        supabase.table("master_assets")
        .select("*")
        .is_("embedding", "null")
        .execute()
    )
    rows = res.data or []
    print(f"Ditemukan {len(rows)} baris tanpa embedding.")

    if not rows:
        print("Tidak ada yang perlu di-backfill. Selesai.")
        return

    done = 0
    failed = 0
    for row in rows:
        resource = resource_from_table_location(
            row.get("category"), row.get("sub_category"), row.get("sub_sub")
        )
        embedding = embedding_service.safe_embed_row(resource or "unknown", row)
        if embedding is None:
            failed += 1
            continue
        supabase.table("master_assets").update({"embedding": embedding}).eq("id", row["id"]).execute()
        done += 1
        if done % 50 == 0:
            print(f"  ... {done}/{len(rows)} selesai")

    print(f"Selesai. Berhasil: {done}, gagal: {failed}.")
    if failed:
        print("Baris yang gagal di-embed dilewati (best-effort); jalankan ulang script ini untuk mencoba lagi.")


if __name__ == "__main__":
    main()
