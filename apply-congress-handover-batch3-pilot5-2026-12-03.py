#!/usr/bin/env python3
"""
apply-congress-handover-batch3-pilot5-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER round 2,
batch 3 pilot.

Continues the pilot-10 / batch-2 passes (round 1). This is the FIRST FIVE of the 34-name
batch-3 queue documented in PHASE1-FINDINGS-2026-12-03.md ("Batch-3 queue" section) —
confirmed real flip/open-seat 2026 winners still status='active' weeks before they take
office Jan 3, 2027. Per the task's own instruction ("pilot five, read the five live pages
and Find My Reps for those districts, then the rest"), this script converts only 5; the
remaining 27 are apply-congress-handover-batch3-rest-2026-12-03.py, run only after this
pilot is built, tested, pushed, and spot-checked live.

Two of the five also require a PREDECESSOR fix found during this pass's verification
(not previously caught): Andy Biggs (AZ-5) and David Schweikert (AZ-1) both ran for higher
office in 2026 (AZ Governor and AZ Senate primary respectively) and did NOT seek House
reelection — same pattern as John James (MI-10) and Darrell Issa (CA-48), both already
correctly lame_duck. Biggs and Schweikert's OWN House records were simply never touched
by that earlier pass; still status='active' today.

Sourcing: each winner's own `sources` array already on file carries 2+ independent URLs
from the prior Night Mill W1 pass (CID MBP-1201-MILL-W1). This script cites the two most
load-bearing of the existing URLs in each confidence_note rather than re-deriving sourcing
from scratch.

Idempotent-safe: if run twice, a record already at the target status is a no-op (status
unchanged, no duplicate note appended — checked via substring match on the confidence_note).

Writes data/scorecard.json with indent=2, ensure_ascii=False (the repo's real convention,
confirmed on origin/main as of 2026-12-03 round 2). Backs up before writing
(scorecard.json.bak-* — gitignored, do NOT commit).
"""
import json
import shutil
from pathlib import Path
from datetime import datetime

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-03'
CID = 'CID SRC-1203-CONGRESS-HANDOVER'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def mark_member_elect(cands, slug, seat_label, predecessor_name, log, src1, src2):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    prior_status = c.get('status')
    if prior_status == 'member_elect':
        log.append(f'{slug}: already member_elect, no change')
        return
    c['status'] = 'member_elect'
    p = c.setdefault('profile', {})
    note = (f'{TODAY} — Congress handover prep batch 3 pilot: status corrected active -> '
            f'member_elect (won {seat_label} Nov 3 2026, replacing {predecessor_name}; does '
            f'not take office until noon Jan 3, 2027 under the 20th Amendment). Two sources '
            f'already on file: {src1} ; {src2}. ({CID})')
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    log.append(f'{slug}: status {prior_status!r}->member_elect')


def mark_predecessor_lame_duck(cands, slug, seat_label, reason, log):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    prior_status = c.get('status')
    if prior_status == 'lame_duck':
        log.append(f'{slug}: already lame_duck, no change')
        return
    c['status'] = 'lame_duck'
    p = c.setdefault('profile', {})
    note = (f'{TODAY} — Congress handover prep batch 3 pilot CORRECTION: status active -> '
            f'lame_duck. {reason} Still the sitting {seat_label} member through Jan 3, 2027, '
            f'but not returning after — same pattern already correctly applied to John '
            f'James (MI-10) and Darrell Issa (CA-48). ({CID})')
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    log.append(f'{slug}: status {prior_status!r}->lame_duck (predecessor fix)')


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-batch3pilot5-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    mark_predecessor_lame_duck(
        cands, 'andy-biggs', 'AZ-5',
        'Ran for 2026 AZ Governor (R primary 8/4/2026); did not seek AZ-05 House reelection.', log)
    mark_predecessor_lame_duck(
        cands, 'david-schweikert', 'AZ-1',
        'Withdrew Sept 30 2025 to run for 2026 AZ Governor; did not seek AZ-01 House reelection.', log)

    mark_member_elect(cands, 'adrian-boafo', 'MD-5', 'Steny Hoyer (not running)', log,
        'https://ballotpedia.org/Adrian_Boafo',
        'https://www.baltimoresun.com/2026/11/03/adrian-boafo-maryland-5th-district-election-steny-hoyer/')
    mark_member_elect(cands, 'scott-wiener-ca-11', 'CA-11', 'Nancy Pelosi (not running)', log,
        'https://ballotpedia.org/California%27s_11th_Congressional_District_election,_2026',
        'https://ballotpedia.org/Scott_Wiener')
    mark_member_elect(cands, 'mark-lamb', 'AZ-5', 'Andy Biggs (ran for governor)', log,
        'https://ballotpedia.org/Arizona%27s_5th_Congressional_District_election,_2026',
        'https://ktar.com/arizona-politics-news/election/mark-lamb-lee-election-results-cd5')
    mark_member_elect(cands, 'amish-shah-az-01', 'AZ-1', 'David Schweikert (ran for governor)', log,
        'https://ballotpedia.org/Arizona%27s_1st_Congressional_District_election,_2026',
        'https://www.kjzz.org/elections/2026-11-05/democrat-amish-shah-wins-arizona-congressional-district-1-seat-over-jay-feely-elex')
    mark_member_elect(cands, 'abdul-el-sayed', 'MI Senate', 'Gary Peters (not running)', log,
        'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Michigan',
        'https://www.npr.org/2026/11/04/g-s1-150029/michigan-senate-race-abdul-el-sayed-mike-rogers')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
