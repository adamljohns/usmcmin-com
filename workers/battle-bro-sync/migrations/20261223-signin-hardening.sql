-- Sign-in hardening (2026-12-23). Run BEFORE deploying the matching server code.
-- Men who already have accounts stay signed in and keep their PINs.
ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 0;
UPDATE users SET email_verified = 1;
CREATE TABLE IF NOT EXISTS auth_limits (
  key TEXT PRIMARY KEY,
  hits INTEGER NOT NULL,
  expires_at TEXT NOT NULL
);
