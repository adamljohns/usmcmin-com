#!/usr/bin/env python3
"""
apply-congress-handover-il-senate-stratton-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER
round 2.

An EIGHTH conflated record, found completing the Senate half of the seat table (checking
all 35 2026 Senate seats individually rather than inferring from status fields turned up
a missing Illinois winner). Juliana Stratton, Illinois' sitting Lieutenant Governor,
defeated Don Tracy (R) for the IL U.S. Senate seat Dick Durbin is vacating — but her only
scorecard record is her STATE-level Lieutenant Governor record, with the federal Senate
win crammed into that record's office-text string (same pattern as James Talarico/TX,
crossing state/federal levels rather than House/Senate within federal).

  1. EXISTING record (juliana-stratton, IL Lieutenant Governor, level=state): stays the
     historical state-executive record. candidacy_status corrected 'won' (wrongly
     described the FEDERAL Senate race) -> 'running_higher_office'. status corrected
     active -> lame_duck (sitting through the end of her LG term, not returning — no
     early-resignation quirk found for Illinois, standard Jan 3, 2027 timeline).

  2. NEW record (juliana-stratton-senate): federal, IL, Senate, status='member_elect',
     candidacy_status='won', unscored, next_election 2032 (regular Class 2 full term).

Sources (two, confirmed 2026-12-03):
  https://www.cbsnews.com/chicago/news/illinois-senate-election-results-2026/
  https://www.nbcchicago.com/news/local/chicago-politics/illinois-senate-election-juliana-stratton-defeats-don-tracy-nbc-news-projects/4011549/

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
    'https://www.cbsnews.com/chicago/news/illinois-senate-election-results-2026/',
    'https://www.nbcchicago.com/news/local/chicago-politics/illinois-senate-election-juliana-stratton-defeats-don-tracy-nbc-news-projects/4011549/',
]


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-ilstratton-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    old = find(cands, 'juliana-stratton')
    if not old:
        log.append('!! juliana-stratton NOT FOUND')
    elif old.get('candidacy_status') == 'running_higher_office':
        log.append('juliana-stratton: already split, no change')
    else:
        old['candidacy_status'] = 'running_higher_office'
        old['status'] = 'lame_duck'
        old['office'] = 'Lieutenant Governor of Illinois (sitting · ran for the U.S. Senate instead of seeking another term)'
        p = old.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover 8th conflated-record fix (SRC-1203-CONGRESS-HANDOVER round 2): '
                 f'this record was conflating her Illinois Lieutenant Governor seat (level=state) with her 2026 '
                 f'U.S. Senate win in one object — found completing the Senate half of the seat table. Split per '
                 f'scorecard-person-lifecycle-2026-12-03.md §1/§2: her Senate win now lives on a new federal '
                 f'record, juliana-stratton-senate (member_elect, unscored). This record stays the historical '
                 f'state-executive record. candidacy_status corrected \'won\' -> running_higher_office; status '
                 f'corrected active -> lame_duck. ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        log.append("juliana-stratton (IL Lt. Gov, state): status active->lame_duck, candidacy_status 'won'->'running_higher_office', office text cleaned")

    if not find(cands, 'juliana-stratton-senate'):
        scores = {k: [None] * 5 for k in FED_NULL_CATS}
        scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
        cands.append({
            'name': 'Juliana Stratton', 'slug': 'juliana-stratton-senate', 'state': 'IL',
            'office': 'U.S. Senator-elect, Illinois (defeated Don Tracy Nov. 3, 2026, replacing retiring Dick '
                      'Durbin; takes office Jan. 3, 2027)',
            'jurisdiction': 'United States Senate', 'party': 'D',
            'level': 'federal', 'district': None, 'id': 'juliana-stratton-senate', 'status': 'member_elect',
            'candidacy_status': 'won', 'website': '', 'photo': '', 'sources': list(SOURCES),
            'notes': 'Won the 2026 U.S. Senate race for Illinois, defeating Don Tracy (R) — replacing retiring '
                     'Sen. Dick Durbin. Sitting Illinois Lieutenant Governor at the time of the race (that record '
                     'stays separate as her historical state-executive service). This is a NEW federal Senate '
                     'seat for her — no federal voting record exists yet.',
            'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
            'profile': {
                'next_election': 2032, 'next_election_type': 'general', 'seat_up_next': True,
                'next_election_date': '2032-11-03', 'confidence': None,
                'confidence_note': f'{TODAY} — ADDED: split out of the conflated juliana-stratton state Lt. '
                                   f'Governor record (SRC-1203-CONGRESS-HANDOVER round 2). Won the Nov 3, 2026 '
                                   f'U.S. Senate general. Does not take office until noon Jan 3, 2027. Unscored — '
                                   f'awaiting the local grind. ({CID})',
            },
        })
        log.append('juliana-stratton-senate -> ADDED (member_elect, D, IL Senate)')
    else:
        log.append('juliana-stratton-senate: already exists, no change')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
