#!/usr/bin/env python3
"""
add-al-tn-new-members-2026-12-03.py — SRC-1203-ADD-NEW round 2 (Alabama + Tennessee).

Adds newly seated AL and TN legislators (Nov 3, 2026 general, or decided earlier
by primary/uncontested-general per AL/TN election law) who won and are now in
office but had NO record in data/scorecard.json (checked 2026-12-03 by exact
name match; confirmed again at add() time against the live file).

Source data: ~/.openclaw/shared-memory/context/early-seat-AL-TN-results-2026-12-03.json
(SRC-1203-EARLY-SEAT) — each new_holder, district, party already web-verified in
round 1 against alreporter.com (AL unofficial SoS results)/TN SoS official PDF
plus MultiState. This script adds two reliable, always-loading corroborating
source links to every record per CID SRC-1203-ADD-NEW hard rule 7/8:
  AL: https://www.multistate.us/elections/results/alabama-2026 (per-race results)
      + https://ballotpedia.org/Alabama_state_legislative_election_results,_2026
  TN: https://www.multistate.us/elections/results/tennessee-2026 (per-race results)
      + https://ballotpedia.org/Tennessee_state_legislative_election_results,_2026
(Per-candidate Ballotpedia pages don't resolve for everyone — e.g. Rudolph
Valentino Drake 404s — so the stable per-state results hub + MultiState race
page are used uniformly instead of chasing one link per name.)

Roster-scaffold only, per resolute-local doctrine: NO invented TRUE/FALSE.
All score cells null except the state-tier N/A mask (confirmed 2026-12-03 as
IDENTICAL across AL/TN/WV/IN/NV/HI existing state-level records — same pattern
already used for the FL pilot). profile.confidence is null. No grade.

EXCLUDED from this batch (not duplicated, listed in commit message):
  - Rusty Glover (AL Senate District 34): already has a scorecard.json record
    under the wrong office (2026 AL Lt. Gov candidate, slug rusty-glover-ltgov).
    Needs its own reconciliation pass, not a new duplicate record.
  - John Bradley (TN House District 93): HOLD per task brief — write-in winner,
    certification not confirmed by an official source this pass.

Name collision handled: TN's Brian Stewart (House District 45) is NOT the same
person as the existing scorecard.json record slug "brian-stewart" (an unrelated
Ohio state representative) — given slug brian-stewart-tn45 to avoid collision.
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

AL_SOURCES = [
    'https://www.multistate.us/elections/results/alabama-2026',
    'https://ballotpedia.org/Alabama_state_legislative_election_results,_2026',
]
TN_SOURCES = [
    'https://www.multistate.us/elections/results/tennessee-2026',
    'https://ballotpedia.org/Tennessee_state_legislative_election_results,_2026',
]
# AL: both chambers on a 4-year cycle, elected together 2022/2026/2030
AL_NEXT = {'next_election_date': '2030-11-03', 'next_election_type': 'general',
           'next_election': 2030, 'seat_up_next': False}
# TN House: 2-year term, elected every even year
TN_HOUSE_NEXT = {'next_election_date': '2028-11-07', 'next_election_type': 'general',
                  'next_election': 2028, 'seat_up_next': False}


def slugify(name):
    s = name.lower()
    for ch in [".", "(", ")", ",", "'"]:
        s = s.replace(ch, "")
    return "-".join(s.split())


# (name, party, chamber('house'/'senate'), district, note, source_override_slug)
AL_NEW = [
    ("Rudolph Valentino Drake", "D", "senate", 2,
     "Won AL Senate District 2 over incumbent Tom Butler, 56.0%, Nov 3 2026 general."),
    ("Jared Sluss", "D", "senate", 7,
     "Won AL Senate District 7 over incumbent Sam Givhan, 50.5%, Nov 3 2026 general."),
    ("Jesse Battles", "I", "senate", 10,
     "Won AL Senate District 10 as an independent over incumbent Andrew Jones, 49.9% plurality, Nov 3 2026 general."),
    ("Scott Ortis", "R", "senate", 15,
     "Won AL Senate District 15, unopposed in the Nov 3 2026 general after defeating incumbent Dan Roberts in the May 19 2026 GOP primary."),
    ("Terry L. Waters", "R", "senate", 22,
     "Won AL Senate District 22 over incumbent Greg Albritton, 72.6%, Nov 3 2026 general."),
    ("Maurice McCaney", "R", "house", 1,
     "Won AL House District 1 after defeating incumbent Phillip Pettus 59.2% in the May 19 2026 GOP primary."),
    ("Patrick Johnson", "R", "house", 8,
     "Won AL House District 8 over incumbent Terri Collins, 52.4%, Nov 3 2026 general."),
    ("Mike Elliott", "R", "house", 13,
     "Won AL House District 13, defeating incumbent Greg Barnes in a May 2026 GOP primary rematch."),
    ("Nell Brown", "D", "house", 15,
     "Won AL House District 15 over incumbent Leigh Hulsey, 51.2% (flip), Nov 3 2026 general."),
    ("Phil Segraves", "R", "house", 17,
     "Won AL House District 17, defeating incumbent Tracy Estes in the June 16 2026 GOP primary runoff."),
    ("Allison T. Montgomery", "D", "house", 25,
     "Won AL House District 25 over incumbent Phillip Rigsby, 53.3% (flip), Nov 3 2026 general."),
    ("Debra D. Foster", "D", "house", 32,
     "Won AL House District 32 over incumbent Barbara Boyd, 67.6%, Nov 3 2026 general."),
    ("Jeff Monroe", "R", "house", 37,
     "Won AL House District 37 over incumbent Bob Fincher, 66.5%, Nov 3 2026 general."),
    ("Lloyd Peeples", "R", "house", 48,
     "Won AL House District 48, defeating incumbent Jim Carns 55.8% in the May 2026 GOP primary."),
    ("Bill Morris", "R", "house", 50,
     "Won AL House District 50 over incumbent Jim Hill, 69.2%, Nov 3 2026 general."),
    ("GiGi Hayes", "D", "house", 52,
     "Won AL House District 52, defeating incumbent Kelvin Datcher in the June 16 2026 Democratic primary runoff."),
    ("Alicia Escott Lumpkin", "D", "house", 60,
     "Won AL House District 60, defeating incumbent Juandalynn Givan in the May 2026 Democratic primary."),
    ("John Knapp", "R", "house", 65,
     "Won AL House District 65 over incumbent Brett Easterbrook, 58.8%, Nov 3 2026 general."),
    ("Jasmyne Crimiel", "D", "house", 74,
     "Won AL House District 74, Nov 3 2026 general, after incumbent Phillip Ensler ran instead for AL State Auditor (lost)."),
    ("Jody Linton", "R", "house", 91,
     "Won AL House District 91 unopposed, Nov 3 2026 general, after incumbent Rhett Marques ran instead for U.S. House AL-2 (lost)."),
    ("Danielle Duggar", "R", "house", 96,
     "Won AL House District 96 over incumbent Matt Simpson, 64.0%, Nov 3 2026 general."),
]

TN_NEW = [
    ("Jessica Means", "R", "house", 1, "Won TN House District 1 unopposed, Nov 3 2026 general, succeeding John Crawford."),
    ("Gary Stidham", "R", "house", 2, "Won TN House District 2 unopposed, Nov 3 2026 general, succeeding Bud Hulsey."),
    ("Jordan Henderson", "R", "house", 8, "Won TN House District 8, Nov 3 2026 general, succeeding Jerome Moon."),
    ("Kenny Cody", "R", "house", 11, "Won TN House District 11, Nov 3 2026 general, succeeding Jeremy Faison."),
    ("Brett Windrow", "D", "house", 13, "Won TN House District 13 over incumbent Robert Stevens (flip), Nov 3 2026 general."),
    ("Bryan Goldberg", "D", "house", 18, "Won TN House District 18 over incumbent Elaine Davis (flip), Nov 3 2026 general."),
    ("Andy Swafford", "R", "house", 31, "Won TN House District 31, Nov 3 2026 general, succeeding Ron Travis."),
    ("Jack Stockton", "R", "house", 32, "Won TN House District 32, Nov 3 2026 general, succeeding Monty Fritts."),
    ("Owen Farnsworth", "D", "house", 34, "Won TN House District 34 over incumbent Tim Rudd (flip), Nov 3 2026 general."),
    ("Noah Smith", "R", "house", 36, "Won TN House District 36 unopposed, Nov 3 2026 general, succeeding Dennis Powers."),
    ("Connie Casha", "D", "house", 49, "Won TN House District 49 over incumbent Mike Sparks (flip), Nov 3 2026 general."),
    ("Mark Proctor", "D", "house", 59, "Won TN House District 59, Nov 3 2026 general, succeeding Caleb Hemmer (who was not the Nov ballot Democrat)."),
    ("Allie Phillips", "D", "house", 75, "Won TN House District 75 over incumbent Michael Lankford (flip), Nov 3 2026 general."),
    ("Perry Keenan", "R", "house", 78, "Won TN House District 78, Nov 3 2026 general, succeeding Mary Littleton."),
    ("Andrea Bond Johnson", "D", "house", 80, "Won TN House District 80, Nov 3 2026 general, succeeding Johnny Shaw."),
    ("Brett A. Giannini", "R", "house", 81, "Won TN House District 81 unopposed, Nov 3 2026 general, succeeding Debra Moody."),
    ("Matthew Szalaj", "D", "house", 84, "Won TN House District 84 unopposed, Nov 3 2026 general, succeeding Joe Towns Jr."),
    ("Telisa Franklin", "D", "house", 96, "Won TN House District 96 unopposed, Nov 3 2026 general, succeeding Gabby Salinas."),
    ("Jesse Huseth", "D", "house", 97, "Won TN House District 97 over incumbent John Gillespie (flip), Nov 3 2026 general."),
    ("Brian Stewart", "R", "house", 45, "Won TN House District 45, Nov 3 2026 general. Not the same person as the existing scorecard.json 'brian-stewart' record (an unrelated Ohio state representative)."),
    ("Jimmy Matlock", "R", "senate", 5, "Won TN Senate District 5, Nov 3 2026 general."),
]


def build_record(name, party, chamber, district, note, state, slug_override=None):
    slug = slug_override or slugify(name)
    office_word = 'State Representative' if chamber == 'house' else 'State Senator'
    chamber_title = ('House of Representatives' if chamber == 'house' else 'Senate')
    office = f"{office_word} ({state} {('House' if chamber=='house' else 'Senate')} District {district})"
    jurisdiction = f"{'Alabama' if state=='AL' else 'Tennessee'} State {chamber_title}" if chamber=='senate' else f"{'Alabama' if state=='AL' else 'Tennessee'} House of Representatives"
    sources = list(AL_SOURCES if state == 'AL' else TN_SOURCES)
    if state == 'TN':
        next_fields = TN_HOUSE_NEXT  # all TN adds here are House
    else:
        next_fields = AL_NEXT
    rec = {
        'name': name,
        'slug': slug,
        'office': office,
        'jurisdiction': jurisdiction,
        'level': 'state',
        'party': party,
        'district': district,
        'state': state,
        'scores': {k: list(v) for k, v in STATE_TIER_NA_MASK.items()},
        'notes': (note + ' SRC-1203-ADD-NEW roster scaffold — NOT evidence-scored; '
                  'all score cells null pending the grind.'),
        'photo': '',
        'website': '',
        'sources': sources,
        'profile': {
            'religion': None, 'net_worth': None, 'birthplace': None, 'education': None,
            'background': None,
            'prev_election_opponent': None,
            'next_election_contenders': [],
            **next_fields,
            'confidence': None,
            'confidence_note': (f'2026-12-03 — ADDED as roster scaffold: won {state} '
                                 f'{"House" if chamber=="house" else "Senate"} District {district} '
                                 '(web-verified, MultiState + Ballotpedia state legislative results). '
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

    batch = [(n, p, c, d, note, 'AL', None) for (n, p, c, d, note) in AL_NEW]
    batch += [(n, p, c, d, note, 'TN', 'brian-stewart-tn45' if n == 'Brian Stewart' else None)
              for (n, p, c, d, note) in TN_NEW]

    for name, party, chamber, district, note, state, slug_override in batch:
        rec = build_record(name, party, chamber, district, note, state, slug_override)
        slug = rec['slug']
        if slug in existing_slugs:
            print(f'!! ALREADY EXISTS: {slug} — not re-adding')
            skipped.append(slug)
            continue
        max_id += 1
        rec['id'] = max_id
        cands.append(rec)
        existing_slugs.add(slug)
        added.append((slug, max_id, state))
        print(f'ADDED: {slug} (id={max_id}, {state})')

    data['candidates'] = cands
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'\n{len(added)} added, {len(skipped)} skipped (already existed).')


if __name__ == '__main__':
    main()
