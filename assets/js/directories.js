/* directories.js — site-wide name search for the Directories bar
   (2026-12-05, com-directory-nav). No dependencies, no trackers.

   Finds an official (scorecard) or a Fredericksburg business by name from any
   directory page. Uses the two indexes the site already builds and keeps
   current, and downloads them only when a visitor actually types in the box:
     /data/search-index.json                    officials (build-search-index.py)
     /fxbg/commerce/data/directory-index.json   businesses (business directory build)
   Nothing is loaded on page view. */
(function () {
  'use strict';
  initSourceCards();
  var bar = document.querySelector('.dirbar');
  if (!bar) return;
  var btn = bar.querySelector('.dirbar-search');
  var panel = bar.querySelector('.dirbar-panel');
  var input = bar.querySelector('#dirbarQ');
  var list = bar.querySelector('.dirbar-results');
  var status = bar.querySelector('.dirbar-status');
  var more = bar.querySelector('.dirbar-more');
  if (!btn || !panel || !input || !list) return;

  var OFF = null, BIZ = null, loading = false, failed = false;
  var BAND = { green: 'Recommended', yellow: 'Caution', red: 'Not recommended', black: 'Avoid', gray: 'Unrated' };
  var PARTY = { R: 'Republican', D: 'Democrat', I: 'Independent', L: 'Libertarian', G: 'Green', NP: 'Nonpartisan' };
  var STATUS = { former: 'former', lost: 'lost race', lame_duck: 'leaving office', member_elect: 'member-elect', deceased: 'deceased' };

  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function load() {
    if (OFF || loading) return;
    loading = true; failed = false;
    status.textContent = 'Loading the name lists…';
    var a = fetch('/data/search-index.json').then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) { OFF = (d.rows || []).map(function (r) { r._n = norm(r.n); return r; }); });
    var b = fetch('/fxbg/commerce/data/directory-index.json').then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) { BIZ = (d.rows || []).map(function (r) { r._n = norm(r.n); return r; }); BIZ.labels = d.labels || {}; });
    Promise.all([a, b]).then(function () { loading = false; render(); })
      .catch(function () { loading = false; failed = true; status.textContent = 'Search could not load. Use the links below.'; });
  }

  // Score a name against the query tokens. Higher is better; 0 = no match.
  function score(n, q, toks) {
    if (!n) return 0;
    if (n === q) return 100;
    if (n.indexOf(q) === 0) return 80;
    var words = n.split(' '), hit = 0;
    for (var i = 0; i < toks.length; i++) {
      var t = toks[i], ok = false;
      for (var j = 0; j < words.length; j++) { if (words[j].indexOf(t) === 0) { ok = true; break; } }
      if (!ok) { if (n.indexOf(t) >= 0) { hit += 0.5; continue; } return 0; }
      hit += 1;
    }
    return 40 + hit;
  }

  function top(rows, q, toks, max, activeKey) {
    var out = [];
    for (var i = 0; i < rows.length; i++) {
      var s = score(rows[i]._n, q, toks);
      if (s) {
        if (activeKey && rows[i][activeKey] && rows[i][activeKey] !== 'active') s -= 15;
        out.push([s, rows[i]]);
      }
    }
    out.sort(function (x, y) { return y[0] - x[0] || (x[1].n < y[1].n ? -1 : 1); });
    return { rows: out.slice(0, max).map(function (x) { return x[1]; }), total: out.length };
  }

  var active = -1;
  function render() {
    var raw = input.value, q = norm(raw);
    var qs = encodeURIComponent(raw.trim());
    more.innerHTML =
      '<a href="/find-my-reps.html">Find my reps by ZIP or town &rarr;</a>' +
      '<a href="/fxbg/commerce/directory.html' + (q ? '?q=' + qs : '') + '">' + (q ? 'All businesses matching &ldquo;' + esc(raw.trim()) + '&rdquo;' : 'Business directory') + ' &rarr;</a>' +
      '<a href="https://usmcmin.org/churches.html">Church directory &rarr;</a>';
    active = -1;
    if (q.length < 2) { list.innerHTML = ''; if (!loading && !failed) status.textContent = 'Type at least two letters of a name.'; return; }
    if (!OFF || !BIZ) { load(); return; }
    var toks = q.split(' ');
    var o = top(OFF, q, toks, 8, 'sts'), b = top(BIZ, q, toks, 6, null);
    var h = '';
    if (o.rows.length) {
      h += '<li class="dirbar-h">Officials' + (o.total > o.rows.length ? ' &middot; top ' + o.rows.length + ' of ' + o.total : '') + '</li>';
      o.rows.forEach(function (r) {
        var st = (r.st || '').toUpperCase();
        var sub = [st, r.o, r.j && r.j !== r.o ? r.j : ''].filter(Boolean).join(' · ');
        var flag = STATUS[r.sts] ? ' (' + STATUS[r.sts] + ')' : '';
        // Party, as the scorecard's own name search shows it. The score lives on the profile page.
        var g = r.p || '—';
        var gl = PARTY[r.p] || 'Party not listed';
        h += '<li><a href="/candidates/' + esc(r.st) + '/' + esc(r.s) + '.html"><span class="dr-main"><span class="dr-name">' + esc(r.n) + esc(flag) +
          '</span><span class="dr-sub">' + esc(sub) + '</span></span><span class="dr-tag" title="' + esc(gl) + '" aria-label="' + esc(gl) + '">' + esc(g) + '</span></a></li>';
      });
    }
    if (b.rows.length) {
      h += '<li class="dirbar-h">Fredericksburg-area businesses' + (b.total > b.rows.length ? ' &middot; top ' + b.rows.length + ' of ' + b.total : '') + '</li>';
      b.rows.forEach(function (r) {
        var cat = (BIZ.labels && BIZ.labels[r.c]) || r.c || '';
        var sub = [cat, r.t].filter(Boolean).join(' · ');
        h += '<li><a href="/fxbg/commerce/business/' + esc(r.s) + '.html"><span class="dr-main"><span class="dr-name">' + esc(r.n) +
          '</span><span class="dr-sub">' + esc(sub) + '</span></span><span class="dr-tag">' + esc(BAND[r.o] || 'Unrated') + '</span></a></li>';
      });
    }
    list.innerHTML = h;
    status.textContent = h ? '' : 'No official or business by that name. Try part of the name, or use a link below.';
  }

  function open(v) {
    panel.hidden = !v;
    btn.setAttribute('aria-expanded', v ? 'true' : 'false');
    if (v) { render(); setTimeout(function () { input.focus(); }, 0); }
  }
  btn.addEventListener('click', function (e) { e.preventDefault(); open(panel.hidden); });
  input.addEventListener('input', render);
  input.addEventListener('keydown', function (e) {
    var links = list.querySelectorAll('a');
    if (e.key === 'Escape') { open(false); btn.focus(); return; }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      if (!links.length) return;
      e.preventDefault();
      active = (active + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      for (var i = 0; i < links.length; i++) links[i].classList.toggle('is-active', i === active);
      links[active].scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter') {
      var go = links[active >= 0 ? active : 0];
      if (go) { e.preventDefault(); location.href = go.href; }
    }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !panel.hidden) open(false);
  });
  document.addEventListener('click', function (e) {
    if (!panel.hidden && !bar.contains(e.target)) open(false);
  });

  // Official profiles: tapping an answer's footnote number shows that source
  // right under the answer (title, outlet, archive link) instead of jumping
  // to the reference list at the bottom. The list itself is unchanged.
  function initSourceCards() {
    if (!document.querySelector('.prof-fn-link')) return;
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('.prof-fn-link');
      if (!a) return;
      var id = (a.getAttribute('href') || '').replace(/^#/, '');
      var src = id && document.getElementById(id);
      var body = src && src.querySelector('.prof-fn-body');
      var host = a.closest('.prof-q') || a.closest('.prof-q-answer') || a.parentNode;
      if (!body || !host) return;
      e.preventDefault();
      var open = host.querySelector(':scope > .fn-pop');
      var was = open && open.getAttribute('data-for') === id;
      if (open) { open.remove(); }
      host.querySelectorAll('.prof-fn-link[aria-expanded="true"]').forEach(function (x) { x.setAttribute('aria-expanded', 'false'); });
      if (was) return;
      var num = (src.querySelector('.prof-fn-num') || {}).textContent || '';
      var pop = document.createElement('div');
      pop.className = 'fn-pop';
      pop.setAttribute('data-for', id);
      pop.setAttribute('role', 'note');
      pop.innerHTML = '<div class="fn-pop-head"><span>Source ' + esc(num.trim()) + '</span>' +
        '<button type="button" class="fn-pop-close" aria-label="Close source">&times;</button></div>' +
        body.innerHTML +
        '<a class="fn-pop-all" href="#' + esc(id) + '">See it in the full source list &darr;</a>';
      host.appendChild(pop);
      a.setAttribute('aria-expanded', 'true');
      pop.querySelector('.fn-pop-close').addEventListener('click', function () {
        pop.remove(); a.setAttribute('aria-expanded', 'false'); a.focus();
      });
    });
  }
})();

