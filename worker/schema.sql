-- PregSafe professional accounts (Cloudflare D1, free tier).
-- Apply once per database:  npx wrangler d1 execute pregsafe-auth --remote --file schema.sql
-- Passwords are PBKDF2-HMAC-SHA256 hashes with per-user random salts (worker/chat.js).
-- verified=1 is set by the dashboard owner after checking the licence number
-- against the relevant professional council register.
CREATE TABLE IF NOT EXISTS users (
  username TEXT PRIMARY KEY,
  display_name TEXT,
  role TEXT,
  licence_no TEXT,
  pw_salt TEXT NOT NULL,
  pw_hash TEXT NOT NULL,
  pw_iters INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'active',
  verified INTEGER NOT NULL DEFAULT 0,
  created_at TEXT,
  updated_at TEXT
);
