#!/usr/bin/env python3
"""
apply-congress-handover-house-replacement-seats-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER
round 2.

Found while cross-checking the full House seat table: when a sitting House member ran for
Senate instead of House reelection (the 6 conflated-record people, minus Letlow and Hern
who are already handled), round 1 and this round's earlier conflated-record split work
only ever added the SENATE side of the split. Nobody ever added the person who actually
WON the now-open HOUSE seat in the Nov 3, 2026 general — a straightforward open-seat
coverage gap, same class as TX-23/TN-9 from round 1, just not previously noticed because
the conflated predecessor's own record (now correctly lame_duck) still LOOKED like "this
seat is handled" at a glance.

Four House seats, four new member_elect records (web-verified, two sources each,
confirmed 2026-12-03):

  - AL-01 (Barry Moore's old seat): Jerry Carl (R) won — the same Jerry Carl who held this
    seat 2021-2025 before losing the 2024 GOP primary to Moore.
    https://www.al.com/election/2026/11/jerry-carl-returns-to-congress-with-alabama-district-1-win.html
    https://www.wkrg.com/news/your-local-election-hq/jerry-carl-wins-alabama-house/

  - KY-06 (Andy Barr's old seat): Zach Dembo (D) defeated Ralph Alvarado (R), 52.7%-43.3%
    — a Democratic flip.
    https://ballotpedia.org/Kentucky%27s_6th_Congressional_District_election,_2026
    https://www.nytimes.com/interactive/2026/11/03/us/elections/results-kentucky-us-house-6.html

  - WY-AL (Harriet Hageman's old seat): Chuck Gray (R), sitting WY Secretary of State,
    defeated Democrat Lisa Kinney and two others.
    https://cowboystatedaily.com/2026/11/03/republican-chuck-gray-wins-wyomings-u-s-house-seat/
    https://oilcity.news/community/elections/2026/11/03/election-2026-gray-to-succeed-hageman-as-wyomings-next-us-house-representative/

  - NH-01 (Chris Pappas's old seat): Stefany Shaheen (D) defeated Anthony DiLorenzo (R).
    https://news.ballotpedia.org/2026/11/05/stefany-shaheen-defeated-anthony-dilorenzo-in-the-general-election-for-new-hampshires-1st-congressional-district/
    https://www.unionleader.com/news/local-news/two-versions-of-shaheen-dilorenzo-cd1-story-appear-below-866817c9

Status member_elect for all four (standard Jan 3, 2027 timeline — no early-seating quirk
found for any of these four states, unlike OH/OK). next_election 2028 (House).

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


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def new_house_member_elect(name, slug, state, district, party, notes, sources, won_note):
    scores = {k: [None] * 5 for k in FED_NULL_CATS}
    scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
    return {
        'name': name, 'slug': slug, 'state': state,
        'office': f'U.S. Representative {state}-{district:02d} (elect · {won_note}; takes office Jan. 3, 2027)',
        'jurisdiction': 'United States House of Representatives', 'party': party,
        'level': 'federal', 'district': district, 'id': slug, 'status': 'member_elect',
        'candidacy_status': 'won', 'website': '', 'photo': '', 'sources': list(sources),
        'notes': notes, 'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
        'profile': {
            'next_election': 2028, 'next_election_type': 'general', 'seat_up_next': True,
            'next_election_date': '2028-11-07', 'confidence': None,
            'confidence_note': f'{TODAY} — ADDED: coverage-gap fix (SRC-1203-CONGRESS-HANDOVER round 2). Won the '
                                f'Nov 3, 2026 U.S. House general for the open seat vacated by the predecessor who '
                                f'ran for Senate instead. Does not take office until noon Jan 3, 2027. Unscored — '
                                f'awaiting the local grind. ({CID})',
        },
    }


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-houserepl-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    seats = [
        ('jerry-carl-al-01', 'Jerry Carl', 'AL', 1, 'R',
         'Won the AL-01 U.S. House general Nov 3, 2026, the seat he held 2021-2025 before losing the 2024 GOP '
         'primary to Barry Moore (who moved up to the U.S. Senate in 2026). Returns to Congress for the seat '
         'Moore vacated.',
         ['https://www.al.com/election/2026/11/jerry-carl-returns-to-congress-with-alabama-district-1-win.html',
          'https://www.wkrg.com/news/your-local-election-hq/jerry-carl-wins-alabama-house/'],
         'won Nov. 3, 2026 general, replacing Barry Moore (moved to U.S. Senate)'),
        ('zach-dembo-ky-06', 'Zach Dembo', 'KY', 6, 'D',
         'Won the KY-06 U.S. House general Nov 3, 2026, 52.7% to Ralph Alvarado (R) 43.3% — a Democratic flip of '
         'the open seat Andy Barr vacated to run for the U.S. Senate.',
         ['https://ballotpedia.org/Kentucky%27s_6th_Congressional_District_election,_2026',
          'https://www.nytimes.com/interactive/2026/11/03/us/elections/results-kentucky-us-house-6.html'],
         'won Nov. 3, 2026 general (D flip), replacing Andy Barr (moved to U.S. Senate)'),
        ('chuck-gray-wy-al', 'Chuck Gray', 'WY', 0, 'R',
         "Won Wyoming's at-large U.S. House general Nov 3, 2026. Sitting Wyoming Secretary of State at the time "
         'of the race; defeated Democrat Lisa Kinney and two minor-party candidates. Replaces Harriet Hageman, '
         'who moved up to the U.S. Senate in 2026.',
         ['https://cowboystatedaily.com/2026/11/03/republican-chuck-gray-wins-wyomings-u-s-house-seat/',
          'https://oilcity.news/community/elections/2026/11/03/election-2026-gray-to-succeed-hageman-as-wyomings-next-us-house-representative/'],
         'won Nov. 3, 2026 general, replacing Harriet Hageman (moved to U.S. Senate)'),
        ('stefany-shaheen-nh-01', 'Stefany Shaheen', 'NH', 1, 'D',
         'Won the NH-01 U.S. House general Nov 3, 2026, defeating Anthony DiLorenzo (R). Replaces Chris Pappas, '
         'who moved up to the U.S. Senate in 2026.',
         ['https://news.ballotpedia.org/2026/11/05/stefany-shaheen-defeated-anthony-dilorenzo-in-the-general-election-for-new-hampshires-1st-congressional-district/',
          'https://www.unionleader.com/news/local-news/two-versions-of-shaheen-dilorenzo-cd1-story-appear-below-866817c9'],
         'won Nov. 3, 2026 general, replacing Chris Pappas (moved to U.S. Senate)'),
    ]

    for slug, name, state, district, party, notes, sources, won_note in seats:
        if find(cands, slug):
            log.append(f'{slug}: already exists, no change')
            continue
        cands.append(new_house_member_elect(name, slug, state, district, party, notes, sources, won_note))
        log.append(f'{slug} -> ADDED (member_elect, {party}, {state}-{district:02d})')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
