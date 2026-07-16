-- Migration: adds the "Request Admin Access" feature (Guest/User -> Admin
-- self-service request, reviewed by an Admin/Superuser from the Admin
-- Portal). Safe to run multiple times.
--
-- Run this once against your existing Supabase database (SQL Editor).

ALTER TABLE users
  ADD COLUMN IF NOT EXISTS admin_request_status TEXT DEFAULT NULL;

-- Allowed values: NULL (never asked), 'pending', 'approved', 'declined'.
COMMENT ON COLUMN users.admin_request_status IS
  'NULL | pending | approved | declined — set when a "user" role account requests admin access.';
