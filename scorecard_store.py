#!/usr/bin/env python3
"""scorecard_store.py: the one place that loads and saves the RESOLUTE Citizen master data.

WHY. The master used to be one file, data/scorecard.json. On 2026-12-23 it reached
97.5 million bytes, and GitHub refuses any file over 100 MiB (104,857,600 bytes). In git
it is now a folder of small files:

    data/scorecard/_head.json   meta, categories, and the order of the records
    data/scorecard/va.json      every Virginia record, and so on, one file per state

A state file that would pass PART_MAX_BYTES is continued in va.2.json, va.3.json ...
by itself, so no file in git can reach the limit however many officials are added.

data/scorecard.json still exists, but only as a BUILT file: the deploy job joins it for
the live site, and `join` makes one on your machine for an old script that needs it.
Git ignores it. The joined file is byte for byte what the single file was.

IN A SCRIPT

    import scorecard_store
    sc = scorecard_store.load()          # {'meta':…, 'categories':…, 'candidates':[…]}
    …change sc…
    scorecard_store.save(sc)             # writes only the state files that changed

ON THE COMMAND LINE

    python3 scorecard_store.py check           is the folder complete and under the limits?
    python3 scorecard_store.py join            folder -> data/scorecard.json
    python3 scorecard_store.py split           data/scorecard.json -> folder
    python3 scorecard_store.py split --from F  replace the folder's contents with file F
    python3 scorecard_store.py run OLD.py …    join, run an unconverted script, split
    python3 scorecard_store.py sha             SHA-256 of the joined data
    python3 scorecard_store.py discard         set a joined file's edits aside

NEVER LOSING AN EDIT. If an unconverted script edits the joined file, the next load()
folds that edit into the folder. If the folder ALSO changed since the join (a git pull,
say), nobody can tell which side is right, so load() and save() stop and say so.

If data/scorecard/ does not exist, load() and save() use the single file as before. That
keeps small test fixtures working and makes the switch easy to undo.

Standard library only. Runs on Python 3.9 and later.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime

REPO = os.path.dirname(os.path.abspath(__file__))
PART_REL = 'data/scorecard'
JOINED_REL = 'data/scorecard.json'
STAMP_REL = 'data/.scorecard-joined'      # what the joined file was made from (git-ignored)
HEAD = '_head.json'
LAYOUT = 1
PART_MAX_BYTES = 20_000_000               # a state file is continued in a second file above this
GITHUB_MAX_BYTES = 104_857_600            # GitHub's own limit for one file, 100 MiB
GIT_MAX_BYTES = 50_000_000                # nothing in data/scorecard/ may ever be bigger than this
OTHER = '_other'                          # records whose state is not a plain two-letter code

_PART_RE = re.compile(r'^([a-z]{2}|_other)(?:\.([1-9][0-9]*))?\.json$')


class ScorecardError(SystemExit):
    """Stops a script with a plain message. Nothing has been written when it is raised."""

    def __init__(self, msg):
        super().__init__('SCORECARD STORE: ' + msg)


# ---------------------------------------------------------------- small helpers

def _p(repo, rel):
    return os.path.join(str(repo or REPO), *rel.split('/'))


def dumps(obj):
    """The house format: two-space indent, real characters, newline at the end."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + '\n'


def _encode(obj):
    return dumps(obj).encode('utf-8')


def _write(path, raw):
    """Write beside the target, then rename, so a crash never leaves half a file."""
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(raw)
    os.replace(tmp, path)


def _read(path):
    try:
        with open(path, 'rb') as f:
            return f.read()
    except FileNotFoundError:
        return None


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def is_split(repo=None):
    return os.path.isdir(_p(repo, PART_REL))


def _key(rec):
    """Which file a record lives in: its two-letter state in lower case, else _other."""
    st = rec.get('state') if isinstance(rec, dict) else None
    return st.lower() if isinstance(st, str) and re.match(r'^[A-Z]{2}\Z', st) else OTHER


# ---------------------------------------------------------------- one object <-> many files

def to_parts(data, part_max=None):
    """{'meta','categories','candidates'} -> {file name: bytes}. Writes nothing."""
    part_max = part_max or PART_MAX_BYTES
    if not isinstance(data, dict) or not isinstance(data.get('candidates'), list):
        raise ScorecardError("the data has no 'candidates' list; refusing to save it.")
    keys = list(data)
    if keys[-1] != 'candidates':
        raise ScorecardError("'candidates' must be the last key of the data, found: %s." % keys)

    by_key, order = {}, []
    for rec in data['candidates']:
        k = _key(rec)
        by_key.setdefault(k, []).append(rec)
        if order and order[-1][0] == k:
            order[-1][1] += 1
        else:
            order.append([k, 1])

    files = {}
    for k, recs in by_key.items():
        chunks, size = [[]], 0
        for rec in recs:
            # Each record sits two levels deep in the file; indenting adds 4 bytes a line.
            text = json.dumps(rec, indent=2, ensure_ascii=False)
            n = len(text.encode('utf-8')) + 4 * (text.count('\n') + 1) + 2
            if chunks[-1] and size + n > part_max:
                chunks.append([])
                size = 0
            chunks[-1].append(rec)
            size += n
        for i, chunk in enumerate(chunks, 1):
            name = '%s.json' % k if i == 1 else '%s.%d.json' % (k, i)
            files[name] = _encode({'candidates': chunk})

    head = {k: v for k, v in data.items() if k != 'candidates'}
    # The order is kept as runs, one per line, so a diff of this file stays readable.
    runs = ',\n'.join('    [%s, %d]' % (json.dumps(k), n) for k, n in order)
    body = dumps({'layout': LAYOUT, 'head': head})[:-3]          # drop the closing "\n}\n"
    files[HEAD] = ('%s,\n  "order": [%s]\n}\n' % (body, '\n%s\n  ' % runs if runs else '')).encode('utf-8')

    for name, raw in files.items():
        if len(raw) > GIT_MAX_BYTES:
            raise ScorecardError('%s would be %s bytes, over the %s limit. Nothing was written.'
                                 % (name, format(len(raw), ','), format(GIT_MAX_BYTES, ',')))
    return files


def from_parts(files):
    """{file name: bytes} -> the data. Stops if anything is missing, extra or miscounted."""
    if HEAD not in files:
        raise ScorecardError('%s/%s is missing.' % (PART_REL, HEAD))
    try:
        parsed = {n: json.loads(raw.decode('utf-8')) for n, raw in files.items()}
    except ValueError as e:
        raise ScorecardError('a file in %s is not valid JSON (unfinished merge?): %s' % (PART_REL, e))
    head = parsed.pop(HEAD)
    if head.get('layout') != LAYOUT:
        raise ScorecardError('unknown layout %r in %s.' % (head.get('layout'), HEAD))

    groups = {}
    for name, doc in parsed.items():
        m = _PART_RE.match(name)
        if not m:
            raise ScorecardError('unexpected file %s/%s.' % (PART_REL, name))
        groups.setdefault(m.group(1), []).append((int(m.group(2) or 1), name, doc['candidates']))
    pools = {}
    for k, chunks in groups.items():
        chunks.sort(key=lambda c: c[0])
        if [c[0] for c in chunks] != list(range(1, len(chunks) + 1)):
            raise ScorecardError('a file is missing from the run %s.' % [c[1] for c in chunks])
        pools[k] = [r for c in chunks for r in c[2]]
        for r in pools[k]:
            if _key(r) != k:
                raise ScorecardError('%s (state %r) is in the file for %r.' % (r.get('slug'), r.get('state'), k))

    counted = {}
    for k, n in head['order']:
        counted[k] = counted.get(k, 0) + n
    actual = {k: len(v) for k, v in pools.items()}
    if counted != actual:
        bad = {k: (counted.get(k, 0), actual.get(k, 0))
               for k in sorted(set(counted) | set(actual)) if counted.get(k, 0) != actual.get(k, 0)}
        raise ScorecardError('the order list and the state files disagree, {file: (listed, found)} = %s. '
                             'A record was added or removed by hand, or a merge went wrong.' % bad)
    at, cands = {k: 0 for k in pools}, []
    for k, n in head['order']:
        cands.extend(pools[k][at[k]:at[k] + n])
        at[k] += n
    out = dict(head['head'])
    out['candidates'] = cands
    return out


def _read_files(repo=None):
    d = _p(repo, PART_REL)
    return {n: _read(os.path.join(d, n)) for n in sorted(os.listdir(d)) if n.endswith('.json')}


def _fingerprint(files):
    return _sha('\n'.join('%s %s' % (n, _sha(files[n])) for n in sorted(files)).encode('utf-8'))


def _write_files(files, repo=None):
    """Bring the folder to exactly `files`, touching only what differs. Returns names changed."""
    d = _p(repo, PART_REL)
    os.makedirs(d, exist_ok=True)
    now = _read_files(repo)
    changed = [n for n in files if now.get(n) != files[n]]
    for n in changed:                                    # all temp files first, then the renames
        with open(os.path.join(d, n + '.tmp'), 'wb') as f:
            f.write(files[n])
    for n in sorted(changed, key=lambda n: n == HEAD):   # the head goes last
        os.replace(os.path.join(d, n + '.tmp'), os.path.join(d, n))
    gone = [n for n in now if n not in files]
    for n in gone:
        os.remove(os.path.join(d, n))
    return sorted(changed + gone)


# ---------------------------------------------------------------- the joined file

def _stamp(repo, joined_raw, fp):
    st = os.stat(_p(repo, JOINED_REL))
    _write(_p(repo, STAMP_REL), json.dumps(
        {'folder': fp, 'joined_sha256': _sha(joined_raw), 'size': st.st_size, 'mtime_ns': st.st_mtime_ns},
        indent=1).encode('utf-8'))


def _joined_state(repo, fp):
    """'none' no joined file · 'same' untouched since the join · 'edited' safe to fold in ·
    'conflict' edited, but the folder moved too (or nobody knows what it was made from)."""
    path = _p(repo, JOINED_REL)
    if not os.path.exists(path):
        return 'none'
    raw_stamp = _read(_p(repo, STAMP_REL))
    stamp = json.loads(raw_stamp.decode('utf-8')) if raw_stamp else None
    if stamp:
        st = os.stat(path)
        if (st.st_size, st.st_mtime_ns) == (stamp['size'], stamp['mtime_ns']):
            return 'same'
        if _sha(_read(path)) == stamp['joined_sha256']:
            return 'same'
    return 'edited' if stamp and stamp['folder'] == fp else 'conflict'


CONFLICT = (
    'data/scorecard.json on this machine holds edits, and data/scorecard/ changed as well (or the file '
    'was not made by `join`). Nothing was read or written. Look at the edits, then either\n'
    '  python3 scorecard_store.py discard    (sets the file aside in data/.backups/), join again and redo them, or\n'
    '  python3 scorecard_store.py split --from data/scorecard.json    (ONLY if that file is the newer, complete one)')


def _parse_joined(raw):
    try:
        data = json.loads(raw.decode('utf-8'))
    except ValueError as e:
        raise ScorecardError('data/scorecard.json is not valid JSON: %s' % e)
    return data


def _settle(repo):
    """Fold in or refuse edits made to the joined file. Returns the folder's files."""
    files = _read_files(repo)
    fp = _fingerprint(files)
    state = _joined_state(repo, fp)
    if state == 'conflict':
        if _read(_p(repo, JOINED_REL)) == _encode(from_parts(files)):
            return files                                 # unstamped, but the same data: harmless
        raise ScorecardError(CONFLICT)
    if state == 'edited':
        raw = _read(_p(repo, JOINED_REL))
        files = to_parts(_parse_joined(raw))
        changed = _write_files(files, repo)
        _stamp(repo, raw, _fingerprint(files))
        print('scorecard_store: folded edits from data/scorecard.json into %d file(s) of data/scorecard/'
              % len(changed), file=sys.stderr)
    return files


# ---------------------------------------------------------------- what scripts call

def load(repo=None):
    """The whole master: {'meta', 'categories', 'candidates'}, records in their original order."""
    if is_split(repo):
        return from_parts(_settle(repo))
    raw = _read(_p(repo, JOINED_REL))
    if raw is None:
        raise ScorecardError('neither data/scorecard/ nor data/scorecard.json exists here.')
    return _parse_joined(raw)


def save(data, repo=None):
    """Write the master back. Returns the names of the files that changed."""
    if not is_split(repo):
        raw = _encode(data)
        if len(raw) > 97_500_000:
            raise ScorecardError('the single file would be %s bytes, too close to the GitHub limit. '
                                 'Nothing was written.' % format(len(raw), ','))
        _write(_p(repo, JOINED_REL), raw)
        return [JOINED_REL]
    files = to_parts(data)
    now = _read_files(repo)
    state = _joined_state(repo, _fingerprint(now))
    if state in ('edited', 'conflict') and _read(_p(repo, JOINED_REL)) != _encode(from_parts(now)):
        raise ScorecardError(CONFLICT if state == 'conflict' else
                             'data/scorecard.json was edited while this script ran. Nothing was written. '
                             'Run the script again; it will pick those edits up.')
    changed = _write_files(files, repo)
    if state != 'none':                                  # keep a joined file in step
        raw = _encode(data)
        _write(_p(repo, JOINED_REL), raw)
        _stamp(repo, raw, _fingerprint(files))
    return changed


def load_ref(ref='origin/main', repo=None):
    """The master as committed at a git ref, without touching the working files."""
    git = ['git', '-C', str(repo or REPO)]
    names = subprocess.check_output(git + ['ls-tree', '-z', '--name-only', ref, PART_REL + '/']).decode('utf-8')
    names = [n for n in names.split('\0') if n.endswith('.json')]
    if not names:
        return json.loads(subprocess.check_output(git + ['show', '%s:%s' % (ref, JOINED_REL)]).decode('utf-8'))
    return from_parts({n.rsplit('/', 1)[1]: subprocess.check_output(git + ['show', '%s:%s' % (ref, n)])
                       for n in names})


def joined_bytes(repo=None):
    return _encode(load(repo))


def sha256(repo=None):
    """SHA-256 of the joined data: the number `shasum -a 256 data/scorecard.json` used to give."""
    return _sha(joined_bytes(repo))


def backup(tag, repo=None):
    """Put a joined copy in data/.backups/ (git-ignored) and return its path."""
    d = _p(repo, 'data/.backups')
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, 'scorecard.%s.%s.json' % (datetime.now().strftime('%Y%m%d-%H%M%S'), tag))
    _write(path, joined_bytes(repo))
    return path


# ---------------------------------------------------------------- command line

def _need_split(repo=None):
    if not is_split(repo):
        raise ScorecardError('data/scorecard/ does not exist here; the data is still one file.')


def join(repo=None):
    if not is_split(repo):                               # still, or again, one file: nothing to join
        return joined_bytes(repo)
    files = _settle(repo)
    raw = _encode(from_parts(files))
    _write(_p(repo, JOINED_REL), raw)
    _stamp(repo, raw, _fingerprint(files))
    return raw


def split(repo=None, source=None):
    if source:
        raw = _read(source)
        if raw is None:
            raise ScorecardError('%s not found.' % source)
        data = _parse_joined(raw)
        files = to_parts(data)
        if _encode(from_parts(files)) != _encode(data):
            raise ScorecardError('self-check failed: the split does not give back the same data. Nothing was written.')
        changed = _write_files(files, repo)
    else:
        _need_split(repo)
        before = _read_files(repo)
        after = _settle(repo)
        changed = [n for n in after if before.get(n) != after[n]] + [n for n in before if n not in after]
    # Folded in, so the joined file is now a leftover that could only go stale.
    if not source or os.path.realpath(source) == os.path.realpath(_p(repo, JOINED_REL)):
        for rel in (JOINED_REL, STAMP_REL):
            if os.path.exists(_p(repo, rel)):
                os.remove(_p(repo, rel))
    return changed


def discard(repo=None):
    path = _p(repo, JOINED_REL)
    if not os.path.exists(path):
        return None
    d = _p(repo, 'data/.backups')
    os.makedirs(d, exist_ok=True)
    dest = os.path.join(d, 'scorecard.%s.discarded.json' % datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    os.replace(path, dest)
    if os.path.exists(_p(repo, STAMP_REL)):
        os.remove(_p(repo, STAMP_REL))
    return dest


def check(repo=None):
    if not is_split(repo):
        raw = joined_bytes(repo)
        if len(raw) > GITHUB_MAX_BYTES:
            raise ScorecardError('the single file is %s bytes; GitHub refuses files over %s.'
                                 % (format(len(raw), ','), format(GITHUB_MAX_BYTES, ',')))
        return 'no data/scorecard/ folder, so the single file is in use: %s bytes' % format(len(raw), ',')
    files = _read_files(repo)
    data = from_parts(files)
    big = max(files, key=lambda n: len(files[n]))
    if len(files[big]) > GIT_MAX_BYTES:
        raise ScorecardError('%s is %s bytes, over the limit.' % (big, format(len(files[big]), ',')))
    tracked = subprocess.run(['git', '-C', str(repo or REPO), 'ls-files', '--', JOINED_REL],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()
    if tracked:
        raise ScorecardError('data/scorecard.json is back in git. It is a built file now; the records live in '
                             'data/scorecard/. Move any edits over with `split`, then `git rm --cached` the file.')
    return '%s records in %d files; largest is %s at %s bytes (limit %s).' % (
        format(len(data['candidates']), ','), len(files), big, format(len(files[big]), ','),
        format(GIT_MAX_BYTES, ','))


def main(argv):
    cmd, rest = (argv[0] if argv else ''), argv[1:]
    if cmd == 'check' and not rest:
        print('ok: ' + check())
    elif cmd == 'join' and not rest:
        raw = join()
        print('data/scorecard.json is ready, %s bytes' % format(len(raw), ','))
    elif cmd == 'split' and (not rest or (len(rest) == 2 and rest[0] == '--from')):
        changed = split(source=rest[1] if rest else None)
        print('%d file(s) of data/scorecard/ changed%s' % (len(changed), ': ' + ', '.join(changed) if changed else ''))
        print('ok: ' + check() if not rest else 'next: python3 scorecard_store.py check')
    elif cmd == 'run' and rest:
        _need_split()
        join()
        before = _read_files()
        rc = subprocess.call([sys.executable] + rest)
        if rc:
            raise ScorecardError('%s ended with code %d, so nothing it wrote was folded in. Its copy is at %s.'
                                 % (rest[0], rc, os.path.relpath(discard(), REPO)))
        split()
        after = _read_files()
        changed = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
        print('scorecard_store: %s finished; %d file(s) of data/scorecard/ changed%s'
              % (rest[0], len(changed), ': ' + ', '.join(changed) if changed else ''))
    elif cmd == 'sha' and not rest:
        print(sha256())
    elif cmd == 'discard' and not rest:
        dest = discard()
        print('set aside: %s' % os.path.relpath(dest, REPO) if dest else 'there is no joined file')
    else:
        print(__doc__)
        return 0 if cmd in ('-h', '--help', 'help') else 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
