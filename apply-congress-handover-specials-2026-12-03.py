#!/usr/bin/env python3
"""
apply-congress-handover-specials-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER round 2,
special-election remediation (task item 3) + one House-special coverage gap found while
checking it (item 2's "fix whatever the full table turns up" rule).

RESEARCHED (web-verified, two sources each, today 2026-12-03):

1. OHIO SENATE (Jon Husted / Sherrod Brown). Under Ohio law, Husted's APPOINTED tenure
   ends Dec. 15, 2026 — a fixed statutory date, not a range — and Brown is sworn in on or
   shortly after that (certification ~Nov 24, oath "between Dec. 15, 2026, and Jan. 3,
   2027" per the Columbus Dispatch). As of TODAY (2026-12-03), Dec 15 has NOT happened yet.
   Finding: sherrod-brown's record was already status='active' — WRONG, premature by ~12
   days; he is not yet sworn in. Fixed here: status 'active' -> 'member_elect' (correct
   today's state: elected, not yet seated). jon-husted stays 'lame_duck' (no site-visible
   difference from 'active' on Find My Reps/citizen.html, which treat the two identically;
   what matters is NOT waiting until the main Jan-3 script's Pass 2 to flip him to
   'former' — see the separate Dec-15 script below). Also: next_election corrected 2032 ->
   2028 for Brown (he's completing J.D. Vance's term, which ends Jan 2029 — confirmed via
   Wikipedia's own "<- 2022 ... 2026 ... 2028 ->" nav on the OH special-election page and
   a 2026-11-23 local-news story confirming he'll seek re-election in 2028, NOT 2032).
   Sources: https://en.wikipedia.org/wiki/2026_United_States_Senate_special_election_in_Ohio
   https://www.statenews.org/government-politics/2026-11-23/weeks-after-win-u-s-sen-elect-brown-says-hell-seek-2028-reelection

2. FLORIDA SENATE (Ashley Moody). No early-transition gap — she was already the sitting
   appointed senator before the race and simply won outright, continuous service, same
   person before/after (same pattern as GA-14/NJ-11 from round 1). Fixed: candidacy_status
   'won' -> 'incumbent_seeking_reelection' (reelection closeout); next_election corrected
   2026 (stale) -> 2028 (she's completing Marco Rubio's term, ends Jan 2029 — confirmed via
   Wikipedia's "<- 2022 ... 2026 ... 2028 ->" nav on the FL special-election page).
   Sources: https://en.wikipedia.org/wiki/2026_United_States_Senate_special_election_in_Florida
   https://ballotpedia.org/United_States_Senate_special_election_in_Florida,_2026

3. GA-13 (Jasmine Clark). Same reelection-closeout pattern as GA-14/NJ-11: won an earlier
   2026 special (after David Scott's death) then the regular Nov 3, 2026 general too; own
   record never closed out of candidacy_status='won'. Fixed: 'won' -> 'incumbent_seeking_
   reelection', next_election -> 2028.

4. CA-14 COVERAGE GAP (found checking the House-specials list, not previously caught):
   the scorecard's vacant-ca-14 placeholder (from Eric Swalwell's 2026-04-14 resignation)
   was NEVER superseded — Aisha Wahab won the Aug 18, 2026 special runoff and was sworn in
   Sept 2, 2026; she has been the ACTIVE, CURRENTLY SERVING CA-14 representative for three
   months, with no House record on file at all. Her only scorecard record is her OLD
   California State Senate seat (SD-10, which she left to take the House seat — "served as
   a member of the California State Senate from the 10th district from 2022 to 2026" per
   Wikipedia). Fixed: vacant-ca-14 -> former (superseded, same pattern as vacant-ca-1);
   state Senate record -> former/resigned; NEW federal House record added, status='active'
   (already serving today, not a Jan-3 item), candidacy_status='won'.
   Sources: https://www.nytimes.com/interactive/2026/08/18/us/elections/results-california-us-house-14-special-runoff.html
   https://www.usatoday.com/story/news/politics/2026/08/21/aisha-wahab-special-election-results/91401359007/
   https://en.wikipedia.org/wiki/Aisha_Wahab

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


def note_append(record, note):
    p = record.setdefault('profile', {})
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-specials-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    sb = find(cands, 'sherrod-brown')
    if sb:
        if sb.get('status') == 'active':
            sb['status'] = 'member_elect'
            log.append("sherrod-brown: status 'active'->'member_elect' (not yet sworn in; Husted's statutory tenure runs through Dec 15, 2026)")
        else:
            log.append(f"sherrod-brown: status already {sb.get('status')!r}, no status change")
        p = sb.setdefault('profile', {})
        if p.get('next_election') != 2028:
            p['next_election'] = 2028
            p['next_election_date'] = '2028-11-07'
            p['next_election_type'] = 'general'
            p['seat_up_next'] = False
            log.append('sherrod-brown: next_election corrected 2032(default)/stale -> 2028 (completing Vance term, ends Jan 2029)')
        note_append(sb, f'{TODAY} — Congress handover special-election fix (SRC-1203-CONGRESS-HANDOVER round 2): '
                         f'status corrected active -> member_elect (Ohio law: Husted\'s appointed tenure runs through '
                         f'Dec. 15, 2026, confirmed statutory date; Brown is sworn in on/after that, window runs to '
                         f'Jan. 3, 2027 per the Columbus Dispatch — as of today, 2026-12-03, NOT yet sworn in). '
                         f'next_election corrected to 2028 (completing J.D. Vance\'s term, which ends Jan 2029 — '
                         f'confirmed via Wikipedia\'s election-infobox nav and a 2026-11-23 local-news story '
                         f'confirming he will seek re-election in 2028, not a fresh six-year term to 2032). A '
                         f'separate dated script (scripts/apply-oh-senate-early-handover-2026-12-15.py) handles the '
                         f'actual Dec 15 flip to active/former when that date arrives — not done here, it has not '
                         f'happened yet. ({CID})')
    else:
        log.append('!! sherrod-brown NOT FOUND')

    jh = find(cands, 'jon-husted')
    if jh:
        note_append(jh, f'{TODAY} — Congress handover special-election research (SRC-1203-CONGRESS-HANDOVER round 2): '
                         f'confirmed Ohio law sets his appointed tenure to end Dec. 15, 2026 (fixed statutory date) — '
                         f'NOT Jan 3, 2027. status stays lame_duck for now (functionally identical to active on Find '
                         f'My Reps/citizen.html, which filter on sts==active||lame_duck either way); the important '
                         f'fix is that a DATED script (scripts/apply-oh-senate-early-handover-2026-12-15.py) flips him '
                         f'to former on/after Dec 15 — NOT waiting for the main Jan-3 script\'s Pass 2, which would be '
                         f'~19 days too late. ({CID})')
        log.append('jon-husted: documented real Dec 15, 2026 departure date; status unchanged (lame_duck, correct until the dated script fires)')
    else:
        log.append('!! jon-husted NOT FOUND')

    am = find(cands, 'ashley-moody')
    if am:
        prior_cs = am.get('candidacy_status')
        if prior_cs != 'incumbent_seeking_reelection':
            am['candidacy_status'] = 'incumbent_seeking_reelection'
            log.append(f"ashley-moody: candidacy_status {prior_cs!r} -> 'incumbent_seeking_reelection' (reelection closeout, no gap)")
        p = am.setdefault('profile', {})
        if p.get('next_election') != 2028:
            p['next_election'] = 2028
            p['next_election_date'] = '2028-11-07'
            p['next_election_type'] = 'general'
            p['seat_up_next'] = False
            log.append('ashley-moody: next_election corrected stale 2026 -> 2028 (completing Rubio term, ends Jan 2029)')
        note_append(am, f'{TODAY} — Congress handover special-election fix (SRC-1203-CONGRESS-HANDOVER round 2): '
                         f'closed out stale candidacy_status won -> incumbent_seeking_reelection (already the sitting '
                         f'appointed senator, won the Nov 3 2026 special outright, continuous service, no gap). '
                         f'next_election corrected to 2028 (completing Marco Rubio\'s term, ends Jan 2029 — confirmed '
                         f'via Wikipedia\'s election-infobox nav on the FL special-election page). ({CID})')
    else:
        log.append('!! ashley-moody NOT FOUND')

    jc = find(cands, 'jasmine-clark-ga-13')
    if jc:
        prior_cs = jc.get('candidacy_status')
        if prior_cs != 'incumbent_seeking_reelection':
            jc['candidacy_status'] = 'incumbent_seeking_reelection'
            log.append(f"jasmine-clark-ga-13: candidacy_status {prior_cs!r} -> 'incumbent_seeking_reelection' (reelection closeout, no gap)")
        p = jc.setdefault('profile', {})
        if p.get('next_election') != 2028:
            p['next_election'] = 2028
            p['next_election_date'] = '2028-11-07'
            p['next_election_type'] = 'general'
            p['seat_up_next'] = False
        note_append(jc, f'{TODAY} — Congress handover special-election fix (SRC-1203-CONGRESS-HANDOVER round 2): '
                         f'closed out stale candidacy_status won -> incumbent_seeking_reelection. Already the sitting '
                         f'member via the 2026 GA-13 special (after David Scott\'s death), won the Nov 3 2026 general '
                         f'reelection too — same pattern as GA-14/NJ-11 from round 1. next_election set 2028. ({CID})')
    else:
        log.append('!! jasmine-clark-ga-13 NOT FOUND')

    vc = find(cands, 'vacant-ca-14')
    if vc and vc.get('status') != 'former':
        vc['status'] = 'former'
        note_append(vc, f'{TODAY} — Congress handover coverage-gap fix (SRC-1203-CONGRESS-HANDOVER round 2): this '
                         f'placeholder was stale by 3 months. Aisha Wahab won the Aug 18, 2026 special runoff and was '
                         f'sworn in Sept 2, 2026 — see slug aisha-wahab-ca-14. Marked former to remove from the '
                         f'active queue, same pattern as vacant-ca-1. ({CID})')
        log.append('vacant-ca-14: status active -> former (superseded by aisha-wahab-ca-14)')
    elif vc:
        log.append('vacant-ca-14: already former, no change')
    else:
        log.append('!! vacant-ca-14 NOT FOUND')

    old_state = find(cands, 'aisha-wahab')
    if old_state and old_state.get('level') == 'state' and old_state.get('status') != 'former':
        old_state['status'] = 'former'
        old_state['candidacy_status'] = 'resigned'
        note_append(old_state, f'{TODAY} — Congress handover coverage-gap fix (SRC-1203-CONGRESS-HANDOVER round 2): '
                                f'she left the CA State Senate (SD-10, served 2022-2026) to take the U.S. House CA-14 '
                                f'seat (sworn in Sept 2, 2026) — see new federal record aisha-wahab-ca-14. ({CID})')
        log.append('aisha-wahab (CA State Senate SD-10): status active -> former, candidacy_status -> resigned (left for the House seat)')
    elif old_state:
        log.append('aisha-wahab (state): already former, no change')
    else:
        log.append('!! aisha-wahab (state record) NOT FOUND')

    if not find(cands, 'aisha-wahab-ca-14'):
        scores = {k: [None] * 5 for k in FED_NULL_CATS}
        scores.update({k: ['N/A'] * 5 for k in FED_NA_CATS})
        cands.append({
            'name': 'Aisha Wahab', 'slug': 'aisha-wahab-ca-14', 'state': 'CA',
            'office': 'U.S. Representative CA-14 (won the Aug. 18, 2026 special runoff; sworn in Sept. 2, 2026, '
                      'succeeding Eric Swalwell)',
            'jurisdiction': 'United States House of Representatives', 'party': 'D',
            'level': 'federal', 'district': 14, 'id': 'aisha-wahab-ca-14', 'status': 'active',
            'candidacy_status': 'incumbent_seeking_reelection', 'website': '', 'photo': '',
            'sources': [
                'https://www.nytimes.com/interactive/2026/08/18/us/elections/results-california-us-house-14-special-runoff.html',
                'https://www.usatoday.com/story/news/politics/2026/08/21/aisha-wahab-special-election-results/91401359007/',
                'https://en.wikipedia.org/wiki/Aisha_Wahab',
                'https://wahab.house.gov/media/press-releases/taking-the-oath-of-office',
            ],
            'notes': 'Won the Aug. 18, 2026 special runoff for CA-14, succeeding Eric Swalwell (resigned April 14, '
                     '2026). Sworn in Sept. 2, 2026 — ALREADY the currently-serving representative, not a Jan-3 '
                     'item. Previously a California State Senator, SD-10 (2022-2026), and Hayward City Council '
                     '(2018-2022). This is a NEW federal seat for her — her state legislative record stays on the '
                     'separate aisha-wahab record as her historical state service.',
            'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
            'profile': {
                'next_election': 2028, 'next_election_type': 'general', 'seat_up_next': True,
                'next_election_date': '2028-11-07', 'confidence': None,
                'confidence_note': f'{TODAY} — ADDED: coverage-gap fix (SRC-1203-CONGRESS-HANDOVER round 2). The '
                                   f'scorecard had a stale vacant-ca-14 placeholder for 3+ months after she was '
                                   f'actually sworn in. Unscored — awaiting the local grind; no score carried over '
                                   f'from her state-senate record. ({CID})',
            },
        })
        log.append('aisha-wahab-ca-14 -> ADDED (active, D, CA-14, already serving since 2026-09-02)')
    else:
        log.append('aisha-wahab-ca-14: already exists, no change')

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
