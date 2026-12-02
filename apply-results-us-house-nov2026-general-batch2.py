#!/usr/bin/env python3
"""
apply-results-us-house-nov2026-general-batch2.py — Night mill W1 pass 2
(CID MBP-1201-MILL-W1).

Second House batch resolving most of the rest of the Nov 3 2026 pending
list: CA-14/22/26/27, FL-02/13/16/20/27, IA-02/03, IL-17, KS-03, MI-03/07/
08/10, MN-03/08, MO-06, NJ-03, NV-01/03/04, NY-01/17/18/19/22, PA-01/17,
TN-06/07/09, TX-15/28, WA-03/08, WI-01 — plus KY Senate (Pamela Stevenson,
genuinely a primary candidate per official KY SOS live results) and AL
Lieutenant Governor (Rusty Glover). Every result verified against each
district's own Ballotpedia result sentence or, where Ballotpedia 404'd,
two independent major-outlet sources (AP/NYT/NBC/WaPo/local). LA-06 (Garret
Graves) is explicitly excluded — Ballotpedia shows its general on Dec 12,
2026, still in the future.

Several pre-existing pending records guessed the wrong eventual nominee
(same pattern as the Senate pass); where the real nominee is not already a
scorecard record, marked lost_primary with a generic truthful note instead
of inventing the person. 5 new winners added (not previously in the
scorecard): Austin Rogers (R-FL-02), Sydney Gruters (R-FL-16), Chris Stigall
(R-MO-06), Bob Harvie (D-PA-01, flipped seat), Mitchell Berman (D-WI-01,
flipped seat).
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-01'
CID = 'CID MBP-1201-MILL-W1'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def upd(cands, slug, status, suffix, sources, log):
    c = find(cands, slug)
    if not c:
        log.append(f'!! NOT FOUND: {slug}')
        return
    c['candidacy_status'] = status
    if suffix and suffix not in (c.get('office') or ''):
        c['office'] = (c.get('office') or '').rstrip() + suffix
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    note = f'{TODAY} — Nov 3 2026 House/down-ballot general result (web-verified). Night Mill W1 ({CID}).'
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)
    log.append(f'{slug} -> {status}')


def new_house(name, slug, state, district, party, office_note, notes, sources):
    cats = ['sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty',
            'christian_liberty', 'economic_stewardship', 'election_integrity',
            'border_immigration', 'self_defense', 'foreign_policy_restraint',
            'industry_capture']
    scores = {k: [None] * 5 for k in cats}
    scores.update({k: ['N/A'] * 5 for k in
                    ['public_justice', 'refuse_federal_overreach', 'refuse_state_overreach']})
    return {
        'name': name, 'slug': slug, 'state': state,
        'office': f'U.S. Representative {state}-{district:02d} ({office_note})',
        'jurisdiction': 'United States House of Representatives', 'party': party,
        'level': 'federal', 'district': district, 'id': slug, 'status': 'active',
        'candidacy_status': 'won', 'website': '', 'photo': '', 'sources': list(sources),
        'notes': notes, 'footnotes': {}, 'answer_footnotes': {}, 'scores': scores,
        'profile': {
            'next_election': 2028, 'next_election_type': 'general', 'seat_up_next': True,
            'next_election_date': '2028-11-07', 'confidence': None,
            'confidence_note': f'{TODAY} — ADDED: won the Nov 3 2026 U.S. House general (web-verified). '
                                f'Night Mill W1 ({CID}). Unscored — awaiting the local grind.',
        },
    }


def bp(path):
    return f'https://ballotpedia.org/{path}'


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    winners = [
        ('randy-villegas', ' · WON Nov 3 2026 CA-22 general (D flip) vs incumbent David Valadao', [bp("California%27s_22nd_Congressional_District_election,_2026")]),
        ('jacqui-irwin', ' · WON Nov 3 2026 CA-26 general vs Samuel Gallucci', [bp("California%27s_26th_Congressional_District_election,_2026")]),
        ('george-whitesides', ' · WON Nov 3 2026 CA-27 general reelection vs Jason Gibbs', [bp("California%27s_27th_Congressional_District_election,_2026")]),
        ('anna-paulina-luna', ' · WON Nov 3 2026 FL-13 general reelection vs Leela Gray', [bp("Florida%27s_13th_Congressional_District_election,_2026")]),
        ('debbie-wasserman-schultz', ' · WON Nov 3 2026 FL-20 general reelection vs Brent Andersen', [bp("Florida%27s_20th_Congressional_District_election,_2026")]),
        ('maria-elvira-salazar', ' · WON Nov 3 2026 FL-27 general reelection vs Eliott Rodriguez', [bp("Florida%27s_27th_Congressional_District_election,_2026")]),
        ('lindsay-james-ia-senate', '', []),  # already corrected in correct-me... no-op guard, see IA script
        ('hillary-scholten', ' · WON Nov 3 2026 MI-03 general reelection vs Terri DeBoer', [bp("Michigan%27s_3rd_Congressional_District_election,_2026")]),
        ('william-lawrence', ' · WON Nov 3 2026 MI-07 general (D flip) vs incumbent Tom Barrett', [bp("Michigan%27s_7th_Congressional_District_election,_2026")]),
        ('kristen-mcdonald-rivet', ' · WON Nov 3 2026 MI-08 general reelection vs Thomas J. Smith', [bp("Michigan%27s_8th_Congressional_District_election,_2026")]),
        ('christina-hines', ' · WON Nov 3 2026 MI-10 general (D flip) vs Michael Bouchard', [bp("Michigan%27s_10th_Congressional_District_election,_2026")]),
        ('kelly-morrison', ' · WON Nov 3 2026 MN-03 general reelection vs Tyler Bass', [bp("Minnesota%27s_3rd_Congressional_District_election,_2026")]),
        ('pete-stauber', ' · WON Nov 3 2026 MN-08 general reelection vs Trina Swanson', [bp("Minnesota%27s_8th_Congressional_District_election,_2026")]),
        ('herb-conaway', ' · WON Nov 3 2026 NJ-03 general reelection vs Michael McGuire', [bp("New_Jersey%27s_3rd_Congressional_District_election,_2026")]),
        ('dina-titus', ' · WON Nov 3 2026 NV-01 general reelection', [bp("Nevada%27s_1st_Congressional_District_election,_2026")]),
        ('susie-lee', " · WON Nov 3 2026 NV-03 general reelection vs Marty O'Donnell", [bp("Nevada%27s_3rd_Congressional_District_election,_2026")]),
        ('steven-horsford', ' · WON Nov 3 2026 NV-04 general reelection vs Cody Whipple', [bp("Nevada%27s_4th_Congressional_District_election,_2026")]),
        ('nick-lalota', ' · WON Nov 3 2026 NY-01 general reelection', ['https://www.poliwave.com/us/live/midterms-2026/house/new-york-01']),
        ('cait-conley', ' · WON Nov 3 2026 NY-17 general (D flip) vs incumbent Michael Lawler', [bp("New_York%27s_17th_Congressional_District_election,_2026")]),
        ('pat-ryan', ' · WON Nov 3 2026 NY-18 general reelection vs Jackie Auringer', [bp("New_York%27s_18th_Congressional_District_election,_2026")]),
        ('josh-riley', ' · WON Nov 3 2026 NY-19 general reelection vs Peter Oberacker', [bp("New_York%27s_19th_Congressional_District_election,_2026")]),
        ('john-mannion', ' · WON Nov 3 2026 NY-22 general reelection vs Kailee Buller', [bp("New_York%27s_22nd_Congressional_District_election,_2026")]),
        ('chris-deluzio', ' · WON Nov 3 2026 PA-17 general reelection vs Tony Guy', [bp("Pennsylvania%27s_17th_Congressional_District_election,_2026")]),
        ('monica-de-la-cruz', ' · WON Nov 3 2026 TX-15 general reelection vs Michelle Vallejo', ['https://www.nytimes.com/interactive/2026/11/03/us/elections/results-texas-us-house-15.html']),
        ('henry-cuellar', ' · WON Nov 3 2026 TX-28 general reelection vs Tano Tijerina (won D primary runoff vs Cisneros)', ['https://www.nytimes.com/interactive/2026/11/03/us/elections/results-texas-us-house-28.html']),
        ('marie-gluesenkamp-perez', ' · WON Nov 3 2026 WA-03 general reelection vs Joe Kent', ["https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Washington"]),
        ('kim-schrier', ' · WON Nov 3 2026 WA-08 general reelection vs Carmen Goers', [bp("Washington's_8th_Congressional_District_election,_2026")]),
        ('eric-sorensen', ' · WON Nov 3 2026 IL-17 general reelection vs Joe McGraw', [bp("Illinois'_17th_Congressional_District_election,_2026")]),
        ('sarah-trone-garriott', ' · WON Nov 3 2026 IA-03 general (D flip) vs incumbent Zach Nunn', [bp("Iowa%27s_3rd_Congressional_District_election,_2026")]),
        ('johnny-garrett', ' · WON Nov 3 2026 TN-06 general (open seat) vs Mike Croley', ['https://www.wkrn.com/news/tennessee-politics/johnny-garrett-tn-6th-congressional-district/']),
        ('matt-van-epps', ' · WON Nov 3 2026 TN-07 general reelection vs Darden Copeland', ['https://nashvillebanner.com/2026/11/03/tennessee-district-7van-epps-re-elected/']),
        ('steve-cohen', ' · WON Nov 3 2026 TN-09 general reelection vs Charlotte Bergmann', [bp("Tennessee's_9th_Congressional_District_election,_2026")]),
    ]
    for slug, suffix, srcs in winners:
        if slug == 'lindsay-james-ia-senate':
            continue
        upd(cands, slug, 'won', suffix, srcs, log)

    lost_general = [
        # these ARE the actual nominees who lost the general (not primary mismatches)
        ('melissa-hernandez-ca-14', ' · LOST Nov 3 2026 CA-14 general to incumbent Aisha Wahab (both D, top-two)', [bp("California%27s_14th_Congressional_District_election,_2026")]),
        ('thomas-j-smith-mi-08', ' · LOST Nov 3 2026 MI-08 general to Kristen McDonald Rivet', [bp("Michigan%27s_8th_Congressional_District_election,_2026")]),
        ('peter-oberacker', ' · LOST Nov 3 2026 NY-19 general to Josh Riley', [bp("New_York%27s_19th_Congressional_District_election,_2026")]),
        ('michelle-vallejo', ' · LOST Nov 3 2026 TX-15 general to Monica De La Cruz', ['https://www.nytimes.com/interactive/2026/11/03/us/elections/results-texas-us-house-15.html']),
        ('joe-kent', ' · LOST Nov 3 2026 WA-03 general to Marie Gluesenkamp Perez', ["https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Washington"]),
        ('carmen-goers', ' · LOST Nov 3 2026 WA-08 general to Kim Schrier', [bp("Washington's_8th_Congressional_District_election,_2026")]),
        ('joe-mcgraw', ' · LOST Nov 3 2026 IL-17 general to Eric Sorensen', [bp("Illinois'_17th_Congressional_District_election,_2026")]),
        ('prasanth-reddy', ' · LOST Nov 3 2026 KS-03 general to Sharice Davids', [bp("Kansas'_3rd_Congressional_District_election,_2026")]),
    ]
    for slug, suffix, srcs in lost_general:
        upd(cands, slug, 'lost', suffix, srcs, log)

    lost_primary = [
        ('jasmeet-bains', ' · did not become the 2026 CA-22 D nominee (Randy Villegas was)', [bp("California%27s_22nd_Congressional_District_election,_2026")]),
        ('monique-limon-ca-26', ' · did not become the 2026 CA-26 D nominee (Jacqui Irwin was)', [bp("California%27s_26th_Congressional_District_election,_2026")]),
        ('mike-garcia', ' · did not become the 2026 CA-27 R nominee (incumbent George Whitesides, D, won reelection)', [bp("California%27s_27th_Congressional_District_election,_2026")]),
        ('jay-trumbull', ' · did not become the 2026 FL-02 R nominee (Austin Rogers was)', [bp("Florida%27s_2nd_Congressional_District_election,_2026")]),
        ('whitney-fox', ' · did not become the 2026 FL-13 D nominee (incumbent Anna Paulina Luna, R, won reelection)', [bp("Florida%27s_13th_Congressional_District_election,_2026")]),
        ('fiona-mcfarland-fl-16', ' · did not become the 2026 FL-16 R nominee (Sydney Gruters was)', [bp("Florida%27s_16th_Congressional_District_election,_2026")]),
        ('joe-gruters-fl-16', ' · did not become the 2026 FL-16 R nominee (Sydney Gruters was)', [bp("Florida%27s_16th_Congressional_District_election,_2026")]),
        ('mark-douglas-fl-20', ' · did not become the 2026 FL-20 D nominee (incumbent Debbie Wasserman Schultz won reelection)', [bp("Florida%27s_20th_Congressional_District_election,_2026")]),
        ('lucia-baez-geller', ' · did not become the 2026 FL-27 D nominee (incumbent Maria Elvira Salazar, R, won reelection)', [bp("Florida%27s_27th_Congressional_District_election,_2026")]),
        ('paul-hudson', ' · did not become the 2026 MI-03 R nominee (incumbent Hillary Scholten, D, won reelection)', [bp("Michigan%27s_3rd_Congressional_District_election,_2026")]),
        ('curtis-hertel', ' · did not become the 2026 MI-07 D nominee (William Lawrence was)', [bp("Michigan%27s_7th_Congressional_District_election,_2026")]),
        ('alexandra-prieditis', ' · did not become the 2026 MI-07 D nominee (William Lawrence was)', [bp("Michigan%27s_7th_Congressional_District_election,_2026")]),
        ('elyon-badger', ' · did not become the 2026 MI-07 D nominee (William Lawrence was)', [bp("Michigan%27s_7th_Congressional_District_election,_2026")]),
        ('carl-marlinga-2026', ' · did not become the 2026 MI-10 D nominee (Christina Hines was)', [bp("Michigan%27s_10th_Congressional_District_election,_2026")]),
        ('brian-steven-jaye', ' · did not become the 2026 MI-10 D nominee (Christina Hines was)', [bp("Michigan%27s_10th_Congressional_District_election,_2026")]),
        ('casey-armitage', ' · did not become the 2026 MI-10 R nominee (Christina Hines, D, won the seat)', [bp("Michigan%27s_10th_Congressional_District_election,_2026")]),
        ('tad-jude', ' · did not become the 2026 MN-03 R nominee (incumbent Kelly Morrison, D, won reelection)', [bp("Minnesota%27s_3rd_Congressional_District_election,_2026")]),
        ('jen-schultz', ' · did not become the 2026 MN-08 D nominee (incumbent Pete Stauber, R, won reelection)', [bp("Minnesota%27s_8th_Congressional_District_election,_2026")]),
        ('gena-ross', ' · did not become the 2026 MO-06 R nominee (Chris Stigall was)', [bp("Missouri%27s_6th_Congressional_District_election,_2026")]),
        ('jim-ingram-mo-06', ' · did not become the 2026 MO-06 R nominee (Chris Stigall was)', [bp("Missouri%27s_6th_Congressional_District_election,_2026")]),
        ('rajesh-mohan-nj-03', ' · did not become the 2026 NJ-03 R nominee (incumbent Herb Conaway, D, won reelection)', [bp("New_Jersey%27s_3rd_Congressional_District_election,_2026")]),
        ('mark-robertson', ' · did not become the 2026 NV-01 R nominee (incumbent Dina Titus, D, won reelection)', [bp("Nevada%27s_1st_Congressional_District_election,_2026")]),
        ('drew-johnson', " · did not become the 2026 NV-03 R nominee (incumbent Susie Lee, D, won reelection)", [bp("Nevada%27s_3rd_Congressional_District_election,_2026")]),
        ('john-lee-nv-04', ' · did not become the 2026 NV-04 R nominee (incumbent Steven Horsford, D, won reelection)', [bp("Nevada%27s_4th_Congressional_District_election,_2026")]),
        ('john-avlon', ' · did not become the 2026 NY-01 D nominee (incumbent Nick LaLota, R, won reelection)', ['https://www.poliwave.com/us/live/midterms-2026/house/new-york-01']),
        ('mondaire-jones', ' · did not become the 2026 NY-17 D nominee (Cait Conley was)', [bp("New_York%27s_17th_Congressional_District_election,_2026")]),
        ('alison-esposito-ny-18', ' · did not become the 2026 NY-18 R nominee (incumbent Pat Ryan, D, won reelection)', [bp("New_York%27s_18th_Congressional_District_election,_2026")]),
        ('mike-roth-ny-19', ' · did not become the 2026 NY-19 R nominee (Peter Oberacker was, and lost)', [bp("New_York%27s_19th_Congressional_District_election,_2026")]),
        ('marc-molinaro', ' · did not become the 2026 NY-19 R nominee (Peter Oberacker was, and lost)', [bp("New_York%27s_19th_Congressional_District_election,_2026")]),
        ('brandon-williams', ' · did not become the 2026 NY-22 R nominee (incumbent John Mannion, D, won reelection)', [bp("New_York%27s_22nd_Congressional_District_election,_2026")]),
        ('ashley-ehasz', ' · did not become the 2026 PA-01 D nominee (Bob Harvie was)', ['https://ballotpedia.org/Pennsylvania%27s_1st_Congressional_District_election,_2026']),
        ('rob-mercuri', ' · did not become the 2026 PA-17 R nominee (incumbent Chris Deluzio, D, won reelection)', [bp("Pennsylvania%27s_17th_Congressional_District_election,_2026")]),
        ('jessica-cisneros', ' · LOST the 2026 TX-28 D primary runoff to incumbent Henry Cuellar', ['https://ballotpedia.org/Texas\'_28th_Congressional_District_election,_2026']),
        ('leslie-lewallen', ' · did not become the 2026 WA-03 R nominee (Joe Kent was, and lost)', ["https://en.wikipedia.org/wiki/2026_United_States_House_of_Representatives_elections_in_Washington"]),
        ('lanon-baccam', ' · did not become the 2026 IA-03 D nominee (Sarah Trone Garriott was)', [bp("Iowa%27s_3rd_Congressional_District_election,_2026")]),
        ('sarah-corkery', ' · did not become the 2026 IA-02 D nominee (Lindsay James was)', ['https://en.wikipedia.org/wiki/Lindsay_James_(politician)']),
        ('craig-ballin', ' · did not become the 2026 TN-06 D nominee (Mike Croley was)', ['https://nashvillebanner.com/2026/11/03/tennessee-6th-district-johnny-garrett-wins/']),
        ('david-jones-tn-07', ' · did not become the 2026 TN-07 D nominee (Darden Copeland was)', ['https://nashvillebanner.com/2026/11/03/tennessee-district-7van-epps-re-elected/']),
        ('jason-knight-tn-07', ' · did not become the 2026 TN-07 R nominee (incumbent Matt Van Epps won reelection)', ['https://nashvillebanner.com/2026/11/03/tennessee-district-7van-epps-re-elected/']),
        ('jay-reedy', ' · did not become the 2026 TN-07 R nominee (incumbent Matt Van Epps won reelection)', ['https://nashvillebanner.com/2026/11/03/tennessee-district-7van-epps-re-elected/']),
        ('stewart-parks', ' · did not become the 2026 TN-07 R nominee (incumbent Matt Van Epps won reelection)', ['https://nashvillebanner.com/2026/11/03/tennessee-district-7van-epps-re-elected/']),
        ('james-new-tn-09', ' · did not become the 2026 TN-09 R nominee (Charlotte Bergmann was)', [bp("Tennessee's_9th_Congressional_District_election,_2026")]),
        ('pamela-stevenson', ' · LOST the 2026 KY U.S. Senate D primary to Charles Booker (4% of the vote, per KY SOS live results)', ['https://vrsws.sos.ky.gov/liveresults/?id=65', 'https://en.wikipedia.org/wiki/2026_United_States_Senate_election_in_Kentucky']),
        ('rusty-glover-ltgov', ' · did not become the 2026 AL Lt. Gov R nominee (John Wahl was)', ['https://www.multistate.us/elections/results/alabama-2026']),
    ]
    for slug, suffix, srcs in lost_primary:
        upd(cands, slug, 'lost_primary', suffix, srcs, log)

    new_adds = [
        new_house('Austin Rogers', 'austin-rogers', 'FL', 2, 'R',
                  'WON Nov 3 2026 general, open seat', 'Won the open FL-02 U.S. House seat in the Nov 3, 2026 general, defeating Amanda Green (D).',
                  [bp("Florida%27s_2nd_Congressional_District_election,_2026")]),
        new_house('Sydney Gruters', 'sydney-gruters', 'FL', 16, 'R',
                  'WON Nov 3 2026 general', 'Won the FL-16 U.S. House general election Nov 3, 2026, defeating Kelly Kirschner (D).',
                  [bp("Florida%27s_16th_Congressional_District_election,_2026")]),
        new_house('Chris Stigall', 'chris-stigall', 'MO', 6, 'R',
                  'WON Nov 3 2026 general, open seat (Graves vacancy)', 'Won the open MO-06 U.S. House seat in the Nov 3, 2026 general, defeating Josh Smead (D).',
                  [bp("Missouri%27s_6th_Congressional_District_election,_2026")]),
        new_house('Bob Harvie', 'bob-harvie', 'PA', 1, 'D',
                  'WON Nov 3 2026 general (D flip)', 'Won the PA-01 U.S. House general election Nov 3, 2026, defeating incumbent Brian Fitzpatrick (R) — a Democratic flip.',
                  [bp("Pennsylvania%27s_1st_Congressional_District_election,_2026")]),
        new_house('Mitchell Berman', 'mitchell-berman', 'WI', 1, 'D',
                  'WON Nov 3 2026 general (D flip)', 'Won the WI-01 U.S. House general election Nov 3, 2026, defeating incumbent Bryan Steil (R) — a Democratic flip.',
                  [bp("Wisconsin%27s_1st_Congressional_District_election,_2026")]),
    ]
    for rec in new_adds:
        if find(cands, rec['slug']):
            log.append(f"!! already exists, NOT re-added: {rec['slug']}")
            continue
        cands.append(rec)
        log.append(f"{rec['slug']} -> ADDED (won, {rec['party']}, {rec['state']}-{rec['district']:02d})")

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions applied:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
