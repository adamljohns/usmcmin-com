#!/usr/bin/env python3
"""Read-only check of RESOLUTE Citizen birth/family fields. Exit 1 on any FAIL.
Rules: shared-memory/context/resolute-citizen-profile-rules.md"""
import json, os, re, sys
from datetime import date

def check(c):
    p = c.get('profile') or {}; b = p.get('bio'); fails, warns = [], []
    if p.get('family'): warns.append('old free-text profile.family; move to profile.bio.family or remove')
    if c.get('level') == 'federal' and c.get('status') in ('active', 'lame_duck') and not (b or {}).get('born'):
        warns.append('sitting federal record has no birthdate' + ('' if p.get('bioguide') else ' and no bioguide ID'))
    if not b: return fails, warns
    for k in b:
        if k not in ('born', 'died', 'family'): fails.append(f'unknown bio field {k}')
    for k in ('born', 'family'):
        f = b.get(k)
        if f is None: continue
        if not isinstance(f, dict) or not f.get('value'): fails.append(f'{k}: no value'); continue
        if not str(f.get('source', '')).startswith('https://'): fails.append(f'{k}: no https source')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(f.get('checked', ''))): fails.append(f'{k}: no checked date')
    v = str((b.get('born') or {}).get('value', ''))
    if v and not re.fullmatch(r'\d{4}', v):
        try:
            n = (date.today() - date.fromisoformat(v)).days / 365.25
            if not b.get('died') and not 18 <= n <= 105: fails.append(f'born: implausible {v}')
        except ValueError: fails.append(f'born: bad date {v}')
    t = str((b.get('family') or {}).get('value', ''))
    if re.search(r'\b(daughters?|sons?|child|children|kids?)\b[\s,:(]+(?:named\s+)?[A-Z][a-z]+', t): fails.append('family: appears to name a child')
    if re.search(r'\b(aged?|years? old|\d+-year-old)\b', t, re.I): fails.append('family: gives an age')
    if re.search(r'\b(daughters?|sons?)\b', t, re.I): fails.append('family: say children, count only')
    return fails, warns

if __name__ == '__main__':
    f = sys.argv[1] if len(sys.argv) > 1 else ''
    if f and os.path.exists(f): D = json.load(open(f))
    else:  # no joined file here: read the master, data/scorecard/ (one file per state)
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import scorecard_store; D = scorecard_store.load()
    C = D['candidates']; nf = 0; W = {}
    for c in C:
        f, w = check(c)
        for x in f: print('FAIL', f"{c.get('slug')}@{c.get('state')}", x); nf += 1
        for x in w: W.setdefault(x, []).append(f"{c.get('slug')}@{c.get('state')}")
    for x, l in W.items(): print('WARN', len(l), x, '|', ', '.join(l[:12]))
    print(f"{len(C)} records, {sum(bool((c.get('profile') or {}).get('bio')) for c in C)} with bio, {nf} failures")
    sys.exit(1 if nf else 0)
