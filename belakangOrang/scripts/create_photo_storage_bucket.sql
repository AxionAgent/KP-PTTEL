-- Bikin bucket Supabase Storage buat foto aset (menggantikan base64
-- yang disimpan langsung di kolom `photo` — itu bikin tabel jadi
-- berat/lambat kalau fotonya banyak).
-- Cara pakai: Supabase Dashboard → SQL Editor → paste → Run.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'asset-photos',
  'asset-photos',
  true,                                   -- public = true, biar foto bisa diakses langsung lewat URL tanpa signed-token
  2097152,                                -- 2 MB (dalam bytes) — batas ukuran di level Storage, selain validasi di backend
  array['image/jpeg', 'image/png', 'image/webp']
)
on conflict (id) do update set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

-- Catatan: kolom `photo` di master_assets sekarang isinya URL publik
-- (bukan base64 lagi), contoh:
--   https://xxxxx.supabase.co/storage/v1/object/public/asset-photos/<uuid>.jpg
-- Tidak perlu ubah tipe kolomnya — tetap TEXT, cuma isinya beda.
