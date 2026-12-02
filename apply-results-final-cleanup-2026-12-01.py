#!/usr/bin/env python3
"""
apply-results-final-cleanup-2026-12-01.py — Night mill W1 pass 2 (CID MBP-1201-MILL-W1).

Final cleanup of the weekly-election-sweep.py resolved-pending list down to
just LA-06 (Garret Graves — Dec 12, 2026 general, genuinely still future)
and three down-ballot races I could not independently confirm this pass
(GA Lt. Gov, OH AG, NM SOS) — left untouched rather than guessed.

Resolved here: AR Governor, FL CFO, GA (gina-hinojosa already a record —
just needed Beto O'Rourke corrected), MI AG, WI AG, WI-01 (Peter Barca, the
stale half of the pair already resolved via Mitchell Berman).
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-01'
CID = 'CID MBP-1201-MILL-W1'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def upd(cands, slug, status, suffix, sources, log):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    c['candidacy_status'] = status
    if suffix and suffix not in (c.get('office') or ''):
        c['office'] = (c.get('office') or '').rstrip() + suffix
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    note = f'{TODAY} — Nov 3 2026 general result (web-verified). Night Mill W1 ({CID}).'
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)
    log.append(f'{slug} -> {status}')


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    actions = [
        ('chris-jones-ar-gov-2026', 'lost_primary',
         ' · did not become the 2026 AR D gov nominee (Fred Love was; incumbent Sarah Huckabee Sanders won reelection)',
         ['https://www.multistate.us/elections/governor-race/arkansas-2026']),
        ('blaise-ingoglia-cfo', 'won', ' · WON Nov 3 2026 FL CFO general reelection vs Annette Taddeo',
         ['https://www.tallahassee.com/story/news/politics/elections/2026/11/03/florida-cfo-results-who-won-general-election-blaise-ingoglia-annette-taddeo/92500614007/']),
        ('beto-orourke-gov-2026', 'lost_primary',
         ' · did not become the 2026 TX D gov nominee (Gina Hinojosa was, and WON the general vs Greg Abbott)',
         ['https://en.wikipedia.org/wiki/2026_United_States_gubernatorial_elections']),
        ('matthew-deperno-ag', 'lost',
         ' · LOST Nov 3 2026 MI AG general to incumbent Dana Nessel',
         ['https://ballotpedia.org/Michigan_Attorney_General_election,_2026']),
        ('eric-toney-ag', 'lost',
         ' · LOST Nov 3 2026 WI AG general to incumbent Josh Kaul',
         ['https://en.wikipedia.org/wiki/2026_Wisconsin_Attorney_General_election']),
        ('peter-barca', 'lost_primary',
         ' · did not become the 2026 WI-01 D nominee (Mitchell Berman was, and WON the seat — a D flip)',
         ['https://ballotpedia.org/Wisconsin%27s_1st_Congressional_District_election,_2026']),
    ]
    for slug, status, suffix, srcs in actions:
        upd(cands, slug, status, suffix, srcs, log)

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions applied:')
    for l in log:
        print('  ' + l)
    print('\nLeft untouched (not independently confirmed this pass): Bert Reeves (GA Lt. Gov),')
    print('Mathura Sridharan (OH AG), Bernadette Sanchez (NM SOS). Garret Graves (LA-06) excluded')
    print('— general is Dec 12 2026, still future.')


if __name__ == '__main__':
    main()
