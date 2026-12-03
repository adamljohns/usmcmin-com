#!/usr/bin/env python3
"""
apply-congress-handover-pilot10-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER pilot batch.

Pilot of 10 for the Jan 3, 2027 Congress handover prep (CID SRC-1203-CONGRESS-HANDOVER).
Does NOT touch any score. Two changes only:

1. Four House + four Senate incumbents who were DEFEATED in the Nov 3, 2026 general
   but whose own record's `status` field was never flipped from 'active' to
   'lame_duck' (candidacy_status on four of them was never even touched — still
   said 'incumbent_seeking_reelection'). Confirmed via Ballotpedia's own incumbent-
   defeat summary (aggregate House/Senate overview pages) cross-referenced against
   the live scorecard.json field-by-field. These four House records are the ONLY
   House seats in the whole 435-seat sweep where candidacy_status still read
   'incumbent_seeking_reelection' after the Nov mill passes — an unambiguous "this
   one was missed" signal, not a judgment call:
     - Mike Lawler (NY-17) — lost to Cait Conley
     - David Valadao (CA-22) — lost to Randy Villegas
     - Brian Fitzpatrick (PA-01) — lost to Bob Harvie
     - Bryan Steil (WI-01) — lost to Mitchell Berman
   Four Senate records where candidacy_status was correctly set to 'lost' by the
   Nov mill pass but the `status` field (which is what find-my-reps.html and
   citizen.html actually filter on) was left at 'active':
     - Dan Sullivan (AK) — lost to Mary Peltola
     - Roger Marshall (KS) — lost to Adam Hamilton
     - Cindy Hyde-Smith (MS) — lost to Scott Colom
     - Jon Husted (OH, special) — lost to Sherrod Brown
   All eight are still in office today and will be until noon Jan 3, 2027 —
   'lame_duck' is the existing, already-used value for exactly this (see Susan
   Collins' ME record, done correctly by an earlier pass, as the working model).

2. Introduces ONE new `status` value, 'member_elect', for two of the new 2026
   winners replacing a defeated incumbent above (Cait Conley NY-17, Randy Villegas
   CA-22). Verified safe before writing a single record:
     - find-my-reps.html's per-state fetch filters to `sts === 'active' || sts
       === 'lame_duck'` (grep confirmed, line ~917) — 'member_elect' is excluded,
       so Find My Reps keeps returning the sitting (lame_duck) incumbent, not the
       member-elect, exactly as ordered.
     - citizen.html's default list filter uses the identical active-or-lame_duck
       test — member-elect records are hidden by default (same bucket as
       lost/former) but remain searchable, matching the existing UX convention
       for "not currently serving."
     - generate-profiles.py's status-banner if/elif chain (active implicit /
       former / lost / lame_duck) has no branch for 'member_elect' — it falls
       through with NO banner, which is correct: the separate, pre-existing
       "Elected" banner (triggered independently by candidacy_status == 'won',
       already shipped and proven on Anthony Bonna's FL-85 page per
       scorecard-person-lifecycle-2026-12-03.md) still renders, so the visitor
       sees "Elected — takes office Jan. 3, 2027", never a current-officeholder
       chip.
     - test-scorecard-invariants.py has exactly one status-aware check (the
       'ghost active+lost' guard) and it keys on candidacy_status in
       ('lost','lost_general'), not on an enumerated status whitelist — a new
       status string cannot trip it.
   Backs up scorecard.json before writing.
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


def mark_lame_duck(cands, slug, seat_label, winner_name, log, sources):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    prior_status = c.get('status')
    prior_cs = c.get('candidacy_status')
    c['status'] = 'lame_duck'
    c['candidacy_status'] = 'lost'
    office = c.get('office') or ''
    suffix = f' (defeated Nov. 3, 2026 by {winner_name} — serves until Jan. 3, 2027)'
    if 'defeated Nov. 3, 2026' not in office and 'LOST Nov 3 2026' not in office:
        c['office'] = office.rstrip() + suffix
    p = c.setdefault('profile', {})
    note = (f'{TODAY} — Congress handover prep: status corrected active -> lame_duck '
            f'(was never updated after losing {seat_label} on Nov 3, 2026; '
            f'candidacy_status was {prior_cs!r}, status was {prior_status!r}). '
            f'Still in office through noon Jan 3, 2027 under the 20th Amendment. ({CID})')
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)
    log.append(f'{slug}: status {prior_status!r}->lame_duck, candidacy_status {prior_cs!r}->lost')


def mark_member_elect(cands, slug, seat_label, predecessor_name, log, sources):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    prior_status = c.get('status')
    c['status'] = 'member_elect'
    p = c.setdefault('profile', {})
    note = (f'{TODAY} — Congress handover prep: status corrected active -> member_elect '
            f'(won {seat_label} Nov 3 2026, replacing {predecessor_name}; does not take '
            f'office until noon Jan 3, 2027 under the 20th Amendment — must not show as '
            f'the current officeholder or on Find My Reps until then). ({CID})')
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)
    log.append(f'{slug}: status {prior_status!r}->member_elect')


def bp(path):
    return f'https://ballotpedia.org/{path}'


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    # Backup
    backup = SCORECARD.parent / f'scorecard.json.bak-pilot10-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup}')

    # --- 1. Four House incumbents, never updated at all post-election ---
    mark_lame_duck(cands, 'mike-lawler', 'NY-17', 'Cait Conley', log,
                    [bp("New_York%27s_17th_Congressional_District_election,_2026")])
    mark_lame_duck(cands, 'david-valadao', 'CA-22', 'Randy Villegas', log,
                    [bp("California%27s_22nd_Congressional_District_election,_2026")])
    mark_lame_duck(cands, 'brian-fitzpatrick', 'PA-01', 'Bob Harvie', log,
                    [bp("Pennsylvania%27s_1st_Congressional_District_election,_2026")])
    mark_lame_duck(cands, 'bryan-steil', 'WI-01', 'Mitchell Berman', log,
                    [bp("Wisconsin%27s_1st_Congressional_District_election,_2026")])

    # --- 2. Four Senate incumbents, candidacy_status updated but status field missed ---
    mark_lame_duck(cands, 'dan-sullivan', 'the AK Senate seat', 'Mary Peltola', log,
                    [bp('United_States_Senate_election_in_Alaska,_2026')])
    mark_lame_duck(cands, 'roger-marshall', 'the KS Senate seat', 'Adam Hamilton', log,
                    ['https://www.npr.org/2026/11/03/g-s1-151587/kansas-senate-race-hamilton-marshall'])
    mark_lame_duck(cands, 'cindy-hyde-smith', 'the MS Senate seat', 'Scott Colom', log,
                    ['https://www.theguardian.com/us-news/2026/nov/11/scott-colom-mississippi-senate-race'])
    mark_lame_duck(cands, 'jon-husted', 'the OH Senate special seat', 'Sherrod Brown', log,
                    [bp('United_States_Senate_special_election_in_Ohio,_2026')])

    # --- 3. Two of the replacement winners -> member_elect (not yet current) ---
    mark_member_elect(cands, 'cait-conley', 'NY-17', 'Mike Lawler', log,
                       [bp("New_York%27s_17th_Congressional_District_election,_2026")])
    mark_member_elect(cands, 'randy-villegas', 'CA-22', 'David Valadao', log,
                       [bp("California%27s_22nd_Congressional_District_election,_2026")])

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
