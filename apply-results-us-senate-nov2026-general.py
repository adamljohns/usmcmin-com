#!/usr/bin/env python3
"""
apply-results-us-senate-nov2026-general.py — Night mill W1 (CID MBP-1201-MILL-W1).

Web-verified Nov 3, 2026 U.S. Senate general-election results (all 33 regular
Class 2 seats + the FL and OH specials), per:
  - Ballotpedia overview table (pre/post incumbent per state), full candidate
    rosters for IA / MT / OK / GA state pages, and
  - AP / NBC / CBS / Guardian / NPR / WaPo / Axios / PBS / CNN / Politico / NYT
    race calls for the marquee flips and the six winners not yet in the
    scorecard at all.

Pattern mirrors apply-results-ga-2026.py: direct candidacy_status / office /
profile / sources writes via the engine's own status fields, never a hand
edit of scorecard.json in a text editor. No scores are touched here — that is
a separate grind/refine pass. Backs up scorecard.json before writing.
"""
import json
import shutil
from pathlib import Path
from datetime import datetime

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-01'

BP_MAIN = 'https://ballotpedia.org/United_States_Senate_elections,_2026'


def bp(state_slug):
    return f'https://ballotpedia.org/United_States_Senate_election_in_{state_slug},_2026'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def upd(cands, slug, status, suffix=None, note=None, sources=None, log=None, level=None):
    c = find(cands, slug)
    if not c:
        if log is not None:
            log.append(f'!! NOT FOUND, skipped: {slug}')
        return False
    c['candidacy_status'] = status
    if suffix and suffix not in (c.get('office') or ''):
        c['office'] = (c.get('office') or '').rstrip() + suffix
    if level:
        c['level'] = level
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    if note:
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in (sources or [BP_MAIN]):
        if s not in src_list:
            src_list.append(s)
    if log is not None:
        log.append(f'{slug} -> {status}')
    return True


# Federal N/A mask for a Senator (mirrors existing federal records, e.g. eugene-vindman):
# public_justice, refuse_federal_overreach, refuse_state_overreach are out-of-tier for
# federal office and must stay "N/A"; every other category starts at null (unscored —
# this is exactly the citizen-grind intake the mill needs tonight).
FED_NULL_CATS = ['sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty',
                  'christian_liberty', 'economic_stewardship', 'election_integrity',
                  'border_immigration', 'self_defense', 'foreign_policy_restraint',
                  'industry_capture']
FED_NA_CATS = ['public_justice', 'refuse_federal_overreach', 'refuse_state_overreach']


def new_senator(name, slug, state, party, office_note, notes, sources):
    scores = {k: [None, None, None, None, None] for k in FED_NULL_CATS}
    scores.update({k: ['N/A', 'N/A', 'N/A', 'N/A', 'N/A'] for k in FED_NA_CATS})
    return {
        'name': name, 'slug': slug, 'state': state,
        'office': f'U.S. Senator ({office_note})',
        'jurisdiction': 'United States Senate', 'party': party, 'level': 'federal',
        'district': None, 'id': slug, 'status': 'active', 'candidacy_status': 'won',
        'website': '', 'photo': '', 'sources': list(sources),
        'notes': notes, 'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
        'profile': {
            'next_election': 2032, 'next_election_type': 'general', 'seat_up_next': False,
            'next_election_date': '2032-11-03',
            'confidence': None,
            'confidence_note': f'{TODAY} — ADDED: won the Nov 3, 2026 U.S. Senate general '
                                f'election (web-verified). RESOLUTE Citizen Night Mill W1 '
                                f'(CID MBP-1201-MILL-W1). Unscored — awaiting the local grind.',
        },
    }


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    # ---------------- WINNERS (existing record -> won) ----------------
    winners = [
        ('mary-peltola-senate', ' · WON Nov 3 2026 AK Senate general (flipped R seat)', [bp('Alaska')]),
        ('tom-cotton', ' · WON Nov 3 2026 AR Senate general reelection', [bp('Arkansas')]),
        ('john-hickenlooper', ' · WON Nov 3 2026 CO Senate general reelection', [bp('Colorado')]),
        ('chris-coons', ' · WON Nov 3 2026 DE Senate general reelection', [bp('Delaware')]),
        ('ashley-moody', ' · WON Nov 3 2026 FL Senate special (completing Rubio term)', [bp('Florida') + '_(special)']),
        ('jon-ossoff', ' · WON Nov 3 2026 GA Senate general reelection vs Mike Collins', [bp('Georgia')]),
        ('jim-risch', ' · WON Nov 3 2026 ID Senate general reelection', [bp('Idaho')]),
        ('josh-turek', ' · WON Nov 3 2026 IA Senate general (D flip, Ernst open seat) vs Ashley Hinson', [bp('Iowa')]),
        ('andy-barr', ' · WON Nov 3 2026 KY Senate general (McConnell open seat)', [bp('Kentucky')]),
        ('edward-markey', ' · WON Nov 3 2026 MA Senate general reelection', [bp('Massachusetts')]),
        ('troy-jackson-senate', ' · WON Nov 3 2026 ME Senate general (D flip) vs Susan Collins', [bp('Maine')]),
        ('abdul-el-sayed', ' · WON Nov 3 2026 MI Senate general (Peters open seat)', [bp('Michigan')]),
        ('peggy-flanagan-senate', ' · WON Nov 3 2026 MN Senate general (Tina Smith open seat)', [bp('Minnesota')]),
        ('kurt-alme', ' · WON Nov 3 2026 MT Senate general (Daines open seat)', [bp('Montana')]),
        ('pete-ricketts', ' · WON Nov 3 2026 NE Senate general reelection vs Dan Osborn', [bp('Nebraska')]),
        ('chris-pappas', ' · WON Nov 3 2026 NH Senate general (Shaheen open seat)', [bp('New_Hampshire')]),
        ('cory-booker', ' · WON Nov 3 2026 NJ Senate general reelection', [bp('New_Jersey')]),
        ('ben-ray-lujan', ' · WON Nov 3 2026 NM Senate general reelection', [bp('New_Mexico')]),
        ('roy-cooper-nc-senate', ' · WON Nov 3 2026 NC Senate general (D flip) vs Michael Whatley', [bp('North_Carolina')]),
        ('kevin-hern', ' · WON Nov 3 2026 OK Senate general (Mullin-vacancy special-cycle seat)', [bp('Oklahoma')]),
        ('jeff-merkley', ' · WON Nov 3 2026 OR Senate general reelection', [bp('Oregon')]),
        ('jack-reed', ' · WON Nov 3 2026 RI Senate general reelection', [bp('Rhode_Island')]),
        ('annie-andrews-senate', ' · WON Nov 3 2026 SC Senate general (D flip, Graham-vacancy seat)', [bp('South_Carolina')]),
        ('mike-rounds', ' · WON Nov 3 2026 SD Senate general reelection', [bp('South_Dakota')]),
        ('bill-hagerty', ' · WON Nov 3 2026 TN Senate general reelection', [bp('Tennessee')]),
        ('shelley-moore-capito', ' · WON Nov 3 2026 WV Senate general reelection', [bp('West_Virginia')]),
        ('harriet-hageman', ' · WON Nov 3 2026 WY Senate general (Lummis open seat; moved up from WY-AL House seat)', [bp('Wyoming')]),
        ('barry-moore', ' · WON Nov 3 2026 AL Senate general (Tuberville ran for Governor instead)', [bp('Alabama')]),
        # already-existing, non-"-senate"-suffixed records that were the actual nominees:
        ('juliana-stratton', ' · WON Nov 3 2026 IL Senate general (Durbin open seat) vs Don Tracy',
         ['https://www.pbs.org/newshour/politics/juliana-stratton-makes-history-with-black-women-in-the-senate',
          'https://www.axios.com/local/chicago/2026/11/04/juliana-stratton-wins-illinois-senate-election-2026', bp('Illinois')]),
        ('julia-letlow', ' · WON Nov 3 2026 LA Senate general (Cassidy lost renomination; Letlow won R runoff then general)',
         ['https://www.cnn.com/2026/06/27/politics/louisiana-senate-republican-runoff-trump-letlow-fleming-cassidy',
          'https://www.nbcnews.com/politics/2026-election/trump-backed-rep-julia-letlow-wins-louisiana-senate-primary-runoff-rcna351624',
          bp('Louisiana')]),
        ('james-talarico', ' · WON Nov 3 2026 TX Senate general (D flip, first TX Dem Senate win since 1988) vs Ken Paxton',
         ['https://apnews.com/article/texas-senate-talarico-paxton-midterm-election-66df71a7c2bfa962cffd4134ef1a0364',
          'https://www.nbcnews.com/politics/2026-election/james-talarico-democrat-wins-texas-senate-race-ken-paxton-rcna603319',
          bp('Texas')]),
    ]
    for slug, suffix, srcs in winners:
        upd(cands, slug, 'won', suffix=suffix,
            note=f'{TODAY} — Nov 3 2026 Senate general result (web-verified). RESOLUTE Citizen '
                 f'Night Mill W1 (CID MBP-1201-MILL-W1).',
            sources=srcs, log=log)

    # ---------------- LOSERS (general election, defeated) ----------------
    lost_general = [
        ('dan-sullivan', ' · LOST Nov 3 2026 AK Senate general to Mary Peltola', [bp('Alaska')]),
        ('marcus-jones-ar-senate', ' · LOST Nov 3 2026 AR Senate general to Tom Cotton', [bp('Arkansas')]),
        ('joe-odea-senate-2026', ' · LOST Nov 3 2026 CO Senate general to Hickenlooper', [bp('Colorado')]),
        ('eric-hansen-de-senate', ' · LOST Nov 3 2026 DE Senate general to Coons', [bp('Delaware')]),
        ('mike-collins', ' · LOST Nov 3 2026 GA Senate general to Jon Ossoff (won R runoff first)', [bp('Georgia')]),
        ('cindy-wilson-id-senate', ' · LOST Nov 3 2026 ID Senate general to Risch', [bp('Idaho')]),
        ('ashley-hinson', ' · LOST Nov 3 2026 IA Senate general to Josh Turek', [bp('Iowa')]),
        ('don-tracy', ' · LOST Nov 3 2026 IL Senate general to Juliana Stratton', [bp('Illinois')]),
        ('charles-booker', ' · LOST Nov 3 2026 KY Senate general to Andy Barr', [bp('Kentucky')]),
        ('christopher-campbell-ky-senate', ' · LOST Nov 3 2026 KY Senate general to Andy Barr', [bp('Kentucky')]),
        ('joe-mazzola-ma-senate', ' · LOST Nov 3 2026 MA Senate general to Markey', [bp('Massachusetts')]),
        ('susan-collins', ' · LOST Nov 3 2026 ME Senate general to Troy Jackson', [bp('Maine')]),
        ('mike-rogers-mi-senate-2026', ' · LOST Nov 3 2026 MI Senate general to Abdul El-Sayed', [bp('Michigan')]),
        ('cindy-hyde-smith', ' · LOST Nov 3 2026 MS Senate general to Scott Colom (upset)',
         ['https://www.theguardian.com/us-news/2026/nov/11/scott-colom-mississippi-senate-race', bp('Mississippi')]),
        ('jon-husted', ' · LOST Nov 3 2026 OH Senate special to Sherrod Brown',
         ['https://en.wikipedia.org/wiki/2026_United_States_Senate_special_election_in_Ohio']),
        ('ken-paxton-senate', ' · LOST Nov 3 2026 TX Senate general to James Talarico',
         ['https://apnews.com/article/texas-senate-talarico-paxton-midterm-election-66df71a7c2bfa962cffd4134ef1a0364']),
        ('glenn-elliott-senate', ' · LOST Nov 3 2026 WV Senate general to Capito', [bp('West_Virginia')]),
        ('james-w-byrd-wy-senate', ' · LOST Nov 3 2026 WY Senate general to Harriet Hageman', [bp('Wyoming')]),
        ('everett-wess', ' · LOST Nov 3 2026 AL Senate general to Barry Moore', [bp('Alabama')]),
        ('allen-waters-ri-senate', ' · LOST Nov 3 2026 RI Senate general to Jack Reed', [bp('Rhode_Island')]),
        ('darline-graham-nordone', ' · LOST Nov 3 2026 SC Senate general to Annie Andrews', [bp('South_Carolina')]),
        ('brian-bengs-sd-senate', ' · LOST Nov 3 2026 SD Senate general to Mike Rounds', [bp('South_Dakota')]),
        ('dan-osborn-senate-2026', ' · LOST Nov 3 2026 NE Senate general to Pete Ricketts', [bp('Nebraska')]),
        ('john-sununu', ' · LOST Nov 3 2026 NH Senate general to Chris Pappas', [bp('New_Hampshire')]),
        ('curtis-bashaw-nj-senate-2026', ' · LOST Nov 3 2026 NJ Senate general to Booker', [bp('New_Jersey')]),
        ('mark-ronchetti-senate-2026', ' · LOST Nov 3 2026 NM Senate general to Ben Ray Lujan', [bp('New_Mexico')]),
        ('michael-whatley', ' · LOST Nov 3 2026 NC Senate general to Roy Cooper', [bp('North_Carolina')]),
        ('nkiyla-jasmine-thomas', ' · LOST Nov 3 2026 OK Senate general to Kevin Hern', [bp('Oklahoma')]),
        ('roger-marshall', ' · LOST Nov 3 2026 KS Senate general to Adam Hamilton (upset)',
         ['https://www.npr.org/2026/11/03/g-s1-151587/kansas-senate-race-hamilton-marshall',
          'https://www.theguardian.com/us-news/2026/nov/03/adam-hamilton-roger-marshall-kansas-senate']),
    ]
    for slug, suffix, srcs in lost_general:
        upd(cands, slug, 'lost', suffix=suffix,
            note=f'{TODAY} — Nov 3 2026 Senate general result (web-verified). RESOLUTE Citizen '
                 f'Night Mill W1 (CID MBP-1201-MILL-W1).',
            sources=srcs, log=log)

    # ---------------- LOST PRIMARY / RUNOFF (never made the general) ----------------
    lost_primary = [
        ('bill-cassidy', ' · LOST renomination — eliminated in 2026 LA Senate R primary (did not make runoff)', [bp('Louisiana')]),
        ('john-fleming-senate-2026', ' · LOST 6/27/2026 LA Senate R runoff to Julia Letlow',
         ['https://www.cnn.com/2026/06/27/politics/louisiana-senate-republican-runoff-trump-letlow-fleming-cassidy']),
        ('doug-collins-senate-2026', ' · did not advance past first round of 2026 GA Senate R primary (Mike Collins/Buddy Carter runoff)',
         ['https://www.nytimes.com/interactive/2026/us/elections/results-georgia-us-senate-primary.html']),
        ('buddy-carter', ' · LOST 2026 GA Senate R runoff to Mike Collins',
         ['https://www.nytimes.com/interactive/2026/us/elections/results-georgia-us-senate-primary.html']),
        ('robert-crandall-il-senate', ' · LOST 2026 IL Senate R primary to Don Tracy', [bp('Illinois')]),
        ('rob-sand-senate', ' · LOST 6/2/2026 IA Senate D primary to Josh Turek', [bp('Iowa')]),
        ('lindsay-james-ia-senate', ' · LOST 6/2/2026 IA Senate D primary to Josh Turek', [bp('Iowa')]),
        ('clint-twedt-ball', ' · LOST 6/2/2026 IA Senate D primary to Josh Turek', [bp('Iowa')]),
        ('monica-tranel-mt-senate', ' · did not become the 2026 MT Senate D nominee (Alani Bankhead was)', [bp('Montana')]),
        ('charles-walking-child', ' · did not advance in 2026 MT Senate R field (Daines withdrew + endorsed Kurt Alme)', [bp('Montana')]),
        ('haley-stevens', ' · LOST 2026 MI Senate D primary to Abdul El-Sayed', [bp('Michigan')]),
        ('sharice-davids-senate', ' · did not become the 2026 KS Senate D nominee (Adam Hamilton was)',
         ['https://www.npr.org/2026/11/03/g-s1-151587/kansas-senate-race-hamilton-marshall']),
        ('mike-espy-senate-2026', ' · did not become the 2026 MS Senate D nominee (Scott Colom was)',
         ['https://www.theguardian.com/us-news/2026/nov/11/scott-colom-mississippi-senate-race']),
        ('gary-ty-england', ' · LOST 2026 OK Senate R primary to Kevin Hern', [bp('Oklahoma')]),
        ('madison-horn-ok-senate', ' · did not become the 2026 OK Senate D nominee (N\'Kiyla Thomas was)', [bp('Oklahoma')]),
        ('jasmine-crockett', ' · LOST 2026 TX Senate D primary to James Talarico',
         ['https://apnews.com/article/texas-senate-talarico-paxton-midterm-election-66df71a7c2bfa962cffd4134ef1a0364']),
        ('scott-morrow-wy-senate', ' · LOST 2026 WY Senate D primary to James W. Byrd', [bp('Wyoming')]),
        ('jared-sullivan-nh-senate', ' · LOST 2026 NH Senate D primary to Chris Pappas', [bp('New_Hampshire')]),
        ('joe-baldacci', ' · did not become the 2026 ME Senate D nominee (Troy Jackson, selected by convention, was)', [bp('Maine')]),
        ('mike-tipping-senate', ' · did not become the 2026 ME Senate D nominee (Troy Jackson, selected by convention, was)', [bp('Maine')]),
    ]
    for slug, suffix, srcs in lost_primary:
        upd(cands, slug, 'lost_primary', suffix=suffix,
            note=f'{TODAY} — Nov 3 2026 Senate result chain (web-verified). RESOLUTE Citizen '
                 f'Night Mill W1 (CID MBP-1201-MILL-W1).',
            sources=srcs, log=log)

    # ---------------- NOT RUNNING (retired / withdrew / ran for other office) ----------------
    not_running = [
        ('tommy-tuberville', ' · did NOT seek Senate reelection — ran for Governor of Alabama 2026 instead', [bp('Alabama')]),
        ('joni-ernst', ' · did not seek reelection to the Senate in 2026 (retired; endorsed Ashley Hinson)', [bp('Iowa')]),
        ('steve-daines', ' · withdrew his 2026 Senate reelection bid 3/4/2026 and endorsed Kurt Alme', [bp('Montana')]),
        ('thom-tillis', ' · did not seek reelection to the Senate in 2026 (retired)', [bp('North_Carolina')]),
        ('mike-duggan-senate', ' · ran for Governor of Michigan 2026, not Senate (separate gov record tracks that race)', [bp('Michigan')]),
    ]
    for slug, suffix, srcs in not_running:
        upd(cands, slug, 'not_running', suffix=suffix,
            note=f'{TODAY} — corrected stale status (web-verified). RESOLUTE Citizen Night Mill W1 '
                 f'(CID MBP-1201-MILL-W1).',
            sources=srcs, log=log)

    # ---------------- NEW RECORDS (winners not previously in the scorecard at all) ----------------
    new_additions = [
        new_senator(
            'Adam Hamilton', 'adam-hamilton', 'KS', 'D',
            'won Nov 3 2026 general, first KS Democratic senator since 1932',
            'United Methodist pastor; leads the United Methodist Church of the Resurrection '
            '(Kansas City area), the largest UMC congregation in the country. Entered the 2026 '
            'KS Senate race as a Democrat; self-described "independent-minded Democrat." Defeated '
            'incumbent Republican Sen. Roger Marshall in the Nov 3, 2026 general election — the '
            "state's first Democratic U.S. Senate win since 1932.",
            ['https://www.npr.org/2026/11/03/g-s1-151587/kansas-senate-race-hamilton-marshall',
             'https://www.washingtonpost.com/elections/results/2026/11/03/kansas-senate-hamilton-marshall-live-updates/',
             'https://www.theguardian.com/us-news/2026/nov/03/adam-hamilton-roger-marshall-kansas-senate',
             'https://ballotpedia.org/Adam_Hamilton', bp('Kansas')]),
        new_senator(
            'Scott Colom', 'scott-colom', 'MS', 'D',
            'won Nov 3 2026 general (upset), first Democrat elected to the MS Senate seat since 1982',
            "District attorney for Mississippi's 16th Circuit Court District. Won the Nov 3, 2026 "
            'general election for U.S. Senate in a stunning upset over incumbent Republican Sen. '
            'Cindy Hyde-Smith, after a vote count that stretched more than a week — the first '
            'Democrat elected to a Mississippi U.S. Senate seat since 1982, and the first Black '
            'senator elected from Mississippi since Reconstruction.',
            ['https://www.cbsnews.com/news/mississippi-2026-senate-scott-colom-cindy-hyde-smith/',
             'https://www.theguardian.com/us-news/2026/nov/11/scott-colom-mississippi-senate-race',
             'https://www.nbcnews.com/politics/2026-election/scott-colom-mississippi-senate-election-win-democrat-hyde-smith-rcna605729',
             'https://www.cnbc.com/2026/11/11/democrat-scott-colom-projected-to-win-mississippi-senate-election-over-incumbent-hyde-smith.html',
             bp('Mississippi')]),
        new_senator(
            'Sherrod Brown', 'sherrod-brown', 'OH', 'D',
            'won Nov 3 2026 special election, completing the term J.D. Vance was elected to in 2022',
            'Former U.S. Senator from Ohio (2007-2025), defeated for reelection in 2024 by Bernie '
            "Moreno. Ran again in the Nov 3, 2026 special election to fill the final two years of "
            'the term J.D. Vance was elected to in 2022 (seat held on an interim basis by appointed '
            'Republican Sen. Jon Husted after Vance became Vice President). Defeated Husted to '
            'return to the Senate.',
            ['https://en.wikipedia.org/wiki/2026_United_States_Senate_special_election_in_Ohio',
             'https://www.nytimes.com/interactive/2026/11/03/us/elections/results-ohio-us-senate-special.html',
             'https://www.nbcnews.com/politics/2026-special-elections/ohio-senate-results',
             bp('Ohio') + '_(special)']),
    ]
    for rec in new_additions:
        if find(cands, rec['slug']):
            log.append(f"!! already exists, NOT re-added: {rec['slug']}")
            continue
        cands.append(rec)
        log.append(f"{rec['slug']} -> ADDED (won, {rec['party']}, {rec['state']})")

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'Nov 3 2026 U.S. Senate general — {len(log)} actions applied:')
    for l in log:
        print('  ' + l)
    not_found = [l for l in log if l.startswith('!!')]
    if not_found:
        print(f'\n{len(not_found)} issue(s) above — review before trusting the count.')


if __name__ == '__main__':
    main()
