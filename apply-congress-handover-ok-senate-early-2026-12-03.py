#!/usr/bin/env python3
"""
apply-congress-handover-ok-senate-early-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER round 2.

THIRD early-handover special found (task named OH + FL; this one turned up while cross-
checking the aggregate Senate table against senatordb.com's 2026 results index, then
confirmed on Roll Call, 2026-11-30, and two local TV/news outlets). Oklahoma has the same
"appointed senator is only temporary, ends on certification" rule as Ohio — but unlike
Ohio (Dec 15 trigger, still in the future as of today), Oklahoma's ALREADY HAPPENED:

- Markwayne Mullin resigned his OK Senate seat earlier in 2026 to join the Trump cabinet
  (DHS secretary). Gov. Stitt appointed Alan Armstrong (temporary).
- Kevin Hern (sitting U.S. Rep, OK-01) won the Nov 3, 2026 general for that seat (NOT
  technically a special — Oklahoma law barred Armstrong from running; this is Hern's own
  full new 6-year term, 2027-2033, next regular election correctly 2032, already set
  right by this round's earlier conflated-record fix — no next_election change needed).
- Because Armstrong's appointment was temporary, Oklahoma's AG ruled Hern could be seated
  EARLY, as soon as results certified: Hern resigned his House seat Friday, Nov 27, 2026,
  and took the Senate oath Monday, Nov 30, 2026 — a WEEK BEFORE today (2026-12-03). He is
  ALREADY the sitting senator right now, not a Jan-3 item, not even a Dec-15-style future
  item — this one needs fixing immediately.
- Mark Tedford (a former OK state representative, HD-69) won the resulting OK-01 special
  and was ALSO sworn in Monday, Nov 30, 2026, the same day.

Fixes (all already happened — no time guard needed, unlike the OH Dec-15 script):
  - kevin-hern (OK-01 House): status lame_duck -> former (resigned, not merely term-out);
    candidacy_status running_higher_office -> resigned.
  - kevin-hern-senate: status member_elect -> active (already sworn in); candidacy_status
    won -> incumbent_seeking_reelection. next_election already correctly 2032 (full new
    term, not a remainder) — untouched.
  - alan-armstrong: status active -> former (replaced Nov 30, 2026).
  - mark-tedford (OK House District 69, state level): status active -> former (left to
    take the federal seat).
  - NEW record mark-tedford-ok-01 (federal, OK-01 House): active, incumbent_seeking_
    reelection, next_election 2028.

Sources (two, confirmed 2026-12-03):
  https://rollcall.com/2026/11/30/oklahomas-armstrong-out-hern-and-tedford-in
  https://tulsaflyer.org/2026/11/03/government/post/hern-takes-senate-race-tedford-wins-house-seat/
  https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Oklahoma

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
    'https://rollcall.com/2026/11/30/oklahomas-armstrong-out-hern-and-tedford-in',
    'https://tulsaflyer.org/2026/11/03/government/post/hern-takes-senate-race-tedford-wins-house-seat/',
    'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Oklahoma',
]


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def note_append(record, note):
    p = record.setdefault('profile', {})
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-oksenate-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    kh = find(cands, 'kevin-hern')
    if kh and kh.get('status') != 'former':
        kh['status'] = 'former'
        kh['candidacy_status'] = 'resigned'
        note_append(kh, f'{TODAY} — Congress handover OK Senate early-handover fix (SRC-1203-CONGRESS-HANDOVER '
                         f'round 2): resigned the OK-01 House seat Nov 27, 2026 to take the Senate seat (sworn in '
                         f'Nov 30, 2026). status corrected lame_duck -> former (he already left, not merely '
                         f'serving out his term); candidacy_status corrected running_higher_office -> resigned. '
                         f'({CID})')
        log.append("kevin-hern (House OK-01): status 'lame_duck'->'former', candidacy_status 'running_higher_office'->'resigned'")
    elif kh:
        log.append('kevin-hern: already former, no change')
    else:
        log.append('!! kevin-hern NOT FOUND')

    khs = find(cands, 'kevin-hern-senate')
    if khs and khs.get('status') != 'active':
        khs['status'] = 'active'
        khs['candidacy_status'] = 'incumbent_seeking_reelection'
        note_append(khs, f'{TODAY} — Congress handover OK Senate early-handover fix (SRC-1203-CONGRESS-HANDOVER '
                          f'round 2): ALREADY sworn in Nov 30, 2026 (Oklahoma AG ruled he could be seated early '
                          f'since appointee Alan Armstrong\'s tenure was only temporary, ending on certification — '
                          f'same legal pattern as Ohio\'s Dec 15 rule, but this one already happened, a week before '
                          f'today). status corrected member_elect -> active; candidacy_status won -> '
                          f'incumbent_seeking_reelection. next_election was already correctly 2032 (this is his own '
                          f'full new 6-year term, not a remainder — unlike OH/FL, Oklahoma law barred the appointee '
                          f'from running for the full term, so Hern\'s win IS the regular 2026-2032 cycle seat). '
                          f'({CID})')
        log.append("kevin-hern-senate: status 'member_elect'->'active', candidacy_status 'won'->'incumbent_seeking_reelection'")
    elif khs:
        log.append('kevin-hern-senate: already active, no change')
    else:
        log.append('!! kevin-hern-senate NOT FOUND')

    aa = find(cands, 'alan-armstrong')
    if aa and aa.get('status') != 'former':
        aa['status'] = 'former'
        note_append(aa, f'{TODAY} — Congress handover OK Senate early-handover fix (SRC-1203-CONGRESS-HANDOVER '
                         f'round 2): temporary appointment ended Nov 30, 2026 when Kevin Hern was sworn in to the '
                         f'seat he won outright Nov 3, 2026. ({CID})')
        log.append('alan-armstrong: status active -> former')
    elif aa:
        log.append('alan-armstrong: already former, no change')
    else:
        log.append('!! alan-armstrong NOT FOUND')

    mt_state = find(cands, 'mark-tedford')
    if mt_state and mt_state.get('level') == 'state' and mt_state.get('status') != 'former':
        mt_state['status'] = 'former'
        mt_state['candidacy_status'] = 'resigned'
        note_append(mt_state, f'{TODAY} — Congress handover OK-01 early-handover fix (SRC-1203-CONGRESS-HANDOVER '
                               f'round 2): left OK House District 69 to take the U.S. House OK-01 seat (sworn in '
                               f'Nov 30, 2026) — see new federal record mark-tedford-ok-01. ({CID})')
        log.append('mark-tedford (OK House HD-69, state): status active -> former, candidacy_status -> resigned')
    elif mt_state:
        log.append('mark-tedford (state): already former, no change')
    else:
        log.append('!! mark-tedford (state record) NOT FOUND')

    if not find(cands, 'mark-tedford-ok-01'):
        scores = {k: [None] * 5 for k in FED_NULL_CATS}
        scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
        cands.append({
            'name': 'Mark Tedford', 'slug': 'mark-tedford-ok-01', 'state': 'OK',
            'office': 'U.S. Representative OK-01 (won the Nov. 3, 2026 general after Kevin Hern vacated the seat '
                      'for the Senate; sworn in Nov. 30, 2026)',
            'jurisdiction': 'United States House of Representatives', 'party': 'R',
            'level': 'federal', 'district': 1, 'id': 'mark-tedford-ok-01', 'status': 'active',
            'candidacy_status': 'incumbent_seeking_reelection', 'website': '', 'photo': '',
            'sources': list(SOURCES),
            'notes': 'Won the OK-01 U.S. House seat Kevin Hern vacated to take Oklahoma\'s U.S. Senate seat. '
                     'Emerged first in a crowded June 2026 GOP primary (short of a majority), then defeated Tulsa '
                     'Public Schools board member John Croisant in the Nov 3, 2026 general. Sworn in Nov 30, 2026 '
                     '— ALREADY the currently-serving representative, not a Jan-3 item. Former Oklahoma state '
                     'representative, HD-69 (4 years) — that record stays separate, now closed out as former.',
            'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
            'profile': {
                'next_election': 2028, 'next_election_type': 'general', 'seat_up_next': True,
                'next_election_date': '2028-11-07', 'confidence': None,
                'confidence_note': f'{TODAY} — ADDED (SRC-1203-CONGRESS-HANDOVER round 2): already sworn in Nov 30, '
                                   f'2026, part of the same early-handover event as Kevin Hern\'s Senate seating. '
                                   f'Unscored — awaiting the local grind; no score carried over from his state-'
                                   f'legislative record. ({CID})',
            },
        })
        log.append('mark-tedford-ok-01 -> ADDED (active, R, OK-01, already serving since 2026-11-30)')
    else:
        log.append('mark-tedford-ok-01: already exists, no change')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
