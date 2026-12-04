#!/usr/bin/env python3
"""
apply-congress-handover-conflated-pilot1-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER round 2,
conflated-record remediation, PILOT (1 of 6).

Per the task's explicit instruction: "work out the right handling using the lifecycle
document's section on changing office level, prove it on one in a worktree, and report
before changing the rest." This is that pilot, on Julia Letlow.

THE PROBLEM: julia-letlow is a single JSON record trying to represent TWO sequential
Congressional offices for the same person — her outgoing LA-05 House seat (status already
correctly 'lame_duck', term ends Jan 3 2027) AND her incoming LA Senate seat (she won the
2026 Senate race, takes office the same moment her House term ends). `candidacy_status:
'won'` on her House record is wrong for her House seat — it was describing her Senate win.

THE RIGHT HANDLING (scorecard-person-lifecycle-2026-12-03.md §1 + §2): this is NOT a §2
same-seat relevel — both House and Senate are level='federal' with an IDENTICAL tier N/A
mask (public_justice/refuse_federal_overreach/refuse_state_overreach N/A, foreign_policy_
restraint/industry_capture scoreable, both chambers). The two offices are sequential, not
overlapping; the cleanest fix is the §1 "add a person" pattern: SPLIT into two records.

  1. EXISTING record (julia-letlow) stays the historical HOUSE record — her scored House
     voting record is true and belongs here forever; it does NOT transfer to the Senate
     seat (zero Senate voting record exists). `status` already correctly 'lame_duck'.
     Fixed: `candidacy_status` 'won' -> 'running_higher_office' (now correctly describes
     her HOUSE-seat outcome — same value already used for Biggs/Schweikert/John James).
     `office` text stripped of the Senate-win clause (moved to the new record).

  2. NEW record (julia-letlow-senate): brand-new, fully unscored federal Senate-elect
     scaffold — same shape as round 1's new_house_member_elect() / the live adam-hamilton
     Senate-elect record. No score copied from the House record.

Writes data/scorecard.json with indent=2, ensure_ascii=False. Backs up before writing.
Idempotent-safe: re-running after the split already happened is a no-op on both records.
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


def new_senate_member_elect(name, slug, state, party, notes, sources, won_note):
    scores = {k: [None] * 5 for k in FED_NULL_CATS}
    scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
    return {
        'name': name, 'slug': slug, 'state': state,
        'office': f'U.S. Senator-elect, {state} ({won_note}; takes office Jan. 3, 2027)',
        'jurisdiction': 'United States Senate', 'party': party,
        'level': 'federal', 'district': None, 'id': slug, 'status': 'member_elect',
        'candidacy_status': 'won', 'website': '', 'photo': '', 'sources': list(sources),
        'notes': notes, 'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
        'profile': {
            'next_election': 2032, 'next_election_type': 'general', 'seat_up_next': True,
            'next_election_date': '2032-11-03', 'confidence': None,
            'confidence_note': f'{TODAY} — ADDED: split out of the conflated {slug.replace("-senate","")} '
                                f'House record (SRC-1203-CONGRESS-HANDOVER round 2, conflated-record pilot). '
                                f'Won the Nov 3, 2026 U.S. Senate general. Does not take office until noon '
                                f'Jan 3, 2027. No score carried over from the House record — zero Senate '
                                f'voting record exists yet; unscored, awaiting the local grind. ({CID})',
        },
    }


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-conflatedpilot1-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    old = find(cands, 'julia-letlow')
    if not old:
        log.append('!! julia-letlow NOT FOUND')
    elif old.get('candidacy_status') == 'running_higher_office':
        log.append('julia-letlow: already split (candidacy_status running_higher_office), no change')
    else:
        old['candidacy_status'] = 'running_higher_office'
        old['office'] = 'U.S. Representative LA-05 (sitting until Jan. 3, 2027 · ran for the LA U.S. Senate seat instead of House reelection)'
        p = old.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover conflated-record fix (PILOT, SRC-1203-CONGRESS-HANDOVER '
                f'round 2): this record was conflating her outgoing LA-05 House seat with her 2026 LA '
                f'Senate win in one object. Split per scorecard-person-lifecycle-2026-12-03.md §1: her '
                f'Senate win now lives on a new record, julia-letlow-senate (member_elect, unscored, no '
                f'House votes carried over). This record stays the historical House record — her scored '
                f'voting record as a Representative is unchanged and remains accurate. candidacy_status '
                f'corrected \'won\' (which wrongly described her SENATE race) -> running_higher_office '
                f'(correctly describes her HOUSE-seat outcome: she did not seek House reelection). Status '
                f'was already correctly lame_duck. ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        log.append("julia-letlow: candidacy_status 'won'->'running_higher_office'; office text stripped of Senate-win clause")

    if not find(cands, 'julia-letlow-senate'):
        cands.append(new_senate_member_elect(
            'Julia Letlow', 'julia-letlow-senate', 'LA', 'R',
            'Won the 2026 U.S. Senate race for Louisiana. Sen. Bill Cassidy lost renomination in the '
            'GOP primary; Letlow (sitting U.S. Representative, LA-05) won the Republican runoff then '
            'the Nov 3, 2026 general. This is a NEW federal Senate seat for her — her House voting '
            'record (2021-2027, LA-05) stays on the separate julia-letlow record as her historical '
            'House service.',
            ['https://ballotpedia.org/Julia_Letlow',
             'https://www.cnn.com/2026/06/27/politics/louisiana-senate-republican-runoff-trump-letlow-fleming-cassidy',
             'https://www.nbcnews.com/politics/2026-election/trump-backed-rep-julia-letlow-wins-louisiana-senate-primary-runoff-rcna351624',
             'https://ballotpedia.org/United_States_Senate_election_in_Louisiana,_2026'],
            'won Nov. 3, 2026 general; GOP runoff winner after Cassidy lost renomination'))
        log.append('julia-letlow-senate -> ADDED (member_elect, R, LA Senate)')
    else:
        log.append('julia-letlow-senate: already exists, no change')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
