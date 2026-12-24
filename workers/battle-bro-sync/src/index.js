/**
 * usmcmin-battle-bro-sync
 * Magic-link / PIN / Google auth + habit / share sync for The Family Captain Battle Brother module.
 * v2 (2026-12-10, POP-1210-BBV2): weekly check-ins in D1, armada board + strict email sharing
 * list, per-user history, Saturday 6 PM ET reminder (gated by REMINDERS_ENABLED).
 * Confidential comments are never accepted or stored by this worker.
 */
const MAGIC_TTL_MS = 20 * 60 * 1000;
const SESSION_TTL_MS = 90 * 24 * 60 * 60 * 1000;
const INVITE_TTL_MS = 14 * 24 * 60 * 60 * 1000;
const ARMADA3_ID = 'armada-3';
const GOOGLE_JWKS_URL = 'https://www.googleapis.com/oauth2/v3/certs';
const NOT_MEMBER_MSG = "This page is for members of an armada. Ask your armada's record keeper to add your email.";

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(runReminders(env, new Date(event.scheduledTime || Date.now())).then((r) => {
      console.log('reminders', JSON.stringify(r));
    }));
  },

  async fetch(request, env) {
    try {
      if (request.method === 'OPTIONS') return cors(env, request, new Response(null, { status: 204 }));

      const url = new URL(request.url);
      const path = url.pathname.replace(/\/+$/, '') || '/';

      if (request.method === 'GET' && (path === '/' || path === '/health' || path === '/api/bb/health')) {
        return cors(env, request, json({ ok: true, service: 'battle-bro-sync', ts: new Date().toISOString() }));
      }

      if (request.method === 'POST' && path === '/api/bb/auth/request') {
        return cors(env, request, await authRequest(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/verify') {
        return cors(env, request, await authVerify(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/logout') {
        return cors(env, request, await authLogout(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/register') {
        return cors(env, request, await authRegister(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/login') {
        return cors(env, request, await authLogin(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/set-pin') {
        return cors(env, request, await authSetPin(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/reset-request') {
        return cors(env, request, await authResetRequest(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/reset') {
        return cors(env, request, await authResetConfirm(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/auth/google') {
        return cors(env, request, await authGoogle(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/checkin') {
        return cors(env, request, await checkinPost(request, env));
      }
      if (request.method === 'GET' && path === '/api/bb/checkins') {
        return cors(env, request, await checkinsList(request, env));
      }
      if (request.method === 'GET' && path === '/api/bb/armada') {
        return cors(env, request, await armadaInfo(request, env));
      }
      if (request.method === 'GET' && path === '/api/bb/armada/board') {
        return cors(env, request, await armadaBoard(request, env));
      }
      if (path === '/api/bb/armada/allowlist') {
        if (request.method === 'GET') return cors(env, request, await allowlistGet(request, env));
        if (request.method === 'POST') return cors(env, request, await allowlistAdd(request, env));
        if (request.method === 'DELETE') return cors(env, request, await allowlistRemove(request, env, url));
      }
      if (request.method === 'GET' && path === '/api/bb/reminders/unsubscribe') {
        return await remindersUnsubscribe(env, url);
      }
      if (request.method === 'GET' && path === '/api/bb/me') {
        return cors(env, request, await me(request, env));
      }
      if (request.method === 'GET' && path === '/api/bb/sync') {
        return cors(env, request, await syncGet(request, env));
      }
      if (request.method === 'PUT' && path === '/api/bb/sync') {
        return cors(env, request, await syncPut(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/pair/invite') {
        return cors(env, request, await pairInvite(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/pair/accept') {
        return cors(env, request, await pairAccept(request, env));
      }
      if (request.method === 'POST' && path === '/api/bb/pair/unlink') {
        return cors(env, request, await pairUnlink(request, env));
      }
      if (request.method === 'GET' && path === '/api/bb/brother') {
        return cors(env, request, await brotherShared(request, env));
      }

      return cors(env, request, json({ error: 'not_found' }, 404));
    } catch (err) {
      console.error(err);
      return cors(env, request, json({ error: 'server_error' }, 500));
    }
  },
};

function cors(env, request, response) {
  const origin = request.headers.get('Origin') || '';
  const allowed = String(env.CORS_ORIGINS || 'https://usmcmin.com')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  const headers = new Headers(response.headers);
  if (allowed.includes(origin) || allowed.includes('*')) {
    headers.set('Access-Control-Allow-Origin', origin || '*');
    headers.set('Vary', 'Origin');
  } else if (!origin) {
    // same-origin / curl
  }
  headers.set('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS');
  headers.set('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  headers.set('Access-Control-Max-Age', '86400');
  return new Response(response.body, { status: response.status, headers });
}

// --- Limits on sign-in attempts and outgoing email ---------------------------
// Counts are kept in D1 per action and per email or network address, in fixed windows.
const LIMITS = {
  login_email: [8, 15], login_ip: [40, 15],
  reset_email: [5, 20], reset_ip: [20, 20],
  mail_email: [4, 60], mail_ip: [15, 60],
  register_ip: [10, 60],
  pair_user: [10, 60],
};

function clientIp(request) {
  return request.headers.get('CF-Connecting-IP') || 'unknown';
}

// Counts first, then checks, so simultaneous requests cannot slip past the limit.
async function overLimit(env, kind, who) {
  const [max, minutes] = LIMITS[kind];
  const windowMs = minutes * 60 * 1000;
  const slot = Math.floor(Date.now() / windowMs);
  const key = await sha256Hex(kind + '|' + who + '|' + slot);
  const row = await env.DB.prepare(
    `INSERT INTO auth_limits (key, hits, expires_at) VALUES (?, 1, ?)
     ON CONFLICT(key) DO UPDATE SET hits = hits + 1 RETURNING hits`
  ).bind(key, new Date((slot + 1) * windowMs).toISOString()).first();
  if (row && row.hits === 1) {
    await env.DB.prepare('DELETE FROM auth_limits WHERE expires_at < ?').bind(nowIso()).run();
  }
  return !row || row.hits > max;
}

function tooMany() {
  return json({ error: 'too_many_attempts', message: 'Too many tries. Wait a few minutes, then try again.' }, 429);
}

// Sign-in links and codes may be returned to the browser ONLY on a developer's own machine.
function devLinksAllowed(env) {
  return String(env.DEV_LOGIN_LINKS || '') === '1';
}

function sessionSecret(env) {
  if (!env.SESSION_SECRET) throw new Error('SESSION_SECRET is not set');
  return env.SESSION_SECRET;
}

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
}

function nowIso() {
  return new Date().toISOString();
}

function plusMs(ms) {
  return new Date(Date.now() + ms).toISOString();
}

function normalizeEmail(email) {
  return String(email || '').trim().toLowerCase();
}

function validEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

async function sha256Hex(text) {
  const data = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

function randomToken(bytes = 32) {
  const arr = new Uint8Array(bytes);
  crypto.getRandomValues(arr);
  return [...arr].map((b) => b.toString(16).padStart(2, '0')).join('');
}

async function readJson(request) {
  try {
    return await request.json();
  } catch {
    return {};
  }
}

function bearer(request) {
  const h = request.headers.get('Authorization') || '';
  const m = h.match(/^Bearer\s+(.+)$/i);
  return m ? m[1].trim() : '';
}

async function requireUser(request, env) {
  const token = bearer(request);
  if (!token) return { error: json({ error: 'unauthorized' }, 401) };
  const tokenHash = await sha256Hex(token);
  const row = await env.DB.prepare(
    `SELECT s.user_id, s.expires_at, u.email, u.name, u.brother_id, u.password_hash, u.email_verified
     FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.token_hash = ?`
  ).bind(tokenHash).first();
  if (!row) return { error: json({ error: 'unauthorized' }, 401) };
  if (row.expires_at < nowIso()) {
    await env.DB.prepare('DELETE FROM sessions WHERE token_hash = ?').bind(tokenHash).run();
    return { error: json({ error: 'session_expired' }, 401) };
  }
  return {
    user: {
      id: row.user_id,
      email: row.email,
      name: row.name || '',
      brotherId: row.brother_id || null,
      hasPin: !!row.password_hash,
      emailVerified: !!row.email_verified,
    },
    tokenHash,
  };
}

async function hashPassword(password, email, env) {
  const secret = sessionSecret(env);
  return sha256Hex(secret + ':' + normalizeEmail(email) + ':' + String(password || ''));
}

function validPinOrPassword(value) {
  const s = String(value || '');
  if (s.length >= 6 && s.length <= 64) return true;
  return false;
}

async function mintSession(env, user) {
  const sessionToken = randomToken(32);
  const sessionHash = await sha256Hex(sessionToken);
  await env.DB.prepare(
    'INSERT INTO sessions (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)'
  ).bind(sessionHash, user.id, plusMs(SESSION_TTL_MS), nowIso()).run();
  return sessionToken;
}

function sessionUserPayload(user) {
  return {
    id: user.id,
    email: user.email,
    name: user.name || '',
    brotherId: user.brother_id || null,
    hasPin: !!user.password_hash,
    emailVerified: !!user.email_verified,
  };
}

// Called only after the man has proved he owns the email (magic link or Google).
async function ensureUser(env, email, name) {
  const existing = await env.DB.prepare('SELECT id, email, name, brother_id, password_hash, email_verified FROM users WHERE email = ?')
    .bind(email).first();
  if (existing) {
    if (!existing.email_verified) {
      // Someone made this account before the email was proved, and it may not have been him.
      // Drop the old PIN and every old session; he sets a new PIN after signing in.
      await env.DB.batch([
        env.DB.prepare('UPDATE users SET email_verified = 1, password_hash = NULL, updated_at = ? WHERE id = ?').bind(nowIso(), existing.id),
        env.DB.prepare('DELETE FROM sessions WHERE user_id = ?').bind(existing.id),
      ]);
      existing.email_verified = 1;
      existing.password_hash = null;
    }
    if (name && name !== existing.name) {
      await env.DB.prepare('UPDATE users SET name = ?, updated_at = ? WHERE id = ?')
        .bind(name, nowIso(), existing.id).run();
      existing.name = name;
    }
    return existing;
  }
  const id = 'u_' + randomToken(8);
  const ts = nowIso();
  await env.DB.prepare(
    'INSERT INTO users (id, email, name, brother_id, password_hash, email_verified, created_at, updated_at) VALUES (?, ?, ?, NULL, NULL, 1, ?, ?)'
  ).bind(id, email, name || '', ts, ts).run();
  return { id, email, name: name || '', brother_id: null, password_hash: null, email_verified: 1 };
}

async function authRegister(request, env) {
  const body = await readJson(request);
  const email = normalizeEmail(body.email);
  const pin = String(body.pin || body.password || '').trim();
  const name = String(body.name || '').trim().slice(0, 120);
  if (!validEmail(email)) return json({ error: 'invalid_email' }, 400);
  if (!validPinOrPassword(pin)) return json({ error: 'pin_too_short', message: 'Use at least 6 characters.' }, 400);

  if (await overLimit(env, 'register_ip', clientIp(request))) return tooMany();

  const existing = await env.DB.prepare('SELECT id FROM users WHERE email = ?').bind(email).first();
  if (existing) return json({ error: 'email_taken', message: 'Account exists — sign in or reset your PIN.' }, 409);

  const id = 'u_' + randomToken(8);
  const ts = nowIso();
  const passwordHash = await hashPassword(pin, email, env);
  await env.DB.prepare(
    'INSERT INTO users (id, email, name, brother_id, password_hash, email_verified, created_at, updated_at) VALUES (?, ?, ?, NULL, ?, 0, ?, ?)'
  ).bind(id, email, name, passwordHash, ts, ts).run();

  const user = { id, email, name, brother_id: null, password_hash: passwordHash, email_verified: 0 };
  const sessionToken = await mintSession(env, user);
  const confirm = await issueMagicLink(request, env, email);
  return json({
    ok: true,
    sessionToken,
    user: sessionUserPayload(user),
    armada: null,
    confirmEmailed: !!confirm.sent,
    message: confirm.sent
      ? 'Account created. Open the link we emailed you to confirm your address, then set your PIN again.'
      : 'Account created. Use the email sign-in link to confirm your address before you pair up or join an armada.',
  });
}

async function authLogin(request, env) {
  const body = await readJson(request);
  const email = normalizeEmail(body.email);
  const pin = String(body.pin || body.password || '').trim();
  if (!validEmail(email)) return json({ error: 'invalid_email' }, 400);
  if (!pin) return json({ error: 'missing_pin' }, 400);

  const overEmail = await overLimit(env, 'login_email', email);
  const overIp = await overLimit(env, 'login_ip', clientIp(request));
  if (overEmail || overIp) return tooMany();

  const user = await env.DB.prepare('SELECT id, email, name, brother_id, password_hash, email_verified FROM users WHERE email = ?')
    .bind(email).first();
  if (!user) return json({ error: 'invalid_credentials' }, 401);
  if (!user.password_hash) {
    return json({ error: 'no_pin_set', message: 'No PIN on file — use magic link once, then set a PIN.' }, 401);
  }
  const hash = await hashPassword(pin, email, env);
  if (hash !== user.password_hash) return json({ error: 'invalid_credentials' }, 401);

  const sessionToken = await mintSession(env, user);
  const armada = await refreshMembership(env, user);
  return json({ ok: true, sessionToken, user: sessionUserPayload(user), armada });
}

async function authSetPin(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  const body = await readJson(request);
  const pin = String(body.pin || body.password || '').trim();
  if (!validPinOrPassword(pin)) return json({ error: 'pin_too_short' }, 400);

  const passwordHash = await hashPassword(pin, auth.user.email, env);
  await env.DB.prepare('UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?')
    .bind(passwordHash, nowIso(), auth.user.id).run();
  return json({ ok: true, message: 'PIN saved. Use email + PIN to sign in on any device.' });
}

async function authResetRequest(request, env) {
  const body = await readJson(request);
  const email = normalizeEmail(body.email);
  if (!validEmail(email)) return json({ error: 'invalid_email' }, 400);

  const overEmail = await overLimit(env, 'mail_email', email);
  const overIp = await overLimit(env, 'mail_ip', clientIp(request));
  if (overEmail || overIp) return tooMany();

  const user = await env.DB.prepare('SELECT id FROM users WHERE email = ?').bind(email).first();
  if (!user) {
    // Don't leak whether email exists
    return json({ ok: true, message: 'If that email is registered, a reset code was sent.' });
  }

  const code = randomToken(5).toUpperCase();
  const tokenHash = await sha256Hex(code + ':' + email);
  // Only the newest code works.
  await env.DB.prepare('DELETE FROM reset_tokens WHERE email = ?').bind(email).run();
  await env.DB.prepare(
    'INSERT INTO reset_tokens (token_hash, email, expires_at, used_at) VALUES (?, ?, ?, NULL)'
  ).bind(tokenHash, email, plusMs(MAGIC_TTL_MS)).run();

  if (env.RESEND_API_KEY) {
    await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.RESEND_API_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from: env.EMAIL_FROM || 'The Family Captain <noreply@usmcmin.com>',
        to: [email],
        subject: 'Battle Brother PIN reset code',
        text: 'Your PIN reset code: ' + code + '\n\nEnter it in the app to set a new PIN. Expires in 20 minutes.\n',
      }),
    }).catch(() => {});
  }

  const out = { ok: true, message: 'If that email is registered, a reset code was sent.' };
  if (devLinksAllowed(env)) out.devResetCode = code;
  return json(out);
}

async function authResetConfirm(request, env) {
  const body = await readJson(request);
  const email = normalizeEmail(body.email);
  const code = String(body.code || '').trim().toUpperCase();
  const pin = String(body.pin || body.password || '').trim();
  if (!validEmail(email) || !code) return json({ error: 'invalid_request' }, 400);
  if (!validPinOrPassword(pin)) return json({ error: 'pin_too_short' }, 400);

  const overEmail = await overLimit(env, 'reset_email', email);
  const overIp = await overLimit(env, 'reset_ip', clientIp(request));
  if (overEmail || overIp) return tooMany();

  const tokenHash = await sha256Hex(code + ':' + email);
  const row = await env.DB.prepare(
    'SELECT email, expires_at, used_at FROM reset_tokens WHERE token_hash = ?'
  ).bind(tokenHash).first();
  if (!row || normalizeEmail(row.email) !== email) return json({ error: 'invalid_code' }, 400);
  if (row.used_at) return json({ error: 'code_used' }, 400);
  if (row.expires_at < nowIso()) return json({ error: 'code_expired' }, 400);

  const passwordHash = await hashPassword(pin, email, env);
  const ts = nowIso();
  await env.DB.batch([
    env.DB.prepare('UPDATE reset_tokens SET used_at = ? WHERE token_hash = ?').bind(ts, tokenHash),
    // The code went to his inbox, so the email is proved. Old sessions end with the old PIN.
    env.DB.prepare('UPDATE users SET password_hash = ?, email_verified = 1, updated_at = ? WHERE email = ?')
      .bind(passwordHash, ts, email),
    env.DB.prepare('DELETE FROM sessions WHERE user_id = (SELECT id FROM users WHERE email = ?)').bind(email),
  ]);
  return json({ ok: true, message: 'PIN updated — sign in with your new PIN.' });
}

async function sendMagicEmail(env, to, magicUrl) {
  if (!env.RESEND_API_KEY) {
    return { sent: false, reason: 'resend_not_configured' };
  }
  const from = env.EMAIL_FROM || 'The Family Captain <noreply@usmcmin.com>';
  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${env.RESEND_API_KEY}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      from,
      to: [to],
      subject: 'Your Battle Brother sign-in link',
      text:
        'Sign in to The Family Captain Battle Brother module:\n\n' +
        magicUrl +
        '\n\nThis link expires in 20 minutes. If you did not request it, ignore this email.\n',
      html:
        '<p style="font-family:Georgia,serif;color:#1E293B;">Captain,</p>' +
        '<p style="font-family:system-ui,sans-serif;color:#334155;">Sign in to your Battle Brother habit board:</p>' +
        '<p><a href="' + magicUrl + '" style="display:inline-block;background:#CE8E31;color:#fff;padding:12px 18px;text-decoration:none;font-weight:700;">Sign in</a></p>' +
        '<p style="font-family:system-ui,sans-serif;color:#6B7280;font-size:13px;">Or paste this link:<br>' + magicUrl + '</p>' +
        '<p style="font-family:system-ui,sans-serif;color:#6B7280;font-size:13px;">Expires in 20 minutes.</p>',
    }),
  });
  if (!res.ok) {
    const body = await res.text();
    console.error('resend error', res.status, body);
    return { sent: false, reason: 'resend_' + res.status };
  }
  return { sent: true };
}

// Makes a sign-in link and emails it. The link itself never goes back to whoever asked,
// even when the email fails: anyone can type another man's address.
async function issueMagicLink(request, env, email) {
  const overEmail = await overLimit(env, 'mail_email', email);
  const overIp = await overLimit(env, 'mail_ip', clientIp(request));
  if (overEmail || overIp) return { sent: false, limited: true };

  const token = randomToken(24);
  const tokenHash = await sha256Hex(token);
  await env.DB.prepare(
    'INSERT INTO magic_tokens (token_hash, email, expires_at, used_at) VALUES (?, ?, ?, NULL)'
  ).bind(tokenHash, email, plusMs(MAGIC_TTL_MS)).run();

  const appOrigin = (env.APP_ORIGIN || 'https://usmcmin.com').replace(/\/$/, '');
  const url = appOrigin + '/family-captain/battle-bro-form/viewform.html?magic=' + encodeURIComponent(token);
  if (devLinksAllowed(env)) return { sent: false, url };
  const mail = await sendMagicEmail(env, email, url);
  return { sent: !!mail.sent };
}

async function authRequest(request, env) {
  const body = await readJson(request);
  const email = normalizeEmail(body.email);
  if (!validEmail(email)) return json({ error: 'invalid_email' }, 400);

  const link = await issueMagicLink(request, env, email);
  if (link.limited) return tooMany();
  if (link.url) return json({ ok: true, emailed: false, message: 'Development link created.', devMagicUrl: link.url });
  if (!link.sent) {
    return json({ error: 'email_failed', message: 'The sign-in email did not go out. Try again in a few minutes.' }, 502);
  }
  return json({ ok: true, emailed: true, message: 'Check your email for the sign-in link.' });
}

async function authVerify(request, env) {
  const body = await readJson(request);
  const token = String(body.token || '').trim();
  if (!token) return json({ error: 'missing_token' }, 400);
  const tokenHash = await sha256Hex(token);
  const row = await env.DB.prepare(
    'SELECT email, expires_at, used_at FROM magic_tokens WHERE token_hash = ?'
  ).bind(tokenHash).first();
  if (!row) return json({ error: 'invalid_token' }, 400);
  if (row.used_at) return json({ error: 'token_used' }, 400);
  if (row.expires_at < nowIso()) return json({ error: 'token_expired' }, 400);

  await env.DB.prepare('UPDATE magic_tokens SET used_at = ? WHERE token_hash = ?')
    .bind(nowIso(), tokenHash).run();

  const user = await ensureUser(env, row.email, body.name || '');
  const sessionToken = await mintSession(env, user);
  const armada = await refreshMembership(env, user);

  return json({
    ok: true,
    sessionToken,
    user: sessionUserPayload(user),
    armada,
  });
}

async function authLogout(request, env) {
  const token = bearer(request);
  if (token) {
    const tokenHash = await sha256Hex(token);
    await env.DB.prepare('DELETE FROM sessions WHERE token_hash = ?').bind(tokenHash).run();
  }
  return json({ ok: true });
}

async function me(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  let brother = null;
  if (auth.user.brotherId) {
    brother = await env.DB.prepare('SELECT id, email, name FROM users WHERE id = ?')
      .bind(auth.user.brotherId).first();
  }
  const armada = await refreshMembership(env, auth.user);
  return json({
    ok: true,
    user: auth.user,
    armada,
    googleEnabled: !!env.GOOGLE_CLIENT_ID,
    brother: brother
      ? { id: brother.id, email: brother.email, name: brother.name || '' }
      : null,
  });
}

function parsePayload(raw) {
  try {
    return JSON.parse(raw || '{}');
  } catch {
    return {};
  }
}

async function syncGet(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  const row = await env.DB.prepare('SELECT payload, updated_at FROM habit_state WHERE user_id = ?')
    .bind(auth.user.id).first();
  return json({
    ok: true,
    updatedAt: row ? row.updated_at : null,
    state: row ? parsePayload(row.payload) : null,
  });
}

async function syncPut(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  const body = await readJson(request);
  if (!body || typeof body.state !== 'object' || body.state === null) {
    return json({ error: 'invalid_state' }, 400);
  }
  // Keep payload bounded (habits + checks + profile + submissions slice).
  const serialized = JSON.stringify(body.state);
  if (serialized.length > 750000) return json({ error: 'state_too_large' }, 413);

  const clientUpdated = body.updatedAt || null;
  const existing = await env.DB.prepare('SELECT updated_at, payload FROM habit_state WHERE user_id = ?')
    .bind(auth.user.id).first();

  if (existing && clientUpdated && existing.updated_at > clientUpdated) {
    // Server is newer — return it so the client can merge/reload.
    return json({
      ok: false,
      conflict: true,
      updatedAt: existing.updated_at,
      state: parsePayload(existing.payload),
    }, 409);
  }

  const ts = nowIso();
  if (existing) {
    await env.DB.prepare('UPDATE habit_state SET payload = ?, updated_at = ? WHERE user_id = ?')
      .bind(serialized, ts, auth.user.id).run();
  } else {
    await env.DB.prepare('INSERT INTO habit_state (user_id, payload, updated_at) VALUES (?, ?, ?)')
      .bind(auth.user.id, serialized, ts).run();
  }

  if (body.state.profile && body.state.profile.name) {
    await env.DB.prepare('UPDATE users SET name = ?, updated_at = ? WHERE id = ?')
      .bind(String(body.state.profile.name).slice(0, 120), ts, auth.user.id).run();
  }

  return json({ ok: true, updatedAt: ts });
}

async function pairInvite(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  if (!auth.user.emailVerified) return needsConfirm();
  if (await overLimit(env, 'pair_user', auth.user.id)) return tooMany();
  const body = await readJson(request);
  const toEmail = normalizeEmail(body.email);
  if (!validEmail(toEmail)) return json({ error: 'invalid_email' }, 400);
  if (toEmail === auth.user.email) return json({ error: 'cannot_pair_self' }, 400);

  const code = randomToken(4).slice(0, 8).toUpperCase();
  await env.DB.prepare(
    'INSERT INTO pair_invites (code, from_user_id, to_email, expires_at, accepted_at) VALUES (?, ?, ?, ?, NULL)'
  ).bind(code, auth.user.id, toEmail, plusMs(INVITE_TTL_MS)).run();

  const appOrigin = (env.APP_ORIGIN || 'https://usmcmin.com').replace(/\/$/, '');
  const acceptUrl = appOrigin + '/family-captain/battle-bro-form/viewform.html?mode=habits&invite=' + encodeURIComponent(code);

  // Email invite when possible (best-effort).
  if (env.RESEND_API_KEY) {
    await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.RESEND_API_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from: env.EMAIL_FROM || 'The Family Captain <noreply@usmcmin.com>',
        to: [toEmail],
        subject: 'Battle Brother invite — The Family Captain',
        text:
          (auth.user.name || auth.user.email) +
          ' invited you as their Battle Brother.\n\n' +
          'Accept code: ' + code + '\n' +
          'Or open: ' + acceptUrl + '\n',
      }),
    }).catch(() => {});
  }

  return json({ ok: true, code, acceptUrl, toEmail });
}

function needsConfirm() {
  return json({ error: 'email_not_confirmed', message: 'Confirm your email first: ask for the sign-in link and open it.' }, 403);
}

async function pairAccept(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  if (!auth.user.emailVerified) return needsConfirm();
  if (await overLimit(env, 'pair_user', auth.user.id)) return tooMany();
  const body = await readJson(request);
  const code = String(body.code || '').trim().toUpperCase();
  if (!code) return json({ error: 'missing_code' }, 400);

  const invite = await env.DB.prepare(
    'SELECT code, from_user_id, to_email, expires_at, accepted_at FROM pair_invites WHERE code = ?'
  ).bind(code).first();
  if (!invite) return json({ error: 'invalid_code' }, 400);
  if (invite.accepted_at) return json({ error: 'already_accepted' }, 400);
  if (invite.expires_at < nowIso()) return json({ error: 'invite_expired' }, 400);
  if (normalizeEmail(invite.to_email) !== auth.user.email) {
    return json({ error: 'invite_email_mismatch' }, 403);
  }
  if (invite.from_user_id === auth.user.id) return json({ error: 'cannot_pair_self' }, 400);

  const ts = nowIso();
  await env.DB.batch([
    env.DB.prepare('UPDATE pair_invites SET accepted_at = ? WHERE code = ?').bind(ts, code),
    env.DB.prepare('UPDATE users SET brother_id = ?, updated_at = ? WHERE id = ?')
      .bind(invite.from_user_id, ts, auth.user.id),
    env.DB.prepare('UPDATE users SET brother_id = ?, updated_at = ? WHERE id = ?')
      .bind(auth.user.id, ts, invite.from_user_id),
  ]);

  const brother = await env.DB.prepare('SELECT id, email, name FROM users WHERE id = ?')
    .bind(invite.from_user_id).first();

  return json({
    ok: true,
    brother: brother
      ? { id: brother.id, email: brother.email, name: brother.name || '' }
      : null,
  });
}

async function pairUnlink(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  const brotherId = auth.user.brotherId;
  const ts = nowIso();
  await env.DB.prepare('UPDATE users SET brother_id = NULL, updated_at = ? WHERE id = ?')
    .bind(ts, auth.user.id).run();
  if (brotherId) {
    await env.DB.prepare(
      'UPDATE users SET brother_id = NULL, updated_at = ? WHERE id = ? AND brother_id = ?'
    ).bind(ts, brotherId, auth.user.id).run();
  }
  return json({ ok: true });
}

async function brotherShared(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  if (!auth.user.brotherId) return json({ ok: true, brother: null, pack: null });

  const brother = await env.DB.prepare('SELECT id, email, name FROM users WHERE id = ?')
    .bind(auth.user.brotherId).first();
  if (!brother) return json({ ok: true, brother: null, pack: null });

  const row = await env.DB.prepare('SELECT payload, updated_at FROM habit_state WHERE user_id = ?')
    .bind(brother.id).first();
  const state = row ? parsePayload(row.payload) : { habits: { items: [], checks: {} } };
  const items = ((state.habits && state.habits.items) || []).filter((h) => h && h.shared);
  const checks = {};
  const allChecks = (state.habits && state.habits.checks) || {};
  Object.keys(allChecks).forEach((key) => {
    const habitId = key.split('|')[0];
    if (items.some((h) => h.id === habitId)) checks[key] = true;
  });

  return json({
    ok: true,
    brother: { id: brother.id, email: brother.email, name: brother.name || '' },
    updatedAt: row ? row.updated_at : null,
    pack: {
      v: 1,
      type: 'fc_battle_brother_share',
      name: brother.name || brother.email,
      exportedAt: row ? row.updated_at : nowIso(),
      items,
      checks,
    },
  });
}

// ---------------------------------------------------------------------------
// v2 (POP-1210-BBV2): Google sign-in, check-ins, armada board + sharing list,
// Saturday reminders. Confidential comments are never read from any request.
// ---------------------------------------------------------------------------

let googleJwksCache = { keys: null, exp: 0 };
let ownerSeededFor = '';

function b64urlToBytes(str) {
  let s = String(str || '').replace(/-/g, '+').replace(/_/g, '/');
  while (s.length % 4) s += '=';
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function b64urlJson(str) {
  return JSON.parse(new TextDecoder().decode(b64urlToBytes(str)));
}

async function googleKeys(force) {
  if (!force && googleJwksCache.keys && googleJwksCache.exp > Date.now()) return googleJwksCache.keys;
  const res = await fetch(GOOGLE_JWKS_URL);
  if (!res.ok) throw new Error('google_jwks_' + res.status);
  const body = await res.json();
  let maxAge = 3600;
  const m = (res.headers.get('Cache-Control') || '').match(/max-age=(\d+)/);
  if (m) maxAge = Math.max(60, Math.min(parseInt(m[1], 10), 86400));
  googleJwksCache = { keys: Array.isArray(body.keys) ? body.keys : [], exp: Date.now() + maxAge * 1000 };
  return googleJwksCache.keys;
}

async function verifyGoogleIdToken(token, env) {
  const parts = String(token || '').split('.');
  if (parts.length !== 3) return { error: 'malformed_token' };
  let header;
  let claims;
  try {
    header = b64urlJson(parts[0]);
    claims = b64urlJson(parts[1]);
  } catch {
    return { error: 'malformed_token' };
  }
  if (header.alg !== 'RS256' || !header.kid) return { error: 'bad_alg' };
  let keys = await googleKeys(false);
  let jwk = keys.find((k) => k.kid === header.kid);
  if (!jwk) {
    keys = await googleKeys(true);
    jwk = keys.find((k) => k.kid === header.kid);
  }
  if (!jwk) return { error: 'unknown_key' };
  const key = await crypto.subtle.importKey(
    'jwk',
    { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: 'RS256', ext: true },
    { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' },
    false,
    ['verify']
  );
  const signedOk = await crypto.subtle.verify(
    'RSASSA-PKCS1-v1_5',
    key,
    b64urlToBytes(parts[2]),
    new TextEncoder().encode(parts[0] + '.' + parts[1])
  );
  if (!signedOk) return { error: 'bad_signature' };
  if (claims.iss !== 'accounts.google.com' && claims.iss !== 'https://accounts.google.com') {
    return { error: 'bad_issuer' };
  }
  const aud = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
  if (!aud.includes(env.GOOGLE_CLIENT_ID)) return { error: 'bad_audience' };
  const nowS = Math.floor(Date.now() / 1000);
  if (!claims.exp || Number(claims.exp) < nowS - 60) return { error: 'token_expired' };
  if (!(claims.email_verified === true || claims.email_verified === 'true')) return { error: 'email_not_verified' };
  const email = normalizeEmail(claims.email);
  if (!validEmail(email)) return { error: 'no_email' };
  return { email, name: String(claims.name || '').trim().slice(0, 120) };
}

async function authGoogle(request, env) {
  if (!env.GOOGLE_CLIENT_ID) return json({ error: 'google_not_configured' }, 503);
  const body = await readJson(request);
  const credential = String(body.credential || '').trim();
  if (!credential) return json({ error: 'missing_credential' }, 400);
  const verified = await verifyGoogleIdToken(credential, env);
  if (verified.error) return json({ error: 'invalid_google_token', reason: verified.error }, 401);

  // Find or create by email. Never overwrite a name the man already set.
  const user = await ensureUser(env, verified.email, '');
  if (!user.name && verified.name) {
    await env.DB.prepare('UPDATE users SET name = ?, updated_at = ? WHERE id = ?')
      .bind(verified.name, nowIso(), user.id).run();
    user.name = verified.name;
  }
  const sessionToken = await mintSession(env, user);
  const armada = await refreshMembership(env, user);
  return json({ ok: true, sessionToken, user: sessionUserPayload(user), armada });
}

// --- Week math (America/New_York, Sun–Sat) ---------------------------------

function nyParts(date) {
  const fmt = new Intl.DateTimeFormat('en-US', {
    timeZone: 'America/New_York',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    hourCycle: 'h23',
    weekday: 'short',
  });
  const o = {};
  fmt.formatToParts(date).forEach((p) => { o[p.type] = p.value; });
  return {
    y: Number(o.year),
    m: Number(o.month),
    d: Number(o.day),
    hour: Number(o.hour) % 24,
    wd: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(o.weekday),
  };
}

function currentWeekStart(date = new Date()) {
  const p = nyParts(date);
  return new Date(Date.UTC(p.y, p.m - 1, p.d - p.wd)).toISOString().slice(0, 10);
}

function validWeekStart(s) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(s || ''))) return false;
  const d = new Date(s + 'T00:00:00Z');
  return !isNaN(d.getTime()) && d.getUTCDay() === 0 && d.toISOString().slice(0, 10) === s;
}

// --- Armada membership (strict allowlist) ----------------------------------

async function seedArmadaOwner(env) {
  const ownerEmail = normalizeEmail(env.ARMADA3_OWNER_EMAIL);
  if (!ownerEmail || !validEmail(ownerEmail) || ownerSeededFor === ownerEmail) return;
  await env.DB.prepare(
    `INSERT OR IGNORE INTO armada_allowlist (armada_id, email, role, added_by, added_at, removed_at)
     SELECT ?, ?, 'owner', 'seed', ?, NULL
     WHERE EXISTS (SELECT 1 FROM armadas WHERE id = ?)
       AND NOT EXISTS (SELECT 1 FROM armada_allowlist WHERE armada_id = ? AND role = 'owner' AND removed_at IS NULL)`
  ).bind(ARMADA3_ID, ownerEmail, nowIso(), ARMADA3_ID, ARMADA3_ID).run();
  ownerSeededFor = ownerEmail;
}

// Re-derives membership from the allowlist every time. Removal takes effect on the next request.
async function refreshMembership(env, user) {
  await seedArmadaOwner(env);
  // A typed-in email proves nothing. No armada until the man has opened a link sent to it.
  if (!(user.emailVerified || user.email_verified)) return null;
  const email = normalizeEmail(user.email);
  const row = await env.DB.prepare(
    `SELECT l.armada_id, l.role, a.name
     FROM armada_allowlist l JOIN armadas a ON a.id = l.armada_id
     WHERE l.email = ? AND l.removed_at IS NULL
     ORDER BY CASE l.role WHEN 'owner' THEN 0 ELSE 1 END, l.added_at
     LIMIT 1`
  ).bind(email).first();
  if (!row) {
    await env.DB.prepare('DELETE FROM armada_members WHERE user_id = ?').bind(user.id).run();
    return null;
  }
  await env.DB.batch([
    env.DB.prepare('DELETE FROM armada_members WHERE user_id = ? AND armada_id <> ?').bind(user.id, row.armada_id),
    env.DB.prepare(
      `INSERT INTO armada_members (armada_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)
       ON CONFLICT(armada_id, user_id) DO UPDATE SET role = excluded.role`
    ).bind(row.armada_id, user.id, row.role, nowIso()),
  ]);
  return { id: row.armada_id, name: row.name, role: row.role };
}

async function requireMember(request, env, ownerOnly) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth;
  const armada = await refreshMembership(env, auth.user);
  if (!armada) return { error: json({ error: 'not_member', message: NOT_MEMBER_MSG }, 403) };
  if (ownerOnly && armada.role !== 'owner') {
    return { error: json({ error: 'owner_only', message: "Only the armada's record keeper can manage the sharing list." }, 403) };
  }
  return { user: auth.user, armada };
}

async function armadaInfo(request, env) {
  const ctx = await requireMember(request, env, false);
  if (ctx.error) return ctx.error;
  return json({ ok: true, armada: ctx.armada });
}

// --- Check-ins ---------------------------------------------------------------

function clip(v, n) {
  return String(v == null ? '' : v).trim().slice(0, n || 2000);
}

async function checkinPost(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  const body = await readJson(request);
  const c = (body && typeof body.checkin === 'object' && body.checkin) || body || {};
  let weekStart = clip(c.week_start || c.weekStart, 10);
  if (!validWeekStart(weekStart)) weekStart = currentWeekStart();
  let rating = parseInt(c.rating, 10);
  if (!(rating >= 1 && rating <= 5)) rating = null;
  const armada = await refreshMembership(env, auth.user);
  const ts = nowIso();
  // Explicit column list: any comments field in the body is ignored, never stored.
  await env.DB.prepare(
    `INSERT INTO checkins (id, user_id, armada_id, week_start, theme, my_saca, my_last_result, brother_name,
       brother_last_saca, brother_pass_fail, brother_saca, bb_call, three_q, armada_call, rating, submitted_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
     ON CONFLICT(user_id, week_start) DO UPDATE SET
       armada_id = excluded.armada_id, theme = excluded.theme, my_saca = excluded.my_saca,
       my_last_result = excluded.my_last_result, brother_name = excluded.brother_name,
       brother_last_saca = excluded.brother_last_saca, brother_pass_fail = excluded.brother_pass_fail,
       brother_saca = excluded.brother_saca, bb_call = excluded.bb_call, three_q = excluded.three_q,
       armada_call = excluded.armada_call, rating = excluded.rating, submitted_at = excluded.submitted_at`
  ).bind(
    'c_' + randomToken(8),
    auth.user.id,
    armada ? armada.id : null,
    weekStart,
    clip(c.theme, 80),
    clip(c.my_saca),
    clip(c.my_last_result, 40),
    clip(c.brother_name, 120),
    clip(c.brother_last_saca),
    clip(c.brother_pass_fail, 10),
    clip(c.brother_saca),
    clip(c.bb_call, 10),
    clip(c.three_q, 10),
    clip(c.armada_call, 10),
    rating,
    ts
  ).run();
  const row = await env.DB.prepare('SELECT id FROM checkins WHERE user_id = ? AND week_start = ?')
    .bind(auth.user.id, weekStart).first();
  return json({ ok: true, id: row ? row.id : null, weekStart, armada: armada ? armada.name : null });
}

async function checkinsList(request, env) {
  const auth = await requireUser(request, env);
  if (auth.error) return auth.error;
  const rows = await env.DB.prepare(
    `SELECT id, week_start, theme, my_saca, my_last_result, brother_name, brother_last_saca, brother_pass_fail,
            brother_saca, bb_call, three_q, armada_call, rating, submitted_at
     FROM checkins WHERE user_id = ? ORDER BY week_start DESC, submitted_at DESC LIMIT 520`
  ).bind(auth.user.id).all();
  return json({ ok: true, checkins: rows.results || [] });
}

async function armadaBoard(request, env) {
  const ctx = await requireMember(request, env, false);
  if (ctx.error) return ctx.error;
  const week = currentWeekStart();
  const rows = await env.DB.prepare(
    `SELECT l.role, u.id AS user_id, u.name, c.my_saca, c.submitted_at
     FROM armada_allowlist l
     LEFT JOIN users u ON u.email = l.email
     LEFT JOIN checkins c ON c.user_id = u.id AND c.week_start = ?
     WHERE l.armada_id = ? AND l.removed_at IS NULL
     ORDER BY CASE WHEN c.submitted_at IS NULL THEN 1 ELSE 0 END, COALESCE(NULLIF(u.name, ''), 'zzz') COLLATE NOCASE`
  ).bind(week, ctx.armada.id).all();
  const members = (rows.results || []).map((r) => ({
    name: r.user_id ? (r.name || 'Member (name not set)') : 'Not signed in yet',
    role: r.role,
    me: r.user_id === ctx.user.id,
    signedIn: !!r.user_id,
    hasCheckin: !!r.submitted_at,
    mySaca: r.my_saca || '',
    submittedAt: r.submitted_at || null,
  }));
  return json({ ok: true, armada: ctx.armada, weekStart: week, members });
}

// --- Sharing list (owner only) ---------------------------------------------

async function allowlistEntries(env, armadaId) {
  const rows = await env.DB.prepare(
    `SELECT l.email, l.role, l.added_at, u.id AS user_id, u.name
     FROM armada_allowlist l LEFT JOIN users u ON u.email = l.email
     WHERE l.armada_id = ? AND l.removed_at IS NULL
     ORDER BY CASE l.role WHEN 'owner' THEN 0 ELSE 1 END, l.added_at`
  ).bind(armadaId).all();
  return (rows.results || []).map((r) => ({
    email: normalizeEmail(r.email),
    name: r.name || '',
    role: r.role,
    signedIn: !!r.user_id,
    addedAt: r.added_at,
  }));
}

async function activeOwnerCount(env, armadaId) {
  const r = await env.DB.prepare(
    "SELECT COUNT(*) AS n FROM armada_allowlist WHERE armada_id = ? AND role = 'owner' AND removed_at IS NULL"
  ).bind(armadaId).first();
  return r ? Number(r.n) : 0;
}

async function allowlistGet(request, env) {
  const ctx = await requireMember(request, env, true);
  if (ctx.error) return ctx.error;
  return json({ ok: true, armada: ctx.armada, entries: await allowlistEntries(env, ctx.armada.id) });
}

async function allowlistAdd(request, env) {
  const ctx = await requireMember(request, env, true);
  if (ctx.error) return ctx.error;
  const body = await readJson(request);
  const email = normalizeEmail(body.email);
  if (!validEmail(email)) return json({ error: 'invalid_email' }, 400);
  const role = body.role === 'owner' ? 'owner' : 'member';
  const existing = await env.DB.prepare(
    'SELECT role, removed_at FROM armada_allowlist WHERE armada_id = ? AND email = ?'
  ).bind(ctx.armada.id, email).first();
  if (existing && !existing.removed_at && existing.role === 'owner' && role !== 'owner'
      && (await activeOwnerCount(env, ctx.armada.id)) <= 1) {
    return json({ error: 'last_owner', message: 'An armada needs at least one record keeper.' }, 409);
  }
  const ts = nowIso();
  await env.DB.prepare(
    `INSERT INTO armada_allowlist (armada_id, email, role, added_by, added_at, removed_at)
     VALUES (?, ?, ?, ?, ?, NULL)
     ON CONFLICT(armada_id, email) DO UPDATE SET
       role = excluded.role,
       added_by = excluded.added_by,
       added_at = CASE WHEN armada_allowlist.removed_at IS NULL THEN armada_allowlist.added_at ELSE excluded.added_at END,
       removed_at = NULL`
  ).bind(ctx.armada.id, email, role, ctx.user.id, ts).run();
  return json({ ok: true, armada: ctx.armada, entries: await allowlistEntries(env, ctx.armada.id) });
}

async function allowlistRemove(request, env, url) {
  const ctx = await requireMember(request, env, true);
  if (ctx.error) return ctx.error;
  const body = await readJson(request);
  const email = normalizeEmail(body.email || url.searchParams.get('email'));
  if (!validEmail(email)) return json({ error: 'invalid_email' }, 400);
  const row = await env.DB.prepare(
    'SELECT role FROM armada_allowlist WHERE armada_id = ? AND email = ? AND removed_at IS NULL'
  ).bind(ctx.armada.id, email).first();
  if (!row) return json({ error: 'not_on_list' }, 404);
  if (row.role === 'owner' && (await activeOwnerCount(env, ctx.armada.id)) <= 1) {
    return json({ error: 'last_owner', message: 'An armada needs at least one record keeper.' }, 409);
  }
  await env.DB.batch([
    env.DB.prepare('UPDATE armada_allowlist SET removed_at = ? WHERE armada_id = ? AND email = ?')
      .bind(nowIso(), ctx.armada.id, email),
    env.DB.prepare('DELETE FROM armada_members WHERE armada_id = ? AND user_id IN (SELECT id FROM users WHERE email = ?)')
      .bind(ctx.armada.id, email),
  ]);
  return json({ ok: true, armada: ctx.armada, entries: await allowlistEntries(env, ctx.armada.id) });
}

// --- Saturday reminder -----------------------------------------------------

async function hmacHex(secret, message) {
  const key = await crypto.subtle.importKey(
    'raw', new TextEncoder().encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']
  );
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(message));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

async function unsubscribeToken(env, userId) {
  return (await hmacHex(sessionSecret(env), 'reminders-off:' + userId)).slice(0, 32);
}

function htmlPage(title, message, status = 200) {
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  return new Response(
    '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<title>' + esc(title) + '</title></head><body style="font-family:system-ui,sans-serif;max-width:560px;margin:48px auto;padding:0 20px;color:#1E293B;">' +
    '<h1 style="font-family:Georgia,serif;">' + esc(title) + '</h1><p>' + esc(message) + '</p>' +
    '<p><a href="https://usmcmin.com/family-captain/battle-bro-form/viewform.html" style="color:#CE8E31;">Back to the Battle Brother form</a></p>' +
    '</body></html>',
    { status, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
  );
}

async function remindersUnsubscribe(env, url) {
  const userId = String(url.searchParams.get('u') || '');
  const token = String(url.searchParams.get('t') || '');
  if (!userId || !token || token !== (await unsubscribeToken(env, userId))) {
    return htmlPage('Link not valid', 'That unsubscribe link is not valid. Reply to the reminder email and we will turn it off by hand.', 400);
  }
  await env.DB.prepare('UPDATE users SET reminders_off = 1, updated_at = ? WHERE id = ?').bind(nowIso(), userId).run();
  return htmlPage('Reminders off', 'You will not get the Saturday check-in reminder any more. Your check-ins and habit board are unchanged.');
}

async function sendEmail(env, msg) {
  if (!env.RESEND_API_KEY) return { sent: false, reason: 'resend_not_configured' };
  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      from: env.EMAIL_FROM || 'The Family Captain <noreply@usmcmin.com>',
      to: [msg.to],
      subject: msg.subject,
      text: msg.text,
      html: msg.html,
    }),
  });
  if (!res.ok) {
    console.error('resend error', res.status, await res.text());
    return { sent: false, reason: 'resend_' + res.status };
  }
  return { sent: true };
}

async function runReminders(env, now) {
  if (String(env.REMINDERS_ENABLED || '') !== '1') return { skipped: 'disabled' };
  const p = nyParts(now);
  if (p.wd !== 6 || p.hour !== 18) return { skipped: 'not_saturday_6pm_et', wd: p.wd, hour: p.hour };
  if (!env.RESEND_API_KEY) return { skipped: 'resend_not_configured' };
  const week = currentWeekStart(now);
  const rows = await env.DB.prepare(
    `SELECT DISTINCT u.id, u.email, u.name
     FROM armada_allowlist l JOIN users u ON u.email = l.email
     WHERE l.removed_at IS NULL
       AND COALESCE(u.reminders_off, 0) = 0
       AND NOT EXISTS (SELECT 1 FROM checkins c WHERE c.user_id = u.id AND c.week_start = ?)
       AND NOT EXISTS (SELECT 1 FROM reminder_log r WHERE r.user_id = u.id AND r.week_start = ?)`
  ).bind(week, week).all();
  const appOrigin = (env.APP_ORIGIN || 'https://usmcmin.com').replace(/\/$/, '');
  const apiOrigin = (env.API_ORIGIN || 'https://bb.usmcmin.com').replace(/\/$/, '');
  const formUrl = appOrigin + '/family-captain/battle-bro-form/viewform.html?mode=form';
  let sent = 0;
  for (const u of rows.results || []) {
    // Claim the (user, week) slot first: at most one reminder per man per week.
    const claim = await env.DB.prepare('INSERT OR IGNORE INTO reminder_log (user_id, week_start, sent_at) VALUES (?, ?, ?)')
      .bind(u.id, week, nowIso()).run();
    if (!claim.meta || !claim.meta.changes) continue;
    const unsubUrl = apiOrigin + '/api/bb/reminders/unsubscribe?u=' + encodeURIComponent(u.id) +
      '&t=' + (await unsubscribeToken(env, u.id));
    const first = String(u.name || '').split(/\s+/)[0] || 'Captain';
    const mail = await sendEmail(env, {
      to: u.email,
      subject: 'Battle Brother check-in: this week is still open',
      text:
        first + ',\n\nYour Battle Brother check-in for this week is not in yet. It takes about three minutes:\n\n' +
        formUrl + '\n\nStop these Saturday reminders: ' + unsubUrl + '\n',
      html:
        '<p style="font-family:Georgia,serif;color:#1E293B;">' + first.replace(/[<>&]/g, '') + ',</p>' +
        '<p style="font-family:system-ui,sans-serif;color:#334155;">Your Battle Brother check-in for this week is not in yet. It takes about three minutes.</p>' +
        '<p><a href="' + formUrl + '" style="display:inline-block;background:#CE8E31;color:#fff;padding:12px 18px;text-decoration:none;font-weight:700;">Open the check-in</a></p>' +
        '<p style="font-family:system-ui,sans-serif;color:#6B7280;font-size:12px;"><a href="' + unsubUrl + '" style="color:#6B7280;">Stop these Saturday reminders</a></p>',
    });
    if (mail.sent) sent += 1;
    else await env.DB.prepare('DELETE FROM reminder_log WHERE user_id = ? AND week_start = ?').bind(u.id, week).run();
  }
  return { ok: true, week, candidates: (rows.results || []).length, sent };
}
