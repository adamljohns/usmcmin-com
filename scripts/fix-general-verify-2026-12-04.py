#!/usr/bin/env python3
"""
scripts/fix-general-verify-2026-12-04.py -- SRC-1204-GENERAL-VERIFY round 7.

Independent verification of every 2026 House/Senate winner against official
state results and a second tabulation (see
~/.openclaw/shared-memory/context/congress-handover-2027/general-results-2026-independent.csv
and GENERAL-VERIFY-FINDINGS-2026-12-04.md for full method and sources).

Two actions, same shape as round 6's fix-stale-active-2026-12-04.py:

  DEMOTE: an incumbent/presumed-winner record that the live scorecard still
  shows as status=active, candidacy_status=incumbent_seeking_reelection (or
  'won', in the one TX-15 case where a prior round's note was itself wrong)
  but who actually LOST (general, primary, or retired) -> status flips to
  lame_duck (still serving until noon Jan 3, 2027), candidacy_status flips to
  'lost' (defeated) or 'not_running' (retired, not defeated). Nothing else on
  the record is touched -- no scores, no claims, no district/level/jurisdiction
  (several of these races sit in CA/NC/OH, which redrew congressional maps for
  2026; this script deliberately does not touch district numbering -- that is
  flagged as its own follow-up, not fixed here).

  ADD: a winner who has NO record at all in the scorecard (confirmed via a
  level='federal' name+state search before this list was written) gets a new
  minimal roster-scaffold record: status=member_elect, candidacy_status=won,
  every scored category null (federal-tier N/A mask applied: public_justice /
  refuse_federal_overreach / refuse_state_overreach = 'N/A', everything else
  null), profile.confidence=null, two sources, UNGRADED until a future scoring
  pass -- same convention as add-anthony-bonna-fl-hd85-2026-12-03.py.

Usage:
    python3 scripts/fix-general-verify-2026-12-04.py --dry-run
    python3 scripts/fix-general-verify-2026-12-04.py --apply
"""
import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / 'data' / 'scorecard.json'
CID = 'SRC-1204-GENERAL-VERIFY'
TODAY = '2026-12-04'

# ---------------------------------------------------------------------------
# DEMOTE: (name, state) -> (new_candidacy_status, note)
# ---------------------------------------------------------------------------
DEMOTE = {
    ('Lauren Boebert', 'CO'): ('lost', 'Lost CO-4 general to Eileen Laubacher (D) -- CNN/People/KDVR, Nov 2026.'),
    ('Jeff Crank', 'CO'): ('lost', 'Lost CO-5 general to Jessica Killin (D) and 3 other candidates -- Ballotpedia CO-5, Nov 3 2026.'),
    ('John Larson', 'CT'): ('lost', 'Lost the CT-1 Democratic PRIMARY (Aug 11 2026) to Luke Bronin -- CT Mirror/WFSB; never reached the general.'),
    ('Frederica Wilson', 'FL'): ('not_running', 'Did not appear on the FL-24 2026 general ballot -- Ballotpedia FL election results, 2026 (Oliver Gilbert, D, is the only Democratic general nominee shown); retirement, not a defeat.'),
    ('Victoria Spartz', 'IN'): ('lost', 'Lost IN-5 general to J.D. Ford (D), ~52% -- WRTV/youarecurrent.com, Nov 3-4 2026.'),
    ('Bill Huizenga', 'MI'): ('lost', 'Lost MI-4 general to Sean McCann (D) -- Ballotpedia MI election results, 2026.'),
    ('Angie Craig', 'MN'): ('lost', 'Lost the MN U.S. Senate Democratic PRIMARY to Peggy Flanagan -- Ballotpedia MN Senate primary results, 2026; vacated MN-2 House seat, which Matt Little (D) won. Not seeking House reelection and lost the race she did run.'),
    ('Ann Wagner', 'MO'): ('lost', 'Lost MO-2 general to Fred (Frederick) Wellman (D) -- KSDK, Nov 3 2026.'),
    ('Greg Murphy', 'NC'): ('lost', 'Lost NC-3 general to Raymond Smith Jr. (D) and a Libertarian candidate -- Ballotpedia NC-3, Nov 3 2026.'),
    ('Virginia Foxx', 'NC'): ('lost', 'Conceded to Chuck Hubbard (D) after a recount (margin ~330 of 287,000 votes) -- AP, WFAE, US News, Nov 22 2026.'),
    ('Addison McDowell', 'NC'): ('lost', 'Lost NC-6 general to Cyril Jefferson (D) -- Ballotpedia NC-6, Nov 3 2026.'),
    ('Richard Hudson', 'NC'): ('lost', 'Lost NC-9 general to Richard Ojeda (D) -- Ballotpedia NC-9, Nov 3 2026.'),
    ('Chuck Edwards', 'NC'): ('lost', 'Lost NC-11 general to Jamie Ager (D) and a Libertarian candidate -- Ballotpedia NC-11, Nov 3 2026.'),
    ('Brad Knott', 'NC'): ('lost', 'Lost NC-13 general to Paul Barringer (D) and a Libertarian candidate -- Ballotpedia NC-13, Nov 3 2026.'),
    ('Tim Moore', 'NC'): ('lost', 'Lost NC-14 general to Lakesha Womack (D) -- Ballotpedia NC-14, Nov 3 2026.'),
    ('Jeff Van Drew', 'NJ'): ('lost', 'Lost NJ-2 general to Zack Mullock (D), 47.9%-51.1% -- nj.com/courierpostonline, Nov 3-4 2026.'),
    ('Adriano Espaillat', 'NY'): ('lost', 'Lost the NY-13 Democratic PRIMARY (June 23 2026) to Darializa Avila Chevalier -- NBC News, June 24 2026; never reached the general.'),
    ('Max Miller', 'OH'): ('lost', 'Lost OH-7 general to Brian Poindexter (D) -- Ballotpedia OH-7, Nov 3 2026.'),
    ('Michael Turner', 'OH'): ('lost', 'Lost OH-10 general to Kristina Knickerbocker (D) -- Ballotpedia OH-10, Nov 3 2026.'),
    ('Mike Carey', 'OH'): ('lost', 'Lost OH-15 general to Don Leonard (D) -- Ballotpedia OH-15, Nov 3 2026.'),
    ('Scott DesJarlais', 'TN'): ('lost', 'Lost TN-4 general to Victoria Broderick (D) -- Ballotpedia TN-4, Nov 3 2026.'),
    ('Monica De La Cruz', 'TX'): ('lost', "OVERRIDE of a prior round's \"won vs Michelle Vallejo\" note, which was wrong: Vallejo was her 2022/2024 opponent, not a 2026 candidate. Bobby Pulido (D), a first-time candidate, was the actual 2026 TX-15 Democratic nominee and defeated her on the new (2025 Texas redistricting) map -- Ballotpedia TX-15 election page (campaign bios, fundraising totals, primary results), confirmed consistent with the state's own 'Texas redrew its congressional district boundaries in August 2025' note."),
    ('Kevin Kiley', 'CA'): ('lost', "Ran for the newly-redrawn CA-06 (not re-election to his old CA-03 seat) after California's Prop 50 remap and lost to Richard Pan (D) -- NYT/CBS/CapRadio/Hanford Sentinel, Nov 3-4 2026. His own `district` field is left at the stale pre-remap value (3); the CA/NC/OH mid-decade-redistricting district-numbering gap is flagged separately, not fixed here."),
    ('Young Kim', 'CA'): ('lost', "Drawn into the same new CA-40 as fellow Republican incumbent Ken Calvert by Prop 50; Calvert won the incumbent-v-incumbent primary and general -- NYT/OC Register/Roll Call/Ballotpedia, Nov 2026."),
    ('Jimmy Gomez', 'CA'): ('lost', 'Lost the CA-34 general (both candidates Democratic, top-two system) to Angela Gonzales-Torres -- Ballotpedia CA-34, Nov 3 2026; his own record already carried a currency alert for a pending House Ethics sexual-misconduct investigation.'),
}

# ---------------------------------------------------------------------------
# ADD: brand-new winner, no existing record at any level (checked before this
# list was written). Minimal roster-scaffold, federal-tier N/A mask, UNGRADED.
# ---------------------------------------------------------------------------
FEDERAL_NA = {'public_justice', 'refuse_federal_overreach', 'refuse_state_overreach'}
ALL_CATEGORIES = [
    'sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty', 'christian_liberty',
    'economic_stewardship', 'election_integrity', 'border_immigration', 'self_defense',
    'foreign_policy_restraint', 'industry_capture', 'public_justice', 'refuse_federal_overreach',
    'refuse_state_overreach',
]


def make_scores():
    return {cat: (['N/A'] * 5 if cat in FEDERAL_NA else [None] * 5) for cat in ALL_CATEGORIES}


# (name, state, district, party, slug, office_note, source1, source2)
ADD = [
    ('Eileen Laubacher', 'CO', 4, 'D', 'eileen-laubacher-co-04',
     'U.S. Representative-elect CO-04 (won Nov. 3, 2026 general, defeated incumbent Lauren Boebert)',
     'https://ballotpedia.org/Eileen_Laubacher', 'https://www.cnn.com/2026/11/09/politics/lauren-boebert-lose-reelection-eileen-laubacher'),
    ('Jessica Killin', 'CO', 5, 'D', 'jessica-killin-co-05',
     'U.S. Representative-elect CO-05 (won Nov. 3, 2026 general, defeated incumbent Jeff Crank)',
     'https://ballotpedia.org/Jessica_Killin', "https://ballotpedia.org/Colorado%27s_5th_Congressional_District_election,_2026"),
    ('Luke Bronin', 'CT', 1, 'D', 'luke-bronin-ct-01',
     'U.S. Representative-elect CT-01 (won Nov. 3, 2026 general for the open seat; defeated incumbent John Larson in the Aug. 2026 D primary)',
     'https://ballotpedia.org/Luke_Bronin', 'https://ctmirror.org/2026/08/11/john-larson-luke-bronin-primary-election-results/'),
    ('Oliver Gilbert', 'FL', 24, 'D', 'oliver-gilbert-fl-24',
     'U.S. Representative-elect FL-24 (won Nov. 3, 2026 general for the open seat; Frederica Wilson did not seek reelection)',
     'https://ballotpedia.org/Oliver_Gilbert', "https://ballotpedia.org/Florida_election_results,_2026"),
    ('J.D. Ford', 'IN', 5, 'D', 'jd-ford-in-05',
     'U.S. Representative-elect IN-05 (won Nov. 3, 2026 general, defeated incumbent Victoria Spartz; first Democrat to hold this seat in 30 years; sitting IN State Senator, separate record)',
     'https://ballotpedia.org/J.D._Ford', 'https://www.wrtv.com/news/elections/ford-wins-in-indianas-5th-district-spartz-scolds-hamilton-county-voters/'),
    ('Sean McCann', 'MI', 4, 'D', 'sean-mccann-mi-04',
     'U.S. Representative-elect MI-04 (won Nov. 3, 2026 general, defeated incumbent Bill Huizenga; sitting MI State Senator, separate record)',
     'https://ballotpedia.org/Sean_McCann', "https://ballotpedia.org/Michigan_election_results,_2026"),
    ('Matt Little', 'MN', 2, 'D', 'matt-little-mn-02',
     'U.S. Representative-elect MN-02 (won Nov. 3, 2026 general for the open seat; Angie Craig ran for U.S. Senate instead and lost that primary)',
     'https://ballotpedia.org/Matt_Little', "https://ballotpedia.org/Minnesota_election_results,_2026"),
    ('Fred Wellman', 'MO', 2, 'D', 'fred-wellman-mo-02',
     'U.S. Representative-elect MO-02 (won Nov. 3, 2026 general, defeated incumbent Ann Wagner)',
     'https://ballotpedia.org/Frederick_Wellman', 'https://www.ksdk.com/article/news/politics/elections/fred-wellamn-defeats-ann-wagner-missouri-2nd-congressional-district-election-tuesday/63-f3100d24-a3c8-417e-9340-0bbb62ac06a0'),
    ('Raymond Smith Jr.', 'NC', 3, 'D', 'raymond-smith-jr-nc-03',
     'U.S. Representative-elect NC-03 (won Nov. 3, 2026 general, defeated incumbent Greg Murphy)',
     'https://ballotpedia.org/Raymond_Smith_Jr.', "https://ballotpedia.org/North_Carolina%27s_3rd_Congressional_District_election,_2026"),
    ('Chuck Hubbard', 'NC', 5, 'D', 'chuck-hubbard-nc-05',
     'U.S. Representative-elect NC-05 (won Nov. 3, 2026 general after a recount, defeated incumbent Virginia Foxx by ~330 votes)',
     'https://apnews.com/article/chuck-hubbard-virginia-foxx-north-carolina-23732afcd78a853e98acd9b72d0cbd14', 'https://www.wfae.org/text/politics/2026-11-23/foxx-concedes-to-hubbard-after-recount-in-n-c-5th-district-race'),
    ('Cyril Jefferson', 'NC', 6, 'D', 'cyril-jefferson-nc-06',
     'U.S. Representative-elect NC-06 (won Nov. 3, 2026 general, defeated incumbent Addison McDowell)',
     'https://ballotpedia.org/Cyril_Jefferson', "https://ballotpedia.org/North_Carolina%27s_6th_Congressional_District_election,_2026"),
    ('Richard Ojeda', 'NC', 9, 'D', 'richard-ojeda-nc-09',
     'U.S. Representative-elect NC-09 (won Nov. 3, 2026 general, defeated incumbent Richard Hudson)',
     'https://ballotpedia.org/Richard_Ojeda', "https://ballotpedia.org/North_Carolina%27s_9th_Congressional_District_election,_2026"),
    ('Jamie Ager', 'NC', 11, 'D', 'jamie-ager-nc-11',
     'U.S. Representative-elect NC-11 (won Nov. 3, 2026 general, defeated incumbent Chuck Edwards)',
     'https://ballotpedia.org/Jamie_Ager', "https://ballotpedia.org/North_Carolina%27s_11th_Congressional_District_election,_2026"),
    ('Paul Barringer', 'NC', 13, 'D', 'paul-barringer-nc-13',
     'U.S. Representative-elect NC-13 (won Nov. 3, 2026 general, defeated incumbent Brad Knott)',
     'https://ballotpedia.org/Paul_Barringer', "https://ballotpedia.org/North_Carolina%27s_13th_Congressional_District_election,_2026"),
    ('Lakesha Womack', 'NC', 14, 'D', 'lakesha-womack-nc-14',
     'U.S. Representative-elect NC-14 (won Nov. 3, 2026 general, defeated incumbent Tim Moore)',
     'https://ballotpedia.org/Lakesha_Womack', "https://ballotpedia.org/North_Carolina%27s_14th_Congressional_District_election,_2026"),
    ('Zack Mullock', 'NJ', 2, 'D', 'zack-mullock-nj-02',
     'U.S. Representative-elect NJ-02 (won Nov. 3, 2026 general, defeated incumbent Jeff Van Drew)',
     'https://www.nj.com/politics/2026/11/nj-republican-van-drew-concedes-stunning-defeat-in-trump-friendly-district.html', 'https://www.courierpostonline.com/story/news/politics/elections/2026/11/04/jeff-van-drew-loses-new-jersey-house-seat-zack-mullock/92596824007/'),
    ('Darializa Avila Chevalier', 'NY', 13, 'D', 'darializa-avila-chevalier-ny-13',
     'U.S. Representative-elect NY-13 (won Nov. 3, 2026 general for the open seat; defeated incumbent Adriano Espaillat in the June 2026 D primary)',
     'https://ballotpedia.org/Darializa_Avila_Chevalier', 'https://www.nbcnews.com/politics/2026-election/espaillat-ny-house-primary-loss-district-13-avila-chevalier-rcna351127'),
    ('Brian Poindexter', 'OH', 7, 'D', 'brian-poindexter-oh-07',
     'U.S. Representative-elect OH-07 (won Nov. 3, 2026 general, defeated incumbent Max Miller)',
     'https://ballotpedia.org/Brian_Poindexter', "https://ballotpedia.org/Ohio%27s_7th_Congressional_District_election,_2026"),
    ('Kristina Knickerbocker', 'OH', 10, 'D', 'kristina-knickerbocker-oh-10',
     'U.S. Representative-elect OH-10 (won Nov. 3, 2026 general, defeated incumbent Michael Turner)',
     'https://ballotpedia.org/Kristina_Knickerbocker', "https://ballotpedia.org/Ohio%27s_10th_Congressional_District_election,_2026"),
    ('Don Leonard', 'OH', 15, 'D', 'don-leonard-oh-15',
     'U.S. Representative-elect OH-15 (won Nov. 3, 2026 general, defeated incumbent Mike Carey)',
     'https://ballotpedia.org/Don_Leonard', "https://ballotpedia.org/Ohio%27s_15th_Congressional_District_election,_2026"),
    ('Victoria Broderick', 'TN', 4, 'D', 'victoria-broderick-tn-04',
     'U.S. Representative-elect TN-04 (won Nov. 3, 2026 general, defeated incumbent Scott DesJarlais)',
     'https://ballotpedia.org/Victoria_Broderick', "https://ballotpedia.org/Tennessee%27s_4th_Congressional_District_election,_2026"),
    ('Bobby Pulido', 'TX', 15, 'D', 'bobby-pulido-tx-15',
     'U.S. Representative-elect TX-15 (won Nov. 3, 2026 general on the new post-2025-redistricting map, defeated incumbent Monica De La Cruz)',
     'https://ballotpedia.org/Bobby_Pulido', "https://ballotpedia.org/Texas%27_15th_Congressional_District_election,_2026"),
    ('Richard Pan', 'CA', 6, 'D', 'richard-pan-ca-06',
     'U.S. Representative-elect CA-06 (won Nov. 3, 2026 general on the new post-Prop-50 map, defeated independent incumbent Kevin Kiley; former CA State Senator)',
     'https://www.cbsnews.com/sacramento/news/california-congressional-district-6-kevin-kiley-richard-pan/', 'https://www.capradio.org/articles/2026/11/04/too-strong-to-overcome-kiley-concedes-to-pan-after-running-into-stiff-headwinds/'),
    ('Angela Gonzales-Torres', 'CA', 34, 'D', 'angela-gonzales-torres-ca-34',
     'U.S. Representative-elect CA-34 (won Nov. 3, 2026 general, both candidates Democratic under top-two; defeated incumbent Jimmy Gomez)',
     'https://ballotpedia.org/Angela_Gonzales-Torres', "https://ballotpedia.org/California%27s_34th_Congressional_District_election,_2026"),
]


def next_id(d):
    nums = [c['id'] for c in d['candidates'] if isinstance(c.get('id'), int)]
    return max(nums) + 1


def build_add_record(name, state, district, party, slug, office_note, src1, src2, new_id):
    return {
        'name': name,
        'slug': slug,
        'office': office_note,
        'jurisdiction': 'United States House of Representatives',
        'level': 'federal',
        'party': party,
        'district': district,
        'state': state,
        'id': new_id,
        'scores': make_scores(),
        'notes': f'{office_note}. Added SRC-1204-GENERAL-VERIFY round 7 (independent verification against official state results + Ballotpedia). This record has not been scored yet.',
        'photo': '',
        'website': '',
        'sources': [src1, src2],
        'profile': {
            'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
            'background': None, 'prev_election_opponent': None, 'next_election_contenders': [],
            'next_election_date': '2028-11-07', 'next_election_type': 'general',
            'next_election': 2028, 'seat_up_next': False, 'confidence': None,
            'confidence_note': f'{TODAY} -- ADDED as roster scaffold: won Nov 3 2026 general (web-verified, Ballotpedia + independent news source). Unscored. {CID}.',
        },
        'footnotes': {},
        'answer_footnotes': {},
        'status': 'member_elect',
        'candidacy_status': 'won',
        'claims': [],
    }


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--dry-run', action='store_true')
    g.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    d = json.loads(DATA_PATH.read_text())
    cands = d['candidates']
    by_name_state = {}
    for c in cands:
        by_name_state.setdefault((c.get('name'), c.get('state')), []).append(c)

    demote_actions, demote_skipped = [], []
    for (name, state), (new_cs, note) in DEMOTE.items():
        matches = [c for c in by_name_state.get((name, state), []) if c.get('level') == 'federal']
        if not matches:
            demote_skipped.append(f'NOT FOUND: {name} ({state})')
            continue
        for c in matches:
            if c.get('status') == 'lame_duck' and c.get('candidacy_status') == new_cs:
                demote_skipped.append(f'ALREADY APPLIED: {name} ({state})')
                continue
            demote_actions.append((c, new_cs, note))

    add_actions, add_skipped = [], []
    existing_slugs = {c.get('slug') for c in cands}
    for name, state, district, party, slug, office_note, src1, src2 in ADD:
        if slug in existing_slugs:
            add_skipped.append(f'SLUG EXISTS, skip: {slug}')
            continue
        federal_matches = [c for c in by_name_state.get((name, state), []) if c.get('level') == 'federal']
        if federal_matches:
            add_skipped.append(f'FEDERAL RECORD ALREADY EXISTS: {name} ({state})')
            continue
        add_actions.append((name, state, district, party, slug, office_note, src1, src2))

    print(f'DEMOTE: {len(demote_actions)} to apply, {len(demote_skipped)} skipped')
    for s in demote_skipped:
        print('  ', s)
    print(f'ADD: {len(add_actions)} to apply, {len(add_skipped)} skipped')
    for s in add_skipped:
        print('  ', s)

    if args.dry_run:
        print('\n--dry-run: no changes written.')
        for c, new_cs, note in demote_actions:
            print(f"  DEMOTE {c['name']} ({c['state']}): status active->lame_duck, candidacy_status "
                  f"{c.get('candidacy_status')}->{new_cs}")
        for name, state, district, party, slug, *_ in add_actions:
            print(f'  ADD {name} ({state}-{district}, {party}) slug={slug}')
        return

    # --apply
    backup = DATA_PATH.with_name(f'scorecard.json.bak-round7-{datetime.now().strftime("%Y%m%d-%H%M%S")}')
    shutil.copy2(DATA_PATH, backup)
    print(f'Backup written: {backup}')

    for c, new_cs, note in demote_actions:
        c['status'] = 'lame_duck'
        c['candidacy_status'] = new_cs
        c.setdefault('profile', {})
        old_note = c['profile'].get('confidence_note') or ''
        c['profile']['confidence_note'] = (old_note + ' ' if old_note else '') + f'{TODAY} -- {note} ({CID})'

    new_id = next_id(d)
    for name, state, district, party, slug, office_note, src1, src2 in add_actions:
        rec = build_add_record(name, state, district, party, slug, office_note, src1, src2, new_id)
        cands.append(rec)
        new_id += 1

    DATA_PATH.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    print(f'Applied {len(demote_actions)} DEMOTE + {len(add_actions)} ADD. '
          f'Total candidates now: {len(cands)}.')


if __name__ == '__main__':
    main()
