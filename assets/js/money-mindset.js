/* The Money Mindset Spectrum — self-scoring assessment
 * usmcmin.com · C5iSR Desk E · built 2026-12-12
 *
 * Everything runs in the visitor's browser. Nothing is sent anywhere, there is
 * no network call in this file, and the only storage is localStorage on the
 * visitor's own device under the key below.
 *
 * The 19 pairs are our own wording. Pairs 1-17 follow the same ground covered
 * by the seventeen "Wealth Files" in T. Harv Eker's Secrets of the Millionaire
 * Mind; none of that book's language is reproduced here. Pairs 18 and 19 are
 * not from it at all.
 */
(function () {
  'use strict';

  var STORE = 'usmc-money-mindset-v1';

  var ITEMS = [
    { k: 'ownership', t: 'Who is driving',
      a: 'Where I stand with money is mostly the work of the economy, my employer, and luck.',
      b: 'Where I stand with money is mostly the result of decisions I made, and I can make new ones.',
      m: 'Write down the three decisions that put you where you are. Ownership starts with naming them.' },
    { k: 'posture', t: 'Playing to win, or playing not to lose',
      a: 'I handle money mainly to avoid loss, shame, and surprises.',
      b: 'I handle money to build something, with the loss I can absorb written down in advance.',
      m: 'One sentence: what are you building, and what is the most you can lose getting there.' },
    { k: 'commitment', t: 'A wish or a commitment',
      a: 'I would like to be better off than I am.',
      b: 'I have written down what I am building, what it costs, and what I have already given up for it.',
      m: 'A wish has no price tag. Put a number and a date on the thing you say you want.' },
    { k: 'horizon', t: 'How far ahead you see',
      a: 'My money thinking runs about as far as this month’s bills.',
      b: 'I think in years and in generations, and this month’s bills still get paid.',
      m: 'Name one thing you are doing this month that only pays off ten years from now.' },
    { k: 'attention', t: 'Obstacles or openings',
      a: 'When I look at my finances I mostly see what is in the way.',
      b: 'When I look at my finances I can name the next move available to me.',
      m: 'List your three biggest obstacles, then write the one action each would take. An obstacle with an action beside it is just a task.' },
    { k: 'honor', t: 'How you take another man’s success',
      a: 'Other men’s money makes me suspicious, or a little sour.',
      b: 'I can honor a man who built something well and learn from how he did it.',
      m: 'Pick one man who built something you respect and find out how he actually did it.' },
    { k: 'company', t: 'Who is in the room',
      a: 'The men around me talk mostly about what is broken and who is to blame.',
      b: 'The men around me are building something, and they tell me the truth about my own decisions.',
      m: 'Ask one builder to coffee this month. You tend toward the average of the table you sit at.' },
    { k: 'worth', t: 'Saying what your work is worth',
      a: 'I avoid asking for money, raising my price, or putting my own work forward.',
      b: 'I can state plainly what my work is worth and let the other man decide.',
      m: 'Say your price out loud, alone, until it stops making you flinch. Then say it to a customer.' },
    { k: 'capacity', t: 'The size of the man against the size of the problem',
      a: 'A surprise bill takes me apart for a week.',
      b: 'I have grown to where a surprise bill is a problem I handle, not a crisis that runs the house.',
      m: 'Build the smallest buffer that makes the common surprise boring. One month of fixed costs usually changes the feel of a house.' },
    { k: 'receiving', t: 'Receiving well',
      a: 'I deflect help, gifts, and generosity. I would rather not owe anyone.',
      b: 'I receive gladly, say thank you plainly, and do not make the giver work for it.',
      m: 'Next time something is offered, say yes and thank you, and stop there.' },
    { k: 'structure', t: 'How you get paid',
      a: 'Every dollar I earn is paid for my hours or my pay period.',
      b: 'Some of what I earn is paid for a result, an ownership stake, or something I built once.',
      m: 'Find one thing you already do well that could be sold as a result instead of an hour.' },
    { k: 'both', t: 'Either–or, or both',
      a: 'I assume I have to choose: provide or be present, give or save, serve or be paid.',
      b: 'I look hard for the arrangement that serves both before I accept the trade-off.',
      m: 'Take the trade-off you are most certain about and spend twenty minutes trying to beat it.' },
    { k: 'scoreboard', t: 'The number you actually watch',
      a: 'The number I watch is my paycheck.',
      b: 'The number I watch is net worth: what I own, what I owe, and where it sits.',
      m: 'Write what you own and what you owe on one page. Most men have never seen the whole page at once.' },
    { k: 'administration', t: 'Where the money went',
      a: 'I could not tell you where last month’s money actually went.',
      b: 'Every dollar has an assignment before the month starts, and I check it against what happened.',
      m: 'Reconcile one month. Not budget — reconcile. Hold the plan next to the statement.' },
    { k: 'working', t: 'Who is doing the work',
      a: 'All of my income requires my body and my hours.',
      b: 'Some of my money earns while I sleep, in things I understand well enough to explain.',
      m: 'Put the first small amount into something that pays you without your hours, and learn it well enough to teach it.' },
    { k: 'fear', t: 'What fear does',
      a: 'When a money decision scares me, the conversation ends.',
      b: 'I act anyway, in steps sized so that being wrong does not take the house.',
      m: 'Take the decision you have been avoiding and shrink it until it is survivable. Then do the small version.' },
    { k: 'learning', t: 'Still learning',
      a: 'I mostly know what I need to know about money.',
      b: 'I am actively learning — Scripture, books, and men who are further along than I am.',
      m: 'One book, one chapter a week, and one man you can ask dumb questions.' },
    { k: 'generosity', t: 'When giving happens', beyond: true,
      a: 'Giving happens if there is anything left at the end of the month.',
      b: 'Giving comes off the top, decided before the month starts, and it happens whether the month was good or not.',
      m: 'Move giving to the first line of the month instead of the last. Same amount, different position, different man.' },
    { k: 'legacy', t: 'What counts as wealth', beyond: true,
      a: 'Wealth is the balance in the accounts.',
      b: 'Wealth includes who still wants to sit beside me at the end — and I am funding that every week.',
      m: 'Put one weekly, recurring appointment with your wife or a child on the calendar and defend it like a paying client.' }
  ];

  var BANDS = [
    { max: 1.9, name: 'Adrift',
      say: 'Money is mostly happening to you right now. That is a position, not a verdict — almost every man who builds anything starts here, and the way out is not a windfall. It is one habit, held for ninety days, until the next one is possible.' },
    { max: 2.7, name: 'Awake',
      say: 'You can see it clearly, and that is the hardest part to buy. What you do not yet have is a system: most of what is right in your thinking has not been written down, scheduled, or automated. Pick the two lowest rows below and make them mechanical.' },
    { max: 3.4, name: 'Holding the line',
      say: 'You are disciplined but not yet building. Nothing is on fire; nothing is compounding either. The next move is almost always row 11, 13, or 15 — ownership, a real scoreboard, or money that earns without your hours.' },
    { max: 4.2, name: 'Building',
      say: 'This is deliberate work. Ownership and margin are real, and the plan survives a bad month. Protect the habits that got you here, and spend your attention on the two lowest rows rather than adding anything new.' },
    { max: 5.01, name: 'Stewarding',
      say: 'Ownership, margin, generosity, and legacy are all funded. Be careful what you do with this result: at this end of the scale the risk is no longer poverty, it is pride. Go read row 10 and row 19 again, slowly.' }
  ];

  var SCALE = [
    { v: 1, lab: 'Fully the left statement' },
    { v: 2, lab: 'Mostly the left statement' },
    { v: 3, lab: 'Honestly in the middle' },
    { v: 4, lab: 'Mostly the right statement' },
    { v: 5, lab: 'Fully the right statement' }
  ];

  var answers = {};
  var kept = true; // false once a save has failed: then this sitting's answers are the only true ones
  var rowsEl, progEl, resultEl, scoreBtn;

  function load() {
    try {
      var raw = window.localStorage.getItem(STORE);
      if (raw) {
        var o = JSON.parse(raw);
        if (o && typeof o === 'object') answers = o.answers || {};
      }
    } catch (e) { answers = {}; }
  }

  function save() {
    try {
      window.localStorage.setItem(STORE, JSON.stringify({
        v: 1, saved: new Date().toISOString(), answers: answers
      }));
      kept = true;
    } catch (e) { kept = false; /* private browsing — the page still works, it just won't remember */ }
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function buildRows() {
    ITEMS.forEach(function (it, i) {
      var num = i + 1;
      var fs = el('fieldset', 'mm-row' + (it.beyond ? ' mm-row-beyond' : ''));
      fs.id = 'row-' + it.k;
      fs.setAttribute('data-k', it.k);

      var lg = el('legend', 'mm-legend');
      lg.appendChild(el('span', 'mm-num', String(num)));
      lg.appendChild(el('span', 'mm-title', it.t));
      if (it.beyond) lg.appendChild(el('span', 'mm-tag', 'beyond the book'));
      fs.appendChild(lg);

      var poles = el('div', 'mm-poles');
      var pa = el('p', 'mm-pole mm-pole-a');
      pa.appendChild(el('span', 'mm-pole-k', 'Drift'));
      pa.appendChild(el('span', 'mm-pole-t', it.a));
      var pb = el('p', 'mm-pole mm-pole-b');
      pb.appendChild(el('span', 'mm-pole-k', 'Steward'));
      pb.appendChild(el('span', 'mm-pole-t', it.b));
      poles.appendChild(pa);
      poles.appendChild(pb);
      fs.appendChild(poles);

      var scale = el('div', 'mm-scale');
      SCALE.forEach(function (s) {
        var id = 'mm-' + it.k + '-' + s.v;
        var wrap = el('label', 'mm-opt');
        wrap.setAttribute('for', id);
        var input = document.createElement('input');
        input.type = 'radio';
        input.name = 'mm-' + it.k;
        input.id = id;
        input.value = String(s.v);
        input.className = 'mm-radio';
        input.setAttribute('aria-label', num + '. ' + it.t + ' — ' + s.lab);
        if (answers[it.k] === s.v) input.checked = true;
        input.addEventListener('change', function () {
          // Another tab may have saved answers since this page opened: read
          // them first (keeping this tab's when storage cannot be read).
          var mine = answers;
          if (kept) load();
          if (!Object.keys(answers).length) answers = mine;
          answers[it.k] = s.v;
          // Show what is saved: after another tab's answers were read, the marks on this screen follow them.
          Array.prototype.forEach.call(rowsEl.querySelectorAll('.mm-radio'), function (r) { var v = answers[r.name.slice(3)]; r.checked = v === +r.value; r.closest('.mm-row').classList.toggle('mm-answered', !!v); });
          fs.classList.add('mm-answered');
          save();
          refreshProgress();
        });
        wrap.appendChild(input);
        wrap.appendChild(el('span', 'mm-box', String(s.v)));
        wrap.appendChild(el('span', 'mm-opt-lab', s.lab));
        scale.appendChild(wrap);
      });
      fs.appendChild(scale);
      if (answers[it.k]) fs.classList.add('mm-answered');
      rowsEl.appendChild(fs);
    });
  }

  function answeredCount() {
    var n = 0;
    ITEMS.forEach(function (it) { if (answers[it.k]) n++; });
    return n;
  }

  function refreshProgress() {
    var n = answeredCount();
    progEl.textContent = n + ' of ' + ITEMS.length + ' answered';
    progEl.setAttribute('data-done', n === ITEMS.length ? '1' : '0');
    scoreBtn.disabled = n === 0;
    scoreBtn.textContent = n === ITEMS.length ? 'Score me' : 'Score what I have answered';
  }

  function bandFor(avg) {
    for (var i = 0; i < BANDS.length; i++) if (avg <= BANDS[i].max) return BANDS[i];
    return BANDS[BANDS.length - 1];
  }

  function score() {
    var done = ITEMS.filter(function (it) { return !!answers[it.k]; });
    if (!done.length) return;
    var sum = 0;
    done.forEach(function (it) { sum += answers[it.k]; });
    var avg = sum / done.length;
    var band = bandFor(avg);

    resultEl.innerHTML = '';
    resultEl.appendChild(el('h2', 'mm-res-h', 'Where you are today'));

    var head = el('div', 'mm-res-head');
    head.appendChild(el('div', 'mm-res-band', band.name));
    head.appendChild(el('div', 'mm-res-avg', avg.toFixed(1) + ' of 5.0 · ' +
      done.length + ' of ' + ITEMS.length + ' rows answered'));
    resultEl.appendChild(head);

    // Gradient marker. The band is also named in words above, so the colour
    // is never the only carrier of the result.
    var track = el('div', 'mm-track');
    var mark = el('div', 'mm-mark');
    mark.style.left = (((avg - 1) / 4) * 100).toFixed(2) + '%';
    mark.setAttribute('aria-hidden', 'true');
    track.appendChild(mark);
    var trackWrap = el('div', 'mm-track-wrap');
    var ends = el('div', 'mm-track-ends');
    ends.appendChild(el('span', null, 'Adrift'));
    ends.appendChild(el('span', null, 'Stewarding'));
    trackWrap.appendChild(track);
    trackWrap.appendChild(ends);
    resultEl.appendChild(trackWrap);

    resultEl.appendChild(el('p', 'mm-res-say', band.say));

    if (done.length < ITEMS.length) {
      resultEl.appendChild(el('p', 'mm-res-partial',
        'This is scored on the ' + done.length + ' rows you answered. Finish the rest and score again — the rows a man skips are usually the ones that matter.'));
    }

    var sorted = done.slice().sort(function (x, y) { return answers[x.k] - answers[y.k]; });
    var low = sorted.slice(0, Math.min(3, sorted.length));
    var high = sorted.slice(-2).reverse();

    var lowWrap = el('section', 'mm-res-block');
    lowWrap.appendChild(el('h3', null, 'Your work — the lowest rows'));
    lowWrap.appendChild(el('p', 'mm-res-note',
      'Do not try to move all ' + ITEMS.length + ' rows. Take the two lowest and work only those until this time next quarter.'));
    var ol = el('ol', 'mm-res-list');
    low.forEach(function (it) {
      var li = el('li');
      li.appendChild(el('span', 'mm-res-score', String(answers[it.k])));
      li.appendChild(el('b', null, it.t));
      li.appendChild(el('span', 'mm-res-drift', ' — ' + it.a));
      li.appendChild(el('span', 'mm-res-move', 'First move: ' + it.m));
      ol.appendChild(li);
    });
    lowWrap.appendChild(ol);
    resultEl.appendChild(lowWrap);

    if (high.length && answers[high[0].k] >= 4) {
      var hiWrap = el('section', 'mm-res-block');
      hiWrap.appendChild(el('h3', null, 'Strengths to protect'));
      var ul = el('ul', 'mm-res-list');
      high.forEach(function (it) {
        if (answers[it.k] < 4) return;
        var li = el('li');
        li.appendChild(el('span', 'mm-res-score', String(answers[it.k])));
        li.appendChild(el('b', null, it.t));
        li.appendChild(el('span', 'mm-res-drift', ' — ' + it.b));
        ul.appendChild(li);
      });
      hiWrap.appendChild(ul);
      resultEl.appendChild(hiWrap);
    }

    var stamp = el('p', 'mm-res-stamp', 'Scored ' + new Date().toLocaleDateString(undefined,
      { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' }) +
      ' · The Money Mindset Spectrum · usmcmin.com');
    resultEl.appendChild(stamp);

    resultEl.hidden = false;
    resultEl.setAttribute('tabindex', '-1');
    resultEl.focus();
    resultEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function clearAll() {
    if (!window.confirm('Clear every answer on this device?')) return;
    answers = {};
    try { window.localStorage.removeItem(STORE); } catch (e) { /* nothing to clear */ }
    var checked = rowsEl.querySelectorAll('input.mm-radio:checked');
    Array.prototype.forEach.call(checked, function (i) { i.checked = false; });
    var rows = rowsEl.querySelectorAll('.mm-row');
    Array.prototype.forEach.call(rows, function (r) { r.classList.remove('mm-answered'); });
    resultEl.hidden = true;
    resultEl.innerHTML = '';
    refreshProgress();
    document.getElementById('mm-start').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function init() {
    rowsEl = document.getElementById('mm-rows');
    progEl = document.getElementById('mm-progress');
    resultEl = document.getElementById('mm-result');
    scoreBtn = document.getElementById('mm-score');
    if (!rowsEl) return;
    load();
    buildRows();
    refreshProgress();
    scoreBtn.addEventListener('click', score);
    document.getElementById('mm-clear').addEventListener('click', clearAll);
    document.getElementById('mm-print').addEventListener('click', function () {
      if (resultEl.hidden && answeredCount() === ITEMS.length) score();
      window.print();
    });
    if (answeredCount() === ITEMS.length) score();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
