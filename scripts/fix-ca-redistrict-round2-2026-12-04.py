#!/usr/bin/env python3
"""
scripts/fix-ca-redistrict-round2-2026-12-04.py -- SRC-1204-GENERAL-VERIFY round 7,
second CA addendum. Three items the first CA pass (fix-ca-redistrict-district-
field-2026-12-04.py + fix-general-verify-2026-12-04.py) missed on first sweep:

  1. DEMOTE Mike Thompson (CA-04): lost the general to a fellow Democrat under
     top-two -- Eric Jones (D) defeated incumbent Mike Thompson (D) in
     California's 4th Congressional District, Nov 3 2026 (Ballotpedia CA
     election results, 2026). Status-field only, no district/level touch.
  2. ADD Eric Jones (CA-04): the winner from #1, no existing record.
  3. District-field correction, linda-sanchez: 38 -> 41 (her own office text
     already said "CA-41 (REDISTRICTED from CA-38)"; she won the new CA-41
     general against Mitch Clemmons -- same already-correct status, just a
     stale structured district number, same class of fix as
     fix-ca-redistrict-district-field-2026-12-04.py).
  4. ADD Hilda Solis (CA-38): with Sanchez moved to CA-41, the new CA-38 (not
     the old CA-38) was won by Hilda Solis (D) -- former U.S. Representative
     (CA-32, 2001-2009) and sitting LA County Supervisor -- defeating Pedro
     Casas (R), per Ballotpedia CA election results, 2026. No existing
     federal-level record for her.

Usage:
    python3 scripts/fix-ca-redistrict-round2-2026-12-04.py --dry-run
    python3 scripts/fix-ca-redistrict-round2-2026-12-04.py --apply
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / 'data' / 'scorecard.json'
CID = 'SRC-1204-GENERAL-VERIFY'
TODAY = '2026-12-04'

FEDERAL_NA = {'public_justice', 'refuse_federal_overreach', 'refuse_state_overreach'}
ALL_CATEGORIES = [
    'sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty', 'christian_liberty',
    'economic_stewardship', 'election_integrity', 'border_immigration', 'self_defense',
    'foreign_policy_restraint', 'industry_capture', 'public_justice', 'refuse_federal_overreach',
    'refuse_state_overreach',
]


def make_scores():
    return {cat: (['N/A'] * 5 if cat in FEDERAL_NA else [None] * 5) for cat in ALL_CATEGORIES}


def build_add_record(name, state, district, party, slug, office_note, src1, src2, new_id):
    return {
        'name': name, 'slug': slug, 'office': office_note,
        'jurisdiction': 'United States House of Representatives', 'level': 'federal',
        'party': party, 'district': district, 'state': state, 'id': new_id,
        'scores': make_scores(),
        'notes': f'{office_note}. Added {CID} round 7 CA addendum (independent verification against Ballotpedia). This record has not been scored yet.',
        'photo': '', 'website': '', 'sources': [src1, src2],
        'profile': {
            'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
            'background': None, 'prev_election_opponent': None, 'next_election_contenders': [],
            'next_election_date': '2028-11-07', 'next_election_type': 'general',
            'next_election': 2028, 'seat_up_next': False, 'confidence': None,
            'confidence_note': f'{TODAY} -- ADDED as roster scaffold: won Nov 3 2026 general (web-verified, Ballotpedia). Unscored. {CID}.',
        },
        'footnotes': {}, 'answer_footnotes': {}, 'status': 'member_elect', 'candidacy_status': 'won', 'claims': [],
    }


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--dry-run', action='store_true')
    g.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    d = json.loads(DATA_PATH.read_text())
    cands = d['candidates']

    thompson = next((c for c in cands if c.get('slug') == 'mike-thompson-ca-04'), None)
    sanchez = next((c for c in cands if c.get('slug') == 'linda-sanchez'), None)
    existing_slugs = {c.get('slug') for c in cands}

    actions = []
    if thompson and not (thompson.get('status') == 'lame_duck' and thompson.get('candidacy_status') == 'lost'):
        actions.append(('demote', thompson))
    if sanchez and sanchez.get('district') != 41:
        actions.append(('relevel', sanchez))
    adds = []
    if 'eric-jones-ca-04' not in existing_slugs:
        adds.append(('Eric Jones', 'CA', 4, 'D', 'eric-jones-ca-04',
                      'U.S. Representative-elect CA-04 (won Nov. 3, 2026 general, both candidates Democratic under top-two; defeated incumbent Mike Thompson)',
                      'https://ballotpedia.org/Eric_Jones_(California)', "https://ballotpedia.org/California%27s_4th_Congressional_District_election,_2026"))
    if 'hilda-solis-ca-38' not in existing_slugs:
        adds.append(('Hilda Solis', 'CA', 38, 'D', 'hilda-solis-ca-38',
                      'U.S. Representative-elect CA-38 (won Nov. 3, 2026 general; former U.S. Representative CA-32 2001-2009 and sitting LA County Supervisor; defeated Pedro Casas, R)',
                      'https://ballotpedia.org/Hilda_Solis', "https://ballotpedia.org/California%27s_38th_Congressional_District_election,_2026"))

    print(f'Status/district actions: {len(actions)}')
    for kind, c in actions:
        print(f"  {kind}: {c['name']} ({c['slug']})")
    print(f'ADD actions: {len(adds)}')
    for a in adds:
        print(f'  ADD {a[0]} ({a[1]}-{a[2]})')

    if args.dry_run:
        print('\n--dry-run: no changes written.')
        return

    for kind, c in actions:
        if kind == 'demote':
            c['status'] = 'lame_duck'
            c['candidacy_status'] = 'lost'
            c.setdefault('profile', {})
            note = c['profile'].get('confidence_note') or ''
            c['profile']['confidence_note'] = (note + ' ' if note else '') + (
                f'{TODAY} -- Lost CA-04 general to Eric Jones (D), both Democrats under top-two -- '
                f'Ballotpedia CA election results, 2026. {CID}.')
        elif kind == 'relevel':
            old = c.get('district')
            c['district'] = 41
            c.setdefault('profile', {})
            note = c['profile'].get('confidence_note') or ''
            c['profile']['confidence_note'] = (note + ' ' if note else '') + (
                f'{TODAY} -- district field corrected {old}->41 to match the actual 2026 post-Prop-50 '
                f'map (office text already said CA-41; only the structured field was stale). {CID}.')

    new_id = max((c['id'] for c in cands if isinstance(c.get('id'), int)), default=0) + 1
    for name, state, district, party, slug, office_note, src1, src2 in adds:
        cands.append(build_add_record(name, state, district, party, slug, office_note, src1, src2, new_id))
        new_id += 1

    DATA_PATH.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    print(f'Applied {len(actions)} status/district actions + {len(adds)} ADDs. Total candidates: {len(cands)}.')


if __name__ == '__main__':
    main()
