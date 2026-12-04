#!/usr/bin/env python3
"""
add-in-new-members-2026-12-03.py — SRC-1203-ADD-NEW round 2 (Indiana).

Adds 36 newly seated IN House + Senate members (Nov 3 2026 general) who won
and had NO scorecard.json record. Round 1 had this state blocked (iga.in.gov
is a JS single-page app with no public API key); this pass uses the same
MultiState + Ballotpedia pattern already used for AL/TN/WV/FL/NV/HI instead.

Excluded, not duplicated: Michelle Davis (won Senate District 41) — existing
record (slug michelle-davis) is her sitting IN House District 58 seat —
chamber move, needs its own pass, not a new record. (John Reed, the genuine
new winner of her old House seat H58, IS added below.)

Left alone per task brief: IN Senate District 45 (Chris Garten) — his race
is in a recount and court fight (MultiState: "a court order is blocking
certification"); his seat is not in this batch at all because he is not a
GONE seat — Garten is still the incumbent of record pending that fight, and
the brief says leave his record alone.

Party/winner data: MultiState Indiana 2026 results page (fetched live
2026-12-03), cross-checked against the Ballotpedia roster-check pull
(early-seat-roster-check-2026-12-03.json, same day). Two sources per record:
  https://www.multistate.us/elections/results/indiana-2026
  https://ballotpedia.org/Indiana_state_legislative_election_results,_2026

Roster-scaffold only: no grade, every score cell null / state-tier N/A mask
(confirmed identical for IN in the earlier dominant-pattern check),
profile.confidence null.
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

IN_SOURCES = [
    'https://www.multistate.us/elections/results/indiana-2026',
    'https://ballotpedia.org/Indiana_state_legislative_election_results,_2026',
]
IN_HOUSE_NEXT = {'next_election_date': '2028-11-07', 'next_election_type': 'general',
                  'next_election': 2028, 'seat_up_next': False}
IN_SENATE_NEXT = {'next_election_date': '2030-11-03', 'next_election_type': 'general',
                   'next_election': 2030, 'seat_up_next': False}

# (name, party, chamber, district, note)
IN_SENATE_NEW = [
    ("Scott Houldieson", "D", 1, "Won the open, Republican-held IN Senate District 1 (flip), Nov 3 2026 general, succeeding Dan Dernulc."),
    ("James Starkey", "R", 6, "Won IN Senate District 6, Nov 3 2026 general, succeeding Rick Niemeyer."),
    ("Gabrianna Gratzol", "D", 11, "Won the open, Republican-held IN Senate District 11 (flip), Nov 3 2026 general, succeeding Linda Rogers."),
    ("Julie McGill", "D", 15, "Won IN Senate District 15 (flip) over incumbent Liz Brown (R), Nov 3 2026 general."),
    ("Chris Parker", "R", 17, "Won IN Senate District 17, Nov 3 2026 general, succeeding Nick McKinley."),
    ("Blake Fiechter", "R", 19, "Won IN Senate District 19, Nov 3 2026 general, succeeding Travis Holdman."),
    ("Tracey Powell", "R", 21, "Won IN Senate District 21, Nov 3 2026 general, succeeding Jim Buck."),
    ("Natasha Baker", "D", 22, "Won IN Senate District 22 (flip) over incumbent Ron Alting (R), Nov 3 2026 general."),
    ("Kristina Moorhead", "D", 29, "Won IN Senate District 29, Nov 3 2026 general, succeeding J.D. Ford (who won a U.S. House seat instead)."),
    ("Kerry Forestal", "D", 31, "Won the open, Republican-held IN Senate District 31 (flip), Nov 3 2026 general, succeeding Kyle Walker."),
    ("Jeff Ellington", "R", 39, "Won IN Senate District 39, Nov 3 2026 general, succeeding Eric Bassler."),
    ("Allissa Impink", "D", 46, "Won IN Senate District 46, Nov 3 2026 general, succeeding Andrea Hunley."),
]

IN_HOUSE_NEW = [
    ("Ryan Kominakis", "D", 4, "Won IN House District 4 (flip) over incumbent Ed Soliday (R), Nov 3 2026 general."),
    ("Alex Wait", "D", 5, "Won IN House District 5 (flip) over incumbent Dale DeVon (R), Nov 3 2026 general."),
    ("Nick Neal", "D", 19, "Won IN House District 19 (flip) over incumbent Julie Olthoff (R), Nov 3 2026 general."),
    ("Racheal Bleicher", "D", 24, "Won IN House District 24 (flip) over incumbent Hunter Smith (R), Nov 3 2026 general."),
    ("Tiffany Stoner", "D", 25, "Won IN House District 25 (flip) over incumbent Becky Cash (R), Nov 3 2026 general."),
    ("Paula Davis", "R", 30, "Won IN House District 30 over Jack Chance (D), Nov 3 2026 general, succeeding Michael Karickhoff."),
    ("Sara Gullion", "D", 34, "Won IN House District 34, Nov 3 2026 general, succeeding Sue Errington."),
    ("Kimberly Townsend", "D", 36, "Won IN House District 36 (flip) over incumbent Kyle Pierce (R), Nov 3 2026 general."),
    ("Lauren Cole", "D", 37, "Won IN House District 37 (flip) over incumbent Speaker Todd Huston (R), Nov 3 2026 general."),
    ("Lindsay Gramlich", "D", 39, "Won IN House District 39 (flip) over incumbent Danny Lopez (R), Nov 3 2026 general."),
    ("William Colteryahn", "D", 40, "Won IN House District 40 (flip) over incumbent Greg Steuerwald (R), Nov 3 2026 general."),
    ("Kellie Streeter", "R", 45, "Won IN House District 45, Nov 3 2026 general, succeeding Bruce Borders."),
    ("Randy Retter", "R", 56, "Won IN House District 56, Nov 3 2026 general, succeeding Bradford Barrett."),
    ("Wes Bennett", "R", 57, "Won IN House District 57, Nov 3 2026 general, succeeding Craig Haggard."),
    ("John Reed", "R", 58, "Won IN House District 58, Nov 3 2026 general, succeeding Michelle Davis (who won IN Senate District 41 instead)."),
    ("Amy Huffman Oliver", "D", 62, "Won IN House District 62 (flip) over incumbent Dave Hall (R), Nov 3 2026 general."),
    ("Amy Kippenbrock", "R", 63, "Won IN House District 63, Nov 3 2026 general, succeeding Shane Lindauer."),
    ("Scott Fluhr", "R", 70, "Won IN House District 70, Nov 3 2026 general, succeeding Karen Engleman."),
    ("Michele Henry", "D", 72, "Won the open, Republican-held IN House District 72 (flip), Nov 3 2026 general, succeeding Edward Clere."),
    ("Misti Meehan", "D", 84, "Won IN House District 84 (flip) over incumbent Bob Morris (R), Nov 3 2026 general."),
    ("Stephanie Yocum", "D", 88, "Won IN House District 88 (flip) over incumbent Chris Jeter (R), Nov 3 2026 general."),
    ("David Boyd", "D", 90, "Won IN House District 90 (flip) over incumbent Andrew Ireland (R), Nov 3 2026 general."),
    ("Jarren Hurt", "D", 91, "Won IN House District 91 (flip) over incumbent Rep. Bob Behning (R), Nov 3 2026 general."),
    ("Eva Rosberg", "D", 93, "Won IN House District 93 (flip) over incumbent Julie McGuire (R), Nov 3 2026 general."),
]


def slugify(name):
    s = name.lower()
    for ch in [".", "(", ")", ",", "'"]:
        s = s.replace(ch, "")
    return "-".join(s.split())


def build_record(name, party, chamber, district, note):
    slug = slugify(name)
    office_word = 'State Representative' if chamber == 'house' else 'State Senator'
    chamber_name = 'House of Representatives' if chamber == 'house' else 'Senate'
    office = f"{office_word} (IN {'House' if chamber=='house' else 'Senate'} District {district})"
    jurisdiction = f"Indiana {chamber_name}"
    next_fields = IN_HOUSE_NEXT if chamber == 'house' else IN_SENATE_NEXT
    rec = {
        'name': name,
        'slug': slug,
        'office': office,
        'jurisdiction': jurisdiction,
        'level': 'state',
        'party': party,
        'district': district,
        'state': 'IN',
        'scores': {k: list(v) for k, v in STATE_TIER_NA_MASK.items()},
        'notes': (note + ' SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; '
                  'all score cells null pending the grind.'),
        'photo': '',
        'website': '',
        'sources': list(IN_SOURCES),
        'profile': {
            'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
            'background': None,
            'prev_election_opponent': None,
            'next_election_contenders': [],
            **next_fields,
            'confidence': None,
            'confidence_note': (f'2026-12-03 — ADDED as roster scaffold: won IN '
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

    batch = [(n, p, 'senate', d, note) for (n, p, d, note) in IN_SENATE_NEW]
    batch += [(n, p, 'house', d, note) for (n, p, d, note) in IN_HOUSE_NEW]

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
