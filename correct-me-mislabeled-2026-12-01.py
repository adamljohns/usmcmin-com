#!/usr/bin/env python3
"""
correct-me-mislabeled-2026-12-01.py — Night mill W1 pass 2 (CID MBP-1201-MILL-W1).

Second batch of pre-existing scorecard data corrections found while resolving
the remaining pending list — Maine this time:
  - paul-lepage-gov-2026: office said "Governor of Maine" but LePage actually
    ran for (and WON) ME-02 U.S. House, defeating Matthew Dunlap (D), after
    Austin Theriault dropped out and endorsed him. Not a governor candidate.
  - austin-theriault: stale 2024-cycle record mislabeled with 2026 dates. He
    did not run in 2026 — he endorsed LePage for the ME-02 seat instead.
  - mike-tipping-senate: office said "U.S. Senate Maine" but Tipping ran for
    (and won) reelection to the MAINE STATE SENATE, District 8 — never a U.S.
    Senate candidate. My earlier apply-results-us-senate-nov2026-general.py
    run wrote a misleading "did not become the ME Senate D nominee" note on
    this record; corrected here with the real race.
  - joe-baldacci: office field was already correct (U.S. Representative
    ME-02 D primary candidate), but the note I appended on the same earlier
    run wrongly says "did not become the 2026 ME Senate D nominee" — he was
    never trying to be the Senate nominee. He lost the ME-02 D primary to
    Matthew Dunlap. Note corrected to the real race; office/status untouched
    otherwise.
  - ADDED: Hannah Pingree (D), who WON the 2026 Maine governor's race — not
    previously in the scorecard at all (distinct person from her mother,
    sitting U.S. Rep Chellie Pingree, who already has a record and simply
    won her own reelection — untouched here).

Status-field writes only, same convention as every apply-results-*.py.
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-01'
CID = 'CID MBP-1201-MILL-W1'

PRESS_HERALD = 'https://www.pressherald.com/2026/11/03/polls-open-across-maine-on-election-day/'
CNN_ME = 'https://www.cnn.com/elections/2026/results/maine'
NEWSCENTER_ME = ('https://www.newscentermaine.com/article/news/politics/maine-politics/'
                  'former-governor-paul-lepage-congress-2026-2nd-congressional-district-jared-golden/'
                  '97-9ffe6fbb-d71f-4f18-8885-2c7afd3dcc95')
TIPPING_SD8 = 'https://www.multistate.us/elections/district?st=ME&chamber=Senate&d=8'
MAINEDEMS_TIPPING = 'https://mainedems.org/michael-tipping/'
WIKI_ME_GOV = 'https://en.wikipedia.org/wiki/2026_Maine_gubernatorial_election'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    c = find(cands, 'paul-lepage-gov-2026')
    c['candidacy_status'] = 'won'
    c['office'] = ('U.S. Representative ME-02 (WON Nov 3 2026 general vs Matthew Dunlap — '
                   'CORRECTED: office was mislabeled Governor of Maine; he never ran for governor)')
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    p['confidence_note'] = ((p.get('confidence_note') or '') +
        f' · {TODAY} CORRECTION ({CID}): office field was wrong (said Governor of Maine). '
        f'LePage actually ran for and WON the open ME-02 U.S. House seat (Theriault endorsed him '
        f'instead of running), defeating Matthew Dunlap (D).')
    for s in (PRESS_HERALD, CNN_ME, NEWSCENTER_ME):
        c.setdefault('sources', []).append(s) if s not in c.get('sources', []) else None
    log.append('paul-lepage-gov-2026 -> won, office corrected to ME-02 U.S. House (was: Governor)')

    c = find(cands, 'austin-theriault')
    c['candidacy_status'] = 'not_running'
    c['office'] = (c.get('office') or '').rstrip() + ' · did NOT run in 2026 — endorsed Paul LePage for the seat instead'
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    p['confidence_note'] = ((p.get('confidence_note') or '') +
        f' · {TODAY} CORRECTION ({CID}): stale 2024-cycle record. Theriault did not run for ME-02 '
        f'in 2026 — he endorsed Paul LePage, who won the seat.')
    c.setdefault('sources', []).append(NEWSCENTER_ME) if NEWSCENTER_ME not in c.get('sources', []) else None
    log.append('austin-theriault -> not_running (did not run in 2026)')

    c = find(cands, 'mike-tipping-senate')
    c['candidacy_status'] = 'incumbent_seeking_reelection'
    c['status'] = 'active'
    c['office'] = ('Maine State Senate — District 8 (CORRECTED: office/slug text said "U.S. Senate '
                   'Maine"; he never ran for U.S. Senate — WON reelection to his own State Senate seat)')
    c['level'] = 'state'
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    # strip the misleading note the first Senate pass wrote, replace with the real race
    note = p.get('confidence_note', '') or ''
    bad = ' · did not become the 2026 ME Senate D nominee (Troy Jackson, selected by convention, was)'
    if bad in note:
        note = note.replace(bad, '')
    p['confidence_note'] = (note +
        f' · {TODAY} CORRECTION ({CID}): office was mislabeled "U.S. Senate Maine" — Tipping never '
        f'ran for U.S. Senate (Troy Jackson did, and won it). Tipping WON reelection to Maine State '
        f'Senate District 8 (called margin 13.0%).')
    for s in (TIPPING_SD8, MAINEDEMS_TIPPING):
        c.setdefault('sources', []).append(s) if s not in c.get('sources', []) else None
    log.append('mike-tipping-senate -> incumbent_seeking_reelection, office corrected to ME State Senate D8 (was: U.S. Senate)')

    c = find(cands, 'joe-baldacci')
    p = c.setdefault('profile', {})
    note = p.get('confidence_note', '') or ''
    bad = ' · did not become the 2026 ME Senate D nominee (Troy Jackson, selected by convention, was)'
    if bad in note:
        note = note.replace(bad, '')
    p['confidence_note'] = (note +
        f' · {TODAY} CORRECTION ({CID}): the prior note on this record (from the Senate pass) was '
        f'misapplied — Baldacci was never a U.S. Senate candidate. He ran in, and lost, the 2026 '
        f'ME-02 U.S. House Democratic primary to Matthew Dunlap (office field was already correct).')
    log.append('joe-baldacci -> note corrected (ME-02 House primary, not Senate; office field untouched, already correct)')

    if not find(cands, 'hannah-pingree'):
        cands.append({
            'name': 'Hannah Pingree', 'slug': 'hannah-pingree', 'state': 'ME',
            'office': 'Governor of Maine (WON Nov 3 2026 general)',
            'jurisdiction': 'State of Maine', 'party': 'D', 'level': 'state',
            'district': None, 'id': 'hannah-pingree-me', 'status': 'active',
            'candidacy_status': 'won', 'website': '', 'photo': '',
            'sources': [PRESS_HERALD, CNN_ME, WIKI_ME_GOV],
            'notes': ('Former director of the Maine Governor\'s Office of Policy Innovation and '
                      'former Speaker of the Maine House of Representatives (2008-2010). Daughter '
                      'of sitting U.S. Rep. Chellie Pingree (ME-01), who is a separate, already-'
                      'tracked record and simply won her own reelection. Hannah Pingree won the '
                      '2026 Maine governor\'s race.'),
            'footnotes': {}, 'answer_footnotes': {},
            # All null for now; refine-records.py applies the correct tier/N-A mask on the
            # next engine pass (run separately right after this script, see runbook note below).
            'scores': {k: [None] * 5 for k in
                       ['sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty',
                        'christian_liberty', 'economic_stewardship', 'election_integrity',
                        'border_immigration', 'self_defense', 'public_justice',
                        'refuse_federal_overreach', 'refuse_state_overreach',
                        'foreign_policy_restraint', 'industry_capture']},
            'profile': {
                'next_election': 2030, 'next_election_type': 'general', 'seat_up_next': False,
                'next_election_date': '2030-11-05', 'confidence': None,
                'confidence_note': f'{TODAY} — ADDED: won the 2026 ME governor race (web-verified). '
                                    f'Night Mill W1 ({CID}). Unscored — awaiting the local grind.',
            },
        })
        log.append('hannah-pingree -> ADDED (won, D, ME Governor)')

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions applied:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
