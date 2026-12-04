#!/usr/bin/env python3
"""
add-nv-hi-new-members-2026-12-03.py — SRC-1203-ADD-NEW round 2 (Nevada +
Hawaii).

Adds 13 newly seated NV Assembly members and 8 newly seated HI House/Senate
members (Nov 3 2026 general) who won and had NO scorecard.json record.

Excluded, not duplicated:
  - Danielle Gallant (NV, won Senate District 20): existing record is her
    sitting NV Assembly District 23 seat (slug danielle-gallant-nv-23) —
    chamber move, needs its own pass.
  - Jackson Sayama (HI, won Senate District 10): existing record is his
    sitting HI House District 21 seat (slug jackson-sayama) — chamber move,
    needs its own pass.

Held per task brief, not added: NV H3 (Selena Torres-Fossett — she WON the
Nov 3 race per MultiState, but the Ballotpedia chamber roster reported the
seat vacant; round-1 flagged "need why and when," not resolved this pass,
so left alone), NV S6 (Nicole Cannizzaro's old seat, reported vacant — she
won AG instead), HI S18 (Danielle Bass, no regular race confirmed this
pass).

Party/winner data: MultiState Nevada/Hawaii 2026 results pages (fetched
live 2026-12-03), cross-checked against the Ballotpedia roster-check pull
(early-seat-roster-check-2026-12-03.json, same day). Two sources on every
record:
  NV: https://www.multistate.us/elections/results/nevada-2026
      https://ballotpedia.org/Nevada_state_legislative_election_results,_2026
  HI: https://www.multistate.us/elections/results/hawaii-2026
      https://ballotpedia.org/Hawaii_state_legislative_election_results,_2026

Note: Pa'ele Kiakona (HI HD-14) won as a GREEN PARTY candidate — party
field is "G", not D/R; recorded faithfully, not normalized to a major
party.

Roster-scaffold only: no grade, every score cell null / state-tier N/A mask
(confirmed identical for NV/HI in earlier checks), profile.confidence null.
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

NV_SOURCES = [
    'https://www.multistate.us/elections/results/nevada-2026',
    'https://ballotpedia.org/Nevada_state_legislative_election_results,_2026',
]
HI_SOURCES = [
    'https://www.multistate.us/elections/results/hawaii-2026',
    'https://ballotpedia.org/Hawaii_state_legislative_election_results,_2026',
]
HOUSE_NEXT_2028 = {'next_election_date': '2028-11-07', 'next_election_type': 'general',
                    'next_election': 2028, 'seat_up_next': False}
SENATE_NEXT_2030 = {'next_election_date': '2030-11-03', 'next_election_type': 'general',
                     'next_election': 2030, 'seat_up_next': False}


def slugify(name):
    s = name.lower()
    for ch in [".", "(", ")", ",", "'"]:
        s = s.replace(ch, "")
    return "-".join(s.split())


# (name, party, chamber, district, note)
NV_NEW = [
    ("Alexis Esparza", "D", "house", 1, "Won NV Assembly District 1 over Tarik Alan Barnes (nonpartisan), Nov 3 2026 general, succeeding Daniele Monroe-Moreno."),
    ("Kamilah Bywaters", "D", "house", 2, "Won the open, Republican-held NV Assembly District 2 (flip) over Drew Teitelbaum (R), Nov 3 2026 general."),
    ("Eileen Eady", "D", "house", 4, "Won NV Assembly District 4 (flip) over incumbent Lisa Cole (R), Nov 3 2026 general."),
    ("Cameron Miller", "D", "house", 7, "Won NV Assembly District 7, Nov 3 2026 general, succeeding Tanya P. Flanagan."),
    ("Ryan Hampton", "D", "house", 9, "Won NV Assembly District 9 over Erica Neely (R), Nov 3 2026 general, succeeding Steve Yeager."),
    ("Daniel Andrews", "D", "house", 13, "Won NV Assembly District 13 (flip) over incumbent Brian Hibbetts (R), Nov 3 2026 general."),
    ("Miguel Davila", "D", "house", 15, "Won NV Assembly District 15 unopposed, Nov 3 2026 general, succeeding Howard Watts."),
    ("Shenea Booth", "D", "house", 22, "Won NV Assembly District 22 (flip) over incumbent Melissa Hardy (R) by fewer than 150 votes, Nov 3 2026 general."),
    ("Denise Fanning", "R", "house", 23, "Won NV Assembly District 23 over Jan Allen Aspelund (D), Nov 3 2026 general, succeeding Danielle Gallant (who won NV Senate District 20 instead)."),
    ("Alex Pereszlenyi", "D", "house", 29, "Won NV Assembly District 29, Nov 3 2026 general, succeeding Joe Dalia."),
    ("Joe Spica", "D", "house", 35, "Won NV Assembly District 35 (flip) over incumbent Rebecca Edgeworth (R), Nov 3 2026 general."),
    ("Julie Butler", "R", "house", 40, "Won NV Assembly District 40 over Oscar Fuentes (D), Nov 3 2026 general, succeeding PK O'Neill."),
    ("Vinny Spotleson", "D", "house", 41, "Won NV Assembly District 41 over Kelly Chapman (R), Nov 3 2026 general, succeeding Sandra Jauregui (who won Lt. Governor instead)."),
]

HI_NEW = [
    ("Tricia Nakamatsu", "D", "senate", 13, "Won HI Senate District 13, Nov 3 2026 general, succeeding Karl Rhoads."),
    ("Pa'ele Kiakona", "G", "house", 14, "Won HI House District 14 as a Green Party candidate (flip, R to G) over Sne Patel (D) and incumbent Elle Cochran (R) — one of only a handful of Green Party state-legislature wins in U.S. history, Nov 3 2026 general."),
    ("James Wataru", "D", "house", 18, "Won HI House District 18 (flip) over incumbent Joe Gedeon (R), Nov 3 2026 general."),
    ("Derek Turbin", "D", "house", 21, "Won HI House District 21 unopposed, Nov 3 2026 general, succeeding Jackson Sayama (who won HI Senate District 10 instead)."),
    ("Ian Ross", "D", "house", 26, "Won HI House District 26 over Tony Silva (R), Nov 3 2026 general, succeeding Della Au Belatti."),
    ("Micah Pookela Kim Aiu", "D", "house", 32, "Won HI House District 32 (flip) over incumbent Garner Shimizu (R), Nov 3 2026 general."),
    ("Corey Rosenlee", "D", "house", 39, "Won HI House District 39 (flip, open R-held seat) over Daniel Degracia (R), Nov 3 2026 general, succeeding Elijah Pierick (who ran for Senate instead and lost)."),
    ("Michael Ratcliffe", "D", "house", 28, "Won HI House District 28 unopposed, Nov 3 2026 general."),
]


def build_record(name, party, chamber, district, note, state):
    slug = slugify(name)
    if state == 'NV':
        office_word = 'State Assembly Member' if chamber == 'house' else 'State Senator'
        chamber_name = 'Assembly' if chamber == 'house' else 'Senate'
        jurisdiction = f"Nevada {chamber_name}"
        sources = list(NV_SOURCES)
    else:
        office_word = 'State Representative' if chamber == 'house' else 'State Senator'
        chamber_name = 'House of Representatives' if chamber == 'house' else 'Senate'
        jurisdiction = f"Hawaii {chamber_name}" if chamber == 'senate' else 'Hawaii House of Representatives'
        sources = list(HI_SOURCES)
    office = f"{office_word} ({state} {'Assembly' if (state=='NV' and chamber=='house') else ('House' if chamber=='house' else 'Senate')} District {district})"
    next_fields = HOUSE_NEXT_2028 if chamber == 'house' else SENATE_NEXT_2030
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

    batch = [(n, p, c, d, note, 'NV') for (n, p, c, d, note) in NV_NEW]
    batch += [(n, p, c, d, note, 'HI') for (n, p, c, d, note) in HI_NEW]

    for name, party, chamber, district, note, state in batch:
        rec = build_record(name, party, chamber, district, note, state)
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
