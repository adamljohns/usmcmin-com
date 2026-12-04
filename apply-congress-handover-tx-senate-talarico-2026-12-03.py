#!/usr/bin/env python3
"""
apply-congress-handover-tx-senate-talarico-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER
round 2.

A SEVENTH conflated record, found while cross-checking the full Senate seat table against
senatordb.com's 2026 results index and confirming on AP/CBS/NBC/Texas Tribune: James
Talarico defeated Ken Paxton for Texas' U.S. Senate seat Nov 3, 2026 — a historic D flip,
Texas' first Democratic Senate win since 1988 — but his ONLY scorecard record is his
Texas STATE House seat (District 50, level='state'), with the federal Senate win crammed
into that state record's office-text string. The main handover script's Pass-0 conflated-
record guard only scans level=='federal' records, so this one was never flagged — it's the
same bug pattern (one record, two sequential offices) but crossing state/federal levels
instead of House/Senate within federal, closer to the lifecycle doc's §2 LePage/Tipping
case than the other 6. Handled the same way regardless: split per §1.

  1. EXISTING record (james-talarico, TX House District 50, level=state): stays the
     historical state-legislative record. candidacy_status corrected 'won' (wrongly
     described the FEDERAL Senate race) -> 'running_higher_office' (correctly describes
     his STATE-seat outcome — he didn't seek state house reelection). status corrected
     active -> lame_duck (sitting through the end of his state term, not returning).

  2. NEW record (james-talarico-senate): federal, TX, Senate, level='federal',
     jurisdiction='United States Senate', status='member_elect' (no evidence of an early-
     seating quirk for Texas — standard Jan 3, 2027 timeline, unlike OH/OK), candidacy_
     status='won', unscored (zero federal voting record exists), next_election 2032
     (regular Class 2 full six-year term).

Sources (two, confirmed 2026-12-03):
  https://apnews.com/article/texas-senate-talarico-paxton-midterm-election-66df71a7c2bfa962cffd4134ef1a0364
  https://www.texastribune.org/2026/11/03/texas-ken-paxton-james-talarico-us-senate-elections-2026/

Writes data/scorecard.json with indent=2, ensure_ascii=False. Backs up before writing.
Idempotent-safe.
"""
import json
import shutil
from pathlib import Path
from datetime import datetime

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-03'
CID = 'CID SRC-1203-CONGRESS-HANDOVER'

FED_NULL_CATS = ['sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty',
                 'christian_liberty', 'economic_stewardship', 'election_integrity',
                 'border_immigration', 'self_defense', 'foreign_policy_restraint',
                 'industry_capture']
FED_NA_CATS = ['public_justice', 'refuse_federal_overreach', 'refuse_state_overreach']

SOURCES = [
    'https://apnews.com/article/texas-senate-talarico-paxton-midterm-election-66df71a7c2bfa962cffd4134ef1a0364',
    'https://www.texastribune.org/2026/11/03/texas-ken-paxton-james-talarico-us-senate-elections-2026/',
    'https://www.cbsnews.com/news/texas-2026-senate-james-talarico-ken-paxton/',
]


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-txtalarico-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    old = find(cands, 'james-talarico')
    if not old:
        log.append('!! james-talarico NOT FOUND')
    elif old.get('candidacy_status') == 'running_higher_office':
        log.append('james-talarico: already split, no change')
    else:
        old['candidacy_status'] = 'running_higher_office'
        old['status'] = 'lame_duck'
        old['office'] = 'Texas State Representative, District 50 (sitting · ran for the U.S. Senate instead of state house reelection)'
        p = old.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover 7th conflated-record fix (SRC-1203-CONGRESS-HANDOVER round 2): '
                 f'this record was conflating his TX House District 50 state seat (level=state) with his 2026 '
                 f'U.S. Senate win in one object — found cross-checking the full Senate seat table, not caught by '
                 f'the main script\'s Pass-0 guard (which only scans level==federal records). Split per '
                 f'scorecard-person-lifecycle-2026-12-03.md §1/§2: his Senate win now lives on a new federal '
                 f'record, james-talarico-senate (member_elect, unscored, no state votes carried over). This '
                 f'record stays the historical state House record. candidacy_status corrected \'won\' (wrongly '
                 f'described the SENATE race) -> running_higher_office; status corrected active -> lame_duck '
                 f'(sitting through the end of his state term, not returning). ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        log.append("james-talarico (TX House D50, state): status active->lame_duck, candidacy_status 'won'->'running_higher_office', office text cleaned")

    if not find(cands, 'james-talarico-senate'):
        scores = {k: [None] * 5 for k in FED_NULL_CATS}
        scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
        cands.append({
            'name': 'James Talarico', 'slug': 'james-talarico-senate', 'state': 'TX',
            'office': 'U.S. Senator-elect, Texas (defeated Ken Paxton Nov. 3, 2026 — first TX Democratic Senate '
                      'win since 1988; takes office Jan. 3, 2027)',
            'jurisdiction': 'United States Senate', 'party': 'D',
            'level': 'federal', 'district': None, 'id': 'james-talarico-senate', 'status': 'member_elect',
            'candidacy_status': 'won', 'website': '', 'photo': '', 'sources': list(SOURCES),
            'notes': 'Won the 2026 U.S. Senate race for Texas, defeating Attorney General Ken Paxton (R) — the '
                     'first Texas Democratic U.S. Senate win since 1988. Sitting Texas State House member, '
                     'District 50, at the time of the race (that record stays separate as his historical state '
                     'legislative service). This is a NEW federal Senate seat for him — no federal voting record '
                     'exists yet.',
            'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
            'profile': {
                'next_election': 2032, 'next_election_type': 'general', 'seat_up_next': True,
                'next_election_date': '2032-11-03', 'confidence': None,
                'confidence_note': f'{TODAY} — ADDED: split out of the conflated james-talarico state-House record '
                                   f'(SRC-1203-CONGRESS-HANDOVER round 2). Won the Nov 3, 2026 U.S. Senate general. '
                                   f'Does not take office until noon Jan 3, 2027 (standard timeline, no early-'
                                   f'seating quirk found for Texas, unlike OH/OK). Unscored — awaiting the local '
                                   f'grind. ({CID})',
            },
        })
        log.append('james-talarico-senate -> ADDED (member_elect, D, TX Senate)')
    else:
        log.append('james-talarico-senate: already exists, no change')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
