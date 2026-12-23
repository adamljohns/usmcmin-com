/**
 * The Family Captain — Battle Brother weekly check-in (standalone)
 * Replaces Google Forms with local memory + FormSubmit relay.
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'fc_battle_brother_v1';
  var FORMSUBMIT_URL = 'https://formsubmit.co/ajax/usmcministries2022@gmail.com';

  // The Family Captain team's own Google Form (POP-1210-BBV2-1b). Confidential comments go ONLY here:
  // never into the FormSubmit copy, D1, localStorage, drafts, cloud sync, or the share pack.
  var TFC_FORM_BASE = 'https://docs.google.com/forms/d/e/1FAIpQLSe8mdONIHwlRTRmb_QdbQ-BUQphFjkks8G2oW4QzQQ7ZfAQqQ';
  var TFC_FORM_VIEW_URL = TFC_FORM_BASE + '/viewform';
  var TFC_ENTRY = {
    name: 'entry.1301383002',
    brotherName: 'entry.1620860210',
    brotherLastSaca: 'entry.1813654952',
    passFail: 'entry.1194443478',
    brotherSaca: 'entry.796597855',
    bbCall: 'entry.738386500',
    threeQ: 'entry.1846009539',
    armadaCall: 'entry.1703959142',
    rating: 'entry.2019438249',
    comments: 'entry.2107212449'
  };
  var NOT_MEMBER_MSG = "This page is for members of an armada. Ask your armada's record keeper to add your email.";

  function tfcSubmitEnabled() {
    return window.BB_TFC_FORM_SUBMIT === true;
  }

  function tfcPostUrl() {
    // Local test stub only (127.0.0.1 / localhost). Production always posts to the TFC form.
    var host = window.location.hostname;
    if ((host === '127.0.0.1' || host === 'localhost') && window.BB_TFC_FORM_URL_OVERRIDE) {
      return window.BB_TFC_FORM_URL_OVERRIDE;
    }
    return TFC_FORM_BASE + '/formResponse';
  }

  // Armada theme weeks run Sun–Sat (Wed Armada call sits mid-week).
  // Anchor = Sunday opening a known Sabbath week (Jul 5, 2026).
  // Override anytime with ?week=N or ?theme=key, or by tapping a week chip.
  var ARMADA_ANCHOR = { y: 2026, m: 6, d: 5 }; // month is 0-indexed → Sun Jul 5, 2026
  var ARMADA_ANCHOR_WEEK = 7; // Sabbath

  var THEMES = [
    { week: 1, key: 'vision', title: 'Vision', icon: '🗺️', color: '#B85042' },
    { week: 2, key: 'body', title: 'Body', icon: '💪', color: '#E89B47' },
    { week: 3, key: 'spiritual', title: 'Spiritual', icon: '✝️', color: '#6BA368' },
    { week: 4, key: 'husbanding', title: 'Husbanding', icon: '💍', color: '#4A7BA6' },
    { week: 5, key: 'fathering', title: 'Fathering', icon: '🏡', color: '#8B5FBF' },
    { week: 6, key: 'finance', title: 'Finance', icon: '💰', color: '#D4A574' },
    { week: 7, key: 'sabbath', title: 'Sabbath', icon: '🌅', color: '#557C99' }
  ];

  var STEPS = ['checkin', 'brother', 'armada', 'comments'];
  var currentStep = 0;
  var selectedWeek = 7;
  var weekFromOverride = false;
  var editingId = null;

  var form = {
    reporterName: '',
    brotherName: '',
    lastWeekSaca: '',
    sacaPassFail: '',
    thisWeekSaca: '',
    battleBrotherCall: '',
    threeQuestionsAsked: '',
    armadaCall: '',
    armadaRating: 0,
    confidentialComments: ''
  };

  // Canonical Captain habit board (order matters). Users can still add customs below.
  var HABITS_SCHEMA_V = 3;
  var WEEKLY_CHECK_COL = 3; // Wed — single middle check for weekly habits
  var DEFAULT_HABITS = [
    { id: 'creed', name: 'Review Creed', cadence: 'daily', shared: true },
    { id: 'captains_log', name: "Captain's Log", cadence: 'daily', shared: true },
    { id: 'prayer_525', name: '5:25 Prayer', cadence: 'daily', shared: true },
    { id: 'saca', name: 'Complete my SACA', cadence: 'weekly', shared: true },
    { id: 'bb_call', name: 'Battle Brother call / His SACA complete', cadence: 'weekly', shared: true },
    { id: 'armada_call', name: 'Armada call', cadence: 'weekly', shared: true }
  ];
  var LEGACY_DEFAULT_IDS = {
    creed: true, word: true, prayer_525: true, body: true, captains_log: true,
    saca: true, bb_call: true, armada_call: true, family_meeting: true
  };

  var currentMode = 'habits';
  var viewMode = ''; // 'board' | 'history' when the page is opened with ?mode=board / ?mode=history
  var cloudHistoryRows = [];
  var tfcRetryBody = null; // in memory only; holds comments just long enough to retry one failed send
  var formDirty = false;
  var justSubmitted = false;

  function ymd(date) {
    var y = date.getFullYear();
    var m = String(date.getMonth() + 1).padStart(2, '0');
    var d = String(date.getDate()).padStart(2, '0');
    return y + '-' + m + '-' + d;
  }

  function weekDates(ref) {
    var sun = sundayOf(ref || new Date());
    var days = [];
    for (var i = 0; i < 7; i++) {
      var d = new Date(sun.getFullYear(), sun.getMonth(), sun.getDate() + i);
      days.push(d);
    }
    return days;
  }

  function ensureHabits(store) {
    if (!store.habits) store.habits = { items: [], checks: {}, v: 0 };
    if (!Array.isArray(store.habits.items)) store.habits.items = [];
    if (!store.habits.checks || typeof store.habits.checks !== 'object') store.habits.checks = {};
    migrateHabits(store);
    if (!store.habits.items.length) {
      store.habits.items = DEFAULT_HABITS.map(function (h) {
        return Object.assign({}, h);
      });
      store.habits.v = HABITS_SCHEMA_V;
    }
    return store;
  }

  function canonicalHabitOrder(items) {
    var byId = {};
    (items || []).forEach(function (h) {
      if (h && h.id) byId[h.id] = h;
    });
    var custom = (items || []).filter(function (h) {
      return h && h.id && !LEGACY_DEFAULT_IDS[h.id];
    });
    return DEFAULT_HABITS.map(function (def) {
      var prev = byId[def.id] || null;
      return {
        id: def.id,
        name: def.name,
        cadence: def.cadence,
        shared: prev && typeof prev.shared === 'boolean' ? prev.shared : def.shared
      };
    }).concat(custom.map(function (h) {
      return Object.assign({}, h);
    }));
  }

  function migrateHabits(store) {
    if ((store.habits.v || 0) >= HABITS_SCHEMA_V) {
      store.habits.items = canonicalHabitOrder(store.habits.items);
      return;
    }

    // Preserve checks when renaming Word / prayer → 5:25 Prayer.
    var checks = store.habits.checks;
    var remapped = {};
    Object.keys(checks).forEach(function (key) {
      if (key.indexOf('word|') === 0) remapped['prayer_525|' + key.slice(5)] = checks[key];
      else remapped[key] = checks[key];
    });
    store.habits.checks = remapped;

    var byId = {};
    store.habits.items.forEach(function (h) {
      if (h && h.id) byId[h.id] = h;
    });
    if (byId.word && !byId.prayer_525) {
      byId.prayer_525 = Object.assign({}, byId.word, { id: 'prayer_525', name: '5:25 Prayer' });
    }

    store.habits.items = canonicalHabitOrder(store.habits.items);
    store.habits.v = HABITS_SCHEMA_V;
  }

  function habitCheckKey(habitId, dateStr) {
    return habitId + '|' + dateStr;
  }

  function isChecked(store, habitId, dateStr) {
    return !!(store.habits && store.habits.checks && store.habits.checks[habitCheckKey(habitId, dateStr)]);
  }

  function setChecked(store, habitId, dateStr, on) {
    ensureHabits(store);
    var key = habitCheckKey(habitId, dateStr);
    if (on) store.habits.checks[key] = true;
    else delete store.habits.checks[key];
  }

  function streakFor(store, habit) {
    ensureHabits(store);
    var streak = 0;
    var cursor = new Date();
    cursor.setHours(0, 0, 0, 0);
    if (habit.cadence === 'weekly') {
      cursor = sundayOf(cursor);
      // Grace: this week unchecked still counts last week's run.
      if (!isChecked(store, habit.id, ymd(cursor))) {
        cursor.setDate(cursor.getDate() - 7);
      }
      while (streak < 520) {
        if (!isChecked(store, habit.id, ymd(cursor))) break;
        streak += 1;
        cursor.setDate(cursor.getDate() - 7);
      }
      return streak;
    }
    if (!isChecked(store, habit.id, ymd(cursor))) {
      cursor.setDate(cursor.getDate() - 1);
    }
    while (streak < 800) {
      if (!isChecked(store, habit.id, ymd(cursor))) break;
      streak += 1;
      cursor.setDate(cursor.getDate() - 1);
    }
    return streak;
  }

  function weekHitRate(store) {
    ensureHabits(store);
    var days = weekDates(new Date());
    var today = ymd(new Date());
    var due = 0;
    var hit = 0;
    store.habits.items.forEach(function (habit) {
      if (habit.cadence === 'weekly') {
        var weekOn = isChecked(store, habit.id, ymd(days[0]));
        // Weekly is due after Wednesday (its check column), or once checked.
        if (weekOn || new Date().getDay() > WEEKLY_CHECK_COL) {
          due += 1;
          if (weekOn) hit += 1;
        }
      } else {
        days.forEach(function (d) {
          var key = ymd(d);
          if (key > today) return;
          due += 1;
          if (isChecked(store, habit.id, key)) hit += 1;
        });
      }
    });
    return { due: due, hit: hit, pct: due ? Math.round((hit / due) * 100) : 0 };
  }

  function longestSharedStreak(store) {
    ensureHabits(store);
    var best = 0;
    store.habits.items.forEach(function (h) {
      if (!h.shared) return;
      best = Math.max(best, streakFor(store, h));
    });
    return best;
  }

  function isMobileStack() {
    try {
      return window.matchMedia('(max-width: 900px)').matches;
    } catch (e) {
      return window.innerWidth <= 900;
    }
  }

  function applyWorkspaceLayout(signedIn) {
    document.body.classList.toggle('bb-signed-in', !!signedIn);
    document.body.classList.toggle('bb-split', !!signedIn);
    var wrap = document.querySelector('.bb-wrap');
    var card = el('accountCard');
    var week = el('weekPicker');
    var workspace = el('bbWorkspace');
    if (!wrap || !card) return;
    if (signedIn) {
      if (workspace && workspace.nextElementSibling !== card) {
        wrap.insertBefore(card, el('historyPanel') || null);
      }
    } else if (week && card.nextElementSibling !== week) {
      wrap.insertBefore(card, week);
    }
  }

  function setMode(mode) {
    if (viewMode) return; // board / history views own the page
    currentMode = mode === 'habits' ? 'habits' : 'form';
    var formBtn = el('modeForm');
    var habitBtn = el('modeHabits');
    if (formBtn) {
      formBtn.classList.toggle('active', currentMode === 'form');
      formBtn.setAttribute('aria-selected', currentMode === 'form' ? 'true' : 'false');
    }
    if (habitBtn) {
      habitBtn.classList.toggle('active', currentMode === 'habits');
      habitBtn.setAttribute('aria-selected', currentMode === 'habits' ? 'true' : 'false');
    }
    var habitShell = el('habitShell');
    var formShell = el('formShell');
    var doneShell = el('doneShell');
    var historyPanel = el('historyPanel');
    var split = document.body.classList.contains('bb-split');
    if (split && !justSubmitted) {
      if (isMobileStack()) {
        if (currentMode === 'habits') {
          if (habitShell) habitShell.hidden = false;
          if (formShell) formShell.hidden = true;
        } else {
          if (habitShell) habitShell.hidden = true;
          if (formShell) formShell.hidden = false;
        }
      } else {
        if (habitShell) habitShell.hidden = false;
        if (formShell) formShell.hidden = false;
      }
      if (doneShell) doneShell.hidden = true;
      renderHabitBoard();
      renderHistory();
    } else if (currentMode === 'habits') {
      if (habitShell) habitShell.hidden = false;
      if (formShell) formShell.hidden = true;
      if (doneShell) doneShell.hidden = true;
      if (historyPanel) historyPanel.hidden = true;
      renderHabitBoard();
    } else if (justSubmitted) {
      if (habitShell && !split) habitShell.hidden = true;
      if (formShell) formShell.hidden = true;
      if (doneShell) doneShell.hidden = false;
      renderHistory();
    } else {
      if (habitShell && !split) habitShell.hidden = true;
      if (formShell) formShell.hidden = false;
      if (doneShell) doneShell.hidden = true;
      renderHistory();
    }
    try {
      var url = new URL(window.location.href);
      if (currentMode === 'habits') url.searchParams.set('mode', 'habits');
      else url.searchParams.delete('mode');
      window.history.replaceState({}, '', url.pathname + url.search + url.hash);
    } catch (e) {}
  }

  function renderDayHead(targetId, days) {
    var head = el(targetId);
    if (!head) return;
    var today = ymd(new Date());
    var labels = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    head.innerHTML = '<span class="hd-name">Habit</span>' + days.map(function (d, i) {
      var cls = ymd(d) === today ? ' hd-today' : '';
      return '<span class="hd-day' + cls + '"><span class="hd-date">' + d.getDate() + '</span><span class="hd-dow">' + labels[i] + '</span></span>';
    }).join('') + '<span class="hd-share">Share</span>';
  }

  function renderHabitRows(targetId, items, store, opts) {
    var wrap = el(targetId);
    if (!wrap) return;
    opts = opts || {};
    var readonly = !!opts.readonly;
    var days = weekDates(new Date());
    var weekStartKey = ymd(days[0]);
    if (!items.length) {
      wrap.innerHTML = '<p class="habit-empty">' + (opts.empty || 'No habits yet.') + '</p>';
      return;
    }
    wrap.innerHTML = items.map(function (habit) {
      var streak = streakFor(store, habit);
      var isWeekly = habit.cadence === 'weekly';
      var cells;
      if (isWeekly) {
        var on = isChecked(store, habit.id, weekStartKey);
        cells = days.map(function (d, i) {
          if (i === WEEKLY_CHECK_COL) {
            var disabled = readonly ? ' disabled' : '';
            return '<button type="button" class="habit-check' + (on ? ' on' : '') + '" data-habit="' + habit.id + '" data-day="' + weekStartKey + '"' + disabled + ' aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + escapeHtml(habit.name) + ' this week">' + (on ? '✓' : '') + '</button>';
          }
          return '<span class="habit-check weekly-spacer" aria-hidden="true"></span>';
        }).join('');
      } else {
        cells = days.map(function (d) {
          var key = ymd(d);
          var on = isChecked(store, habit.id, key);
          var disabled = readonly ? ' disabled' : '';
          return '<button type="button" class="habit-check' + (on ? ' on' : '') + '" data-habit="' + habit.id + '" data-day="' + key + '"' + disabled + ' aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + escapeHtml(habit.name) + ' ' + key + '">' + (on ? '✓' : '') + '</button>';
        }).join('');
      }
      var shareBtn = readonly
        ? '<span class="habit-share-btn shared">Shared</span>'
        : '<button type="button" class="habit-share-btn' + (habit.shared ? ' shared' : '') + '" data-share="' + habit.id + '">' + (habit.shared ? 'Shared' : 'Private') + '</button>';
      return '<div class="habit-row' + (isWeekly ? ' weekly-row' : '') + '" data-habit-row="' + habit.id + '">' +
        '<div class="hr-meta"><div class="hr-name">' + escapeHtml(habit.name) + '</div>' +
        '<div class="hr-sub">' + (isWeekly ? 'Weekly' : 'Daily') +
        (streak ? ' · <span class="hr-streak">' + streak + (isWeekly ? '-week' : '-day') + ' streak</span>' : '') + '</div></div>' +
        cells + shareBtn + '</div>';
    }).join('');

    if (!readonly) {
      wrap.querySelectorAll('.habit-check[data-habit]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var s = ensureHabits(loadStore());
          var id = btn.dataset.habit;
          var day = btn.dataset.day;
          setChecked(s, id, day, !isChecked(s, id, day));
          saveStore(s);
          renderHabitBoard();
          var restored = wrap.querySelector('.habit-check[data-habit="' + id + '"][data-day="' + day + '"]');
          if (restored) restored.focus();
        });
      });
      wrap.querySelectorAll('.habit-share-btn[data-share]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          var s = ensureHabits(loadStore());
          var hit = s.habits.items.find(function (h) { return h.id === btn.dataset.share; });
          if (!hit) return;
          hit.shared = !hit.shared;
          saveStore(s);
          renderHabitBoard();
        });
      });
    }
  }

  function escapeHtml(str) {
    return String(str || '').replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function renderHabitStats(store) {
    var box = el('habitStats');
    if (!box) return;
    var rate = weekHitRate(store);
    var shared = store.habits.items.filter(function (h) { return h.shared; }).length;
    var best = longestSharedStreak(store);
    box.innerHTML =
      '<div class="habit-stat"><span class="hs-label">This week</span><span class="hs-value">' + rate.pct + '%</span></div>' +
      '<div class="habit-stat"><span class="hs-label">Shared habits</span><span class="hs-value">' + shared + '</span></div>' +
      '<div class="habit-stat"><span class="hs-label">Best shared streak</span><span class="hs-value">' + best + '</span></div>';
  }

  function renderHabitBoard() {
    var store = ensureHabits(loadStore());
    var days = weekDates(new Date());
    renderDayHead('habitDayHead', days);
    renderDayHead('brotherDayHead', days);
    renderHabitStats(store);
    renderHabitRows('habitRows', store.habits.items, store, { readonly: false });

    var brother = store.brotherPack || null;
    var hint = el('brotherHabitsHint');
    if (!brother || !brother.items || !brother.items.length) {
      if (hint) hint.textContent = 'No brother pack yet — pair by email above, or import a share file.';
      renderHabitRows('brotherHabitRows', [], store, { empty: 'Pair or import to see the habits he marked Shared.' });
      return;
    }
    if (hint) {
      hint.textContent = (brother.name ? brother.name + ' · ' : '') +
        (brother.live ? 'Live from cloud' : 'Imported') +
        (brother.importedAt ? ' · ' + formatSyncTime(brother.importedAt) : '') +
        '. Read-only Shared habits.';
    }
    var brotherStore = {
      habits: {
        items: brother.items,
        checks: brother.checks || {}
      }
    };
    renderHabitRows('brotherHabitRows', brother.items, brotherStore, { readonly: true });
  }

  function buildSharePack() {
    var store = ensureHabits(loadStore());
    var sharedItems = store.habits.items.filter(function (h) { return h.shared; });
    var checks = {};
    Object.keys(store.habits.checks).forEach(function (key) {
      var habitId = key.split('|')[0];
      if (sharedItems.some(function (h) { return h.id === habitId; })) {
        checks[key] = true;
      }
    });
    return {
      v: 1,
      type: 'fc_battle_brother_share',
      name: (store.profile && store.profile.name) || val('reporterName') || '',
      exportedAt: new Date().toISOString(),
      week: calendarWeek(),
      theme: themeByWeek(calendarWeek()).title,
      items: sharedItems,
      checks: checks
    };
  }

  function sharePackOrWarn() {
    var pack = buildSharePack();
    if (!pack.items.length) {
      flash('Mark at least one habit Shared before sending a pack.');
      return null;
    }
    return pack;
  }

  function syncHabitsFromSubmission(payload) {
    var store = ensureHabits(loadStore());
    var weekStart = ymd(sundayOf(new Date(payload.submittedAt || Date.now())));
    if (payload.battleBrotherCall === 'Yes') setChecked(store, 'bb_call', weekStart, true);
    if (payload.armadaCall === 'Yes') setChecked(store, 'armada_call', weekStart, true);
    saveStore(store);
  }

  function addHabit() {
    var name = val('newHabitName');
    if (!name) { flash('Name the habit first.'); return; }
    var cadence = val('newHabitCadence') === 'weekly' ? 'weekly' : 'daily';
    var store = ensureHabits(loadStore());
    var id = 'h_' + Date.now().toString(36);
    store.habits.items.push({ id: id, name: name, cadence: cadence, shared: false });
    saveStore(store);
    setVal('newHabitName', '');
    renderHabitBoard();
    flash('Habit added.');
  }

  function copySharePack() {
    var pack = sharePackOrWarn();
    if (!pack) return;
    var text = JSON.stringify(pack, null, 2);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        flash('Share pack copied — text/email it to your Battle Brother.');
      }).catch(function () {
        el('importSharePack').value = text;
        flash('Copy failed — pack pasted into the import box so you can select it.');
      });
    } else {
      el('importSharePack').value = text;
      flash('Clipboard unavailable — pack pasted into the import box.');
    }
  }

  function downloadSharePack() {
    var pack = sharePackOrWarn();
    if (!pack) return;
    var blob = new Blob([JSON.stringify(pack, null, 2)], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'battle-brother-share-pack.json';
    a.click();
    URL.revokeObjectURL(a.href);
    flash('Share pack downloaded.');
  }

  function nativeSharePack() {
    var pack = sharePackOrWarn();
    if (!pack) return;
    var text = JSON.stringify(pack, null, 2);
    var title = 'Battle Brother share pack — ' + (pack.name || 'Captain');
    if (navigator.share) {
      var sharePromise;
      if (navigator.canShare) {
        try {
          var file = new File([text], 'battle-brother-share-pack.json', { type: 'application/json' });
          var withFile = { title: title, text: 'My Shared captain habits for this Armada week.', files: [file] };
          if (navigator.canShare(withFile)) {
            sharePromise = navigator.share(withFile);
          }
        } catch (e) {}
      }
      if (!sharePromise) {
        sharePromise = navigator.share({
          title: title,
          text: 'Battle Brother share pack (paste into Habit Board → Import):\n\n' + text
        });
      }
      sharePromise.then(function () {
        flash('Share sheet sent.');
      }).catch(function () {
        copySharePack();
      });
      return;
    }
    copySharePack();
  }

  function importSharePack() {
    var raw = val('importSharePack');
    if (!raw) { flash('Paste a share pack first.'); return; }
    try {
      var pack = JSON.parse(raw);
      if (!pack || pack.type !== 'fc_battle_brother_share' || !Array.isArray(pack.items)) {
        flash('That does not look like a Battle Brother share pack.');
        return;
      }
      var store = loadStore();
      store.brotherPack = {
        name: pack.name || 'Battle Brother',
        importedAt: new Date().toISOString(),
        items: pack.items,
        checks: pack.checks || {}
      };
      saveStore(store);
      setVal('importSharePack', '');
      renderHabitBoard();
      flash('Brother pack imported — his Shared habits are below.');
    } catch (e) {
      flash('Could not parse that pack — check the JSON.');
    }
  }

  function clearBrotherPack() {
    var store = loadStore();
    delete store.brotherPack;
    saveStore(store);
    renderHabitBoard();
    flash('Brother board cleared.');
  }

  function openHabitsShare() {
    setMode('habits');
    setTimeout(function () {
      var sess = window.BBCloud && BBCloud.loadSession();
      var paired = !!(sess && sess.brother && (sess.brother.email || sess.brother.name));
      var section = paired
        ? (el('brotherHabitsCard') || el('pairWhenUnlinked') || el('accountCard'))
        : el('sharePackSection');
      if (section) section.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 60);
  }

  // Confidential comments never live in local memory (older builds stored them; scrub on every read/write).
  function scrubComments(store) {
    if (!store || typeof store !== 'object') return store;
    (store.submissions || []).forEach(function (s) {
      if (s && s.data) delete s.data.confidentialComments;
    });
    if (store.draft && store.draft.data) delete store.draft.data.confidentialComments;
    (store.pendingEmails || []).forEach(function (p) {
      if (p) delete p.confidentialComments;
    });
    return store;
  }

  function loadStore() {
    try {
      return scrubComments(JSON.parse(localStorage.getItem(STORAGE_KEY)) || {});
    } catch (e) {
      return {};
    }
  }

  function saveStore(store) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(scrubComments(store)));
    } catch (e) {}
    scheduleCloudPush();
  }

  var cloudPushTimer = null;
  var cloudUpdatedAt = null;
  var cloudAvailable = false;
  var lastCloudStatusText = '';
  var lastPushedFingerprint = '';
  var lastBrotherFingerprint = '';

  function formatSyncTime(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    return d.toLocaleDateString() + ', ' + d.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' });
  }

  function cloudStateFingerprint() {
    try {
      return JSON.stringify(cloudStatePayload());
    } catch (e) {
      return '';
    }
  }

  function scheduleCloudPush() {
    if (!window.BBCloud) return;
    var sess = BBCloud.loadSession();
    if (!sess || !sess.sessionToken) return;
    clearTimeout(cloudPushTimer);
    cloudPushTimer = setTimeout(function () {
      var fp = cloudStateFingerprint();
      if (fp && fp === lastPushedFingerprint) return;
      pushCloudState(false);
    }, 2500);
  }

  function cloudStatePayload() {
    var store = loadStore();
    return {
      profile: store.profile || {},
      habits: store.habits || { items: [], checks: {} },
      submissions: (store.submissions || []).slice(0, 52),
      brotherPack: store.brotherPack || null,
      myActions: store.myActions || {}
    };
  }

  function mergeHabitChecks(local, remote) {
    var out = {};
    [local, remote].forEach(function (src) {
      if (!src || typeof src !== 'object') return;
      Object.keys(src).forEach(function (k) {
        if (src[k]) out[k] = true;
      });
    });
    return out;
  }

  function mergeHabitItems(localItems, remoteItems) {
    var byId = {};
    (localItems || []).forEach(function (h) {
      if (h && h.id) byId[h.id] = Object.assign({}, h);
    });
    (remoteItems || []).forEach(function (h) {
      if (!h || !h.id) return;
      var prev = byId[h.id];
      if (!prev) {
        byId[h.id] = Object.assign({}, h);
        return;
      }
      byId[h.id] = {
        id: h.id,
        name: h.name || prev.name,
        cadence: h.cadence || prev.cadence,
        shared: typeof h.shared === 'boolean' ? h.shared : prev.shared
      };
    });
    var order = [];
    var seen = {};
    (remoteItems || []).concat(localItems || []).forEach(function (h) {
      if (h && h.id && !seen[h.id] && byId[h.id]) {
        order.push(byId[h.id]);
        seen[h.id] = true;
      }
    });
    return order;
  }

  function mergeSubmissions(localSubs, remoteSubs) {
    var byId = {};
    (localSubs || []).concat(remoteSubs || []).forEach(function (s) {
      if (!s || !s.id) return;
      var prev = byId[s.id];
      if (!prev) {
        byId[s.id] = s;
        return;
      }
      var ta = Date.parse(s.submittedAt || '') || 0;
      var tb = Date.parse(prev.submittedAt || '') || 0;
      byId[s.id] = ta >= tb ? s : prev;
    });
    return Object.keys(byId).map(function (k) { return byId[k]; }).sort(function (a, b) {
      return (Date.parse(b.submittedAt || '') || 0) - (Date.parse(a.submittedAt || '') || 0);
    }).slice(0, 52);
  }

  function mergeCloudState(local, remote) {
    var out = Object.assign({}, local);
    var lp = (local && local.profile) || {};
    var rp = (remote && remote.profile) || {};
    out.profile = { name: rp.name || lp.name };
    var lh = (local && local.habits) || { items: [], checks: {} };
    var rh = (remote && remote.habits) || { items: [], checks: {} };
    var lReset = Date.parse(lh.resetAt || '') || 0;
    var rReset = Date.parse(rh.resetAt || '') || 0;
    var checks;
    if (lReset > rReset) checks = Object.assign({}, lh.checks || {});
    else if (rReset > lReset) checks = Object.assign({}, rh.checks || {});
    else checks = mergeHabitChecks(lh.checks, rh.checks);
    var lBoard = (lh.boardWeek || '');
    var rBoard = (rh.boardWeek || '');
    out.habits = {
      items: mergeHabitItems(lh.items, rh.items),
      checks: checks,
      v: Math.max(lh.v || 0, rh.v || 0),
      resetAt: lReset >= rReset ? (lh.resetAt || rh.resetAt || '') : (rh.resetAt || ''),
      boardWeek: lBoard >= rBoard ? lBoard : rBoard
    };
    out.submissions = mergeSubmissions(local && local.submissions, remote && remote.submissions);
    var lb = local && local.brotherPack;
    var rb = remote && remote.brotherPack;
    if (rb || lb) {
      var rAt = Date.parse((rb && rb.importedAt) || '') || 0;
      var lAt = Date.parse((lb && lb.importedAt) || '') || 0;
      out.brotherPack = rAt >= lAt ? (rb || lb) : (lb || rb);
    }
    if (local && local.pendingEmails) out.pendingEmails = local.pendingEmails;
    if (local && local.draft) out.draft = local.draft;
    out.myActions = mergeMyActions(local && local.myActions, remote && remote.myActions);
    return out;
  }

  function mergeMyActions(localMap, remoteMap) {
    var out = {};
    [1, 2, 3, 4, 5, 6, 7].forEach(function (w) {
      var la = (localMap && localMap[w]) || [];
      var ra = (remoteMap && remoteMap[w]) || [];
      var byKey = {};
      la.concat(ra).forEach(function (row) {
        if (!row || !row.text) return;
        var key = (row.savedAt || '') + '|' + row.text;
        var prev = byKey[key];
        if (!prev) {
          byKey[key] = {
            text: row.text,
            savedAt: row.savedAt || '',
            cycle: row.cycle || 1,
            sealed: !!row.sealed
          };
        }
      });
      out[w] = Object.keys(byKey).map(function (k) { return byKey[k]; }).sort(function (a, b) {
        return (Date.parse(b.savedAt || '') || 0) - (Date.parse(a.savedAt || '') || 0);
      }).slice(0, 12);
    });
    return out;
  }

  function applyCloudState(state, updatedAt) {
    if (!state || typeof state !== 'object') return;
    var store = mergeCloudState(loadStore(), state);
    ensureHabits(store);
    cloudUpdatedAt = updatedAt || cloudUpdatedAt;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(scrubComments(store)));
    } catch (e) {}
    if (store.profile && store.profile.name && !val('reporterName')) {
      setVal('reporterName', store.profile.name);
    }
    renderHistory();
    if (currentMode === 'habits') renderHabitBoard();
    renderMyActionCard();
    if (typeof renderWeekRoll === 'function') renderWeekRoll();
  }

  async function pushCloudState(manual) {
    if (!window.BBCloud) return;
    var sess = BBCloud.loadSession();
    if (!sess || !sess.sessionToken) return;
    setCloudStatus(manual ? 'Syncing…' : '');
    try {
      var r = await BBCloud.pushSync(cloudStatePayload(), cloudUpdatedAt);
      if (r.status === 409 && r.data && r.data.state) {
        applyCloudState(r.data.state, r.data.updatedAt);
        setCloudStatus('Merged with newer cloud copy.');
        if (manual) flash('Merged cloud + local — checks kept from both.');
        try {
          var retry = await BBCloud.pushSync(cloudStatePayload(), cloudUpdatedAt);
          if (retry.ok && retry.data && retry.data.updatedAt) {
            cloudUpdatedAt = retry.data.updatedAt;
            lastPushedFingerprint = cloudStateFingerprint();
            setCloudStatus('Synced · ' + formatSyncTime(cloudUpdatedAt));
          }
        } catch (e2) {}
        return;
      }
      if (r.ok && r.data && r.data.updatedAt) {
        cloudUpdatedAt = r.data.updatedAt;
        lastPushedFingerprint = cloudStateFingerprint();
        setCloudStatus('Synced · ' + formatSyncTime(cloudUpdatedAt));
        if (manual) flash('Synced to cloud.');
        await refreshBrotherFromCloud();
        return;
      }
      if (r.status === 401) {
        await renderAccountUI();
        setCloudStatus('Session expired — sign in again.');
        return;
      }
      setCloudStatus('Sync failed' + (r.data && r.data.error ? ' (' + r.data.error + ')' : '') + '.');
    } catch (e) {
      setCloudStatus('Sync offline — local save still works.');
    }
  }

  async function pullCloudState(manual) {
    if (!window.BBCloud) return;
    var sess = BBCloud.loadSession();
    if (!sess || !sess.sessionToken) return;
    try {
      var r = await BBCloud.pullSync();
      if (r.ok && r.data && r.data.state) {
        applyCloudState(r.data.state, r.data.updatedAt);
        var mergedFp = cloudStateFingerprint();
        var remoteFp = '';
        try {
          remoteFp = JSON.stringify({
            profile: r.data.state.profile || {},
            habits: r.data.state.habits || { items: [], checks: {} },
            submissions: (r.data.state.submissions || []).slice(0, 52),
            brotherPack: r.data.state.brotherPack || null
          });
        } catch (e3) {}
        if (mergedFp && remoteFp && mergedFp !== remoteFp) {
          lastPushedFingerprint = '';
          await pushCloudState(manual);
          setCloudStatus('Merged local + cloud' + (cloudUpdatedAt ? ' · ' + formatSyncTime(cloudUpdatedAt) : ''));
          if (manual) flash('Merged cloud + local — checks kept from both.');
        } else {
          lastPushedFingerprint = mergedFp;
          setCloudStatus('Loaded from cloud' + (cloudUpdatedAt ? ' · ' + formatSyncTime(cloudUpdatedAt) : ''));
          if (manual) flash('Loaded cloud memory.');
        }
      } else if (r.ok && r.data && !r.data.state) {
        // First sign-in — push local up.
        await pushCloudState(manual);
      } else if (r.status === 401) {
        await renderAccountUI();
      }
      await refreshBrotherFromCloud();
    } catch (e) {
      setCloudStatus('Could not reach cloud.');
    }
  }

  async function refreshBrotherFromCloud() {
    if (!window.BBCloud) return;
    var sess = BBCloud.loadSession();
    if (!sess || !sess.sessionToken) return;
    try {
      var r = await BBCloud.fetchBrotherPack();
      if (!r.ok || !r.data) return;
      var store = loadStore();
      if (r.data.pack && r.data.pack.items) {
        var fp = JSON.stringify({
          items: r.data.pack.items,
          checks: r.data.pack.checks || {},
          updatedAt: r.data.updatedAt || '',
        });
        if (fp === lastBrotherFingerprint) return;
        lastBrotherFingerprint = fp;
        store.brotherPack = {
          name: (r.data.brother && (r.data.brother.name || r.data.brother.email)) || r.data.pack.name || 'Battle Brother',
          importedAt: r.data.updatedAt || new Date().toISOString(),
          items: r.data.pack.items,
          checks: r.data.pack.checks || {},
          live: true,
        };
        try { localStorage.setItem(STORAGE_KEY, JSON.stringify(store)); } catch (e) {}
        if (currentMode === 'habits') renderHabitBoard();
      }
    } catch (e) {}
  }

  function setCloudStatus(msg) {
    msg = msg || '';
    if (msg === lastCloudStatusText) return;
    lastCloudStatusText = msg;
    var node = el('cloudStatus');
    if (node) node.textContent = msg;
    var bar = el('memoryBarText');
    if (bar) {
      var sess = window.BBCloud && BBCloud.loadSession();
      bar.textContent = sess && sess.sessionToken
        ? 'Signed in — local + cloud sync.'
        : 'Saved locally — sign in below to sync across devices.';
    }
  }

  function showAuthPanel(panel) {
    ['authSignInPanel', 'authRegisterPanel', 'authResetPanel'].forEach(function (id) {
      var node = el(id);
      if (node) node.hidden = id !== panel;
    });
  }

  async function renderAccountUI() {
    await renderAccountUIInner();
    await renderViews();
  }

  async function renderAccountUIInner() {
    var signedOut = el('accountSignedOut');
    var signedIn = el('accountSignedIn');
    var who = el('accountWho');
    var unlink = el('btnPairUnlink');
    var pairStatus = el('pairStatus');
    var pairWhenUnlinked = el('pairWhenUnlinked');
    var sharePack = el('sharePackSection');
    var hint = el('accountHint');
    if (!window.BBCloud) {
      if (hint) hint.textContent = 'Cloud client missing.';
      return;
    }
    var sess = BBCloud.loadSession();
    if (!sess || !sess.sessionToken) {
      if (signedOut) signedOut.hidden = false;
      if (signedIn) signedIn.hidden = true;
      if (sharePack) sharePack.hidden = false;
      if (hint) hint.textContent = 'Sign in with email + PIN to keep habits on every device. Local save still works offline.';
      setCloudStatus(cloudAvailable ? 'Cloud API reachable — sign in to sync.' : 'Cloud API not deployed yet — local + pack sharing still work.');
      applyWorkspaceLayout(false);
      return;
    }
    if (signedOut) signedOut.hidden = true;
    if (signedIn) signedIn.hidden = false;
    var label = (sess.user && (sess.user.name || sess.user.email)) || 'Captain';
    var paired = !!(sess.brother && (sess.brother.email || sess.brother.name));
    if (paired) {
      label += ' · paired with ' + (sess.brother.name || sess.brother.email);
      if (!val('brotherName') && sess.brother.name) setVal('brotherName', sess.brother.name);
      if (unlink) unlink.hidden = false;
      if (pairWhenUnlinked) pairWhenUnlinked.hidden = true;
      if (pairStatus) pairStatus.textContent = 'Live Shared habits sync with your brother.';
      if (sharePack) sharePack.hidden = true;
    } else {
      if (unlink) unlink.hidden = true;
      if (pairWhenUnlinked) pairWhenUnlinked.hidden = false;
      if (pairStatus) pairStatus.textContent = 'Invite your Battle Brother by email, or accept his code.';
      if (sharePack) sharePack.hidden = false;
    }
    if (sess.armada && sess.armada.name) label += ' · ' + sess.armada.name;
    if (who) who.textContent = label;
    if (hint) hint.textContent = 'Signed in. Habits sync to the cloud; Shared habits appear for your paired brother.';
    var setPinBlock = el('setPinBlock');
    var hasPin = sess.user && sess.user.hasPin;
    if (setPinBlock) setPinBlock.hidden = !!hasPin;
    applyWorkspaceLayout(true);
    setMode(currentMode || 'habits');
  }

  async function handleSignIn() {
    var email = val('authEmail');
    var pin = val('authPin');
    if (!email || !pin) { flash('Enter email and PIN.'); return; }
    var status = el('authStatus');
    if (status) status.textContent = 'Signing in…';
    try {
      var r = await BBCloud.login(email, pin);
      if (!r.ok) {
        var err = (r.data && (r.data.message || r.data.error)) || 'Sign-in failed';
        if (status) status.textContent = err;
        if (r.data && r.data.error === 'no_pin_set') {
          flash('No PIN yet — use magic link once in a browser, then set a PIN.');
        }
        return;
      }
      await BBCloud.me();
      await renderAccountUI();
      await pullCloudState(false);
      if (status) status.textContent = '';
      flash('Signed in.');
    } catch (e) {
      if (status) status.textContent = 'Cloud API unreachable.';
    }
  }

  async function handleRegister() {
    var email = val('authEmailReg') || val('authEmail');
    var pin = val('authPinReg');
    var name = val('authName') || val('reporterName');
    if (!email || !pin) { flash('Enter email and choose a PIN (6+ characters).'); return; }
    if (pin.length < 6) { flash('PIN must be at least 6 characters.'); return; }
    var status = el('authStatus');
    if (status) status.textContent = 'Creating account…';
    try {
      var r = await BBCloud.register(email, pin, name);
      if (!r.ok) {
        if (status) status.textContent = (r.data && (r.data.message || r.data.error)) || 'Could not create account';
        return;
      }
      await BBCloud.me();
      await renderAccountUI();
      await pushCloudState(true);
      if (status) status.textContent = '';
      flash('Account created — signed in.');
      showAuthPanel('authSignInPanel');
    } catch (e) {
      if (status) status.textContent = 'Cloud API unreachable.';
    }
  }

  async function handleRequestResetCode() {
    var email = val('authEmailReset') || val('authEmail');
    if (!email) { flash('Enter your email.'); return; }
    var status = el('authStatus');
    try {
      var r = await BBCloud.requestPinReset(email);
      if (status) status.textContent = (r.data && r.data.message) || 'Reset code sent if account exists.';
      if (r.data && r.data.devResetCode) {
        setVal('authResetCode', r.data.devResetCode);
        flash('Dev reset code filled in (email not configured).');
      }
    } catch (e) {
      if (status) status.textContent = 'Could not reach cloud API.';
    }
  }

  async function handleConfirmReset() {
    var email = val('authEmailReset') || val('authEmail');
    var code = val('authResetCode');
    var pin = val('authPinReset');
    if (!email || !code || !pin) { flash('Email, reset code, and new PIN required.'); return; }
    if (pin.length < 6) { flash('PIN must be at least 6 characters.'); return; }
    var r = await BBCloud.confirmPinReset(email, code, pin);
    if (r.ok) {
      flash('PIN updated — sign in now.');
      showAuthPanel('authSignInPanel');
      setVal('authEmail', email);
      setVal('authPin', '');
    } else {
      flash((r.data && (r.data.message || r.data.error)) || 'Reset failed.');
    }
  }

  async function handleMagicLinkClick() {
    var email = val('authEmail');
    var status = el('authStatus');
    var btn = el('btnMagicLink');
    if (!email) {
      if (status) status.textContent = 'Enter your email above first.';
      flash('Enter your email first.');
      var input = el('authEmail');
      if (input) input.focus();
      return;
    }
    if (!window.BBCloud) {
      if (status) status.textContent = 'Cloud script failed to load. Hard-refresh the page.';
      flash('Cloud script missing — hard-refresh.');
      return;
    }
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'Sending…';
    }
    if (status) status.textContent = 'Contacting cloud…';
    try {
      var r = await BBCloud.requestMagicLink(email);
      if (!r.ok) {
        if (status) status.textContent = 'Could not request link' + (r.data && r.data.error ? ': ' + r.data.error : ' (HTTP ' + r.status + ')');
        flash('Magic link request failed.');
        return;
      }
      if (r.data && r.data.emailed) {
        if (status) status.textContent = 'Check your email for the sign-in link (expires in 20 minutes).';
        flash('Magic link sent — check your inbox.');
        return;
      }
      // Resend secret not loading yet — still give a working sign-in path.
      if (r.data && r.data.devMagicUrl) {
        if (status) {
          status.innerHTML = 'Email send is not wired on the Worker yet (Resend secret). ' +
            '<a href="' + r.data.devMagicUrl + '">Click here to sign in now</a>.';
        }
        flash('Resend not sending yet — use the sign-in link below.');
        return;
      }
      if (status) status.textContent = r.data && r.data.message ? r.data.message : 'Request sent.';
    } catch (e) {
      if (status) {
        status.textContent = 'Could not reach the cloud API from this browser (DNS/network). ' +
          'Try again, or ask Max to confirm bb.usmcmin.com resolves.';
      }
      flash('Cloud API unreachable from this browser.');
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = 'Email magic link';
      }
    }
  }

  async function completeMagicFromUrl() {
    var params = new URLSearchParams(window.location.search);
    var magic = params.get('magic');
    if (!magic || !window.BBCloud) return;
    flash('Signing in…');
    var r = await BBCloud.verifyMagic(magic, val('reporterName'));
    if (r.ok) {
      // Strip magic from URL
      try {
        params.delete('magic');
        var qs = params.toString();
        window.history.replaceState({}, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash);
      } catch (e) {}
      await renderAccountUI();
      await pullCloudState(false);
      flash('Signed in. Cloud sync is on.');
      // Prompt magic-link users to set a PIN for PWA re-login
      if (r.data && r.data.user && !r.data.user.hasPin) {
        setTimeout(function () {
          var pin = window.prompt('Set a PIN (6+ characters) for sign-in on this app — no magic link needed next time:');
          if (pin && pin.length >= 6) {
            BBCloud.setPin(pin).then(function (res) {
              if (res.ok) flash('PIN saved — use email + PIN to sign in.');
            });
          }
        }, 400);
      }
    } else {
      flash('Sign-in link invalid or expired. Request a new one.');
    }
  }

  async function handleInviteFromUrl() {
    var params = new URLSearchParams(window.location.search);
    var invite = params.get('invite');
    if (!invite) return;
    setVal('pairCode', invite);
    setMode('habits');
    var sess = window.BBCloud && BBCloud.loadSession();
    if (sess && sess.sessionToken) {
      var ok = window.confirm('Pair with the Battle Brother who sent this invite code (' + invite + ')? Shared habits will sync both ways.');
      if (!ok) {
        flash('Invite ignored. Code is still in the Accept box if you change your mind.');
        return;
      }
      await handlePairAccept();
    } else {
      flash('Sign in with the invited email, then accept the code.');
    }
  }

  async function handlePairInvite() {
    var email = val('pairEmail');
    if (!email) { flash('Enter your brother\'s email.'); return; }
    var r = await BBCloud.inviteBrother(email);
    var status = el('pairStatus');
    if (r.ok && r.data) {
      if (status) {
        status.textContent = 'Invite code ' + r.data.code + ' — send it to him, or share ' + r.data.acceptUrl;
      }
      flash('Invite created' + (r.data.code ? ': ' + r.data.code : ''));
    } else {
      flash((r.data && r.data.error) || 'Invite failed.');
    }
  }

  async function handlePairAccept() {
    var code = val('pairCode');
    if (!code) { flash('Enter the invite code.'); return; }
    var r = await BBCloud.acceptInvite(code);
    if (r.ok) {
      await BBCloud.me();
      await renderAccountUI();
      await refreshBrotherFromCloud();
      flash('Paired. Shared habits will sync live.');
    } else {
      flash((r.data && r.data.error) || 'Could not accept invite.');
    }
  }

  function themeByWeek(n) {
    return THEMES.find(function (t) { return t.week === n; }) || THEMES[6];
  }

  /** Sunday 00:00 local — start of the Armada theme week (Sun–Sat). */
  function sundayOf(date) {
    var d = new Date(date.getFullYear(), date.getMonth(), date.getDate());
    d.setDate(d.getDate() - d.getDay());
    d.setHours(0, 0, 0, 0);
    return d;
  }

  /**
   * Current Armada week from the calendar (Sun–Sat cycle).
   * Anchored to Sabbath week opening Sun 2026-07-05.
   */
  function calendarWeek(now) {
    var today = now || new Date();
    var thisSun = sundayOf(today);
    var anchor = new Date(ARMADA_ANCHOR.y, ARMADA_ANCHOR.m, ARMADA_ANCHOR.d);
    anchor = sundayOf(anchor);
    var msPerWeek = 7 * 24 * 60 * 60 * 1000;
    // round, not floor: spring-forward shortens one week by 1h and would
    // otherwise report the previous theme after 8 Mar 2027.
    var elapsed = Math.round((thisSun - anchor) / msPerWeek);
    var idx = ((ARMADA_ANCHOR_WEEK - 1) + elapsed) % 7;
    if (idx < 0) idx += 7;
    return idx + 1;
  }

  function weekFromUrl() {
    // Refresh always opens the calendar week. A leftover ?week= from a prior
    // chip tap must not pin the board (that is how Finance survived into Husbanding).
    weekFromOverride = false;
    return calendarWeek();
  }

  function formatWeekRange(now) {
    var days = weekDates(now || new Date());
    var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    function bit(d) { return months[d.getMonth()] + ' ' + d.getDate(); }
    var a = days[0];
    var b = days[6];
    var year = a.getFullYear() === b.getFullYear()
      ? String(b.getFullYear())
      : a.getFullYear() + '–' + b.getFullYear();
    return 'Sun ' + bit(a) + ' – Sat ' + bit(b) + ', ' + year;
  }

  function syncWeekToUrl(week) {
    try {
      var url = new URL(window.location.href);
      var t = themeByWeek(week);
      url.searchParams.set('week', String(week));
      url.searchParams.set('theme', t.key);
      window.history.replaceState({}, '', url.pathname + url.search + url.hash);
    } catch (e) {}
  }

  function el(id) { return document.getElementById(id); }

  function val(id) {
    var node = el(id);
    return node ? (node.value || '').trim() : '';
  }

  function setVal(id, v) {
    var node = el(id);
    if (node) node.value = v || '';
  }

  function flash(msg) {
    var bar = el('bbFlash');
    if (!bar) return;
    bar.textContent = msg;
    bar.hidden = false;
    clearTimeout(flash._t);
    flash._t = setTimeout(function () { bar.hidden = true; }, 3200);
  }

  function readForm() {
    form.reporterName = val('reporterName');
    form.brotherName = val('brotherName');
    form.lastWeekSaca = val('lastWeekSaca');
    form.sacaPassFail = val('sacaPassFail');
    form.thisWeekSaca = val('thisWeekSaca');
    form.battleBrotherCall = val('battleBrotherCall');
    form.threeQuestionsAsked = val('threeQuestionsAsked');
    form.armadaCall = val('armadaCall');
    form.armadaRating = parseInt(val('armadaRating'), 10) || 0;
    form.confidentialComments = val('confidentialComments');
  }

  function writeForm(data) {
    if (!data) return;
    setVal('reporterName', data.reporterName);
    if (data.brotherName || !val('brotherName')) setVal('brotherName', data.brotherName);
    setVal('lastWeekSaca', data.lastWeekSaca);
    setVal('sacaPassFail', data.sacaPassFail);
    setVal('thisWeekSaca', data.thisWeekSaca);
    setVal('battleBrotherCall', data.battleBrotherCall);
    setVal('threeQuestionsAsked', data.threeQuestionsAsked);
    setVal('armadaCall', data.armadaCall);
    setVal('confidentialComments', data.confidentialComments || '');
    setStar(data.armadaRating || 0);
  }

  function formWithoutComments() {
    var copy = Object.assign({}, form);
    delete copy.confidentialComments;
    return copy;
  }

  function saveDraft() {
    if (!formDirty) return;
    readForm();
    var store = loadStore();
    store.draft = {
      week: selectedWeek,
      step: currentStep,
      data: formWithoutComments(),
      updatedAt: new Date().toISOString()
    };
    saveStore(store);
  }

  function hideDraftOffer() {
    var box = el('draftOffer');
    if (box) box.hidden = true;
  }

  function offerCrossWeekDraft(draft) {
    var box = el('draftOffer');
    var text = el('draftOfferText');
    if (!box || !text || !draft) return;
    text.textContent = 'You have an unfinished Week ' + draft.week + ' draft — Load it?';
    box.hidden = false;
  }

  function loadCrossWeekDraft() {
    var store = loadStore();
    var draft = store.draft;
    if (!draft || !draft.data) return;
    selectedWeek = draft.week;
    weekFromOverride = selectedWeek !== calendarWeek();
    writeForm(draft.data);
    if (typeof draft.step === 'number') currentStep = draft.step;
    formDirty = true;
    hideDraftOffer();
    renderWeekPicker();
    updateThemeBanner();
    syncWeekToUrl(selectedWeek);
    showStep(currentStep);
    flash('Loaded Week ' + selectedWeek + ' draft.');
  }

  function restoreProfile() {
    var store = loadStore();
    if (store.profile && store.profile.name && !val('reporterName')) {
      setVal('reporterName', store.profile.name);
    }
    if (store.draft && store.draft.data) {
      if (store.draft.week === selectedWeek) {
        writeForm(store.draft.data);
        if (typeof store.draft.step === 'number') currentStep = store.draft.step;
      } else {
        offerCrossWeekDraft(store.draft);
      }
    }
    prefillLastSaca();
    renderMyActionCard();
  }

  function prevThemeWeek(week) {
    return week <= 1 ? 7 : week - 1;
  }

  function formatActionWhen(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  }

  function latestActionForWeek(store, week) {
    var rows = store && store.myActions && store.myActions[week];
    if (!rows || !rows.length) return null;
    return rows[0];
  }

  function previousCycleAction(store, week) {
    var rows = store && store.myActions && store.myActions[week];
    if (!rows || rows.length < 2) return null;
    return rows[1];
  }

  function setRecallBox(id, text, emptyCopy) {
    var box = el(id);
    if (!box) return;
    if (text) {
      box.textContent = text;
      box.classList.remove('empty');
    } else {
      box.textContent = emptyCopy;
      box.classList.add('empty');
    }
  }

  function renderMyActionCard() {
    var t = themeByWeek(selectedWeek);
    var title = el('myActionTitle');
    var label = el('myActionLabel');
    var hint = el('myActionHint');
    var lastWeekLabel = el('myActionLastWeekLabel');
    var lastCycleLabel = el('myActionLastCycleLabel');
    if (title) title.textContent = 'Your SACA · Week ' + t.week + ' — ' + t.title;
    if (label) {
      label.innerHTML = 'Your Self-Assigned Captain’s Action for ' + t.title + ' week <span class="req">*</span>';
    }
    if (hint) {
      hint.textContent = 'One action for this theme. Tap a week chip to rotate. Last week and the last time you walked ' + t.title + ' stay on the card.';
    }
    var store = loadStore();
    var current = latestActionForWeek(store, selectedWeek);
    var node = el('myActionText');
    if (node && document.activeElement !== node) {
      node.value = current && current.text ? current.text : '';
    }
    var quick = el('quickSacaText');
    if (quick && document.activeElement !== quick) {
      quick.value = current && current.text ? current.text : '';
    }
    var quickHint = el('quickSacaHint');
    if (quickHint) {
      quickHint.textContent = 'Week ' + t.week + ' · ' + t.title + '. Same box as "Your SACA this week" in the form. Saves when you tap away.';
    }
    var prevWeek = prevThemeWeek(selectedWeek);
    var prevTheme = themeByWeek(prevWeek);
    var lastWeek = latestActionForWeek(store, prevWeek);
    if (lastWeekLabel) lastWeekLabel.textContent = 'Last week · Wk ' + prevWeek + ' ' + prevTheme.title;
    setRecallBox(
      'myActionLastWeek',
      lastWeek ? lastWeek.text + (lastWeek.savedAt ? '\n(' + formatActionWhen(lastWeek.savedAt) + ')' : '') : '',
      'No action saved for ' + prevTheme.title + ' week yet.'
    );
    var lastCycle = previousCycleAction(store, selectedWeek);
    if (lastCycleLabel) lastCycleLabel.textContent = 'Last time through ' + t.title;
    setRecallBox(
      'myActionLastCycle',
      lastCycle ? lastCycle.text + (lastCycle.savedAt ? '\n(' + formatActionWhen(lastCycle.savedAt) + ')' : '') : '',
      current ? 'First saved pass through ' + t.title + ' on this device.' : 'First time through ' + t.title + ' on this device.'
    );
  }

  function persistMyAction(text, savedAt, seal) {
    var cleaned = String(text || '').trim();
    var store = loadStore();
    store.myActions = store.myActions || {};
    var rows = (store.myActions[selectedWeek] || []).slice();
    var now = savedAt || new Date().toISOString();
    if (!cleaned) {
      if (rows[0] && !rows[0].sealed) {
        rows.shift();
        store.myActions[selectedWeek] = rows;
        saveStore(store);
      }
      return;
    }
    if (rows[0] && !rows[0].sealed) {
      rows[0].text = cleaned;
      rows[0].savedAt = now;
      if (seal) rows[0].sealed = true;
    } else if (rows[0] && rows[0].text === cleaned) {
      rows[0].savedAt = now;
      if (seal) rows[0].sealed = true;
    } else {
      rows.unshift({ text: cleaned, savedAt: now, cycle: rows.length + 1, sealed: !!seal });
    }
    store.myActions[selectedWeek] = rows.slice(0, 12);
    saveStore(store);
    if (seal) renderMyActionCard();
  }

  function prefillLastSaca() {
    var store = loadStore();
    if (val('lastWeekSaca')) return;
    var subs = store.submissions || [];
    if (!subs.length) return;
    var prev = subs.find(function (s) { return s.week < selectedWeek; }) || subs[0];
    if (prev && prev.data && prev.data.thisWeekSaca) {
      setVal('lastWeekSaca', prev.data.thisWeekSaca);
    }
  }

  function renderWeekPicker() {
    var wrap = el('weekPicker');
    if (!wrap) return;
    var cal = calendarWeek();
    wrap.innerHTML = THEMES.map(function (t) {
      var active = t.week === selectedWeek ? ' active' : '';
      var mark = t.week === cal ? ' <span class="wc-now" title="Current Armada week">· now</span>' : '';
      return '<button type="button" class="week-chip' + active + '" data-week="' + t.week + '" style="--chip-color:' + t.color + '">' +
        '<span class="wc-icon">' + t.icon + '</span>' +
        '<span class="wc-label">Wk ' + t.week + ' · ' + t.title + mark + '</span></button>';
    }).join('');
    wrap.querySelectorAll('.week-chip').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var nextWeek = parseInt(btn.dataset.week, 10);
        if (nextWeek === selectedWeek) return;
        persistMyAction(val('myActionText'));
        var prevWeek = selectedWeek;
        if (formDirty) {
          selectedWeek = prevWeek;
          saveDraft();
        }
        selectedWeek = nextWeek;
        weekFromOverride = selectedWeek !== calendarWeek();
        syncWeekToUrl(selectedWeek);
        renderWeekPicker();
        updateThemeBanner();
        var store = loadStore();
        if (store.draft && store.draft.week === selectedWeek && store.draft.data) {
          writeForm(store.draft.data);
          if (typeof store.draft.step === 'number') currentStep = store.draft.step;
          hideDraftOffer();
          showStep(currentStep);
        } else {
          prefillLastSaca();
          if (store.draft && store.draft.week !== selectedWeek) {
            offerCrossWeekDraft(store.draft);
          } else {
            hideDraftOffer();
          }
        }
        renderMyActionCard();
      });
    });
  }

  function updateThemeBanner() {
    var t = themeByWeek(selectedWeek);
    var banner = el('themeBanner');
    if (banner) {
      banner.style.setProperty('--theme-color', t.color);
      var kicker = weekFromOverride && selectedWeek !== calendarWeek()
        ? 'Armada theme (manual pick)'
        : 'This week&rsquo;s Armada theme';
      banner.innerHTML = '<span class="tb-kicker">' + kicker + '</span>' +
        '<span class="tb-title">' + t.icon + ' Week ' + t.week + ' — ' + t.title + '</span>' +
        '<span class="tb-dates">' + escapeHtml(formatWeekRange()) + '</span>';
    }
    document.title = 'Battle Brother Form · Week ' + t.week + ' ' + t.title + ' — The Family Captain';
    renderMyActionCard();
  }

  function showStep(n) {
    currentStep = Math.max(0, Math.min(STEPS.length - 1, n));
    STEPS.forEach(function (key, i) {
      var sec = el('step-' + key);
      if (sec) sec.classList.toggle('active', i === currentStep);
    });
    var pct = Math.round(((currentStep + 1) / STEPS.length) * 100);
    var fill = el('progressFill');
    var text = el('progressText');
    if (fill) fill.style.width = pct + '%';
    if (text) text.textContent = 'Step ' + (currentStep + 1) + ' of ' + STEPS.length;
    var back = el('btnBack');
    var next = el('btnNext');
    var submit = el('btnSubmit');
    if (back) back.style.visibility = currentStep === 0 ? 'hidden' : 'visible';
    if (next) next.hidden = currentStep === STEPS.length - 1;
    if (submit) submit.hidden = currentStep !== STEPS.length - 1;
    saveDraft();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function validateStep() {
    readForm();
    validateStep.field = '';
    function miss(id, msg) { validateStep.field = id; return msg; }
    if (currentStep === 0) {
      if (!form.reporterName) return miss('reporterName', 'Enter your name (first and last).');
      if (!form.lastWeekSaca) return miss('lastWeekSaca', "What was your Battle Brother's SACA for last week?");
      if (!form.sacaPassFail) return miss('sacaPassFail', 'Did he complete his SACA? (Pass/Fail)');
      if (!form.thisWeekSaca) return miss('thisWeekSaca', "What is your Battle Brother's SACA for this week?");
      if (!val('myActionText')) return miss('myActionText', 'Write your own Self-Assigned Captain\'s Action for this theme week.');
    }
    if (currentStep === 1) {
      if (!form.battleBrotherCall) return miss('battleBrotherCall', 'Did you have your Battle Brother call?');
      if (!form.threeQuestionsAsked) return miss('threeQuestionsAsked', 'Did your Battle Brother ask the required 3 questions?');
    }
    if (currentStep === 2) {
      if (!form.armadaCall) return miss('armadaCall', 'Did you attend your Armada call?');
      if (form.armadaCall === 'Yes' && !form.armadaRating) return miss('armadaRating', 'Rate the Armada call (1–5 stars).');
    }
    if (currentStep === 3 && tfcSubmitEnabled()) {
      if (!form.confidentialComments) return miss('confidentialComments', 'Any additional comments? (required — even a short prayer counts)');
    }
    return '';
  }

  // Validation errors must be visible where the thumb is (POP-1016-BBNEXT):
  // message sits right above the button row, and the missing field is scrolled to and focused.
  function clearStepError() {
    var box = el('bbStepError');
    if (box) { box.hidden = true; box.textContent = ''; }
    document.querySelectorAll('.bb-field-invalid').forEach(function (n) { n.classList.remove('bb-field-invalid'); });
  }

  function showStepError(msg, fieldId) {
    clearStepError();
    var box = el('bbStepError');
    if (box) { box.textContent = msg; box.hidden = false; }
    var target = fieldId === 'armadaRating' ? document.querySelector('.star-btn') : el(fieldId);
    if (target) {
      var wrap = target.closest ? (target.closest('.bb-field') || target) : target;
      wrap.classList.add('bb-field-invalid');
      // Put the message directly under the missing field so both are on screen together.
      if (box && wrap.parentNode) wrap.parentNode.insertBefore(box, wrap.nextSibling);
      try { target.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { target.scrollIntoView(); }
      try { target.focus({ preventScroll: true }); } catch (e) { target.focus(); }
    } else if (box) {
      box.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  function setStar(n) {
    form.armadaRating = n;
    setVal('armadaRating', n ? String(n) : '');
    document.querySelectorAll('.star-btn').forEach(function (btn) {
      var v = parseInt(btn.dataset.value, 10);
      btn.classList.toggle('selected', v <= n);
      btn.setAttribute('aria-pressed', v <= n ? 'true' : 'false');
    });
    var hint = el('ratingHint');
    if (hint) hint.textContent = n ? 'Selected: ' + n + ' / 5' : '';
  }

  function bindStars() {
    document.querySelectorAll('.star-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        setStar(parseInt(btn.dataset.value, 10));
        formDirty = true;
        saveDraft();
      });
    });
    var clear = el('clearRating');
    if (clear) clear.addEventListener('click', function (e) {
      e.preventDefault();
      setStar(0);
      formDirty = true;
      saveDraft();
    });
  }

  function buildPayload() {
    readForm();
    var t = themeByWeek(selectedWeek);
    return {
      _subject: 'Battle Brother Form — Wk ' + t.week + ' ' + t.title + ' — ' + form.reporterName,
      _template: 'table',
      _captcha: 'false',
      submittedAt: new Date().toISOString(),
      week: t.week,
      theme: t.title,
      reporterName: form.reporterName,
      brotherName: form.brotherName,
      lastWeekSaca: form.lastWeekSaca,
      sacaPassFail: form.sacaPassFail,
      thisWeekSaca: form.thisWeekSaca,
      battleBrotherCall: form.battleBrotherCall,
      threeQuestionsAsked: form.threeQuestionsAsked,
      armadaCall: form.armadaCall,
      armadaRating: form.armadaCall === 'Yes' ? form.armadaRating : '',
      armadaRatingLabel: form.armadaCall === 'Yes' ? ratingLabel(form.armadaRating) : '',
      // Confidential comments are deliberately NOT in this copy (they go only to the TFC team's form).
      myAction: val('myActionText')
    };
  }

  function ratingLabel(n) {
    var labels = {
      1: '1 — Wasted Time',
      2: '2 — Surface-Level',
      3: '3 — Solid',
      4: '4 — High Impact',
      5: '5 — Transformational'
    };
    return labels[n] || '';
  }

  function persistSubmission(payload) {
    var store = loadStore();
    store.profile = { name: form.reporterName };
    store.submissions = store.submissions || [];
    var entry = {
      id: editingId || ('bb_' + Date.now()),
      week: selectedWeek,
      theme: themeByWeek(selectedWeek).title,
      submittedAt: payload.submittedAt,
      data: formWithoutComments()
    };
    if (editingId) {
      store.submissions = store.submissions.map(function (s) {
        return s.id === editingId ? entry : s;
      });
    } else {
      store.submissions.unshift(entry);
    }
    store.submissions = store.submissions.slice(0, 52);
    delete store.draft;
    formDirty = false;
    saveStore(store);
    persistMyAction(val('myActionText'), payload.submittedAt, true);
    renderHistory();
    return entry.id;
  }

  function queuePendingEmail(payload) {
    var store = loadStore();
    store.pendingEmails = store.pendingEmails || [];
    var exists = store.pendingEmails.some(function (p) {
      return p && p.submittedAt === payload.submittedAt && p.week === payload.week;
    });
    if (!exists) store.pendingEmails.push(payload);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(store)); } catch (e) {}
  }

  function dequeuePendingEmail(payload) {
    var store = loadStore();
    store.pendingEmails = (store.pendingEmails || []).filter(function (p) {
      return !(p && p.submittedAt === payload.submittedAt && p.week === payload.week);
    });
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(store)); } catch (e) {}
  }

  async function emailPayload(payload) {
    var r = await fetch(FORMSUBMIT_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(payload)
    });
    var data = null;
    try { data = await r.json(); } catch (e) {}
    var failed = !r.ok || (data && (data.success === false || data.success === 'false'));
    if (failed) throw new Error('formsubmit ' + r.status);
    return r;
  }

  function setDoneEmailNote(ok, cloudSaved, tfcState) {
    var note = el('doneEmailNote');
    if (!note) return;
    var parts = [];
    parts.push(ok
      ? 'A copy of your answers was emailed (confidential comments are never in that copy).'
      : 'Saved locally. The email copy failed and will retry.');
    if (cloudSaved) parts.push('Saved to your check-in history.');
    if (tfcState === 'sent') parts.push('Your answers and comments went to the TFC team form.');
    parts.push('Battle Brother / Armada call checks were logged on your Habit Board.');
    note.textContent = parts.join(' ');
    var offsite = el('doneTfcLink');
    if (offsite) offsite.hidden = tfcSubmitEnabled();
  }

  function weekStartYmd() {
    return ymd(sundayOf(new Date()));
  }

  function checkinPayload(payload) {
    return {
      week_start: weekStartYmd(),
      theme: payload.theme,
      my_saca: payload.myAction || '',
      my_last_result: '',
      brother_name: form.brotherName || '',
      brother_last_saca: form.lastWeekSaca,
      brother_pass_fail: form.sacaPassFail,
      brother_saca: form.thisWeekSaca,
      bb_call: form.battleBrotherCall,
      three_q: form.threeQuestionsAsked,
      armada_call: form.armadaCall,
      rating: form.armadaCall === 'Yes' && form.armadaRating ? form.armadaRating : null
    };
  }

  async function saveCheckinToCloud(payload) {
    if (!window.BBCloud || !BBCloud.checkin) return false;
    var sess = BBCloud.loadSession();
    if (!sess || !sess.sessionToken) return false;
    try {
      var r = await BBCloud.checkin(checkinPayload(payload));
      return !!r.ok;
    } catch (e) {
      return false;
    }
  }

  function tfcBody() {
    var p = new URLSearchParams();
    p.append(TFC_ENTRY.name, form.reporterName);
    if (form.brotherName) p.append(TFC_ENTRY.brotherName, form.brotherName);
    p.append(TFC_ENTRY.brotherLastSaca, form.lastWeekSaca);
    p.append(TFC_ENTRY.passFail, form.sacaPassFail);
    p.append(TFC_ENTRY.brotherSaca, form.thisWeekSaca);
    p.append(TFC_ENTRY.bbCall, form.battleBrotherCall);
    p.append(TFC_ENTRY.threeQ, form.threeQuestionsAsked);
    p.append(TFC_ENTRY.armadaCall, form.armadaCall);
    if (form.armadaCall === 'Yes' && form.armadaRating) p.append(TFC_ENTRY.rating, String(form.armadaRating));
    if (form.confidentialComments) p.append(TFC_ENTRY.comments, form.confidentialComments);
    p.append('pageHistory', '0,1,2,3,4');
    return p.toString();
  }

  async function sendTfcCopy(body) {
    try {
      await fetch(tfcPostUrl(), {
        method: 'POST',
        mode: 'no-cors',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: body
      });
      return true; // an opaque response counts as sent
    } catch (e) {
      return false;
    }
  }

  function showTfcRetry(show) {
    var box = el('tfcRetry');
    if (box) box.hidden = !show;
  }

  async function retryTfcCopy() {
    if (!tfcRetryBody) { showTfcRetry(false); return; }
    var btn = el('btnTfcRetry');
    if (btn) btn.disabled = true;
    var ok = await sendTfcCopy(tfcRetryBody);
    if (btn) btn.disabled = false;
    if (ok) {
      tfcRetryBody = null;
      showTfcRetry(false);
      flash('Sent to the TFC team form.');
    } else {
      flash('Still could not reach the TFC form. Check your connection and tap retry again.');
    }
  }

  async function retryPendingEmails() {
    var store = loadStore();
    var queue = (store.pendingEmails || []).slice();
    if (!queue.length) return;
    for (var i = 0; i < queue.length; i++) {
      try {
        await emailPayload(queue[i]);
        dequeuePendingEmail(queue[i]);
      } catch (e) {}
    }
  }

  async function submitForm() {
    var err = validateStep();
    if (err) { showStepError(err, validateStep.field); return; }
    clearStepError();
    var payload = buildPayload();
    var tfcState = 'off';
    var tfcSending = null;
    if (tfcSubmitEnabled()) {
      var body = tfcBody();
      tfcSending = sendTfcCopy(body).then(function (ok) {
        tfcState = ok ? 'sent' : 'failed';
        tfcRetryBody = ok ? null : body;
        showTfcRetry(!ok);
      });
    }
    // Comments leave the page now; clear the box so they are not kept anywhere.
    setVal('confidentialComments', '');
    form.confidentialComments = '';
    persistSubmission(payload);
    syncHabitsFromSubmission(payload);
    justSubmitted = true;
    var cloudSaving = saveCheckinToCloud(payload);
    await retryPendingEmails();
    el('formShell').hidden = true;
    el('doneShell').hidden = false;
    el('doneWeek').textContent = 'Week ' + payload.week + ' · ' + payload.theme;
    el('doneName').textContent = payload.reporterName;
    var emailed = false;
    try {
      await emailPayload(payload);
      emailed = true;
      dequeuePendingEmail(payload);
    } catch (e) {
      queuePendingEmail(payload);
    }
    var cloudSaved = await cloudSaving;
    if (tfcSending) await tfcSending;
    setDoneEmailNote(emailed, cloudSaved, tfcState);
    if (!emailed) flash('Saved locally — the email copy failed and will retry.');
    window.scrollTo(0, 0);
  }

  function renderHistory() {
    var list = el('historyList');
    var wrap = el('historyPanel');
    if (!list || !wrap) return;
    var store = loadStore();
    var subs = store.submissions || [];
    if (!subs.length) {
      wrap.hidden = true;
      return;
    }
    wrap.hidden = false;
    list.innerHTML = subs.slice(0, 12).map(function (s) {
      var d = new Date(s.submittedAt);
      var when = d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
      return '<div class="hist-row">' +
        '<div><strong>Wk ' + s.week + ' · ' + escapeHtml(s.theme) + '</strong><br><span class="hist-meta">' + when + ' — ' + escapeHtml((s.data && s.data.reporterName) || '') + '</span></div>' +
        '<button type="button" class="hist-edit" data-id="' + s.id + '">Edit</button></div>';
    }).join('');
    list.querySelectorAll('.hist-edit').forEach(function (btn) {
      btn.addEventListener('click', function () { loadSubmission(btn.dataset.id); });
    });
  }

  function loadSubmission(id) {
    var store = loadStore();
    var hit = (store.submissions || []).find(function (s) { return s.id === id; });
    if (!hit) return;
    editingId = id;
    justSubmitted = false;
    selectedWeek = hit.week;
    writeForm(hit.data);
    renderWeekPicker();
    updateThemeBanner();
    renderMyActionCard();
    el('formShell').hidden = false;
    el('doneShell').hidden = true;
    showStep(0);
    flash('Loaded submission for editing.');
  }

  function resetForm() {
    editingId = null;
    form = {
      reporterName: val('reporterName'),
      brotherName: val('brotherName'),
      lastWeekSaca: '',
      sacaPassFail: '',
      thisWeekSaca: '',
      battleBrotherCall: '',
      threeQuestionsAsked: '',
      armadaCall: '',
      armadaRating: 0,
      confidentialComments: ''
    };
    writeForm(form);
    prefillLastSaca();
    renderMyActionCard();
    formDirty = false;
    justSubmitted = false;
    el('formShell').hidden = false;
    el('doneShell').hidden = true;
    showStep(0);
  }

  function bindInputs() {
    ['reporterName', 'brotherName', 'lastWeekSaca', 'sacaPassFail', 'thisWeekSaca',
      'battleBrotherCall', 'threeQuestionsAsked', 'armadaCall', 'confidentialComments', 'myActionText'
    ].forEach(function (id) {
      var node = el(id);
      if (!node) return;
      node.addEventListener('input', function () {
        formDirty = true;
        saveDraft();
        if (id === 'myActionText') {
          persistMyAction(val('myActionText'));
          var quick = el('quickSacaText');
          if (quick && document.activeElement !== quick) quick.value = node.value;
        }
      });
      node.addEventListener('change', function () {
        formDirty = true;
        saveDraft();
        if (id === 'myActionText') persistMyAction(val('myActionText'));
      });
      if (id === 'myActionText') node.addEventListener('blur', function () {
        persistMyAction(val('myActionText'));
        renderMyActionCard();
      });
      if (id === 'reporterName') node.addEventListener('blur', function () {
        var store = loadStore();
        store.profile = { name: val('reporterName') };
        saveStore(store);
      });
    });
  }

  function downloadHabitMemory() {
    var store = ensureHabits(loadStore());
    var blob = new Blob([JSON.stringify({
      type: 'fc_battle_brother_habit_memory',
      exportedAt: new Date().toISOString(),
      boardWeek: store.habits.boardWeek || '',
      items: store.habits.items,
      checks: store.habits.checks
    }, null, 2)], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'battle-brother-habits-' + ymd(new Date()) + '.json';
    a.click();
    URL.revokeObjectURL(a.href);
    flash('Habit checks downloaded. Nothing was cleared.');
  }

  function resetHabitBoard() {
    if (!window.confirm('Reset the habit board? Download first if you want a copy. This clears the checks.')) return;
    var store = ensureHabits(loadStore());
    store.habits.checks = {};
    store.habits.resetAt = new Date().toISOString();
    store.habits.boardWeek = ymd(sundayOf(new Date()));
    saveStore(store);
    renderHabitBoard();
    renderWeekRoll();
    flash('Board reset. Older checks are gone.');
  }

  function renderWeekRoll() {
    var bar = el('weekRoll');
    if (!bar) return;
    var store = ensureHabits(loadStore());
    var sun = ymd(sundayOf(new Date()));
    if (!store.habits.boardWeek) {
      store.habits.boardWeek = sun;
      saveStore(store);
    }
    if (store.habits.boardWeek >= sun) {
      bar.hidden = true;
      bar.innerHTML = '';
      return;
    }
    bar.hidden = false;
    bar.innerHTML = '<p>New week. Checks from the last board stay until you reset. Download a copy, or start fresh.</p>' +
      '<div class="btn-row">' +
      '<button type="button" class="btn-primary" id="btnDownloadHabits">Download checks</button>' +
      '<button type="button" class="btn-ghost" id="btnResetHabits">Reset board</button>' +
      '</div>';
    var dl = el('btnDownloadHabits');
    var rs = el('btnResetHabits');
    if (dl) dl.addEventListener('click', downloadHabitMemory);
    if (rs) rs.addEventListener('click', resetHabitBoard);
  }

  // ---------------------------------------------------------------------------
  // v2 (POP-1210-BBV2): quick SACA, armada board, check-in history, Google sign-in
  // ---------------------------------------------------------------------------

  function bindQuickSaca() {
    var quick = el('quickSacaText');
    if (!quick) return;
    quick.addEventListener('input', function () {
      var main = el('myActionText');
      if (main) main.value = quick.value;
    });
    quick.addEventListener('blur', function () {
      var text = String(quick.value || '').trim();
      var main = el('myActionText');
      if (main) main.value = text;
      persistMyAction(text);
      renderMyActionCard();
      var status = el('quickSacaStatus');
      if (status) {
        status.textContent = text ? 'Saved for this week.' : '';
        setTimeout(function () { if (status) status.textContent = ''; }, 2500);
      }
    });
  }

  function initViewMode() {
    var params = new URLSearchParams(window.location.search);
    var mode = (params.get('mode') || '').toLowerCase();
    if (mode !== 'board' && mode !== 'history') return;
    viewMode = mode;
    document.body.classList.add('bb-view', 'bb-view-' + mode);
    var board = el('boardView');
    var hist = el('historyView');
    if (board) board.hidden = mode !== 'board';
    if (hist) hist.hidden = mode !== 'history';
    var links = document.querySelectorAll('.bb-views a[data-view]');
    Array.prototype.forEach.call(links, function (a) {
      if (a.getAttribute('data-view') === mode) a.classList.add('active');
    });
  }

  function signedInSession() {
    if (!window.BBCloud) return null;
    var sess = BBCloud.loadSession();
    return sess && sess.sessionToken ? sess : null;
  }

  async function renderViews() {
    if (viewMode === 'board') await renderBoard();
    else if (viewMode === 'history') await renderCloudHistory();
  }

  function viewMessage(node, text) {
    if (!node) return;
    node.innerHTML = '<p class="bb-hint">' + escapeHtml(text) + '</p>';
  }

  function fmtWhen(iso) {
    if (!iso) return '';
    try {
      return new Date(iso).toLocaleString([], { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    } catch (e) {
      return iso;
    }
  }

  async function renderBoard() {
    var body = el('boardBody');
    var title = el('boardTitle');
    var sharing = el('sharingCard');
    if (sharing) sharing.hidden = true;
    if (!body) return;
    if (!signedInSession()) {
      viewMessage(body, 'Sign in below to see your armada board.');
      return;
    }
    viewMessage(body, 'Loading the board…');
    var r;
    try { r = await BBCloud.armadaBoard(); } catch (e) { viewMessage(body, 'Could not reach the server. Try again in a minute.'); return; }
    if (r.status === 401) { viewMessage(body, 'Your session ended. Sign in below.'); return; }
    if (r.status === 403) { viewMessage(body, (r.data && r.data.message) || NOT_MEMBER_MSG); return; }
    if (!r.ok || !r.data) { viewMessage(body, 'Could not load the board.'); return; }
    var d = r.data;
    if (title) title.textContent = (d.armada && d.armada.name ? d.armada.name : 'Armada') + ' — this week';
    var members = d.members || [];
    var done = members.filter(function (m) { return m.hasCheckin; }).length;
    var html = '<p class="bb-hint">Week of ' + escapeHtml(d.weekStart || '') + ' · ' + done + ' of ' + members.length + ' checked in.</p>';
    if (!members.length) html += '<p class="bb-hint">No one on the list yet.</p>';
    members.forEach(function (m) {
      var status = m.hasCheckin ? 'Checked in ' + fmtWhen(m.submittedAt) : (m.signedIn ? 'Not checked in yet' : 'Has not signed in yet');
      html += '<div class="hist-row board-row' + (m.hasCheckin ? ' board-done' : '') + '">'
        + '<div><strong>' + escapeHtml(m.name) + (m.me ? ' (you)' : '') + '</strong>'
        + (m.role === 'owner' ? ' <span class="board-tag">record keeper</span>' : '')
        + '<div class="hist-meta">' + escapeHtml(status) + '</div>'
        + (m.mySaca ? '<div class="board-saca">SACA: ' + escapeHtml(m.mySaca) + '</div>' : '')
        + '</div></div>';
    });
    body.innerHTML = html;
    if (d.armada && d.armada.role === 'owner') await renderSharing();
  }

  async function renderSharing() {
    var card = el('sharingCard');
    var list = el('sharingList');
    if (!card || !list) return;
    var r;
    try { r = await BBCloud.allowlistGet(); } catch (e) { return; }
    if (!r.ok || !r.data) { card.hidden = true; return; }
    card.hidden = false;
    drawSharingList(r.data.entries || []);
  }

  function drawSharingList(entries) {
    var list = el('sharingList');
    if (!list) return;
    var html = '';
    entries.forEach(function (e) {
      html += '<div class="hist-row"><div><strong>' + escapeHtml(e.name || e.email) + '</strong>'
        + (e.role === 'owner' ? ' <span class="board-tag">record keeper</span>' : '')
        + '<div class="hist-meta">' + escapeHtml(e.email) + (e.signedIn ? '' : ' · not signed in yet') + '</div></div>'
        + '<button type="button" class="btn-ghost share-remove" data-email="' + escapeHtml(e.email) + '">Remove</button></div>';
    });
    list.innerHTML = html || '<p class="bb-hint">The list is empty.</p>';
    Array.prototype.forEach.call(list.querySelectorAll('.share-remove'), function (btn) {
      btn.addEventListener('click', function () { removeShare(btn.getAttribute('data-email')); });
    });
  }

  function shareError(r) {
    var d = r && r.data ? r.data : {};
    if (d.message) return d.message;
    if (d.error === 'invalid_email') return 'That email does not look right.';
    if (d.error === 'not_on_list') return 'That email is not on the list.';
    if (d.error === 'owner_only') return "Only the armada's record keeper can change the list.";
    return 'Could not update the list.';
  }

  async function addShare() {
    var email = val('shareEmail');
    if (!email) { flash('Enter an email to add.'); return; }
    var btn = el('btnShareAdd');
    if (btn) btn.disabled = true;
    var r;
    try { r = await BBCloud.allowlistAdd(email, 'member'); } catch (e) { r = null; }
    if (btn) btn.disabled = false;
    if (r && r.ok) {
      setVal('shareEmail', '');
      flash('Added. He can sign in with that email now.');
      await renderBoard();
    } else {
      flash(r ? shareError(r) : 'Could not reach the server.');
    }
  }

  async function removeShare(email) {
    if (!email) return;
    if (!window.confirm('Remove ' + email + ' from the armada list? He will lose access to the board right away.')) return;
    var r;
    try { r = await BBCloud.allowlistRemove(email); } catch (e) { r = null; }
    if (r && r.ok) {
      flash('Removed.');
      await renderBoard();
    } else {
      flash(r ? shareError(r) : 'Could not reach the server.');
    }
  }

  var HISTORY_COLS = [
    ['week_start', 'Week of'], ['theme', 'Theme'], ['my_saca', 'My SACA'], ['brother_name', 'Battle Brother'],
    ['brother_last_saca', "Brother's last SACA"], ['brother_pass_fail', 'Pass/Fail'], ['brother_saca', "Brother's SACA"],
    ['bb_call', 'Battle Brother call'], ['three_q', '3 questions'], ['armada_call', 'Armada call'], ['rating', 'Armada rating'],
    ['submitted_at', 'Submitted']
  ];

  async function renderCloudHistory() {
    var rowsNode = el('historyRows');
    if (!rowsNode) return;
    if (!signedInSession()) {
      viewMessage(rowsNode, 'Sign in below to see your saved check-ins.');
      return;
    }
    viewMessage(rowsNode, 'Loading your check-ins…');
    var r;
    try { r = await BBCloud.listCheckins(); } catch (e) { viewMessage(rowsNode, 'Could not reach the server.'); return; }
    if (r.status === 401) { viewMessage(rowsNode, 'Your session ended. Sign in below.'); return; }
    if (r.status === 403) { viewMessage(rowsNode, (r.data && r.data.message) || NOT_MEMBER_MSG); return; }
    if (!r.ok || !r.data) { viewMessage(rowsNode, 'Could not load your check-ins.'); return; }
    cloudHistoryRows = r.data.checkins || [];
    var sel = el('historyTheme');
    if (sel) {
      var keep = sel.value;
      var themes = [];
      cloudHistoryRows.forEach(function (c) { if (c.theme && themes.indexOf(c.theme) < 0) themes.push(c.theme); });
      sel.innerHTML = '<option value="">All themes</option>' + themes.map(function (t) {
        return '<option value="' + escapeHtml(t) + '">' + escapeHtml(t) + '</option>';
      }).join('');
      sel.value = themes.indexOf(keep) >= 0 ? keep : '';
    }
    drawCloudHistory();
  }

  function filteredHistory() {
    var theme = val('historyTheme');
    return cloudHistoryRows.filter(function (c) { return !theme || c.theme === theme; });
  }

  function drawCloudHistory() {
    var rowsNode = el('historyRows');
    if (!rowsNode) return;
    var rows = filteredHistory();
    if (!rows.length) { viewMessage(rowsNode, 'No check-ins saved yet. Submit one from the check-in page while signed in.'); return; }
    rowsNode.innerHTML = rows.map(function (c) {
      var lines = [];
      if (c.my_saca) lines.push('My SACA: ' + c.my_saca);
      if (c.brother_name || c.brother_saca) lines.push('Brother' + (c.brother_name ? ' (' + c.brother_name + ')' : '') + ': ' + (c.brother_saca || '—') + (c.brother_pass_fail ? ' · last week ' + c.brother_pass_fail : ''));
      lines.push('BB call: ' + (c.bb_call || '—') + ' · 3 questions: ' + (c.three_q || '—') + ' · Armada call: ' + (c.armada_call || '—') + (c.rating ? ' (' + c.rating + '/5)' : ''));
      return '<div class="hist-row"><div><strong>Week of ' + escapeHtml(c.week_start) + '</strong> · ' + escapeHtml(c.theme || '')
        + lines.map(function (l) { return '<div class="hist-meta">' + escapeHtml(l) + '</div>'; }).join('')
        + '</div></div>';
    }).join('');
  }

  function csvCell(v) {
    var s = v === null || v === undefined ? '' : String(v);
    if (/^[=+\-@]/.test(s)) s = "'" + s; // keep spreadsheets from running cell text as a formula
    return '"' + s.replace(/"/g, '""') + '"';
  }

  function downloadHistoryCsv() {
    var rows = filteredHistory();
    if (!rows.length) { flash('Nothing to download yet.'); return; }
    var lines = [HISTORY_COLS.map(function (c) { return csvCell(c[1]); }).join(',')];
    rows.forEach(function (r) {
      lines.push(HISTORY_COLS.map(function (c) { return csvCell(r[c[0]]); }).join(','));
    });
    var blob = new Blob([lines.join('\r\n') + '\r\n'], { type: 'text/csv' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'battle-brother-checkins.csv';
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  }

  function googleClientId() {
    return String(window.BB_GOOGLE_CLIENT_ID || '').trim();
  }

  function initGoogleSignIn() {
    var clientId = googleClientId();
    var wrap = el('googleSignInWrap');
    if (!clientId || !wrap) return;
    var s = document.createElement('script');
    s.src = 'https://accounts.google.com/gsi/client';
    s.async = true;
    s.defer = true;
    s.onload = function () {
      if (!window.google || !google.accounts || !google.accounts.id) return;
      google.accounts.id.initialize({ client_id: clientId, callback: handleGoogleCredential });
      google.accounts.id.renderButton(el('googleSignInBtn'), { theme: 'outline', size: 'large', text: 'signin_with' });
      wrap.hidden = false;
    };
    document.head.appendChild(s);
  }

  async function handleGoogleCredential(resp) {
    var status = el('authStatus');
    if (!resp || !resp.credential) return;
    if (status) status.textContent = 'Signing in with Google…';
    try {
      var r = await BBCloud.googleSignIn(resp.credential);
      if (!r.ok) {
        if (status) status.textContent = (r.data && (r.data.message || r.data.error)) || 'Google sign-in failed.';
        return;
      }
      await BBCloud.me();
      await renderAccountUI();
      await pullCloudState(false);
      if (status) status.textContent = '';
      flash('Signed in.');
    } catch (e) {
      if (status) status.textContent = 'Cloud API unreachable.';
    }
  }

  function applyCommentsGate() {
    var on = tfcSubmitEnabled();
    var inline = el('commentsInline');
    var offsite = el('commentsOffsite');
    if (inline) inline.hidden = !on;
    if (offsite) offsite.hidden = on;
  }

  function init() {
    selectedWeek = weekFromUrl();
    syncWeekToUrl(selectedWeek);
    renderWeekPicker();
    updateThemeBanner();
    renderWeekRoll();
    restoreProfile();
    initViewMode();
    applyCommentsGate();
    bindStars();
    bindInputs();
    bindQuickSaca();
    initGoogleSignIn();
    if (el('btnShareAdd')) el('btnShareAdd').addEventListener('click', addShare);
    if (el('shareEmail')) el('shareEmail').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); addShare(); }
    });
    if (el('historyTheme')) el('historyTheme').addEventListener('change', drawCloudHistory);
    if (el('btnHistoryCsv')) el('btnHistoryCsv').addEventListener('click', downloadHistoryCsv);
    if (el('btnTfcRetry')) el('btnTfcRetry').addEventListener('click', retryTfcCopy);
    ensureHabits(loadStore());
    renderHistory();
    showStep(currentStep);
    retryPendingEmails();

    el('modeForm').addEventListener('click', function () { setMode('form'); });
    el('modeHabits').addEventListener('click', function () { setMode('habits'); });
    var stackMq = null;
    try { stackMq = window.matchMedia('(max-width: 900px)'); } catch (e) {}
    var onStackChange = function () {
      if (document.body.classList.contains('bb-split') && !justSubmitted) setMode(currentMode);
    };
    if (stackMq && stackMq.addEventListener) stackMq.addEventListener('change', onStackChange);
    else if (stackMq && stackMq.addListener) stackMq.addListener(onStackChange);
    else window.addEventListener('resize', onStackChange);
    el('btnAddHabit').addEventListener('click', addHabit);
    el('newHabitName').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); addHabit(); }
    });
    el('btnCopySharePack').addEventListener('click', copySharePack);
    el('btnDownloadSharePack').addEventListener('click', downloadSharePack);
    el('btnNativeSharePack').addEventListener('click', nativeSharePack);
    el('btnImportSharePack').addEventListener('click', importSharePack);
    el('btnClearBrotherPack').addEventListener('click', clearBrotherPack);
    var goHabits = el('btnGoHabits');
    if (goHabits) goHabits.addEventListener('click', openHabitsShare);

    el('btnNext').addEventListener('click', function () {
      var err = validateStep();
      if (err) { showStepError(err, validateStep.field); return; }
      clearStepError();
      showStep(currentStep + 1);
    });
    el('btnBack').addEventListener('click', function () { clearStepError(); showStep(currentStep - 1); });
    el('formShell').addEventListener('input', function (ev) {
      var f = ev.target && ev.target.closest && ev.target.closest('.bb-field-invalid');
      if (f) clearStepError();
    });
    el('formShell').addEventListener('change', function (ev) {
      var f = ev.target && ev.target.closest && ev.target.closest('.bb-field-invalid');
      if (f) clearStepError();
    });
    el('btnSubmit').addEventListener('click', submitForm);
    el('btnAnother').addEventListener('click', resetForm);
    el('btnClearDraft').addEventListener('click', function () {
      var store = loadStore();
      delete store.draft;
      saveStore(store);
      formDirty = false;
      hideDraftOffer();
      resetForm();
      flash('Draft cleared.');
    });
    if (el('btnLoadDraft')) el('btnLoadDraft').addEventListener('click', loadCrossWeekDraft);
    if (el('btnKeepWeek')) el('btnKeepWeek').addEventListener('click', hideDraftOffer);
    el('btnExport').addEventListener('click', function () {
      var blob = new Blob([JSON.stringify(loadStore(), null, 2)], { type: 'application/json' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'battle-brother-memory.json';
      a.click();
      URL.revokeObjectURL(a.href);
    });

    var params = new URLSearchParams(window.location.search);
    var mode = (params.get('mode') || '').toLowerCase();
    if (viewMode) { /* board / history views: leave the check-in tabs alone */ }
    else if (params.get('share') === '1' || mode === 'share') openHabitsShare();
    else if (mode === 'form') setMode('form');
    else setMode('habits');

    // Cloud account wiring
    if (el('btnSignIn')) el('btnSignIn').addEventListener('click', handleSignIn);
    if (el('btnRegister')) el('btnRegister').addEventListener('click', handleRegister);
    if (el('btnShowRegister')) el('btnShowRegister').addEventListener('click', function () { showAuthPanel('authRegisterPanel'); });
    if (el('btnShowSignIn')) el('btnShowSignIn').addEventListener('click', function () { showAuthPanel('authSignInPanel'); });
    if (el('btnShowReset')) el('btnShowReset').addEventListener('click', function () { showAuthPanel('authResetPanel'); });
    if (el('btnResetBack')) el('btnResetBack').addEventListener('click', function () { showAuthPanel('authSignInPanel'); });
    if (el('btnRequestResetCode')) el('btnRequestResetCode').addEventListener('click', handleRequestResetCode);
    if (el('btnConfirmReset')) el('btnConfirmReset').addEventListener('click', handleConfirmReset);
    if (el('btnSetPin')) el('btnSetPin').addEventListener('click', async function () {
      var pin = val('authPinNew');
      if (!pin || pin.length < 6) { flash('PIN must be at least 6 characters.'); return; }
      var r = await BBCloud.setPin(pin);
      if (r.ok) {
        await BBCloud.me();
        setVal('authPinNew', '');
        await renderAccountUI();
        flash('PIN saved — use email + PIN next time.');
      } else {
        flash((r.data && r.data.error) || 'Could not save PIN.');
      }
    });
    if (el('authPin')) el('authPin').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); handleSignIn(); }
    });
    if (el('btnMagicLink')) el('btnMagicLink').addEventListener('click', handleMagicLinkClick);
    if (el('btnLogout')) el('btnLogout').addEventListener('click', async function () {
      await BBCloud.logout();
      await renderAccountUI();
      flash('Signed out. Local memory stays on this device.');
    });
    if (el('btnSyncNow')) el('btnSyncNow').addEventListener('click', async function () {
      await pushCloudState(true);
      await pullCloudState(false);
    });
    if (el('btnPairInvite')) el('btnPairInvite').addEventListener('click', handlePairInvite);
    if (el('btnPairAccept')) el('btnPairAccept').addEventListener('click', handlePairAccept);
    if (el('btnPairUnlink')) el('btnPairUnlink').addEventListener('click', async function () {
      await BBCloud.unlinkBrother();
      await BBCloud.me();
      await renderAccountUI();
      flash('Unlinked.');
    });

    (async function bootCloud() {
      if (!window.BBCloud) return;
      cloudAvailable = await BBCloud.health();
      if (BBCloud.loadSession()) {
        var me = await BBCloud.me();
        if (me.status === 401) BBCloud.saveSession(null);
      }
      await renderAccountUI();
      await completeMagicFromUrl();
      if (BBCloud.loadSession()) await pullCloudState(false);
      await handleInviteFromUrl();
    })();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
