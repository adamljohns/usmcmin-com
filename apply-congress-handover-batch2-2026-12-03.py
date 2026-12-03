#!/usr/bin/env python3
"""
apply-congress-handover-batch2-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER batch 2.

Continues the pilot-10 pass (apply-congress-handover-pilot10-2026-12-03.py).
No scores touched. Three groups:

1. member_elect: the remaining confirmed brand-new, fully-unscored Nov 3 2026
   winners of REGULAR (non-special) elections currently shown status='active'
   (confirmed via full_scan.py — each is a scaffold with profile.confidence
   None and every score cell null/N-A, i.e. never scored, so no score is at
   risk): Austin Rogers (FL-02), Sydney Gruters (FL-16), Chris Stigall (MO-06),
   Bob Harvie (PA-01), Mitchell Berman (WI-01), Adam Hamilton (KS Senate),
   Scott Colom (MS Senate). Sherrod Brown (OH Senate special) and Ashley Moody
   (FL Senate special/continuation) are correctly excluded — special-election
   winners for an already-vacant seat take office on certification, not Jan 3.

2. TN-9 data-quality fix (Ballotpedia-verified, two sources: the TN-9 2026
   general-election result table citing NYT/TN SOS/DecisionDeskHQ, and the
   pre-election retirement record from mark-retiring-house-2026.py, itself
   Ballotpedia-sourced). Tennessee's mid-2026 redistricting made TN-9 a
   different, more Republican seat; Steve Cohen (D) RETIRED and did not run —
   he did NOT win reelection. A prior mill pass (apply-results-us-house-
   nov2026-general-batch2.py) incorrectly recorded him as the Nov 3, 2026
   winner against "Charlotte Bergmann," who in fact placed 4th in the GOP
   PRIMARY and was never his opponent. This reverts that error and adds the
   real winner, Brent Taylor (R), as a member_elect scaffold. Justin Pearson
   (D), the real general-election loser, is closed out from the stale
   'general_candidate' status to 'lost'.

3. TX-23 data-quality fix (Ballotpedia-verified): Katy Padilla Stout (D) won
   the Nov 3, 2026 general over Brandon Herrera (R) — a D flip, open seat
   after Tony Gonzales (already correctly marked 'former'/resigned) withdrew
   post-primary. Stout had no record at all; added as member_elect. Herrera's
   stale 'general_candidate' status closed out to 'lost'.

4. GA-14 / NJ-11 reelection-closeout (Ballotpedia-verified, two independent
   sources per seat: Ballotpedia's own general-election result table citing
   NYT/DecisionDeskHQ for GA-14, and Ballotpedia's result table citing NYT for
   NJ-11). Both seats had a 2026 special election earlier in the year after a
   resignation (MTG in GA-14, Sherrill in NJ-11); both special-election
   winners (Clayton Fuller, Analilia Mejia) then won the regular Nov 3, 2026
   general too, as the sitting incumbent. Their own records were never closed
   out of 'incumbent_seeking_reelection' post-election — status stays 'active'
   (correct, no gap, they ARE the current officeholder today and remain so
   straight through Jan 3, 2027), only candidacy_status moves to 'won'.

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


def bp(path):
    return f'https://ballotpedia.org/{path}'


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
            f'office until noon Jan 3, 2027 under the 20th Amendment). ({CID})')
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)
    log.append(f'{slug}: status {prior_status!r}->member_elect')


FED_NULL_CATS = ['sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty',
                 'christian_liberty', 'economic_stewardship', 'election_integrity',
                 'border_immigration', 'self_defense', 'foreign_policy_restraint',
                 'industry_capture']
FED_NA_CATS = ['public_justice', 'refuse_federal_overreach', 'refuse_state_overreach']


def new_house_member_elect(name, slug, state, district, party, notes, sources):
    scores = {k: [None] * 5 for k in FED_NULL_CATS}
    scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
    return {
        'name': name, 'slug': slug, 'state': state,
        'office': f'U.S. Representative {state}-{district:02d} (elect · won Nov. 3, 2026 general; takes office Jan. 3, 2027)',
        'jurisdiction': 'United States House of Representatives', 'party': party,
        'level': 'federal', 'district': district, 'id': slug, 'status': 'member_elect',
        'candidacy_status': 'won', 'website': '', 'photo': '', 'sources': list(sources),
        'notes': notes, 'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
        'profile': {
            'next_election': 2028, 'next_election_type': 'general', 'seat_up_next': True,
            'next_election_date': '2028-11-07', 'confidence': None,
            'confidence_note': f'{TODAY} — ADDED: won the Nov 3, 2026 U.S. House general '
                                f'(web-verified, Ballotpedia). Does not take office until '
                                f'noon Jan 3, 2027. Unscored — awaiting the local grind. ({CID})',
        },
    }


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-batch2-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    # --- 1. member_elect for the remaining confirmed brand-new unscored 2026 winners ---
    for slug, seat, predecessor, src in [
        ('austin-rogers', 'FL-02', 'Neal Dunn (retired)', bp("Florida%27s_2nd_Congressional_District_election,_2026")),
        ('sydney-gruters', 'FL-16', 'Vern Buchanan (retired)', bp("Florida%27s_16th_Congressional_District_election,_2026")),
        ('chris-stigall', 'MO-06', 'Sam Graves (retired)', bp("Missouri%27s_6th_Congressional_District_election,_2026")),
        ('bob-harvie', 'PA-01', 'Brian Fitzpatrick', bp("Pennsylvania%27s_1st_Congressional_District_election,_2026")),
        ('mitchell-berman', 'WI-01', 'Bryan Steil', bp("Wisconsin%27s_1st_Congressional_District_election,_2026")),
        ('adam-hamilton', 'the KS Senate seat', 'Roger Marshall',
         'https://www.npr.org/2026/11/03/g-s1-151587/kansas-senate-race-hamilton-marshall'),
        ('scott-colom', 'the MS Senate seat', 'Cindy Hyde-Smith',
         'https://www.theguardian.com/us-news/2026/nov/11/scott-colom-mississippi-senate-race'),
    ]:
        mark_member_elect(cands, slug, seat, predecessor, log, [src])

    # --- 2. TN-9 fix ---
    cohen = find(cands, 'steve-cohen')
    if cohen:
        office = cohen.get('office') or ''
        bad_suffix_markers = ['WON Nov 3 2026 TN-09 general reelection', 'WON Nov 3 2026 general reelection vs Charlotte Bergmann']
        for marker in bad_suffix_markers:
            idx = office.find(marker)
            if idx != -1:
                # strip back to the nearest preceding ' ·' or '(' that opened this clause
                cut = office.rfind('·', 0, idx)
                if cut == -1:
                    cut = office.rfind('(', 0, idx)
                if cut != -1:
                    office = office[:cut].rstrip()
                else:
                    office = office  # leave as-is if we can't safely trim
        cohen['office'] = office
        cohen['candidacy_status'] = 'not_running'
        cohen['status'] = 'lame_duck'  # unchanged in substance, confirmed correct
        p = cohen.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover prep CORRECTION: a 2026-12-01 mill pass wrongly '
                f'recorded Steve Cohen as winning TN-9 reelection Nov 3 2026. Tennessee redrew '
                f'TN-9 in May 2026 (mid-decade redistricting); Cohen RETIRED (announced '
                f'2026-05-15, per Ballotpedia) and did not run. "Charlotte Bergmann" was not his '
                f'opponent — she placed 4th in the Aug 6 2026 GOP PRIMARY. The actual Nov 3 2026 '
                f'winner was Brent Taylor (R) over Justin Pearson (D). Reverted candidacy_status '
                f'to not_running (matches the original 2026-05-19 retirement flag) and removed the '
                f'false office suffix. Sources: Ballotpedia TN-9 2026 general election page '
                f'(cites NYT, TN SOS, DecisionDeskHQ); Ballotpedia list of U.S. House incumbents '
                f'not running for re-election in 2026. ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        src_list = cohen.setdefault('sources', [])
        for s in [bp('Tennessee%27s_9th_Congressional_District_election,_2026'),
                  bp('List_of_U.S._House_incumbents_who_are_not_running_for_re-election_in_2026')]:
            if s not in src_list:
                src_list.append(s)
        log.append(f"steve-cohen: CORRECTED false 'won' back to not_running; office suffix stripped")
    else:
        log.append('!! steve-cohen NOT FOUND')

    pearson = find(cands, 'justin-pearson-tn-09')
    if pearson:
        pearson['candidacy_status'] = 'lost'
        pearson['status'] = 'lost'
        p = pearson.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover prep: closed out stale general_candidate -> lost. '
                f'LOST Nov 3 2026 TN-9 general to Brent Taylor (R), 48.5% to 49.6%. ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        pearson.setdefault('sources', []).append(bp('Tennessee%27s_9th_Congressional_District_election,_2026'))
        log.append('justin-pearson-tn-09: general_candidate -> lost')
    else:
        log.append('!! justin-pearson-tn-09 NOT FOUND')

    if not find(cands, 'brent-taylor-tn-09'):
        cands.append(new_house_member_elect(
            'Brent Taylor', 'brent-taylor-tn-09', 'TN', 9, 'R',
            'Won the TN-9 U.S. House general election Nov 3, 2026 (49.6% to 48.5%), defeating '
            "Justin Pearson (D) in the state's mid-2026-redistricted 9th district (Memphis-area, "
            'redrawn Republican-leaning). Tennessee State Senate, District 31 (2022-2026); former '
            'Memphis City Council (1995-2007) and Shelby County Election Commission.',
            [bp('Tennessee%27s_9th_Congressional_District_election,_2026'),
             'https://www.nytimes.com/interactive/2026/11/03/us/elections/results-tennessee-us-house-9.html']))
        log.append('brent-taylor-tn-09 -> ADDED (member_elect, R, TN-09)')

    # --- 3. TX-23 fix ---
    herrera = find(cands, 'brandon-herrera-tx-23')
    if herrera:
        herrera['candidacy_status'] = 'lost'
        herrera['status'] = 'lost'
        p = herrera.setdefault('profile', {})
        note = f'{TODAY} — Congress handover prep: closed out stale general_candidate -> lost. LOST Nov 3 2026 TX-23 general to Katy Padilla Stout (D). ({CID})'
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        herrera.setdefault('sources', []).append(bp("Texas%27_23rd_Congressional_District_election,_2026"))
        log.append('brandon-herrera-tx-23: general_candidate -> lost')
    else:
        log.append('!! brandon-herrera-tx-23 NOT FOUND')

    if not find(cands, 'katy-padilla-stout'):
        cands.append(new_house_member_elect(
            'Katy Padilla Stout', 'katy-padilla-stout', 'TX', 23, 'D',
            'Won the TX-23 U.S. House general election Nov 3, 2026, defeating Brandon Herrera (R) '
            'and Ben Mendoza (I) — a Democratic flip of the open seat vacated by Tony Gonzales (R), '
            'who resigned April 2026 and withdrew from the Republican primary runoff.',
            [bp("Texas%27_23rd_Congressional_District_election,_2026"),
             'https://www.nytimes.com/interactive/2026/11/03/us/elections/results-texas-us-house-23.html']))
        log.append('katy-padilla-stout -> ADDED (member_elect, D, TX-23)')

    # --- 4. GA-14 / NJ-11 reelection closeout (status stays active — no gap) ---
    for slug, seat, opp, src in [
        ('clay-fuller', 'GA-14', 'Shawn Harris (D)', bp("Georgia%27s_14th_Congressional_District_election,_2026")),
        ('analilia-mejia', 'NJ-11', 'Joe Hathaway (R)', bp("New_Jersey%27s_11th_Congressional_District_election,_2026")),
    ]:
        c = find(cands, slug)
        if not c:
            log.append(f'!! {slug} NOT FOUND')
            continue
        prior_cs = c.get('candidacy_status')
        c['candidacy_status'] = 'won'
        p = c.setdefault('profile', {})
        note = (f'{TODAY} — Congress handover prep: closed out stale {prior_cs!r} -> won. '
                f'WON Nov 3 2026 {seat} general reelection vs {opp} (already the sitting member '
                f'via an earlier 2026 special election after the prior occupant resigned — no gap, '
                f'status remains active straight through and past Jan 3, 2027). ({CID})')
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
        c.setdefault('sources', []).append(src)
        log.append(f'{slug}: candidacy_status {prior_cs!r} -> won (status unchanged, active)')

    SCORECARD.write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
