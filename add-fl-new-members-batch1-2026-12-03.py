#!/usr/bin/env python3
"""
add-fl-new-members-batch1-2026-12-03.py — SRC-1203-ADD-NEW, CID SRC-1203-ADD-NEW.

Adds 9 newly seated Florida legislators (Nov 3, 2026 general) who won and are
now in office but had NO record at all in data/scorecard.json (checked by
exact and normalized name match, repo-wide, all levels, 2026-12-03).

Roster-scaffold only, per resolute-local doctrine: NO invented TRUE/FALSE.
All score cells null except the state-tier N/A mask (copied verbatim from the
dominant pattern across 159/166 existing FL state-level records — confirmed
2026-12-03 — rather than re-derived from apply-tier-applicability.py's
QUESTION_TIERS, which predates the 3 categories added since and disagrees
with live data on 2 cells; using the live dominant pattern keeps these new
records internally consistent with the rest of the dataset).
profile.confidence is null — banking a source is not evidence. No grade.

Excluded from this batch (per task holds / already-on-file, SRC-1203-ADD-NEW):
  - Luis Viera (HD-67), Fiona McFarland (HD-73), Jay Trumbull (SD-2),
    James Buchanan (SD-22): each already has a scorecard.json record under a
    different office/candidacy — listed separately as "moved or already on
    file", not duplicated here.
  - Chris Nocco (FL SD-21): HOLD per task brief (no regular race confirmed).
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'

# Dominant FL state-tier N/A mask (159/166 existing FL state records, 2026-12-03 count)
STATE_TIER_NA_MASK = {
    'sanctity_of_life': [None, None, None, None, None],
    'biblical_marriage': [None, None, None, None, None],
    'family_child_sovereignty': [None, None, None, None, None],
    'christian_liberty': [None, None, None, None, None],
    'economic_stewardship': [None, 'N/A', None, None, None],
    'election_integrity': [None, None, None, None, None],
    'border_immigration': [None, None, None, None, None],
    'self_defense': [None, None, None, None, None],
    'foreign_policy_restraint': ['N/A', 'N/A', 'N/A', 'N/A', 'N/A'],
    'industry_capture': ['N/A', 'N/A', 'N/A', 'N/A', 'N/A'],
    'public_justice': [None, None, None, None, None],
    'refuse_federal_overreach': [None, None, None, None, None],
    'refuse_state_overreach': ['N/A', 'N/A', 'N/A', 'N/A', 'N/A'],
}

HOUSE_NEXT = {
    'next_election_date': '2028-11-07', 'next_election_type': 'general',
    'next_election': 2028, 'seat_up_next': False,
}
SENATE_NEXT = {
    'next_election_date': '2030-11-05', 'next_election_type': 'general',
    'next_election': 2030, 'seat_up_next': False,
}

RECORDS = [
    dict(
        name='Anthony Bonna', slug='anthony-bonna', party='R', district=85,
        office='State Representative (FL House District 85)',
        jurisdiction='Florida House of Representatives', chamber='house',
        notes=('Won Nov 3, 2026 general election for FL House District 85 (50.25% over '
               'Wayne Richter, D, 49.33%; Amr Metwally, Men Going Their Own Way minor party, '
               '0.41%). Port St. Lucie city councilman and former St. Lucie County '
               'commissioner. District covers southern St. Lucie County (Port St. Lucie, '
               'Hutchinson Island South) and parts of Martin County. SRC-1203-ADD-NEW roster '
               'scaffold — NOT evidence-scored; all score cells null pending the grind.'),
        sources=[
            'https://www.yahoo.com/news/politics/articles/florida-election-results-house-representatives-060544233.html',
            'https://www.tcpalm.com/story/news/politics/elections/2026/11/04/florida-general-election-results-house-district-85-port-st-lucie-county-martin-county-jensen-beach/92384709007/',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL House '
                          'District 85 general (web-verified, TCPalm/Yahoo). Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='Audrey Gibson', slug='audrey-gibson', party='D', district=13,
        office='State Representative (FL House District 13)',
        jurisdiction='Florida House of Representatives', chamber='house',
        notes=('Won the Aug 18, 2026 Democratic primary for FL House District 13 by roughly '
               '14 points over Leslie Jean-Bart; no Republican qualified, so the Nov 3, 2026 '
               'general was canceled under Florida law and Gibson was declared elected '
               'outright. Jacksonville-area district. SRC-1203-ADD-NEW roster scaffold — NOT '
               'evidence-scored; all score cells null pending the grind.'),
        sources=[
            'https://floridapolitics.com/archives/814393-hd-13-primary-result/',
            'https://ballotpedia.org/Audrey_Gibson',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won FL House District 13 '
                          '(Aug 18 2026 primary, general canceled/unopposed; web-verified, '
                          'Florida Politics + Ballotpedia). Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='Kyandra Darling', slug='kyandra-darling', party='D', district=62,
        office='State Representative (FL House District 62)',
        jurisdiction='Florida House of Representatives', chamber='house',
        notes=('Defeated former state Rep. Wengay Newton in the open 2026 Democratic primary '
               'for FL House District 62; no Republican qualified, so the Nov 3, 2026 general '
               'was canceled under Florida law and Darling was declared elected outright. '
               'St. Petersburg-area district. SRC-1203-ADD-NEW roster scaffold — NOT '
               'evidence-scored; all score cells null pending the grind.'),
        sources=[
            'https://floridapolitics.com/archives/814042-kyandra-darling-bests-wengay-newton-in-hd-62-delivering-his-fifth-defeat-since-2020/',
            'https://ballotpedia.org/Kyandra_Darling',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won FL House District 62 '
                          '(2026 primary, general canceled/unopposed; web-verified, Florida '
                          'Politics + Ballotpedia). Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='Liesa Priddy', slug='liesa-priddy', party='R', district=82,
        office='State Representative (FL House District 82)',
        jurisdiction='Florida House of Representatives', chamber='house',
        notes=('Won the Nov 3, 2026 general election for FL House District 82 with about 61% '
               'of the vote over Arthur Boyer (D). SW Florida (Hendry/Collier-area) district. '
               'SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; all score cells null '
               'pending the grind.'),
        sources=[
            'https://www.wgcu.org/elections/2026-11-03/liesa-priddy-wins-district-82-state-representative-seat',
            'https://ballotpedia.org/Liesa_Priddy',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL House '
                          'District 82 general (web-verified, WGCU/NPR + Ballotpedia). '
                          'Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='Gloria Romero Roses', slug='gloria-romero-roses', party='D', district=113,
        office='State Representative (FL House District 113)',
        jurisdiction='Florida House of Representatives', chamber='house',
        notes=('Won the Nov 3, 2026 general election for FL House District 113 (Miami-Dade) '
               'with about 54.7% of the vote over Bruno Barreiro (R); race called by AP the '
               'night of Nov 3. Confirmed on the official Florida House member roster. '
               'SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; all score cells null '
               'pending the grind.'),
        sources=[
            'https://www.flhouse.gov/Sections/Representatives/details.aspx?MemberId=5105',
            'https://movement.vote/election-results/2026/florida/state-house-district-113/',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL House '
                          'District 113 general (web-verified, official flhouse.gov roster + '
                          'movement.vote/AP call). Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='Jake Johansson', slug='jake-johansson', party='R', district=8,
        office='State Senator (FL Senate District 8)',
        jurisdiction='Florida State Senate', chamber='senate',
        notes=('Former Port Orange city manager and Volusia County Council at-large member. '
               'Won the Nov 3, 2026 general election for FL Senate District 8 with more than '
               'half the vote over two other candidates (Judy M. Ngying, Gabriel Jude '
               'Wozniak). Term 2026-2030. SRC-1203-ADD-NEW roster scaffold — NOT '
               'evidence-scored; all score cells null pending the grind.'),
        sources=[
            'https://www.headlinesurfer.com/content/2026-elections-republican-jake-johansson-port-orange-wins-district-8-florida-state-senate',
            'https://ballotpedia.org/Jake_Johansson',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL Senate '
                          'District 8 general (web-verified, Headline Surfer + Ballotpedia). '
                          'Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='John Lowndes', slug='john-lowndes', party='D', district=10,
        office='State Senator (FL Senate District 10)',
        jurisdiction='Florida State Senate', chamber='senate',
        notes=('Former Maitland mayor. Defeated incumbent Republican Sen. Jason Brodeur, '
               '56.0% to 44.0%, flipping FL Senate District 10 (Seminole County/Oviedo/'
               'Winter Springs) in the Nov 3, 2026 general election. Term 2026-2030. '
               'SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; all score cells null '
               'pending the grind.'),
        sources=[
            'https://floridapolitics.com/archives/827511-democrat-john-lowndes-defeats-incumbent-jason-brodeur-to-flip-sd-10/',
            'https://www.cfpublic.org/politics/2026-11-03/john-lowndes-upsets-incumbent-republican-jason-brodeur',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL Senate '
                          'District 10 general, defeated incumbent Jason Brodeur (web-verified, '
                          'Florida Politics + Central Florida Public Media). Unscored. '
                          'SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='David Silvers', slug='david-silvers', party='D', district=26,
        office='State Senator (FL Senate District 26)',
        jurisdiction='Florida State Senate', chamber='senate',
        notes=('Previously served in the FL House of Representatives (2016-2024). Won the '
               'Nov 3, 2026 general election for FL Senate District 26 (Palm Beach County). '
               'Term 2026-2030. Had no scorecard.json record under either chamber before this '
               'add. SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; all score cells '
               'null pending the grind.'),
        sources=[
            'https://ballotpedia.org/David_Silvers',
            'https://www.flsenate.gov/Senators/s26',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL Senate '
                          'District 26 general (web-verified, Ballotpedia + official '
                          'flsenate.gov roster). Unscored. SRC-1203-ADD-NEW.'),
    ),
    dict(
        name='Lauren Book', slug='lauren-book', party='D', district=30,
        office='State Senator (FL Senate District 30)',
        jurisdiction='Florida State Senate', chamber='senate',
        notes=('Previously served in the FL State Senate (2016-2024, different district seat). '
               'Won the Nov 3, 2026 general election for FL Senate District 30 (Broward '
               'County). Term 2026-2030. Had no scorecard.json record before this add. '
               'SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; all score cells null '
               'pending the grind.'),
        sources=[
            'https://ballotpedia.org/Lauren_Book',
            'https://www.flsenate.gov/Senators/s30',
        ],
        confidence_note=('2026-12-03 — ADDED as roster scaffold: won Nov 3 2026 FL Senate '
                          'District 30 general (web-verified, Ballotpedia + official '
                          'flsenate.gov roster). Unscored. SRC-1203-ADD-NEW.'),
    ),
]


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    existing_slugs = set(c.get('slug') for c in cands)

    max_id = max((c.get('id') for c in cands if isinstance(c.get('id'), int)), default=0)
    added, skipped = [], []

    for r in RECORDS:
        slug = r['slug']
        if slug in existing_slugs:
            print(f'!! ALREADY EXISTS: {slug} — not re-adding')
            skipped.append(slug)
            continue

        max_id += 1
        rec = {
            'name': r['name'],
            'slug': slug,
            'office': r['office'],
            'jurisdiction': r['jurisdiction'],
            'level': 'state',
            'party': r['party'],
            'district': r['district'],
            'state': 'FL',
            'id': max_id,
            'scores': {k: list(v) for k, v in STATE_TIER_NA_MASK.items()},
            'notes': r['notes'],
            'photo': '',
            'website': '',
            'sources': r['sources'],
            'profile': {
                'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
                'background': None,
                'prev_election_opponent': None,
                'next_election_contenders': [],
                **(SENATE_NEXT if r['chamber'] == 'senate' else HOUSE_NEXT),
                'confidence': None,
                'confidence_note': r['confidence_note'],
            },
            'footnotes': {},
            'answer_footnotes': {},
            'status': 'active',
            'candidacy_status': 'won',
            'claims': [],
        }
        cands.append(rec)
        existing_slugs.add(slug)
        added.append((slug, max_id))
        print(f'ADDED: {slug} (id={max_id})')

    data['candidates'] = cands
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'\n{len(added)} added, {len(skipped)} skipped (already existed).')


if __name__ == '__main__':
    main()
