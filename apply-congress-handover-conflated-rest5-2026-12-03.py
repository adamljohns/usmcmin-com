#!/usr/bin/env python3
"""
apply-congress-handover-conflated-rest5-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER round 2,
conflated-record remediation, remaining 5 (of 6).

Applies the exact split pattern proven on Julia Letlow (apply-congress-handover-conflated-
pilot1-2026-12-03.py, built/tested/pushed/spot-checked live first) to the other 5 real
conflated records flagged by the handover script's Pass 0 guard: Barry Moore (AL-01 ->
AL Senate), Andy Barr (KY-06 -> KY Senate), Harriet Hageman (WY-AL -> WY Senate), Chris
Pappas (NH-01 -> NH Senate), Kevin Hern (OK-01 -> OK Senate).

ONE DIFFERENCE FROM THE PILOT: Julia Letlow's House record was already status='lame_duck'
from round 1. These 5 were never touched at all — still status='active' today, which is
WRONG the same way the batch-3 queue was wrong (they ARE currently still the sitting House
member, correctly active right now, but they will NOT return after Jan 3 — same pattern as
Andy Biggs / David Schweikert / John James / Darrell Issa, all already-fixed). So each of
these 5 gets status 'active' -> 'lame_duck' IN ADDITION to the candidacy_status + office-
text fix, then the same new-Senate-record add as the pilot.

All 5 Senate seats are regular Class 2, full six-year term 2027-2033, next regular election
2032 — none is a special-cycle election (confirmed: Kevin Hern's OK seat descriptive text
says "Mullin-vacancy special-cycle seat" referring to how the seat's six-year cycle got
aligned back in 2022 when Mullin won a special to finish Inhofe's term through Jan 2027 —
the 2026 election for that seat is itself a normal regular general, not a special).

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
            'confidence_note': f'{TODAY} — ADDED: split out of the conflated House record '
                                f'(SRC-1203-CONGRESS-HANDOVER round 2). Won the Nov 3, 2026 '
                                f'U.S. Senate general. Does not take office until noon Jan 3, '
                                f'2027. No score carried over from the House record — zero '
                                f'Senate voting record exists yet; unscored, awaiting the '
                                f'local grind. ({CID})',
        },
    }


def split_one(cands, house_slug, house_seat_label, house_office_text, senate_slug, state,
              party, senate_notes, senate_sources, won_note, log):
    old = find(cands, house_slug)
    if not old:
        log.append(f'!! {house_slug} NOT FOUND')
    elif old.get('candidacy_status') == 'running_higher_office':
        log.append(f'{house_slug}: already split, no change')
    else:
        prior_status = old.get('status')
        old['status'] = 'lame_duck'
        old['candidacy_status'] = 'running_higher_office'
        old['office'] = house_office_text
        p = old.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover conflated-record fix (SRC-1203-CONGRESS-HANDOVER '
                f'round 2): this record was conflating the outgoing {house_seat_label} House seat '
                f'with the 2026 {state} Senate win in one object. Split per scorecard-person-'
                f'lifecycle-2026-12-03.md §1 (same pattern proven on Julia Letlow): the Senate '
                f'win now lives on a new record, {senate_slug} (member_elect, unscored, no House '
                f'votes carried over). This record stays the historical House record — scored '
                f'House voting record unchanged. status corrected active -> lame_duck (sitting '
                f'through Jan 3, 2027, not returning — same pattern as Biggs/Schweikert/James/'
                f'Issa). candidacy_status corrected \'won\' (wrongly described the SENATE race) -> '
                f'running_higher_office (correctly describes the HOUSE-seat outcome). ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        log.append(f"{house_slug}: status {prior_status!r}->lame_duck, candidacy_status 'won'->'running_higher_office', office text cleaned")

    if not find(cands, senate_slug):
        name = old.get('name') if old else senate_slug
        cands.append(new_senate_member_elect(
            name, senate_slug, state, party, senate_notes, senate_sources, won_note))
        log.append(f'{senate_slug} -> ADDED (member_elect, {party}, {state} Senate)')
    else:
        log.append(f'{senate_slug}: already exists, no change')


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-conflatedrest5-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    split_one(
        cands, 'barry-moore', 'AL-01',
        'U.S. Representative AL-01 (sitting until Jan. 3, 2027 · ran for the AL U.S. Senate seat instead of House reelection)',
        'barry-moore-senate', 'AL', 'R',
        'Won the 2026 U.S. Senate race for Alabama (Tommy Tuberville\'s open seat, Tuberville ran for '
        'Governor). Sitting U.S. Representative, AL-01, at the time of the race. This is a NEW federal '
        'Senate seat for him — his House voting record stays on the separate barry-moore record.',
        ['https://ballotpedia.org/Barry_Moore',
         'https://alabamareflector.com/2026/05/20/steve-marshall-concedes-in-u-s-senate-race-barry-moore-jared-hudson-go-to-gop-runoff/',
         'https://www.al.com/election/2026/11/barry-moore-wins-us-senate-seat.html',
         'https://ballotpedia.org/United_States_Senate_election_in_Alabama,_2026'],
        'won Nov. 3, 2026 general; Tuberville open seat', log)

    split_one(
        cands, 'andy-barr', 'KY-06',
        'U.S. Representative KY-06 (sitting until Jan. 3, 2027 · ran for the KY U.S. Senate seat instead of House reelection)',
        'andy-barr-senate', 'KY', 'R',
        'Won the 2026 U.S. Senate race for Kentucky (Mitch McConnell\'s open seat). Sitting U.S. '
        'Representative, KY-06, at the time of the race. This is a NEW federal Senate seat for him — '
        'his House voting record stays on the separate andy-barr record.',
        ['https://ballotpedia.org/Andy_Barr',
         'https://kentuckylantern.com/2026/05/19/u-s-rep-andy-barr-wins-republican-primary-for-mitch-mcconnells-senate-seat/',
         'https://www.lpm.org/news/2026-11-03/andy-barr-wins-against-booker-to-replace-mitch-mcconnell-as-kentuckys-new-us-senator',
         'https://ballotpedia.org/United_States_Senate_election_in_Kentucky,_2026'],
        'won Nov. 3, 2026 general; McConnell open seat', log)

    split_one(
        cands, 'harriet-hageman', 'WY-AL',
        'U.S. Representative WY-AL (sitting until Jan. 3, 2027 · ran for the WY U.S. Senate seat instead of House reelection)',
        'harriet-hageman-senate', 'WY', 'R',
        'Won the 2026 U.S. Senate race for Wyoming (Cynthia Lummis\'s open seat). Sitting U.S. '
        'Representative, WY at-large, at the time of the race. This is a NEW federal Senate seat for '
        'her — her House voting record stays on the separate harriet-hageman record.',
        ['https://ballotpedia.org/Harriet_Hageman',
         'https://ballotpedia.org/United_States_Senate_election_in_Wyoming,_2026'],
        'won Nov. 3, 2026 general; Lummis open seat', log)

    split_one(
        cands, 'chris-pappas', 'NH-01',
        'U.S. Representative NH-01 (sitting until Jan. 3, 2027 · ran for the NH U.S. Senate seat instead of House reelection)',
        'chris-pappas-senate', 'NH', 'D',
        'Won the 2026 U.S. Senate race for New Hampshire (Jeanne Shaheen\'s open seat). Sitting U.S. '
        'Representative, NH-01, at the time of the race. This is a NEW federal Senate seat for him — '
        'his House voting record stays on the separate chris-pappas record.',
        ['https://ballotpedia.org/Chris_Pappas',
         'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_New_Hampshire',
         'https://ballotpedia.org/United_States_Senate_election_in_New_Hampshire,_2026'],
        'won Nov. 3, 2026 general; Shaheen open seat', log)

    split_one(
        cands, 'kevin-hern', 'OK-01',
        'U.S. Representative OK-01 (sitting until Jan. 3, 2027 · ran for the OK U.S. Senate seat instead of House reelection)',
        'kevin-hern-senate', 'OK', 'R',
        'Won the 2026 U.S. Senate race for Oklahoma (the seat Markwayne Mullin won via a 2022 special '
        'to finish Jim Inhofe\'s term; that term ended Jan 2027, triggering this regular 2026 general — '
        'not itself a special election). Sitting U.S. Representative, OK-01, at the time of the race. '
        'This is a NEW federal Senate seat for him — his House voting record stays on the separate '
        'kevin-hern record.',
        ['https://ballotpedia.org/Kevin_Hern',
         'https://ballotpedia.org/United_States_Senate_election_in_Oklahoma,_2026'],
        'won Nov. 3, 2026 general; Mullin-cycle seat, regular election not a special', log)

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
