/**
 * Battle Brother: "Send to my brother" note.
 *
 * Opens a short note the man can edit, then hands ONLY that text to the phone's own share menu.
 * He picks the app (Signal, Messages...) and the person, and he taps Send there himself.
 *
 * Privacy: this file makes no network calls and saves nothing. It reads one thing from the saved
 * form, whether this week's check-in is already in, so the starter note is true. No habit, SACA,
 * name or pass/fail is ever put in the note.
 *
 * Use: <div data-bb-note="board"></div> or <div data-bb-note="done"></div>, then load this file.
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'fc_battle_brother_v1';
  var NOTE_DONE = 'My Battle Brother check-in is in for this week. Can you talk tonight?';
  var NOTE_OPEN = 'Checking in, brother. Can you talk tonight?';
  var count = 0;

  // Read-only. True when a check-in was submitted since Sunday on this phone.
  function checkinIsIn() {
    try {
      var store = JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
      var now = new Date();
      var sunday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - now.getDay());
      return (store.submissions || []).some(function (s) {
        return s && s.submittedAt && new Date(s.submittedAt) >= sunday;
      });
    } catch (e) {
      return false;
    }
  }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function button(className, text) {
    var b = make('button', className, text);
    b.type = 'button';
    return b;
  }

  function mount(host) {
    if (host.getAttribute('data-bb-note-ready')) return;
    host.setAttribute('data-bb-note-ready', '1');
    count += 1;
    var id = 'bbNoteText' + count;
    var canShare = typeof navigator.share === 'function';

    var open = button('bb-note-main', 'Send to my brother');
    open.setAttribute('aria-expanded', 'false');

    var panel = make('div', 'bb-note-panel');
    panel.hidden = true;
    var label = make('label', '', 'Your note');
    label.htmlFor = id;
    var text = make('textarea');
    text.id = id;
    text.rows = 3;
    text.maxLength = 1000;
    var hint = make('p', 'bb-hint', 'Only these words are sent. Nothing from your board or check-in is added.');
    var row = make('div', 'bb-note-row');
    var send = button('bb-note-main', 'Choose Signal');
    send.hidden = !canShare;
    var copy = button(canShare ? 'bb-note-plain' : 'bb-note-main', 'Copy note');
    var close = button('bb-note-plain', 'Close');
    var status = make('p', 'bb-note-status');
    status.setAttribute('role', 'status');

    row.appendChild(send);
    row.appendChild(copy);
    row.appendChild(close);
    [label, text, hint, row, status].forEach(function (n) { panel.appendChild(n); });
    host.appendChild(open);
    host.appendChild(panel);

    if (canShare) {
      hint.appendChild(document.createTextNode(' In the menu that opens, tap Signal, pick your brother, then tap Send.'));
    } else {
      hint.appendChild(document.createTextNode(' Copy the note, then paste it to your brother in Signal.'));
    }

    function show(on) {
      panel.hidden = !on;
      open.hidden = on;
      open.setAttribute('aria-expanded', on ? 'true' : 'false');
      status.textContent = '';
    }

    function note() {
      var value = text.value.trim();
      if (!value) {
        status.textContent = 'Write a few words first.';
        text.focus();
      }
      return value;
    }

    function selectText() {
      text.focus();
      text.setSelectionRange(0, text.value.length);
      status.textContent = 'Your note is selected. Copy it, then paste it in Signal.';
    }

    open.addEventListener('click', function () {
      var done = host.getAttribute('data-bb-note') === 'done' || checkinIsIn();
      text.value = done ? NOTE_DONE : NOTE_OPEN;
      show(true);
      send.hidden ? copy.focus() : send.focus();
    });

    close.addEventListener('click', function () {
      show(false);
      open.focus();
    });

    send.addEventListener('click', function () {
      var value = note();
      if (!value) return;
      status.textContent = '';
      var sharing;
      try {
        // Text only: no title, link or file, so nothing else can ride along.
        sharing = navigator.share({ text: value });
      } catch (e) {
        sharing = Promise.reject(e);
      }
      sharing.then(function () {
        // The phone doesn't say whether the message was sent, so don't claim it was.
        status.textContent = 'Check Signal to see that your note went.';
      }).catch(function (e) {
        if (e && e.name === 'AbortError') {
          status.textContent = 'You closed the menu. Your note is still here.';
        } else {
          status.textContent = 'The menu did not open. Tap Copy note and paste it in Signal.';
        }
      });
    });

    copy.addEventListener('click', function () {
      var value = note();
      if (!value) return;
      if (!navigator.clipboard || !navigator.clipboard.writeText) { selectText(); return; }
      navigator.clipboard.writeText(value).then(function () {
        status.textContent = 'Copied. Paste it to your brother in Signal.';
      }).catch(selectText);
    });
  }

  function start() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-bb-note]'), mount);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
