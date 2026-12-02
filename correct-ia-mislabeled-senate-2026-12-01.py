#!/usr/bin/env python3
"""
correct-ia-mislabeled-senate-2026-12-01.py — Night mill W1 (CID MBP-1201-MILL-W1).

Fixes a PRE-EXISTING scorecard.json data error discovered while verifying the
Nov 3, 2026 Senate general: three Iowa Democrats were filed under Senate-race
slugs/office text, but web-verification (AP, PBS, Iowa Public Radio, Wikipedia,
Ballotpedia, iowadecides.com) shows:
  - The actual 2026 IA Senate Democratic primary was Josh Turek vs. Zach Wahls
    ONLY (Turek won, then won the Nov 3 general — already applied separately).
  - rob-sand-senate: Rob Sand never ran for Senate in 2026; he ran for
    Governor (and WON the Nov 3 general over Zach Lahn (R), not Brad Zaun,
    who lost the R primary to Lahn).
  - lindsay-james-ia-senate: Lindsay James ran for and WON the IA-02 U.S.
    House general election (open seat, Hinson vacated to run for Senate),
    defeating Joe Mitchell (R) — not a Senate race at all.
  - clint-twedt-ball: ran in and lost the IA-02 Democratic primary to
    Lindsay James (correctly a primary loss, but House not Senate).

My apply-results-us-senate-nov2026-general.py run earlier today wrote a FALSE
"LOST 6/2/2026 IA Senate D primary to Josh Turek" note onto all three. This
script corrects that with the verified facts. No hand-edit of scorecard.json —
status-field writes only, same as every other apply-results-*.py in this repo.
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-01'
CID = 'CID MBP-1201-MILL-W1'

IOWA_SEN_SRC = 'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Iowa'
IOWA_SEN_PRIMARY_SRC = 'https://apnews.com/article/iowa-primary-sand-turek-wahls-hinson-feenstra-e7dd0976adce33da4424c75e1533e0fb'
IA02_SRC = 'https://en.wikipedia.org/wiki/Lindsay_James_(politician)'
IA02_SRC2 = 'https://www.thewellnews.com/2026-elections/2026-candidate-profiles/ia-02-lindsay-james-d/'
IA02_PRIMARY_SRC = 'https://www.pbs.org/newshour/politics/iowa-democrats-to-settle-a-competitive-senate-primary-as-the-party-looks-to-flip-gop-seats-this-fall'
IA_GOV_SRC = 'https://apnews.com/projects/elections-2026/iowa-governor-results/'
IA_GOV_SRC2 = 'https://en.wikipedia.org/wiki/2026_Iowa_gubernatorial_election'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def correct(c, status, office, note, sources, level=None):
    c['candidacy_status'] = status
    c['office'] = office
    if level:
        c['level'] = level
    p = c.setdefault('profile', {})
    existing = p.get('confidence_note', '') or ''
    # strip the false note this mill already wrote today, then append the correction
    bad = ' · 2026-12-01 — Nov 3 2026 Senate result chain (web-verified). RESOLUTE Citizen Night Mill W1 (CID MBP-1201-MILL-W1).'
    if bad in existing:
        existing = existing.replace(bad, '')
    p['confidence_note'] = existing + f' · {TODAY} CORRECTION ({CID}): {note}'
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    c = find(cands, 'rob-sand-senate')
    correct(c, 'not_running',
            'U.S. Senate Iowa (data-error record — Rob Sand never ran for this seat)',
            'Rob Sand did not run for U.S. Senate in 2026 — he ran for Governor of Iowa and WON '
            'the Nov 3, 2026 general over Zach Lahn (R). This record was a pre-existing scorecard '
            'data error conflating him with the actual IA Senate D primary field (Josh Turek vs. '
            'Zach Wahls). See rob-sand-gov for the correct (now corrected) record of his race.',
            [IOWA_SEN_SRC, IOWA_SEN_PRIMARY_SRC, IA_GOV_SRC])
    log.append('rob-sand-senate -> not_running (corrected: he ran for Governor, not Senate)')

    c = find(cands, 'lindsay-james-ia-senate')
    correct(c, 'won', 'U.S. Representative IA-02 (WON Nov 3 2026 general; Hinson-vacancy open seat)',
            "Lindsay James never ran for U.S. Senate — this slug/office text was a pre-existing "
            "scorecard data error. She is an Iowa state representative (Dubuque) who ran for and "
            "WON the open IA-02 U.S. House seat (Hinson vacated it to run for Senate), defeating "
            "Joe Mitchell (R) in the Nov 3, 2026 general.",
            [IA02_SRC, IA02_SRC2], level='federal')
    log.append('lindsay-james-ia-senate -> won (corrected: IA-02 U.S. House, not Senate)')

    c = find(cands, 'clint-twedt-ball')
    correct(c, 'lost_primary', 'U.S. Representative IA-02 (LOST 6/2/2026 D primary to Lindsay James)',
            'Clint Twedt-Ball never ran for U.S. Senate — this slug/office text was a pre-existing '
            'scorecard data error. He ran in the IA-02 U.S. House Democratic primary (open seat) '
            'and lost to Lindsay James on June 2, 2026.',
            [IA02_PRIMARY_SRC, IA02_SRC2], level='federal')
    log.append('clint-twedt-ball -> lost_primary (corrected: IA-02 U.S. House primary, not Senate)')

    c = find(cands, 'rob-sand-gov')
    correct(c, 'won', 'Governor of Iowa (WON Nov 3 2026 general, D flip) vs Zach Lahn',
            'WON the Nov 3, 2026 general election for Governor of Iowa, defeating Republican '
            'Zach Lahn — a Democratic flip of the governorship.',
            [IA_GOV_SRC, IA_GOV_SRC2])
    log.append('rob-sand-gov -> won')

    c = find(cands, 'brad-zaun-gov')
    if c:
        correct(c, 'lost_primary', (c.get('office') or '') + ' · did not become the 2026 IA R gov nominee (Zach Lahn was)',
                'Did not become the 2026 Republican nominee for Governor of Iowa — Zach Lahn won '
                'that nomination and lost the Nov 3, 2026 general to Rob Sand.',
                [IA_GOV_SRC2])
        log.append('brad-zaun-gov -> lost_primary')
    else:
        log.append('!! brad-zaun-gov not found')

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} corrections applied:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
