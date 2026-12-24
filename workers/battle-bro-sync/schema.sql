-- Battle Brother cloud sync schema (Cloudflare D1 / SQLite)

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  name TEXT NOT NULL DEFAULT '',
  brother_id TEXT,
  password_hash TEXT,
  reminders_off INTEGER NOT NULL DEFAULT 0,
  email_verified INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY (brother_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS reset_tokens (
  token_hash TEXT PRIMARY KEY,
  email TEXT NOT NULL COLLATE NOCASE,
  expires_at TEXT NOT NULL,
  used_at TEXT
);

CREATE TABLE IF NOT EXISTS magic_tokens (
  token_hash TEXT PRIMARY KEY,
  email TEXT NOT NULL COLLATE NOCASE,
  expires_at TEXT NOT NULL,
  used_at TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS habit_state (
  user_id TEXT PRIMARY KEY,
  payload TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS pair_invites (
  code TEXT PRIMARY KEY,
  from_user_id TEXT NOT NULL,
  to_email TEXT NOT NULL COLLATE NOCASE,
  expires_at TEXT NOT NULL,
  accepted_at TEXT,
  FOREIGN KEY (from_user_id) REFERENCES users(id)
);

-- Counts of sign-in tries and emails per window. Keys are hashed; rows are cleared after they expire.
CREATE TABLE IF NOT EXISTS auth_limits (
  key TEXT PRIMARY KEY,
  hits INTEGER NOT NULL,
  expires_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_magic_email ON magic_tokens(email);
CREATE INDEX IF NOT EXISTS idx_invites_to ON pair_invites(to_email);

-- v2 (2026-12-10): check-ins, armadas, strict sharing list, reminders
CREATE TABLE IF NOT EXISTS checkins (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  armada_id TEXT,
  week_start TEXT NOT NULL,            -- Sunday (YYYY-MM-DD) of the Sun–Sat week, America/New_York
  theme TEXT NOT NULL DEFAULT '',
  my_saca TEXT NOT NULL DEFAULT '',
  my_last_result TEXT NOT NULL DEFAULT '',
  brother_name TEXT NOT NULL DEFAULT '',
  brother_last_saca TEXT NOT NULL DEFAULT '',
  brother_pass_fail TEXT NOT NULL DEFAULT '',
  brother_saca TEXT NOT NULL DEFAULT '',
  bb_call TEXT NOT NULL DEFAULT '',
  three_q TEXT NOT NULL DEFAULT '',
  armada_call TEXT NOT NULL DEFAULT '',
  rating INTEGER,
  submitted_at TEXT NOT NULL,
  UNIQUE (user_id, week_start),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS armadas (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS armada_members (
  armada_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'member',
  joined_at TEXT NOT NULL,
  PRIMARY KEY (armada_id, user_id),
  FOREIGN KEY (armada_id) REFERENCES armadas(id),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Strict sharing list: a man is a member only while his email is here with removed_at NULL.
CREATE TABLE IF NOT EXISTS armada_allowlist (
  armada_id TEXT NOT NULL,
  email TEXT NOT NULL COLLATE NOCASE,
  role TEXT NOT NULL DEFAULT 'member',
  added_by TEXT,
  added_at TEXT NOT NULL,
  removed_at TEXT,
  UNIQUE (armada_id, email),
  FOREIGN KEY (armada_id) REFERENCES armadas(id)
);

CREATE TABLE IF NOT EXISTS reminder_log (
  user_id TEXT NOT NULL,
  week_start TEXT NOT NULL,
  sent_at TEXT NOT NULL,
  PRIMARY KEY (user_id, week_start)
);

CREATE INDEX IF NOT EXISTS idx_checkins_user_week ON checkins(user_id, week_start);
CREATE INDEX IF NOT EXISTS idx_checkins_armada_week ON checkins(armada_id, week_start);
CREATE INDEX IF NOT EXISTS idx_members_user ON armada_members(user_id);
CREATE INDEX IF NOT EXISTS idx_allowlist_email ON armada_allowlist(email);

-- Seed Armada 3. The owner row is seeded at runtime from var ARMADA3_OWNER_EMAIL (no emails in git).
INSERT OR IGNORE INTO armadas (id, name, created_at)
VALUES ('armada-3', 'Armada 3', strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
