#!/usr/bin/env python3
"""
add-fl-new-members-batch2-2026-12-03.py — SRC-1203-ADD-NEW round 2 (Florida,
remaining FL House winners not covered by the round-1 pilot of 9).

Adds 33 newly seated FL House members (Nov 3 2026 general, or unopposed after
a ballot-access ruling in HD-47) who won and had NO scorecard.json record.

Checked against the live file 2026-12-03: four FL GONE-seat winners are
ALREADY on file and are NOT duplicated here — list only:
  - Fentrice Driskell (SD-16 winner): existing record is her sitting FL House
    District 67 seat (slug fentrice-driskell) — chamber move, needs its own
    pass, not a new record.
  - Lauren Melo (SD-28 winner): ALREADY correctly recorded as "State Senator,
    District 28 (sitting · elected Nov. 3, 2026)" (slug lauren-melo) — no
    action needed at all.
  - Ashley Gantt (SD-34 winner): existing record (slug ashley-gantt) still
    says "State Representative" (her old House seat) — chamber move, needs
    its own pass, not a new record.
  - Terrance Freeman (HD-12 winner): existing record (slug terrance-freeman)
    is his sitting Jacksonville City Council seat — local-to-state LEVEL
    change, the exact case scorecard-person-lifecycle-2026-12-03.md flags as
    the doctrine's weak point (relevel() helper not yet built). Not attempted
    here — would risk a stale/wrong tier mask without that helper.
  - Lucia Baez-Geller (HD-106 winner): existing record (slug
    lucia-baez-geller) is her 2026 FL-27 congressional candidacy (lost) —
    already on file under a different office, needs reconciliation, not a
    new record.

HELD per task brief, not added: Chris Nocco (FL SD-21, unsettled), Keith L.
Truenow (FL SD-13, no regular race confirmed this pass), Bryan Avila's old
seat FL SD-39 (reported vacant, Avila became Lt. Governor).

Party/winner data: MultiState Florida 2026 results page (fetched live
2026-12-03), cross-checked against the roster-check Ballotpedia pull
(early-seat-roster-check-2026-12-03.json, same day). Two sources on every
record:
  https://www.multistate.us/elections/results/florida-2026
  https://ballotpedia.org/Florida_state_legislative_election_results,_2026
(flhouse.gov/myfloridahouse.gov continue to block automated fetch per the
round-1 note — not used as a direct per-member link this round either.)

Roster-scaffold only: no grade, every score cell null / state-tier N/A mask
(same mask already confirmed identical for FL in the round-1 pilot),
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

FL_SOURCES = [
    'https://www.multistate.us/elections/results/florida-2026',
    'https://ballotpedia.org/Florida_state_legislative_election_results,_2026',
]
FL_HOUSE_NEXT = {'next_election_date': '2028-11-07', 'next_election_type': 'general',
                  'next_election': 2028, 'seat_up_next': False}


def slugify(name):
    s = name.lower()
    for ch in [".", "(", ")", ",", "'"]:
        s = s.replace(ch, "")
    return "-".join(s.split())


# (name, party, district, note)
FL_HOUSE_NEW = [
    ("Jon Fay", "R", 2, "Won FL House District 2 over Johnny Thompson (D), Nov 3 2026 general, succeeding Alex Andrade."),
    ("Tricia Berry", "R", 6, "Won FL House District 6 over Stephanie Lyn Leonard (D), Nov 3 2026 general, succeeding Griff Griffitts Jr."),
    ("Marshall Rawson", "R", 10, "Won FL House District 10 over Merrillee Malwitz Jipson (D), Nov 3 2026 general, succeeding Chuck Brannan III."),
    ("Jacquelyn Randall", "D", 21, "Won FL House District 21 unopposed, Nov 3 2026 general, succeeding Yvonne Hayes Hinson."),
    ("Amy Trask", "D", 22, "Won FL House District 22 (flip) over incumbent Chad Johnson (R), Nov 3 2026 general."),
    ("Matt Woodside", "R", 31, "Won FL House District 31 over Daniel Lewis Cicirelli (D), Nov 3 2026 general, succeeding Tyler I. Sirois."),
    ("Daniel McDow", "D", 33, "Won FL House District 33 (flip) over incumbent Monique Miller (R) by fewer than 300 votes, headed toward a recount, Nov 3 2026 general."),
    ("Eric Gray", "D", 35, "Won FL House District 35 (flip) over incumbent Erika Booth (R), Nov 3 2026 general."),
    ("Darryl Block", "D", 36, "Won FL House District 36 (flip) over incumbent Rachel Plakon (R), Nov 3 2026 general."),
    ("Jane Aman", "D", 37, "Won FL House District 37 (flip, open R-held seat), Nov 3 2026 general, succeeding Susan Plasencia."),
    ("Nik Dean", "D", 38, "Won FL House District 38 (flip, open R-held seat), Nov 3 2026 general, succeeding David Smith."),
    ("Jarod Fox", "D", 39, "Won FL House District 39 (flip) over incumbent Doug Bankson (R), Nov 3 2026 general."),
    ("Felipe Sousa Lazaballet", "D", 42, "Won FL House District 42, Nov 3 2026 general, succeeding Anna V. Eskamani."),
    ("Samuel Vilchez Santiago", "D", 43, "Won FL House District 43, Nov 3 2026 general, succeeding Johanna Lopez."),
    ("Anthony Nieves", "D", 47, "Won FL House District 47 unopposed after a judge ruled incumbent Paula Stark (R) missed the candidate filing deadline and kept her off the ballot, Nov 3 2026 general."),
    ("Octavio Hernandez", "D", 51, "Won FL House District 51 (flip) over incumbent Hilary Holley (R), Nov 3 2026 general."),
    ("Brian Hawkins", "R", 53, "Won FL House District 53, Nov 3 2026 general, succeeding Jeff Holcomb."),
    ("Walter Price", "R", 55, "Won FL House District 55, Nov 3 2026 general, succeeding Kevin M. Steele."),
    ("Jacqueline Coffie-Leeks", "D", 63, "Won FL House District 63, Nov 3 2026 general, succeeding Dianne Hart-Lowman."),
    ("Luis Salazar", "D", 64, "Won FL House District 64 (flip, open R-held seat), Nov 3 2026 general, succeeding Susan L. Valdes."),
    ("Ryan Gill", "R", 68, "Won FL House District 68, Nov 3 2026 general, succeeding Lawrence McClure."),
    ("Ashley Herrmann", "D", 69, "Won FL House District 69 (flip) over incumbent Danny Alvarez (R), Nov 3 2026 general."),
    ("Jordan Varnadore", "R", 71, "Won FL House District 71, Nov 3 2026 general, succeeding Will Robinson Jr."),
    ("Nick Pachota", "R", 74, "Won FL House District 74, Nov 3 2026 general, succeeding James Buchanan (who won FL Senate District 22 instead)."),
    ("Susan Frantz", "R", 78, "Won FL House District 78, Nov 3 2026 general, succeeding Jenna Persons-Mulicka."),
    ("Jon Maples", "R", 87, "Won FL House District 87 (flip back to R) over incumbent Emily Gregory (D), a rematch of a March 2026 special election, in the Palm Beach County district that includes Mar-a-Lago, Nov 3 2026 general."),
    ("August Mangeney", "D", 93, "Won FL House District 93 (flip) over incumbent Anne Gerwig (R), Nov 3 2026 general."),
    ("Elizabeth Holmes", "D", 94, "Won FL House District 94 (flip) over incumbent Meg Weinberger (R), Nov 3 2026 general."),
    ("Michael Ferguson", "D", 100, "Won FL House District 100 (flip) over incumbent Chip LaMarca (R), Nov 3 2026 general."),
    ("Todd Delmay", "D", 101, "Won FL House District 101 (flip) over incumbent Hillary Cassel (R, who had switched from D to R after winning in 2024), Nov 3 2026 general."),
    ("Michael Friend", "D", 102, "Won FL House District 102, Nov 3 2026 general, succeeding Mike Gottlieb."),
    ("Daphne Campbell", "D", 108, "Won FL House District 108, Nov 3 2026 general, succeeding Dotie Joseph."),
    ("James Bush III", "D", 109, "Won FL House District 109, Nov 3 2026 general, succeeding Ashley Gantt (who won FL Senate District 34 instead)."),
    ("Ashley Perez-Biliskov", "R", 116, "Won FL House District 116 (flip) over incumbent Daniel Perez (R's own open seat; Perez term-limited as Speaker), Nov 3 2026 general."),
]


def build_record(name, party, district, note):
    slug = slugify(name)
    office = f"State Representative (FL House District {district})"
    rec = {
        'name': name,
        'slug': slug,
        'office': office,
        'jurisdiction': 'Florida House of Representatives',
        'level': 'state',
        'party': party,
        'district': district,
        'state': 'FL',
        'scores': {k: list(v) for k, v in STATE_TIER_NA_MASK.items()},
        'notes': (note + ' SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; '
                  'all score cells null pending the grind.'),
        'photo': '',
        'website': '',
        'sources': list(FL_SOURCES),
        'profile': {
            'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
            'background': None,
            'prev_election_opponent': None,
            'next_election_contenders': [],
            **FL_HOUSE_NEXT,
            'confidence': None,
            'confidence_note': (f'2026-12-03 — ADDED as roster scaffold: won FL House '
                                 f'District {district} (web-verified, MultiState + '
                                 'Ballotpedia state legislative results). Unscored. '
                                 'SRC-1203-ADD-NEW round 2.'),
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

    for name, party, district, note in FL_HOUSE_NEW:
        rec = build_record(name, party, district, note)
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
