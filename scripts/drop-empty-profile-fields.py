#!/usr/bin/env python3
"""drop-empty-profile-fields.py — remove empty placeholders from the profile
block of every record in data/scorecard.json.

A profile field that holds null, '' or an empty list says nothing, and every
reader treats a missing field the same way. Removing them makes room under the
file's size limit without losing a fact (ruling by Adam, 2026-12-23).

Never removed: `confidence`. refine-records.py stamps "evidence_<tier>" on a
record whose profile has no `confidence` key, so there a null is a statement
("not reviewed"), not a placeholder. The local grind also writes it back.

Only top-level profile fields are touched. Nothing outside `profile`, nothing
nested inside a profile field, no record, no order, no filled value.

The script proves this itself before it writes: it walks old and new side by
side and stops if anything other than an empty profile field is different.
Safe to run again: a second run removes nothing.

    python3 scripts/drop-empty-profile-fields.py            # dry run
    python3 scripts/drop-empty-profile-fields.py --apply    # then the usual build
    python3 scripts/drop-empty-profile-fields.py --prove OLD.json NEW.json
"""
import collections
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORECARD = os.path.join(REPO, 'data', 'scorecard.json')
KEEP = {'confidence'}


def is_empty(v):
    return v is None or (isinstance(v, str) and v == '') or (isinstance(v, list) and not v)


def same(a, b):
    """Equal in type, value and key order (1 is not True, 1 is not 1.0)."""
    return json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False)


def prove(old, new):
    """Return (removed Counter, records touched). Raise SystemExit on any other difference."""
    if list(old) != list(new):
        raise SystemExit('STOP: top-level keys differ')
    for k in old:
        if k != 'candidates' and not same(old[k], new[k]):
            raise SystemExit(f'STOP: {k!r} differs')
    if len(old['candidates']) != len(new['candidates']):
        raise SystemExit('STOP: record count differs')
    removed, touched = collections.Counter(), 0
    for i, (a, b) in enumerate(zip(old['candidates'], new['candidates'])):
        who = f"record {i} ({a.get('state')} {a.get('slug')})"
        if list(a) != list(b):
            raise SystemExit(f'STOP: {who}: fields or their order differ')
        for k in a:
            if k != 'profile' and not same(a[k], b[k]):
                raise SystemExit(f'STOP: {who}: {k!r} differs')
        pa, pb = a.get('profile'), b.get('profile')
        if not isinstance(pa, dict):
            if not same(pa, pb):
                raise SystemExit(f'STOP: {who}: profile differs')
            continue
        gone = [k for k in pa if k not in pb]
        for k in gone:
            if not is_empty(pa[k]) or k in KEEP:
                raise SystemExit(f'STOP: {who}: profile.{k} was removed but held {pa[k]!r}')
            removed[k] += 1
        if not same({k: v for k, v in pa.items() if k in pb}, pb):
            raise SystemExit(f'STOP: {who}: a remaining profile value or the order differs')
        touched += bool(gone)
    return removed, touched


def main():
    if '--prove' in sys.argv:
        i = sys.argv.index('--prove')
        old, new = (json.load(open(p, encoding='utf-8')) for p in sys.argv[i + 1:i + 3])
        removed, touched = prove(old, new)
        print(f'PROVED: {sum(removed.values())} empty fields removed on {touched} records; everything else equal')
        print(json.dumps(dict(removed.most_common()), indent=1))
        return 0

    raw = open(SCORECARD, encoding='utf-8').read()
    old, new = json.loads(raw), json.loads(raw)
    if json.dumps(old, indent=2, ensure_ascii=False) + '\n' != raw:
        raise SystemExit('STOP: the file is not in the expected layout; writing would reformat it')
    for c in new['candidates']:
        prof = c.get('profile')
        if isinstance(prof, dict):
            for k in [k for k, v in prof.items() if is_empty(v) and k not in KEEP]:
                del prof[k]
    removed, touched = prove(old, new)
    out = json.dumps(new, indent=2, ensure_ascii=False) + '\n'
    apply = '--apply' in sys.argv
    print(f"{'APPLY' if apply else 'DRY RUN'}: {sum(removed.values())} empty profile fields on {touched} records, "
          f"{len(raw.encode()):,} -> {len(out.encode()):,} bytes")
    for k, n in removed.most_common():
        print(f'  {n:6d}  {k}')
    if apply and removed:
        tmp = SCORECARD + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(out)
        os.replace(tmp, SCORECARD)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
