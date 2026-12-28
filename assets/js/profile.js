/* RESOLUTE Citizen Scorecard — profile-page client-side scripts.
 *
 * All five DOM-side concerns that don't need per-candidate template
 * variables, bundled here so the browser caches them once and reuses
 * across every profile-to-profile navigation:
 *   1. Page-view counter (Goatcounter API call)
 *   2. Keyboard prev/next (left/right arrow keys -> a.prof-nav-btn)
 *   3. Jump-to dropdown + Prev/Next sort override (reads data-state attr)
 *   4. Mobile nav-toggle hamburger
 *   5. Light/dark theme toggle
 *   6. Next Election banner: "date passed" once the date on file is past
 *   7. Registration deadline / early voting: "(passed)" once past
 *
 * Originally inlined into every profile.html via generate-profiles.py
 * (~8 KB × ~8,670 profiles = ~70 MB of duplicated JS). Extracted on
 * 2026-04-29 alongside profile.css.
 *
 * EDIT THIS FILE DIRECTLY. Profile HTML regen does NOT regenerate this
 * JS — generate-profiles.py just emits a <script src> to it.
 */

(function(){
  var p = window.location.pathname;
  fetch('https://usmcmin.goatcounter.com/counter/' + encodeURIComponent(p) + '.json')
    .then(function(r){ return r.json(); })
    .then(function(d){
      var el = document.getElementById('pageViews');
      if (el && d && typeof d.count !== 'undefined') el.textContent = d.count + ' views';
    })
    .catch(function(){});
})();

(function(){
  document.addEventListener('keydown', function(e){
    var t = e.target;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    var dir = e.key === 'ArrowLeft' ? 'prev' : 'next';
    var btn = document.querySelector('a.prof-nav-btn[data-direction="' + dir + '"]');
    if (btn && btn.href) { window.location.href = btn.href; }
  });
})();

(function(){
  var sel = document.getElementById('profJumpSelect');
  if (!sel) return;
  var st = (sel.getAttribute('data-state') || 'VA').toLowerCase();
  var currentSlug = sel.getAttribute('data-current-slug') || '';

  // ---- Score helpers (mirror server-side, no categories needed) ----
  // Per-state JSONs do not include the categories array, so we compute the
  // total directly by walking the keys of candidate.scores. In data/lists/ the
  // answers are one string, '1' for each yes.
  var POINTS_PER_TRUE = 2;
  function calcTotal(scores){
    if (!scores) return 0;
    if (typeof scores === 'string') return (scores.split('1').length - 1) * POINTS_PER_TRUE;
    var t = 0;
    for (var k in scores) {
      if (!Object.prototype.hasOwnProperty.call(scores, k)) continue;
      var arr = scores[k] || [];
      for (var i = 0; i < arr.length; i++) {
        if (arr[i] === true) t += POINTS_PER_TRUE;
      }
    }
    return t;
  }

  var LEVEL_RANK = { executive: 1, judicial: 2, federal: 3, state: 4, local: 5 };
  var PARTY_RANK = { R: 1, D: 2, I: 3 };

  function makeComparator(sortKey){
    function totalOf(c){ return calcTotal(c.scores); }
    function nameTie(a, b){ return (a.name||'').toLowerCase().localeCompare((b.name||'').toLowerCase()); }
    switch (sortKey) {
      case 'score-asc':
        return function(a, b){ return (totalOf(a) - totalOf(b)) || nameTie(a, b); };
      case 'name':
        return nameTie;
      case 'level-score':
        return function(a, b){
          return ((LEVEL_RANK[a.level]||6) - (LEVEL_RANK[b.level]||6))
              || (totalOf(b) - totalOf(a))
              || nameTie(a, b);
        };
      case 'jurisdiction-score':
        return function(a, b){
          return ((a.jurisdiction||'').toLowerCase().localeCompare((b.jurisdiction||'').toLowerCase()))
              || (totalOf(b) - totalOf(a))
              || nameTie(a, b);
        };
      case 'party-score':
        return function(a, b){
          return ((PARTY_RANK[a.party]||4) - (PARTY_RANK[b.party]||4))
              || (totalOf(b) - totalOf(a))
              || nameTie(a, b);
        };
      case 'score-desc':
      default:
        return function(a, b){ return (totalOf(b) - totalOf(a)) || nameTie(a, b); };
    }
  }

  var SORT_LABELS = {
    'score-desc': 'Score High → Low',
    'score-asc': 'Score Low → High',
    'name': 'Name A → Z',
    'level-score': 'Level + Score',
    'jurisdiction-score': 'Jurisdiction + Score',
    'party-score': 'Party + Score'
  };

  function activeSort(){
    var fromUrl = null;
    try { fromUrl = new URL(window.location).searchParams.get('sort'); } catch(e) {}
    var fromStorage = null;
    try { fromStorage = localStorage.getItem('rc-sort'); } catch(e) {}
    var v = fromUrl || fromStorage;
    return SORT_LABELS[v] ? v : null; // null = no override, keep static order
  }

  function buildNavBtnHtml(neighbor, direction, arrow){
    if (!neighbor) {
      return '<span class="prof-nav-btn prof-nav-disabled">' + arrow + '</span>';
    }
    var name = (neighbor.name || '').replace(/[<>]/g, '');
    var office = (neighbor.office || '').replace(/[<>]/g, '');
    var href = (neighbor.slug || '') + '.html';
    return '<a class="prof-nav-btn" href="' + href + '" data-direction="' + direction + '">'
      + '<span class="prof-nav-arrow">' + arrow + '</span>'
      + '<span class="prof-nav-text"><span class="prof-nav-name">' + name + '</span>'
      + '<span class="prof-nav-office">' + office + '</span></span></a>';
  }

  function rerenderNav(prev, next, position, total, sortLabel){
    var bars = document.querySelectorAll('.prof-nav-bar');
    var prevHtml = buildNavBtnHtml(prev, 'prev', '← Prev');
    var nextHtml = buildNavBtnHtml(next, 'next', 'Next →');
    var posHtml = '<div class="prof-nav-position">' + position + ' of ' + total
                + (sortLabel ? ' &middot; ' + sortLabel : '') + '</div>';
    bars.forEach(function(bar){
      bar.innerHTML = prevHtml + posHtml + nextHtml;
    });
  }

  function getJson(url){
    return fetch(url).then(function(r){ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  }

  // data/lists/ is the small copy of the state (2026-12-28); data/states/ has the
  // same officials in full and stands in if the small file is missing.
  function loadOfficials(){
    getJson('../../data/lists/' + st + '.json')
    .catch(function(){ return getJson('../../data/states/' + st + '.json'); })
    .then(function(data){
      var cands = (data && data.candidates) || [];

      // ---- Jump-to dropdown (alphabetical within jurisdiction groups) ----
      var groups = {};
      cands.forEach(function(c){
        var j = c.jurisdiction || 'Other';
        if (!groups[j]) groups[j] = [];
        groups[j].push(c);
      });
      var groupNames = Object.keys(groups).sort();
      sel.innerHTML = '<option value="">Jump to another official…</option>';
      groupNames.forEach(function(g){
        var og = document.createElement('optgroup');
        og.label = g + ' (' + groups[g].length + ')';
        groups[g].sort(function(a, b){
          return (a.name || '').localeCompare(b.name || '');
        });
        groups[g].forEach(function(c){
          var opt = document.createElement('option');
          opt.value = c.slug + '.html';
          opt.textContent = c.name + (c.office ? ' — ' + c.office : '');
          if (c.slug === currentSlug) {
            opt.selected = true;
            opt.textContent = '★ ' + opt.textContent + ' (current)';
          }
          og.appendChild(opt);
        });
        sel.appendChild(og);
      });
      sel.addEventListener('change', function(){
        if (sel.value) window.location.href = sel.value;
      });

      // ---- Prev/Next sort override ----
      // If no sort is active, leave the baked-in static order alone.
      var sortKey = activeSort();
      if (!sortKey) return;
      var sorted = cands.slice().sort(makeComparator(sortKey));
      var idx = -1;
      for (var i = 0; i < sorted.length; i++) {
        if (sorted[i].slug === currentSlug) { idx = i; break; }
      }
      if (idx === -1) return;
      var prev = idx > 0 ? sorted[idx - 1] : null;
      var next = idx < sorted.length - 1 ? sorted[idx + 1] : null;
      rerenderNav(prev, next, idx + 1, sorted.length, SORT_LABELS[sortKey]);
    })
    .catch(function(){
      sel.innerHTML = '<option value="">Could not load officials list</option>';
    });
  }

  // The menu can wait until the page itself has loaded. It is filled then, not on the
  // first tap: a phone opens its own picker at once and would show an empty list.
  // A saved sort changes the Prev/Next links, so that case starts right away, and so
  // does a reader who reaches the menu first.
  var started = false;
  function start(){
    if (started) return;
    started = true;
    loadOfficials();
  }
  if (activeSort()) { start(); return; }
  ['focus', 'pointerdown', 'touchstart'].forEach(function(type){
    sel.addEventListener(type, start, { once: true, passive: true });
  });
  function whenIdle(){
    if (window.requestIdleCallback) window.requestIdleCallback(start, { timeout: 2000 });
    else setTimeout(start, 300);
  }
  if (document.readyState === 'complete') whenIdle();
  else window.addEventListener('load', whenIdle);
})();

(function() {
  var navToggle = document.querySelector('.nav-toggle');
  var navLinks = document.querySelector('.nav-links');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', function() { navLinks.classList.toggle('open'); });
  }
})();

// ─── Share button (X / email / SMS / copy-link) ──────────────────────────
// Pre-fills text mentioning the candidate's name + RESOLUTE Citizen
// branding. URL is built from window.location so it works on local +
// production. Copy-link triggers a 1.5s "Copied!" feedback.
(function() {
  var menu = document.querySelector('.prof-share-menu');
  if (!menu) return;
  menu.addEventListener('click', function(e) {
    var btn = e.target.closest('.prof-share-opt');
    if (!btn) return;
    var kind = btn.getAttribute('data-share');
    var name = btn.getAttribute('data-name') || 'this candidate';
    var url = window.location.href.split('#')[0];
    var msg = 'RESOLUTE Citizen Scorecard: ' + name + ' — see the full record';
    var encoded = encodeURIComponent(msg + ' ' + url);
    if (kind === 'x') {
      window.open('https://twitter.com/intent/tweet?text=' + encoded, '_blank', 'noopener');
    } else if (kind === 'email') {
      window.location.href = 'mailto:?subject=' + encodeURIComponent('RESOLUTE Citizen Scorecard: ' + name)
        + '&body=' + encodeURIComponent(msg + '\n\n' + url + '\n\nFrom Uniting, Serving, Mentoring, and Counseling Ministries.');
    } else if (kind === 'sms') {
      window.location.href = 'sms:?&body=' + encoded;
    } else if (kind === 'copy') {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(function() {
          btn.classList.add('copied');
          var prev = btn.textContent;
          btn.textContent = 'Copied!';
          setTimeout(function() {
            btn.classList.remove('copied');
            btn.textContent = prev;
          }, 1500);
        });
      } else {
        var ta = document.createElement('textarea');
        ta.value = url;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); } catch (err) {}
        document.body.removeChild(ta);
        btn.classList.add('copied');
        setTimeout(function() { btn.classList.remove('copied'); }, 1500);
      }
    }
    if (kind !== 'copy') {
      var details = btn.closest('details');
      if (details) details.open = false;
    }
  });
  document.addEventListener('click', function(e) {
    var details = document.querySelector('.prof-share');
    if (details && details.open && !details.contains(e.target)) {
      details.open = false;
    }
  });
})();

// ─── Sticky TOC: highlight the currently-visible section ──────────────────
// Uses IntersectionObserver — simple, no scroll-listener perf cost. Section
// with the highest intersection ratio wins the .active class.
(function() {
  var tocLinks = document.querySelectorAll('.prof-toc-link');
  if (!tocLinks.length) return;
  var byTarget = {};
  tocLinks.forEach(function(l) { byTarget[l.getAttribute('data-target')] = l; });

  var activeId = null;
  function setActive(id) {
    if (id === activeId) return;
    activeId = id;
    tocLinks.forEach(function(l) {
      l.classList.toggle('active', l.getAttribute('data-target') === id);
    });
  }

  var visible = new Map();
  var io = new IntersectionObserver(function(entries) {
    entries.forEach(function(e) {
      if (e.isIntersecting) visible.set(e.target.id, e.intersectionRatio);
      else visible.delete(e.target.id);
    });
    if (visible.size === 0) return;
    var ids = Array.from(visible.keys());
    var ratios = Array.from(visible.values());
    var maxR = Math.max.apply(null, ratios);
    var winner = ids[ratios.indexOf(maxR)];
    setActive(winner);
  }, { rootMargin: '-80px 0px -50% 0px', threshold: [0, 0.25, 0.5, 0.75, 1] });

  Object.keys(byTarget).forEach(function(id) {
    var el = document.getElementById(id);
    if (el) io.observe(el);
  });
})();

(function() {
  var toggle = document.getElementById('themeToggle');
  var saved = localStorage.getItem('usmc-theme');
  if (saved !== 'light') {
    document.documentElement.setAttribute('data-theme', 'dark');
    toggle.textContent = '\u2600\uFE0F';
  }
  toggle.addEventListener('click', function() {
    var isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    if (isDark) {
      document.documentElement.removeAttribute('data-theme');
      localStorage.setItem('usmc-theme', 'light');
      toggle.textContent = '\uD83C\uDF19';
    } else {
      document.documentElement.setAttribute('data-theme', 'dark');
      localStorage.setItem('usmc-theme', 'dark');
      toggle.textContent = '\u2600\uFE0F';
    }
  });
})();


/* 6. Next Election banner: once the date on file has passed, say so instead of
 * counting "0 days until" (the inline countdown floors at 0). Reads the printed
 * date, e.g. "March 3, 2026"; passed = after that whole local day. 2026-10-06. */
(function(){
  var MONTHS = ['january','february','march','april','may','june','july','august','september','october','november','december'];
  function fixPassedElections() {
    var els = document.querySelectorAll('[id^="countdown-"]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      var main = el.closest ? el.closest('.prof-election-main') : null;
      if (!main) continue;
      var dateEl = main.querySelector('.prof-election-date');
      var m = dateEl && /([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})/.exec(dateEl.textContent || '');
      if (!m) continue;
      var mo = MONTHS.indexOf(m[1].toLowerCase());
      if (mo < 0) continue;
      var dayAfter = new Date(+m[3], mo, +m[2] + 1);
      if (Date.now() < dayAfter.getTime()) continue;
      var label = main.querySelector('.prof-election-label');
      if (label) label.textContent = 'Last election on file';
      if (el.parentNode) el.parentNode.textContent = 'Date passed · next election not yet on file';
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fixPassedElections);
  else fixPassedElections();
})();

/* 7. Election side panel: registration deadline / early-voting window printed as
 * ISO dates — once the (end) date is past, append "(passed)". 2026-10-06. */
(function(){
  function markPassed() {
    var today = new Date();
    var iso = today.getFullYear() + '-' + ('0' + (today.getMonth() + 1)).slice(-2) + '-' + ('0' + today.getDate()).slice(-2);
    var items = document.querySelectorAll('.prof-election-side-item');
    for (var i = 0; i < items.length; i++) {
      var it = items[i], s = it.querySelector('strong');
      if (!s || it.getAttribute('data-passed')) continue;
      var k = s.textContent || '';
      if (k.indexOf('Registration deadline') !== 0 && k.indexOf('Early voting') !== 0) continue;
      var dates = (it.textContent || '').match(/\d{4}-\d{2}-\d{2}/g);
      if (!dates) continue;
      if (dates[dates.length - 1] < iso) {
        it.setAttribute('data-passed', '1');
        it.appendChild(document.createTextNode(' (passed)'));
      }
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', markPassed);
  else markPassed();
})();

/* 8. State desks — links only, never a score. Principal 2026-10-24.
 * State and federal cards get the state desk. Local cards get a local desk only.
 * Virginia Scope removed: not a conservative desk. Progressive outlets excluded.
 * Keep in sync with data/state-news-desks.json. */
(function(){
  var CS = {
    AL:"alabama", AK:"alaska", AZ:"arizona", AR:"arkansas", CA:"california",
    CO:"colorado", CT:"connecticut", DE:"delaware", FL:"florida", GA:"georgia",
    HI:"hawaii", ID:"idaho", IL:"illinois", IN:"indiana", IA:"iowa",
    KS:"kansas", KY:"kentucky", LA:"louisiana", ME:"maine", MD:"maryland",
    MA:"massachusetts", MI:"michigan", MN:"minnesota", MS:"mississippi", MO:"missouri",
    MT:"montana", NE:"nebraska", NV:"nevada", NH:"new_hampshire", NJ:"new_jersey",
    NM:"new_mexico", NY:"new_york", NC:"north_carolina", ND:"north_dakota", OH:"ohio",
    OK:"oklahoma", OR:"oregon", PA:"pennsylvania", RI:"rhode_island", SC:"south_carolina",
    SD:"south_dakota", TN:"tennessee", TX:"texas", UT:"utah", VT:"vermont",
    VA:"virginia", WA:"washington", WV:"west_virginia", WI:"wisconsin", WY:"wyoming"
  };
  var STATE = {
    AL:[{n:"1819 News", u:"https://1819news.com/"}],
    AK:[{n:"Must Read Alaska", u:"https://mustreadalaska.com/"}],
    AZ:[{n:"AZ Free News", u:"https://azfreenews.com/"},{n:"Arizona Sun Times", u:"https://thestarnewsnetwork.com/the-arizona-sun-times/"}],
    AR:[{n:"Conduit News", u:"https://conduitnews.com/"}],
    CA:[{n:"California Globe", u:"https://californiaglobe.com/"}],
    CO:[{n:"Complete Colorado", u:"https://completecolorado.com/"}],
    CT:[{n:"Connecticut Star", u:"https://thestarnewsnetwork.com/the-connecticut-star/"}],
    DE:[{n:"Caesar Rodney Institute", u:"https://www.caesarrodney.org/"}],
    FL:[{n:"Florida Capital Star", u:"https://thestarnewsnetwork.com/the-florida-capital-star/"}],
    GA:[{n:"Georgia Star News", u:"https://thestarnewsnetwork.com/the-georgia-star-news/"}],
    HI:[{n:"Grassroot Institute", u:"https://www.grassrootinstitute.org/"}],
    ID:[{n:"Idaho Freedom", u:"https://idahofreedom.org/"}],
    IL:[{n:"Illinois Policy", u:"https://www.illinoispolicy.org/"}],
    IN:[{n:"Indiana Policy Review", u:"https://inpolicy.org/"}],
    IA:[{n:"Iowa Star", u:"https://thestarnewsnetwork.com/the-iowa-star/"}],
    KS:[{n:"Kansas Policy Institute", u:"https://kansaspolicy.org/"}],
    KY:[{n:"Bluegrass Institute", u:"https://www.bluegrassinstitute.org/"}],
    LA:[{n:"Pelican Institute", u:"https://www.pelicanpolicy.org/"}],
    ME:[{n:"The Maine Wire", u:"https://www.themainewire.com/"}],
    MD:[{n:"Maryland Public Policy", u:"https://www.mdpolicy.org/"}],
    MA:[{n:"MassFiscal", u:"https://www.massfiscal.org/"}],
    MI:[{n:"Capitol Confidential", u:"https://www.michigancapitolconfidential.com/"},{n:"Michigan Star", u:"https://thestarnewsnetwork.com/the-michigan-star/"}],
    MN:[{n:"Minnesota Sun", u:"https://thestarnewsnetwork.com/the-minnesota-sun/"}],
    MS:[{n:"Mississippi Center for Public Policy", u:"https://mspolicy.org/"}],
    MO:[{n:"Show-Me Institute", u:"https://showmeinstitute.org/"}],
    MT:[{n:"Frontier Institute", u:"https://frontierinstitute.org/"}],
    NE:[{n:"Platte Institute", u:"https://platteinstitute.org/"}],
    NV:[{n:"Nevada Policy", u:"https://nevadapolicy.org/"}],
    NH:[{n:"New Hampshire Star", u:"https://thestarnewsnetwork.com/the-new-hampshire-star/"}],
    NJ:[{n:"Garden State Initiative", u:"https://www.gardenstateinitiative.org/"}],
    NM:[{n:"Rio Grande Foundation", u:"https://www.riograndefoundation.org/"}],
    NY:[{n:"Empire Center", u:"https://www.empirecenter.org/"}],
    NC:[{n:"John Locke Foundation", u:"https://www.johnlocke.org/"}],
    ND:[{n:"Say Anything", u:"https://www.sayanythingblog.com/"}],
    OH:[{n:"Ohio Star", u:"https://thestarnewsnetwork.com/the-ohio-star/"}],
    OK:[{n:"Oklahoma Council of Public Affairs", u:"https://ocpathink.org/"}],
    OR:[{n:"Cascade Policy", u:"https://cascadepolicy.org/"}],
    PA:[{n:"Pennsylvania Daily Star", u:"https://thestarnewsnetwork.com/the-pennsylvania-daily-star/"}],
    RI:[{n:"Rhode Island Center for Freedom", u:"https://rifreedom.org/"}],
    SC:[{n:"South Carolina Sun", u:"https://thestarnewsnetwork.com/the-south-carolina-sun/"}],
    SD:[{n:"Dakota War College", u:"https://dakotawarcollege.com/"}],
    TN:[{n:"Tennessee Star", u:"https://tennesseestar.com/"}],
    TX:[{n:"The Texan", u:"https://thetexan.news/"},{n:"Texas Scorecard", u:"https://texasscorecard.com/"},{n:"Texas Public Policy Foundation", u:"https://www.texaspolicy.com/"}],
    UT:[{n:"Sutherland Institute", u:"https://sutherlandinstitute.org/"}],
    VT:[{n:"Ethan Allen Institute", u:"https://www.ethanallen.org/"}],
    VA:[{n:"Virginia Star", u:"https://thestarnewsnetwork.com/the-virginia-star/"},{n:"Republican Standard", u:"https://therepublicanstandard.com/"},{n:"The Bull Elephant", u:"https://thebullelephant.com/"}],
    WA:[{n:"Washington Policy Center", u:"https://www.washingtonpolicy.org/"}],
    WV:[{n:"Cardinal Institute", u:"https://cardinalinstitute.com/"}],
    WI:[{n:"Wisconsin Daily Star", u:"https://thestarnewsnetwork.com/the-wisconsin-daily-star/"},{n:"MacIver Institute", u:"https://www.maciverinstitute.com/"}],
    WY:[{n:"Cowboy State Daily", u:"https://cowboystatedaily.com/"}]
  };
  var LOCAL = {};
  function isLocal(office){
    return /city of|county|school board|sheriff|mayor|council|supervisor|commonwealth's attorney|district attorney|circuit attorney|judicial circuit|board of|city commission|alder|police chief|township|village|borough|selectm/i.test(String(office || "").split("(")[0]);
  }
  function mount(){
    var old = document.getElementById("prof-state-desks");
    if (old) old.remove();
    var sel = document.getElementById("profJumpSelect");
    var st = String((sel && sel.getAttribute("data-state")) || "").toUpperCase();
    var officeEl = document.querySelector(".prof-office");
    var office = officeEl ? officeEl.textContent : "";
    var local = isLocal(office);
    var links = local ? (LOCAL[st] || []) : (STATE[st] || []);
    var score = document.getElementById("prof-score");
    if (!score) return;
    if (!local && !CS[st] && !links.length) return;
    if (!document.getElementById("prof-state-desks-style")) {
      var style = document.createElement("style");
      style.id = "prof-state-desks-style";
      style.textContent = ".prof-state-desks{margin:12px 0 18px;padding:10px 12px;border:1px solid var(--border,#d7d2c8);border-radius:8px}.prof-state-desks-label{font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;opacity:.7;margin-bottom:6px}.prof-state-desks-links{display:flex;flex-wrap:wrap;gap:8px 14px}.prof-state-desks-links a{color:var(--accent,#1a4f8b);font-size:.92rem}.prof-state-desks-note{margin:6px 0 0;font-size:.78rem;opacity:.72}";
      document.head.appendChild(style);
    }
    var html = "";
    if (!local && CS[st]) html += '<a href="https://www.thecentersquare.com/' + CS[st] + '/" target="_blank" rel="noopener">Center Square</a>';
    for (var i = 0; i < links.length; i++) html += '<a href="' + links[i].u + '" target="_blank" rel="noopener">' + links[i].n + "</a>";
    var note = local
      ? (links.length ? "Local desk only. A headline is not a grade." : "No verified conservative local desk for this city yet. State papers are not used as a substitute.")
      : "State desks only. A headline is not a grade.";
    if (local && !links.length) html = "";
    var box = document.createElement("div");
    box.id = "prof-state-desks";
    box.className = "prof-state-desks";
    box.innerHTML = '<div class="prof-state-desks-label">' + (local ? "Local desk" : "State desks") + '</div><div class="prof-state-desks-links">' + html + '</div><p class="prof-state-desks-note">' + note + "</p>";
    score.insertAdjacentElement("afterend", box);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount);
  else mount();
})();
