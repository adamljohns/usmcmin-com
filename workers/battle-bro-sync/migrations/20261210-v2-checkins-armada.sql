-- Battle Brother form v2 Phase 1 (CID POP-1210-BBV2-1 / -1b / -1c)
-- Weekly check-ins in D1, armadas with a strict email sharing list, Saturday reminders.
-- Apply:  npx wrangler d1 execute usmcmin-battle-bro --remote --file=migrations/20261210-v2-checkins-armada.sql
-- Confidential comments are NEVER stored here (they go only to the TFC team's form).

ALTER TABLE users ADD COLUMN reminders_off INTEGER NOT NULL DEFAULT 0;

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
