#!/usr/bin/env python3
"""test-state-lists.py — data/lists/ says the same as data/states/ for every official.

Pages draw their lists from data/lists/<st>.json (small) and fall back to
data/states/<st>.json (full), so the two must agree. This fails if:
  1. data/lists/ is not exactly what build-data.py would write from data/states/ now,
     which happens when a script edits the state files and nobody runs build-data.py;
  2. a staff-only field, or any field outside the allowlist below, is in a small file;
  3. a small record, opened by the shipped assets/js/state-list.js, gives a different
     card, table row, grade or evidence count than the full record, run through the
     shipped functions of citizen.html, compare.html, find-my-reps.html and profile.js.

    python3 test-state-lists.py
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
STATES = os.path.join(ROOT, 'data', 'states')
LISTS = os.path.join(ROOT, 'data', 'lists')
ALLOWED = {'slug', 'name', 'office', 'jurisdiction', 'level', 'party', 'status', 'district',
           'office_tier', 'photo', 'state', 'scores', 'adj', 'backed_count', 'own_count',
           'claim_count', 'race_id', 'incumbent', 'church', 'contact', 'phone'}

RUNNER = r"""
const fs = require('fs'), path = require('path');
const [root, guards] = process.argv.slice(2);
global.window = {};
require(path.join(root, 'assets/js/state-list.js'));
const m = require(guards);
const cats = JSON.parse(fs.readFileSync(path.join(root, 'data/index.json'), 'utf8')).categories;
const same = ['slug', 'name', 'office', 'jurisdiction', 'level', 'party', 'status', 'state', 'office_tier', 'photo'];
const none = v => v === undefined || v === null || v === '' ? null : v;
const view = (c, raw) => {
  const p = c.profile || {}, church = c.church_affiliation || {}, run = p.candidacy || {};
  const federalOrGovernor = c.level === 'federal' || /governor/i.test(c.office || '');
  return {
    fields: same.map(k => none(c[k])), district: none(c.district),
    scores: cats.map(k => (c.scores || {})[k.id] || []),
    adj: Object.values(p.score_adjustments || {}).reduce((t, a) => t + ((a && a.delta) || 0), 0),
    display: m.computeDisplay(c), citizenBacked: m.citizenBacked(c), compareBacked: m.compareBacked(c),
    menuTotal: m.calcTotal(raw.scores),
    hasClaims: c.claim_count > 0 || (c.claims || []).length > 0,
    race: none(run.race_id), incumbent: !!run.is_incumbent,
    church: church.name || church.denomination ? [none(church.name), none(church.denomination), !!church.verified] : null,
    contact: federalOrGovernor ? [none(p.contact_form || c.website), none(p.phone)] : null,
  };
};
let count = 0; const bad = [];
for (const f of fs.readdirSync(path.join(root, 'data/states')).filter(f => f.endsWith('.json'))) {
  const read = d => JSON.parse(fs.readFileSync(path.join(root, 'data', d, f), 'utf8'));
  const full = read('states').candidates, raw = read('lists').candidates;
  const small = window.loadStateList.expand(read('lists')).candidates;
  if (full.length !== small.length) bad.push(f + ': ' + full.length + ' officials, ' + small.length + ' in the small file');
  full.forEach((c, i) => {
    count++;
    const a = JSON.stringify(view(c, c)), b = small[i] ? JSON.stringify(view(small[i], raw[i])) : 'missing';
    if (a !== b) bad.push(f + ' ' + c.slug + '\n    full  ' + a + '\n    small ' + b);
  });
}
console.log(JSON.stringify({ count, bad: bad.length, first: bad.slice(0, 5) }));
"""


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    fails = []
    build = load('build_data', 'build-data.py')
    cards = load('thin_guard', 'test-thin-guard-cards.py')
    with open(os.path.join(ROOT, 'data', 'index.json'), encoding='utf-8') as f:
        category_ids = [c['id'] for c in json.load(f)['categories']]

    names = sorted(n for n in os.listdir(STATES) if n.endswith('.json'))
    if sorted(n for n in os.listdir(LISTS) if n.endswith('.json')) != names:
        fails.append('data/lists/ and data/states/ do not hold the same states')
    for name in names:
        with open(os.path.join(STATES, name), encoding='utf-8') as f:
            state = json.load(f)
        with open(os.path.join(LISTS, name), encoding='utf-8') as f:
            small = json.load(f)
        if small != build.build_list_file(state['meta']['state'], state['candidates'], category_ids):
            fails.append(f'data/lists/{name} is out of date: run python3 build-data.py')
        extra = {k for c in small['candidates'] for k in c} - ALLOWED
        if extra:
            fails.append(f'data/lists/{name} holds fields that are not allowed: {sorted(extra)}')

    node = shutil.which('node')
    if not node:
        fails.append('node is required to run the shipped page functions')
    elif not fails:
        def src(rel):
            with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
                return f.read()
        fmr, profile = src('find-my-reps.html'), src('assets/js/profile.js')
        parts = [cards.variable(fmr, n) for n in ('POINTS_PER_TRUE', 'CATEGORY_PILLARS',
                                                  'MIN_ANSWERED_FOR_DYNAMIC_GRADE', 'MIN_BACKED_FOR_GRADE')]
        parts += [cards.function(fmr, n) for n in ('calcTotalTiered', 'letterGrade', 'backedAnswerCount',
                                                   'ownRecordCount', 'computeDisplay')]
        parts.append(cards.function(profile, 'calcTotal'))
        for page in ('citizen', 'compare'):
            parts.append(re.sub(r'\bbackedAnswerCount\b', page + 'Backed',
                                cards.function(src(page + '.html'), 'backedAnswerCount')))
        parts.append('module.exports={computeDisplay,calcTotal,citizenBacked,compareBacked};')
        with tempfile.TemporaryDirectory() as tmp:
            guards, runner = os.path.join(tmp, 'guards.js'), os.path.join(tmp, 'run.js')
            for path, text in ((guards, '\n'.join(parts)), (runner, RUNNER)):
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(text)
            run = subprocess.run([node, runner, ROOT, guards], text=True, capture_output=True, timeout=300)
        if run.returncode:
            fails.append(run.stderr[-2000:])
        else:
            result = json.loads(run.stdout)
            if result['bad']:
                fails.append(f"{result['bad']} of {result['count']} officials differ, e.g.\n  " + '\n  '.join(result['first']))
            else:
                print(f"{result['count']:,} officials in {len(names)} files: the small copy and the full record agree")

    for f in fails:
        print('FAIL', f)
    print('FAILED' if fails else 'PASS: test-state-lists')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
