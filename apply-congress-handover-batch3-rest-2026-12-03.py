#!/usr/bin/env python3
"""
apply-congress-handover-batch3-rest-2026-12-03.py — SRC-1203-CONGRESS-HANDOVER round 2,
batch 3, remainder.

Run only after apply-congress-handover-batch3-pilot5-2026-12-03.py's output was built,
tested, pushed, and spot-checked live (Boafo, Wiener-CA11, Lamb, Shah, El-Sayed; confirmed
live on usmcmin.com). This script finishes the 34-name batch-3 queue from
PHASE1-FINDINGS-2026-12-03.md: 21 remaining House + 6 remaining Senate member_elect
conversions (confirmed real flip/open-seat 2026 winners, predecessor already correctly
lame_duck or former on file).

Two names from the original 34 are DELIBERATELY EXCLUDED here, not forgotten:
James Walkinshaw (VA-11) and Matt Van Epps (TN-7). Both already took office via an
earlier 2026 special election (Gerry Connolly died 2025-05-21; Mark Green resigned
2025-07-20) and are the CURRENTLY SERVING member today — converting them to member_elect
would be WRONG (they are not merely elect, they are already active). Both also won the
regular Nov 3 2026 general as the sitting incumbent, so their own 'won' record needs the
same reelection-closeout treatment round 1 gave Clay Fuller (GA-14) and Analilia Mejia
(NJ-11): candidacy_status 'won' -> 'incumbent_seeking_reelection', next_election rolled to
the next regular cycle. Included in this script as its own small group.

Lindsay James (lindsay-james-ia-senate) gets one extra fix beyond the standard
member_elect conversion: her `jurisdiction` field is already correct ('United States
Senate'), but her `office` text is stale, still reading "U.S. Representative IA-02" from
before she ran for Senate. Pure cosmetic string fix (not a structural relevel like the 6
true conflated records handled separately) — jurisdiction already right, no level/tier risk.

Sourcing: each record's own `sources` array already carries 2+ independent URLs from the
prior Night Mill W1 pass; this script cites the two most load-bearing per record.

Idempotent-safe: already-correct status is a no-op.

Writes data/scorecard.json with indent=2, ensure_ascii=False. Backs up before writing.
"""
import json
import shutil
from pathlib import Path
from datetime import datetime

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-03'
CID = 'CID SRC-1203-CONGRESS-HANDOVER'

HOUSE_NEXT_YEAR, HOUSE_NEXT_DATE = 2028, '2028-11-07'
SENATE_NEXT_YEAR, SENATE_NEXT_DATE = 2032, '2032-11-03'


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
    note = (f'{TODAY} — Congress handover prep batch 3: status corrected active -> '
            f'member_elect (won {seat_label} Nov 3 2026, replacing {predecessor_name}; does '
            f'not take office until noon Jan 3, 2027 under the 20th Amendment). Two sources '
            f'already on file: {src1} ; {src2}. ({CID})')
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    log.append(f'{slug}: status {prior_status!r}->member_elect')


def reelection_closeout(cands, slug, seat_label, note_extra, log, src1, src2, is_senate):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    prior_cs = c.get('candidacy_status')
    if prior_cs == 'incumbent_seeking_reelection':
        log.append(f'{slug}: already incumbent_seeking_reelection, no change')
        return
    c['candidacy_status'] = 'incumbent_seeking_reelection'
    year, date = (SENATE_NEXT_YEAR, SENATE_NEXT_DATE) if is_senate else (HOUSE_NEXT_YEAR, HOUSE_NEXT_DATE)
    p = c.setdefault('profile', {})
    p['next_election'] = year
    p['next_election_date'] = date
    p['next_election_type'] = 'general'
    p['seat_up_next'] = False
    note = (f"{TODAY} — Congress handover prep batch 3: closed out stale {prior_cs!r} -> "
            f"incumbent_seeking_reelection. WON Nov 3 2026 {seat_label} general reelection. "
            f"{note_extra} status remains active (already the sitting member via an earlier "
            f"2026 special election — no gap, serves continuously through and past Jan 3, "
            f"2027). next_election rolled to {year}. Sources: {src1} ; {src2}. ({CID})")
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    log.append(f"{slug}: candidacy_status {prior_cs!r} -> incumbent_seeking_reelection (reelection closeout, status unchanged active)")


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    backup = SCORECARD.parent / f'scorecard.json.bak-batch3rest-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    shutil.copy2(SCORECARD, backup)
    log.append(f'backup -> {backup} (gitignored, not committed)')

    house = [
        ('houston-gaines', 'GA-10', 'Mike Collins (ran for Senate)',
         'https://ballotpedia.org/Houston_Gaines',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Georgia'),
        ('johnny-garrett', 'TN-6', 'John Rose (ran for higher office)',
         'https://ballotpedia.org/Johnny_Garrett',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Tennessee'),
        ('manny-rutinel', 'CO-8', 'Gabe Evans (lost)',
         'https://ballotpedia.org/Manny_Rutinel',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Colorado'),
        ('la-shawn-ford', 'IL-7', 'Danny Davis (not running)',
         'https://ballotpedia.org/La_Shawn_Ford',
         'https://chicago.suntimes.com/elections/2026/graphics/voter-guide-midterm-election-illinois/illinois-midterm-results-2026/us-house-district-7/'),
        ('sarah-trone-garriott', 'IA-3', 'Zach Nunn (lost)',
         'https://ballotpedia.org/Sarah_Trone_Garriott',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Iowa'),
        ('denise-powell-ne-02', 'NE-2', 'Don Bacon (not running)',
         'https://news.ballotpedia.org/2026/11/06/denise-powell-d-defeated-brinker-harding-r-and-eric-michael-foreman-l-in-the-general-election-for-nebraskas-2nd-congressional-district/',
         'https://www.cnn.com/2026/05/12/politics/nebraska-blue-dot-2nd-district-primary-tuesday'),
        ('marni-von-wilpert', 'CA-48', 'Darrell Issa (not running)',
         'https://ballotpedia.org/CA_48_2026_House',
         'https://www.cbs8.com/article/news/politics/elections/ca-congressional-district-48-live-election-results/509-d055d70e-a5a4-4ec9-a8a1-8a8550880c3c'),
        ('sam-forstag', 'MT-1', 'Ryan Zinke (not running)',
         'https://ballotpedia.org/MT_1_2026_House',
         'https://projects.montanafreepress.org/election-guide-2026/candidates/sam-forstag/'),
        ('christina-hines', 'MI-10', 'John James (ran for higher office)',
         'https://ballotpedia.org/MI_10_2026_House',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Michigan'),
        ('jim-kingston', 'GA-1', 'Buddy Carter (lost primary)',
         'https://ballotpedia.org/Georgia%27s_1st_Congressional_District_election,_2026',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Georgia'),
        ('john-cowan-ga-11', 'GA-11', 'Barry Loudermilk (not running)',
         'https://ballotpedia.org/John_Cowan_(Georgia)',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Georgia'),
        ('patty-garcia-il-04', 'IL-4', 'Jesus Garcia (not running)',
         'https://ballotpedia.org/Patty_Garcia',
         'https://chicago.suntimes.com/elections/2026/11/03/us-house-illinois-midterm-results'),
        ('daniel-biss', 'IL-9', 'Jan Schakowsky (not running)',
         'https://ballotpedia.org/Daniel_Biss',
         'https://chicago.suntimes.com/elections/2026/graphics/voter-guide-midterm-election-illinois/illinois-midterm-results-2026/us-house-district-9/'),
        ('mike-mcguire-ca-01', 'CA-1', 'James Gallagher (lost; sitting since a June 2026 special)',
         'https://ballotpedia.org/Mike_McGuire',
         'https://www.newsnationnow.com/politics/2026-midterm-elections/ca-01-election-results-2026/'),
        ('ia-04-r-placeholder', 'IA-4', 'Randy Feenstra (not running)',
         'https://ballotpedia.org/IA_4_2026',
         'https://kscj.com/2026/06/02/mcgowan-dawson-will-compete-for-iowas-4th-district-congressional-seat/'),
        ('ed-gallrein', 'KY-4', 'Thomas Massie (lost primary)',
         'https://ballotpedia.org/Ed_Gallrein',
         'https://www.nbcnews.com/politics/2026-election/kentucky-house-district-4-winners-primary-election-gallrein-massie-rcna345010'),
        ('christina-bohannan', 'IA-1', 'Mariannette Miller-Meeks (lost)',
         'https://ballotpedia.org/Christina_Bohannan',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Iowa'),
        ('joanna-mendoza', 'AZ-6', 'Juan Ciscomani (lost)',
         'https://ballotpedia.org/JoAnna_Mendoza',
         'https://www.notus.org/2026-election/juan-ciscomani-challenger-joanna-mendoza'),
        ('elaine-luria', 'VA-2', 'Jen Kiggans (lost)',
         'https://ballotpedia.org/Elaine_Luria',
         'https://www.vpm.org/elections/2025-11-12/elaine-luria-house-of-representatives-va02-kiggans-eastern-shore-virginia-beach'),
        ('william-lawrence-mi-07', 'MI-7', 'Tom Barrett (lost)',
         'https://ballotpedia.org/William_Lawrence',
         'https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Michigan'),
        ('shannon-taylor', 'VA-1', 'Rob Wittman (lost)',
         'https://ballotpedia.org/United_States_House_of_Representatives_elections_in_Virginia,_2026',
         'https://cardinalnews.org/2026/05/28/5th-district-will-have-both-a-democratic-and-republican-congressional-primary-in-august/'),
    ]
    for slug, seat, pred, s1, s2 in house:
        mark_member_elect(cands, slug, seat, pred, log, s1, s2)

    senate = [
        ('roy-cooper-nc-senate', 'NC Senate', 'Thom Tillis (not running)',
         'https://ballotpedia.org/Roy_Cooper', 'https://en.wikipedia.org/wiki/Roy_Cooper'),
        ('kurt-alme', 'MT Senate', 'Steve Daines (not running)',
         'https://ballotpedia.org/United_States_Senate_election_in_Montana,_2026',
         'https://montanafreepress.org/2026/03/04/republican-u-s-senate-steve-daines-withdraws/'),
        ('peggy-flanagan-senate', 'MN Senate', 'Tina Smith (not running)',
         'https://ballotpedia.org/Peggy_Flanagan', 'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Minnesota'),
        ('mary-peltola-senate', 'AK Senate', 'Dan Sullivan (lost)',
         'https://ballotpedia.org/Mary_Peltola', 'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Alaska'),
        ('annie-andrews-senate', 'SC Senate', 'Lindsey Graham (deceased)',
         'https://ballotpedia.org/Annie_Andrews', 'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_South_Carolina'),
    ]
    for slug, seat, pred, s1, s2 in senate:
        mark_member_elect(cands, slug, seat, pred, log, s1, s2)

    # --- Lindsay James: member_elect conversion + office-text cleanup (jurisdiction already
    # correct) ---
    mark_member_elect(cands, 'lindsay-james-ia-senate', 'IA Senate', 'Joni Ernst (not running)', log,
        'https://ballotpedia.org/United_States_Senate_election_in_IA_2026',
        'https://en.wikipedia.org/wiki/Lindsay_James_(politician)')
    lj = find(cands, 'lindsay-james-ia-senate')
    if lj:
        old_office = lj.get('office')
        if old_office and 'IA-02' in old_office:
            lj['office'] = 'U.S. Senator-elect, Iowa (won Nov. 3, 2026 general; takes office Jan. 3, 2027)'
            p = lj.setdefault('profile', {})
            note = (f'{TODAY} — Congress handover prep batch 3 CORRECTION: office text was stale, '
                     f'still read "U.S. Representative IA-02" from before she ran for Senate '
                     f'(jurisdiction field was already correctly "United States Senate" — cosmetic '
                     f'text-only fix, no level/district/tier change). ({CID})')
            existing = p.get('confidence_note', '') or ''
            if note not in existing:
                p['confidence_note'] = (existing + ' · ' if existing else '') + note
            log.append(f"lindsay-james-ia-senate: office text corrected (was stale IA-02 House text)")

    # --- Walkinshaw / Van Epps: reelection closeout, NOT member_elect (already serving) ---
    reelection_closeout(cands, 'james-walkinshaw', 'VA-11',
        'Already the sitting member since a 2025-09-09 special election (Gerry Connolly died 2025-05-21).',
        log, 'https://ballotpedia.org/James_Walkinshaw',
        'https://en.wikipedia.org/wiki/2025_Virginia%27s_11th_congressional_district_special_election',
        is_senate=False)
    reelection_closeout(cands, 'matt-van-epps', 'TN-7',
        'Already the sitting member since a 2025-12-02 special election (Mark Green resigned 2025-07-20).',
        log, 'https://ballotpedia.org/Matt_Van_Epps',
        "https://en.wikipedia.org/wiki/2025_Tennessee's_7th_congressional_district_special_election",
        is_senate=False)

    data['meta']['last_updated'] = TODAY
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
