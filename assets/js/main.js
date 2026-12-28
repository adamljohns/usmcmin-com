/* Uniting, Serving, Mentoring, and Counseling Ministries — shared site JS (nav toggle, theme toggle, accessibility) */
(function () {
  'use strict';

  // ── Old intake answers ───────────────────────────────────────────
  // Copies left on this device from before 2026-12-28, or from a send that never
  // went through, are deleted after a day. Nothing on the site reads them.
  try {
    Object.keys(localStorage).forEach(function (k) {
      if (!/_intake_/.test(k)) return;
      var at = 0; try { at = Date.parse(JSON.parse(localStorage.getItem(k)).submittedAt) || 0; } catch (e) {}
      if (Date.now() - at > 864e5) localStorage.removeItem(k);
    });
  } catch (e) {}

  // ── Mobile nav toggle ─────────────────────────────────────────────
  var navToggle = document.querySelector('.nav-toggle');
  var navLinks = document.querySelector('.nav-links');
  if (navToggle && navLinks) {
    navToggle.setAttribute('aria-expanded', 'false');
    navToggle.setAttribute('aria-controls', 'nav-links');
    if (!navLinks.id) navLinks.id = 'nav-links';
    navToggle.addEventListener('click', function () {
      var open = navLinks.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // ── Theme toggle (dark default, light opt-in, persisted) ─────────
  // Reads BOTH 'usmc-theme' and legacy 'theme' so pages migrated from
  // older inline scripts don't lose the user's saved preference.
  var themeToggle = document.getElementById('themeToggle');
  if (themeToggle) {
    var saved = localStorage.getItem('usmc-theme') || localStorage.getItem('theme');
    var startDark = saved !== 'light';
    applyTheme(startDark);
    themeToggle.addEventListener('click', function () {
      var isDark = document.documentElement.getAttribute('data-theme') === 'dark';
      applyTheme(!isDark);
      localStorage.setItem('usmc-theme', isDark ? 'light' : 'dark');
      // One-time migration: drop the legacy key so we don't read stale values.
      if (localStorage.getItem('theme')) localStorage.removeItem('theme');
    });
  }

  function applyTheme(dark) {
    if (dark) {
      document.documentElement.setAttribute('data-theme', 'dark');
      if (themeToggle) {
        themeToggle.textContent = '☀️'; // ☀️
        themeToggle.setAttribute('aria-pressed', 'true');
        themeToggle.setAttribute('aria-label', 'Switch to light mode');
      }
    } else {
      document.documentElement.removeAttribute('data-theme');
      if (themeToggle) {
        themeToggle.textContent = '🌙'; // 🌙
        themeToggle.setAttribute('aria-pressed', 'false');
        themeToggle.setAttribute('aria-label', 'Switch to dark mode');
      }
    }
  }
})();
