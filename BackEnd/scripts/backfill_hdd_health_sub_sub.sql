-- Cara pakai: Supabase Dashboard → SQL Editor → paste → Run.
-- AMAN dijalankan berkali-kali (idempotent) — baris yang sudah benar

UPDATE master_assets
SET sub_sub = 'HDD Health'
WHERE category = 'Storage Management'
  AND sub_category = 'HDD'
  AND health IS NOT NULL
  AND health <> ''
  AND (sub_sub IS NULL OR sub_sub = '');

-- Verifikasi hasilnya:
SELECT
    sub_sub,
    COUNT(*) AS jumlah_baris
FROM master_assets
WHERE category = 'Storage Management' AND sub_category = 'HDD'
GROUP BY sub_sub;

-- Output yang diharapkan: 2 baris —
--   sub_sub = NULL         -> jumlah unit HDD fisik
--   sub_sub = 'HDD Health' -> jumlah laporan kesehatan
