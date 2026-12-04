#!/usr/bin/env python3
"""
add-wv-new-members-2026-12-03.py — SRC-1203-ADD-NEW round 2 (West Virginia).

Adds the 43 newly seated WV House of Delegates + Senate members (Nov 3, 2026
general, or a same-day special for SD-17) who are now in office and had NO
record in data/scorecard.json.

IMPORTANT CORRECTION vs round 1's queued pilot: round 1 had queued "Stack
(HD-4), Vest (HD-50)" as the true new members, sourced from mid-2026
governor-appointment news (governor.wv.gov, WV MetroNews, dated July/August
2026). Those appointees filled only the UNEXPIRED portion of the prior term.
WV's swearing-in date for legislators elected Nov 3, 2026 is December 1, 2026
(ballotpedia.org/Swearing-in_dates_of_state_legislators_elected_on_November_3,
_2026 — confirmed 2026-12-03, today being Dec 3). That date has now passed, so
the Nov 3 general-election winners for the FULL next term have already
superseded those mid-term appointees. Fresh-checked 2026-12-03: HD-4 is now
Derek Ennis (R), not Stack; HD-50 is now Mathew Anderson (D), not Vest. HD-22
checks out the same person either way: Aaron Holley (R) won the seat himself
in the Nov 3 general, so he continues. This script adds the CURRENT (Dec 3)
winners only — Stack and Vest are NOT added (they already left office Dec 1
and were never in scorecard.json to begin with, so there is nothing to mark
"former" either).

Also excluded, not duplicated: John Williams (D), winner of Senate District
13 — he is a sitting WV House member (slug john-williams, office "State
Delegate") who moved chambers. Needs its own chamber-move pass per
scorecard-person-lifecycle-2026-12-03.md §2, not a new duplicate record.

Party/winner data for all 44 WV races: MultiState West Virginia 2026 page
(saved copy read 2026-12-03,
~/.openclaw/shared-memory/context/early-seat-src/ms-west-virginia.html),
cross-checked against the live Ballotpedia WV chamber roster fetch
(early-seat-roster-check-2026-12-03.json, also 2026-12-03). Two sources cited
on every record:
  https://www.multistate.us/elections/results/west-virginia-2026
  https://ballotpedia.org/West_Virginia_state_legislative_election_results,_2026
Mathew Anderson's spelling (not "Matthew") confirmed against wowktv.com and
woay.com news coverage of the HD-50 race.

Roster-scaffold only, per resolute-local doctrine: NO invented TRUE/FALSE.
All score cells null except the state-tier N/A mask (confirmed identical
across AL/TN/WV/IN/NV/HI existing records). profile.confidence null. No
grade.
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'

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

WV_SOURCES = [
    'https://www.multistate.us/elections/results/west-virginia-2026',
    'https://ballotpedia.org/West_Virginia_state_legislative_election_results,_2026',
]
WV_HOUSE_NEXT = {'next_election_date': '2028-11-07', 'next_election_type': 'general',
                  'next_election': 2028, 'seat_up_next': False}
WV_SENATE_NEXT = {'next_election_date': '2030-11-03', 'next_election_type': 'general',
                   'next_election': 2030, 'seat_up_next': False}


def slugify(name):
    s = name.lower()
    for ch in [".", "(", ")", ",", "'"]:
        s = s.replace(ch, "")
    return "-".join(s.split())


# (name, party, chamber, district, note)
WV_HOUSE_NEW = [
    ("Tony Viola", "R", 2, "Won WV House District 2 over Daniel Day (D), Nov 3 2026 general."),
    ("Derek Ennis", "R", 4, "Won WV House District 4 over Joe Jividen (D), Nov 3 2026 general, succeeding Bill Flanigan."),
    ("Karen Shuler Stakem", "D", 5, "Won WV House District 5 over Beth Hinebaugh (R), Nov 3 2026 general, succeeding Shawn Fluharty."),
    ("Don Dewitt", "R", 6, "Won WV House District 6 over Cody Cumpston (D), Nov 3 2026 general, succeeding Jeffrey Stephens."),
    ("Steven Smith", "R", 8, "Won WV House District 8 unopposed, Nov 3 2026 general, succeeding Bill Bell."),
    ("Kerry Murphy", "R", 9, "Won WV House District 9 unopposed, Nov 3 2026 general, succeeding Betsy Kelly."),
    ("Justin Beanard", "R", 10, "Won WV House District 10 over Christopher Jones (D), Nov 3 2026 general, succeeding William Anderson. Unseated a 17-term incumbent in the May 2026 GOP primary by 3 votes."),
    ("Jeffrey Sandy", "R", 11, "Won WV House District 11 over Daniel Miller (D), Nov 3 2026 general, succeeding Bob Fehrenbacher."),
    ("Dennis Rempel", "D", 12, "Won WV House District 12 (flip), beating write-in Vernon Criss and GOP primary winner Charles Hartzog, Nov 3 2026 general."),
    ("Melissa McCrady", "R", 13, "Won WV House District 13 over Marley Umensetter (D), Nov 3 2026 general, succeeding Scot C. Heckert."),
    ("C. D. Caldwell", "R", 21, "Won WV House District 21 over Michael Mosteller II (D), Nov 3 2026 general, succeeding Jarred Cannon."),
    ("Aaron Holley", "R", 22, "Won WV House District 22 unopposed, Nov 3 2026 general. (Appointed to the seat July 28 2026 to fill Daniel Linville's unexpired term, then won the full next term himself.)"),
    ("Steve Williams", "D", 24, "Won WV House District 24 over incumbent Patrick Lucas (R) (flip), Nov 3 2026 general."),
    ("Ric Griffith", "D", 27, "Won WV House District 27 (flip) over two Republican candidates, Nov 3 2026 general, succeeding Michael Amos."),
    ("Chris Tipton", "R", 33, "Won WV House District 33 over Michael Browning (D), Nov 3 2026 general, succeeding Jordan Bridges."),
    ("Barry Marcum", "R", 34, "Won WV House District 34 over Tara Sexton (D), Nov 3 2026 general, succeeding Mark Dean."),
    ("John Morgan", "R", 35, "Won WV House District 35 over Rachael Hawkins-Church (D), Nov 3 2026 general, succeeding Adam Vance."),
    ("Samuel Lusk", "R", 39, "Won WV House District 39 over Brianna Pearcy (D), Nov 3 2026 general, succeeding Doug Smith."),
    ("Mackenzie Holdren", "R", 48, "Won WV House District 48 over Jourdan Deitz (D), Nov 3 2026 general, succeeding Gregory A. Watt."),
    ("Newt McCutcheon", "R", 49, "Won WV House District 49 over Byron Tucker Jr. (D), Nov 3 2026 general, succeeding Stanley Adkins."),
    ("Mathew Anderson", "D", 50, "Won WV House District 50 (flip), 51.8% AP-called, Nov 3 2026 general, succeeding Elliott Pritt. (Not the mid-2026 appointee William 'Bill' Vest, who lost his own write-in bid for this seat.)"),
    ("Cy Persinger", "R", 51, "Won WV House District 51 over Colby Lopez (D), Nov 3 2026 general, succeeding Marshall W. Clay."),
    ("Marisa Jackson", "D", 58, "Won WV House District 58 (flip) over incumbent Walter Hall (R), Nov 3 2026 general."),
    ("Les Mallow", "R", 67, "Won WV House District 67 over Mandy Smith Weirich (D), Nov 3 2026 general, succeeding Elias Coop-Gonzalez."),
    ("Danny Hamrick", "R", 69, "Won WV House District 69 over Jocelyn Blackwell (D), Nov 3 2026 general, succeeding Keith Marple."),
    ("Shannon Welsh", "D", 70, "Won WV House District 70 (flip) over Paul Howe (R), Nov 3 2026 general."),
    ("Tim McNeely", "R", 71, "Won WV House District 71 over Robert Garcia (D), Nov 3 2026 general, succeeding Laura Kimble."),
    ("Frank Sturm", "R", 73, "Won WV House District 73 over Kathleen Ford (D), Nov 3 2026 general, succeeding Bryan Smith."),
    ("Linda Longstreth", "D", 75, "Won WV House District 75 (flip) over incumbent Phil Mallow (R), Nov 3 2026 general."),
    ("Michael Wendell", "D", 78, "Won WV House District 78 (flip) over incumbent Geno Chiarelli (R), Nov 3 2026 general."),
    ("Olivia Miller", "D", 80, "Won WV House District 80, Nov 3 2026 general, succeeding John Williams (who ran for and won WV Senate District 13 instead)."),
    ("Eddie Wagoner", "D", 82, "Won WV House District 82 (flip) over incumbent David McCormick (R), Nov 3 2026 general."),
    ("Alex Bosley", "R", 85, "Won WV House District 85 over Deborah Stiles (D), Nov 3 2026 general, succeeding John Paul Hott."),
    ("Steven Schetrom", "R", 86, "Won WV House District 86 over Betsy Orndoff-Sayers (D), Nov 3 2026 general, succeeding Bryan Ward."),
    ("Chris Clagett", "R", 91, "Won WV House District 91 over David Michaels (D), Nov 3 2026 general, succeeding Ian T. Masters."),
    ("Katie Rose", "R", 96, "Won WV House District 96 over Lisa Cathro (D), Nov 3 2026 general, succeeding Lisa White."),
    ("Lucia Valentine", "D", 97, "Won WV House District 97 (flip) over incumbent Chris Anders (R), Nov 3 2026 general."),
    ("Regina Dyer", "D", 99, "Won WV House District 99 (flip) over incumbent Wayne Clark (R), Nov 3 2026 general."),
    ("Jenny Thacker", "D", 100, "Won WV House District 100 (flip) over incumbent Bill Ridenour (R), Nov 3 2026 general."),
]

WV_SENATE_NEW = [
    ("Toby Heaney", "R", 2, "Won WV Senate District 2 over Christopher Claypole (D), Nov 3 2026 general, succeeding Charles H. Clements."),
    ("Duron Jackson", "D", 5, "Won WV Senate District 5 over Chris Miller (R), Nov 3 2026 general, succeeding Mike Woelfel."),
    ("Lance V. Wheeler", "R", 8, "Won WV Senate District 8 over Kim Hundley (D), Nov 3 2026 general, succeeding T. Kevan Bartlett."),
    ("Richie Robb", "D", 17, "Won a same-day special election for the remainder of WV Senate District 17's term, 53.24% over appointed incumbent Anne B. Charnock (R), Nov 3 2026 (flip)."),
]


def build_record(name, party, chamber, district, note):
    slug = slugify(name)
    office_word = 'State Representative' if chamber == 'house' else 'State Senator'
    chamber_name = 'House of Delegates' if chamber == 'house' else 'Senate'
    office = f"{office_word} (WV {chamber_name} District {district})"
    jurisdiction = f"West Virginia {chamber_name}"
    next_fields = WV_HOUSE_NEXT if chamber == 'house' else WV_SENATE_NEXT
    rec = {
        'name': name,
        'slug': slug,
        'office': office,
        'jurisdiction': jurisdiction,
        'level': 'state',
        'party': party,
        'district': district,
        'state': 'WV',
        'scores': {k: list(v) for k, v in STATE_TIER_NA_MASK.items()},
        'notes': (note + ' SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; '
                  'all score cells null pending the grind.'),
        'photo': '',
        'website': '',
        'sources': list(WV_SOURCES),
        'profile': {
            'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
            'background': None,
            'prev_election_opponent': None,
            'next_election_contenders': [],
            **next_fields,
            'confidence': None,
            'confidence_note': (f'2026-12-03 — ADDED as roster scaffold: won WV '
                                 f'{chamber_name} District {district} (web-verified, '
                                 'MultiState + Ballotpedia state legislative results). '
                                 'Unscored. SRC-1203-ADD-NEW round 2.'),
        },
        'footnotes': {},
        'answer_footnotes': {},
        'status': 'active',
        'candidacy_status': 'won',
        'claims': [],
    }
    return rec


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    existing_slugs = set(c.get('slug') for c in cands)

    max_id = max((c.get('id') for c in cands if isinstance(c.get('id'), int)), default=0)
    added, skipped = [], []

    batch = [(n, p, 'house', d, note) for (n, p, d, note) in WV_HOUSE_NEW]
    batch += [(n, p, 'senate', d, note) for (n, p, d, note) in WV_SENATE_NEW]

    for name, party, chamber, district, note in batch:
        rec = build_record(name, party, chamber, district, note)
        slug = rec['slug']
        if slug in existing_slugs:
            print(f'!! ALREADY EXISTS: {slug} — not re-adding')
            skipped.append(slug)
            continue
        max_id += 1
        rec['id'] = max_id
        cands.append(rec)
        existing_slugs.add(slug)
        added.append((slug, max_id))
        print(f'ADDED: {slug} (id={max_id})')

    data['candidates'] = cands
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'\n{len(added)} added, {len(skipped)} skipped (already existed).')


if __name__ == '__main__':
    main()
