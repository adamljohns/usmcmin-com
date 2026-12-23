#!/usr/bin/env python3
"""test-scorecard-store.py: proves the split scorecard master (data/scorecard/) is sound.

    python3 test-scorecard-store.py                      # structure, publishing, behaviour
    python3 test-scorecard-store.py --against REF        # also: exactly the data of REF's scorecard.json
    python3 test-scorecard-store.py --against FILE.json

--against compares records, order, values, meta, categories, and then the bytes. REF is a commit
that still has the single file. Use it on the day of the switch, with origin/main.

Never touches the live data: every write happens in a temporary folder. Standard library only.
Exit 0 = all pass, 1 = something broke.
"""
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import scorecard_store as store

REPO = Path(__file__).resolve().parent
GIT_LIMIT = 50_000_000
FAILS = []


def check(name, ok, detail=''):
    print(('  PASS  ' if ok else '  FAIL  ') + name + ('' if ok or not detail else '\n          ' + str(detail)[:600]))
    if not ok:
        FAILS.append(name)


def stops(fn, *a, **k):
    """True if fn stops with a ScorecardError."""
    try:
        fn(*a, **k)
    except store.ScorecardError:
        return True
    return False


def same(a, b, path='$'):
    """First difference between two values, types and key order included, or None."""
    if type(a) is not type(b):
        return '%s: %r is not %r' % (path, a, b)
    if isinstance(a, dict):
        if list(a) != list(b):
            return '%s: keys differ' % path
        for k in a:
            d = same(a[k], b[k], '%s.%s' % (path, k))
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return '%s: %d items, not %d' % (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            d = same(x, y, '%s[%d]' % (path, i))
            if d:
                return d
        return None
    return None if a == b else '%s: %r is not %r' % (path, a, b)


def test_against(ref):
    print('\nSame data as %s' % ref)
    if os.path.isfile(ref):
        raw = Path(ref).read_bytes()
    else:
        raw = subprocess.check_output(['git', '-C', str(REPO), 'show', ref + ':data/scorecard.json'])
    old, new = json.loads(raw.decode('utf-8')), store.load()
    o, n = old['candidates'], new['candidates']
    check('same number of records: %s' % format(len(o), ','), len(o) == len(n), len(n))
    check('same records in the same order', [c.get('id') for c in o] == [c.get('id') for c in n])
    check('every value of every record is the same', same(o, n) is None, same(o, n))
    check('meta is the same', same(old['meta'], new['meta']) is None, same(old['meta'], new['meta']))
    check('categories are the same', same(old['categories'], new['categories']) is None)
    joined = store.joined_bytes()
    check('the joined file is byte for byte the old file: %s bytes, sha256 %s'
          % (format(len(raw), ','), hashlib.sha256(raw).hexdigest()[:16]), joined == raw)
    return raw


def test_git_files():
    print('\nFiles in git')
    names = subprocess.check_output(['git', '-C', str(REPO), 'ls-files', '-z']).decode('utf-8').split('\0')
    sizes = sorted(((REPO / n).stat().st_size, n) for n in names if n and (REPO / n).is_file())
    check('no file is over 50 MB; the largest is %s at %.1f MB' % (sizes[-1][1], sizes[-1][0] / 1e6),
          sizes[-1][0] <= GIT_LIMIT)
    check('data/scorecard.json is not in git', 'data/scorecard.json' not in names)
    ignored = subprocess.run(['git', '-C', str(REPO), 'check-ignore', '-q', 'data/scorecard.json']).returncode == 0
    check('git ignores data/scorecard.json, so `git add -A` cannot bring it back', ignored)
    check('scorecard_store check passes', 'records in' in store.check())


def test_publishing(old_raw):
    print('\nWhat would be published')
    wf = (REPO / '.github/workflows/deploy-r2.yml').read_text(encoding='utf-8')
    order = [wf.find(s) for s in ('scorecard_store.py check', 'scorecard_store.py join',
                                  'strip_staff_fields.py .', 'bin/rclone-sync-guarded.sh . ')]
    check('the deploy job checks, joins, strips, then syncs, in that order', -1 not in order and order == sorted(order), order)
    check("the sync leaves out data/scorecard/", "--exclude 'data/scorecard/**'" in wf)
    check('the delete guard still stops at 50', 'RCLONE_MAX_DELETES: "50"' in wf and '-- 50 ' in wf)
    with tempfile.TemporaryDirectory() as td:
        site = Path(td)
        for rel in ('data/states', 'data/scorecard'):
            shutil.copytree(REPO / rel, site / rel)
        (site / 'fxbg/commerce/data').mkdir(parents=True)
        shutil.copy(REPO / 'fxbg/commerce/data/businesses.json', site / 'fxbg/commerce/data/businesses.json')
        master = store.load(site)
        store.join(site)
        run = subprocess.run([sys.executable, str(REPO / 'strip_staff_fields.py'), str(site)],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        check('the strip step succeeds on the joined file', run.returncode == 0, run.stderr)
        pub_raw = (site / 'data/scorecard.json').read_bytes()
        pub = json.loads(pub_raw.decode('utf-8'))
        had = sum('notes' in c for c in master['candidates'])
        check('notes were on %s records and are on none of the published ones' % format(had, ','),
              had > 0 and not any('notes' in c for c in pub['candidates']))
        want = copy.deepcopy(master)
        for c in want['candidates']:
            c.pop('notes', None)
        check('nothing else changed on the way out', same(want, pub) is None, same(want, pub))
        left = [p.name for d in ('data/states', 'data/scorecard') for p in (site / d).glob('*.json')
                for c in json.loads(p.read_text(encoding='utf-8')).get('candidates', []) if 'notes' in c]
        check('notes are also gone from the state files and from the master folder', not left, left[:3])
        if old_raw is not None:                          # the old way, for comparison
            (site / 'data/scorecard.json').write_bytes(old_raw)
            subprocess.run([sys.executable, str(REPO / 'strip_staff_fields.py'), str(site)],
                           stdout=subprocess.DEVNULL, check=True)
            check('the published scorecard.json is byte for byte what the old way publishes',
                  (site / 'data/scorecard.json').read_bytes() == pub_raw)


def rec(i, st, pad=0):
    return {'name': 'Peña “%d”' % i, 'state': st, 'id': i, 'scores': {'a': [True, None, 1.5, 'N/A']}, 'notes': 'x' * pad}


def fixture(recs):
    return {'meta': {'v': '1'}, 'categories': [{'id': 'a'}], 'candidates': recs}


def new_repo(td, data):
    root = Path(tempfile.mkdtemp(dir=td))
    (root / 'data').mkdir()
    src = root / 'whole.json'
    src.write_text(store.dumps(data), encoding='utf-8')
    store.split(root, source=str(src))
    return root


def test_behaviour():
    print('\nBehaviour, in throwaway folders')
    mixed = fixture([rec(1, 'VA'), rec(2, 'TX'), rec(3, 'VA'), rec(4, None), rec(5, 'va'), rec(6, 'New York'), rec(7, 'VA')])
    with tempfile.TemporaryDirectory() as td:
        r = new_repo(td, mixed)
        check('mixed order and odd state values survive', same(store.load(r), mixed) is None, same(store.load(r), mixed))
        empty = new_repo(td, fixture([]))
        check('an empty list survives', store.load(empty) == fixture([]))

        d = store.load(r)
        d['candidates'][1]['name'] = 'Changed'
        check('a change to one Texas record writes only tx.json', store.save(d, r) == ['tx.json'])
        check('saving again writes nothing', store.save(store.load(r), r) == [])
        del d['candidates'][1]
        d['candidates'].append(rec(8, 'OH'))
        store.save(d, r)
        check('adding and removing records, and a state left empty', same(store.load(r), d) is None
              and not (r / 'data/scorecard/tx.json').exists())

        # Growth: ten times today's Virginia, with a small ceiling so the test is quick.
        keep = store.PART_MAX_BYTES
        store.PART_MAX_BYTES = 5000
        try:
            big = fixture([rec(i, 'VA' if i % 3 else 'TX', pad=300) for i in range(200)])
            g = new_repo(td, big)
            parts = sorted(p.name for p in (g / 'data/scorecard').glob('va*.json'))
            sizes = [p.stat().st_size for p in (g / 'data/scorecard').glob('*.json') if p.name != '_head.json']
            check('a state that outgrows its file is continued by itself (%d Virginia files)' % len(parts), len(parts) > 10)
            check('no file passes the ceiling', max(sizes) <= 5000 + 100, max(sizes))
            check('the data still comes back whole and in order', same(store.load(g), big) is None)
            store.save(fixture(big['candidates'][:3]), g)
            check('files no longer needed are removed', len(list((g / 'data/scorecard').glob('*.json'))) == 3)
        finally:
            store.PART_MAX_BYTES = keep
        limit = store.GIT_MAX_BYTES
        store.GIT_MAX_BYTES = 4000
        try:
            before = store._read_files(r)
            check('one record too large for git stops the save', stops(store.save, fixture([rec(1, 'VA', pad=5000)]), r))
            check('and nothing was written', store._read_files(r) == before)
        finally:
            store.GIT_MAX_BYTES = limit

        # An old script that edits the joined file.
        def edit_joined(root, name):
            p = root / 'data/scorecard.json'
            j = json.loads(p.read_text(encoding='utf-8'))
            j['candidates'][0]['name'] = name
            p.write_text(json.dumps(j), encoding='utf-8')    # not even the house format
        r = new_repo(td, mixed)
        store.join(r)
        edit_joined(r, 'Old script')
        check("an old script's edit to the joined file is picked up by the next load",
              store.load(r)['candidates'][0]['name'] == 'Old script')
        d = store.load(r)
        d['candidates'][0]['name'] = 'New script'
        store.save(d, r)
        check('a save keeps an existing joined file in step',
              json.loads((r / 'data/scorecard.json').read_text(encoding='utf-8'))['candidates'][0]['name'] == 'New script')
        store.split(r)
        check('split folds in and clears the joined file', not (r / 'data/scorecard.json').exists()
              and store.load(r)['candidates'][0]['name'] == 'New script')

        # Both sides changed: never guess.
        store.join(r)
        edit_joined(r, 'Joined side')
        va = r / 'data/scorecard/va.json'
        va.write_text(va.read_text(encoding='utf-8').replace('New script', 'Pulled side'), encoding='utf-8')
        before = store._read_files(r)
        check('edits on both sides stop load, save, join and split',
              all([stops(store.load, r), stops(store.save, mixed, r), stops(store.join, r), stops(store.split, r)]))
        check('and neither side was touched', store._read_files(r) == before
              and 'Joined side' in (r / 'data/scorecard.json').read_text(encoding='utf-8'))
        aside = store.discard(r)
        check('discard keeps the edited file and unblocks the folder', os.path.exists(aside)
              and store.load(r)['candidates'][0]['name'] == 'Pulled side')
        (r / 'data/scorecard.json').write_text('{"candidates": []}', encoding='utf-8')
        check('a single file nobody joined is refused, not trusted', stops(store.load, r))
        os.remove(r / 'data/scorecard.json')

        # A stale joined file nobody edited is harmless.
        store.join(r)
        va.write_text(va.read_text(encoding='utf-8').replace('Pulled side', 'Newer'), encoding='utf-8')
        check('an unedited joined file never overrides a newer folder', store.load(r)['candidates'][0]['name'] == 'Newer')
        os.remove(r / 'data/scorecard.json')

        # Damage.
        head = r / 'data/scorecard/_head.json'
        for label, path, change in (
                ('a record deleted by hand', va, lambda t: store.dumps({'candidates': json.loads(t)['candidates'][1:]})),
                ('merge markers left in a file', va, lambda t: '<<<<<<< HEAD\n' + t),
                ('a record in the wrong state file', va, lambda t: t.replace('"state": "VA"', '"state": "MD"', 1)),
                ('a missing head file', head, None)):
            good = path.read_text(encoding='utf-8')
            if change:
                path.write_text(change(good), encoding='utf-8')
            else:
                os.remove(path)
            check('%s is caught' % label, stops(store.load, r))
            path.write_text(good, encoding='utf-8')

        # Before the switch, or after an undo: one file, same calls.
        one = Path(tempfile.mkdtemp(dir=td))
        (one / 'data').mkdir()
        (one / 'data/scorecard.json').write_text(store.dumps(mixed), encoding='utf-8')
        d = store.load(one)
        store.save(d, one)
        check('with no folder, load and save use the single file as before',
              (one / 'data/scorecard.json').read_text(encoding='utf-8') == store.dumps(mixed)
              and not store.is_split(one))
        check('and the deploy steps, check and join, still pass on it', 'single file' in store.check(one)
              and store.join(one) == store.dumps(mixed).encode('utf-8'))


def test_pages():
    print('\nPages')
    for page in ('citizen', 'compare', 'find-my-reps', 'stats', 'changelog'):
        html = (REPO / (page + '.html')).read_text(encoding='utf-8')
        code = re.sub(r'<!--.*?-->', '', html, flags=re.S)
        fetched = sorted(set(re.findall(r"""(?:fetch|getJson)\(\s*['"](/?data/[^'"]+\.json)['"]""", code)))
        missing = [u for u in fetched if u != 'data/scorecard.json' and not (REPO / u.lstrip('/')).is_file()]
        check('%s.html: its %d data file(s) are in the site (%s)' % (page, len(fetched), ', '.join(fetched) or 'asks GitHub'),
              not missing, missing)


def main():
    old_raw = None
    if '--against' in sys.argv:
        old_raw = test_against(sys.argv[sys.argv.index('--against') + 1])
    test_git_files()
    test_publishing(old_raw)
    test_behaviour()
    test_pages()
    print('\n%s: test-scorecard-store, %d broken' % ('FAIL' if FAILS else 'PASS', len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
