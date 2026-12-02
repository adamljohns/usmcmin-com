#!/usr/bin/env python3
"""
apply-results-governors-batch1-2026-12-01.py — Night mill W1 pass 2 (CID MBP-1201-MILL-W1).

Nov 3, 2026 gubernatorial general-election results, web-verified per state
(Wikipedia/Ballotpedia/AP/NBC/MultiState/NYT/local outlets). Status-field
writes only — same convention as every apply-results-*.py in this repo.

New winners added (not previously in the scorecard): Xavier Becerra (D-CA),
Brad Little (R-ID, reelection — surprisingly had no record at all), David
Crowley (D-WI). Hannah Pingree (D-ME) already added in
correct-me-mislabeled-2026-12-01.py. Losing nominees NOT added (conservative
pattern: only add winners; losers who are not already scorecard records are
left for a future pass rather than invented here).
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
    note = f'{TODAY} — Nov 3 2026 governor general result (web-verified). Night Mill W1 ({CID}).'
    existing = p.get('confidence_note', '') or ''
    if note not in existing:
        p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in sources:
        if s not in src_list:
            src_list.append(s)
    log.append(f'{slug} -> {status}')


def new_gov(name, slug, state, party, office_note, notes, sources):
    cats = ['sanctity_of_life', 'biblical_marriage', 'family_child_sovereignty',
            'christian_liberty', 'economic_stewardship', 'election_integrity',
            'border_immigration', 'self_defense', 'public_justice',
            'refuse_federal_overreach', 'refuse_state_overreach',
            'foreign_policy_restraint', 'industry_capture']
    return {
        'name': name, 'slug': slug, 'state': state,
        'office': f'Governor of {state} ({office_note})',
        'jurisdiction': f'State of {state}', 'party': party, 'level': 'state',
        'district': None, 'id': slug, 'status': 'active', 'candidacy_status': 'won',
        'website': '', 'photo': '', 'sources': list(sources), 'notes': notes,
        'footnotes': {}, 'answer_footnotes': {},
        'scores': {k: [None] * 5 for k in cats},
        'profile': {
            'next_election': 2030, 'next_election_type': 'general', 'seat_up_next': False,
            'next_election_date': '2030-11-05', 'confidence': None,
            'confidence_note': f'{TODAY} — ADDED: won the Nov 3 2026 governor general (web-verified). '
                                f'Night Mill W1 ({CID}). Unscored — awaiting the local grind.',
        },
    }


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    bp = lambda path: f'https://ballotpedia.org/{path}'

    updates = [
        ('steve-hilton-gov', 'lost', ' · LOST Nov 3 2026 CA gov general to Xavier Becerra',
         [bp('California_gubernatorial_election,_2026')]),
        ('kamala-harris-gov', 'lost_primary', ' · did not advance from the 6/2/2026 CA top-two primary (Becerra/Hilton did)',
         [bp('California_gubernatorial_election,_2026')]),
        ('david-jolly', 'lost', ' · LOST Nov 3 2026 FL gov general to Byron Donalds',
         ['https://en.wikipedia.org/wiki/2026_Florida_gubernatorial_election']),
        ('casey-desantis-gov', 'lost_primary', ' · did not become the 2026 FL R gov nominee (Byron Donalds was)',
         ['https://en.wikipedia.org/wiki/2026_Florida_gubernatorial_election']),
        ('anna-eskamani-gov', 'lost_primary', ' · did not become the 2026 FL D gov nominee (David Jolly was)',
         ['https://en.wikipedia.org/wiki/2026_Florida_gubernatorial_election']),
        ('james-aiona-gov-2026', 'lost_primary', ' · did not become the 2026 HI R gov nominee (Gary Cordery was); incumbent Joshua Green (D) won reelection',
         ['https://ballotpedia.org/Hawaii_gubernatorial_and_lieutenant_gubernatorial_election,_2026']),
        ('janice-mcgeachin-gov-2026', 'lost_primary', ' · did not become the 2026 ID R gov nominee (incumbent Brad Little won renomination + reelection)',
         ['https://www.multistate.us/elections/governor-race/idaho-2026']),
        ('darren-bailey-gov-2026', 'lost', ' · LOST Nov 3 2026 IL gov general to incumbent JB Pritzker',
         ['https://en.wikipedia.org/wiki/2026_Illinois_gubernatorial_election']),
        ('mike-duggan-gov', 'lost', ' · LOST Nov 3 2026 MI gov general (ran as Independent) to Jocelyn Benson',
         ['https://www.nbcnews.com/politics/2026-elections/michigan-governor-results']),
        ('amy-klobuchar', 'won', ' · WON Nov 3 2026 MN governor general vs Lisa Demuth',
         ['https://www.washingtonpost.com/elections/results/2026/11/03/minnesota-governor-demuth-klobuchar-live-updates/']),
        ('cinde-warmington-gov', 'lost', ' · LOST Nov 3 2026 NH gov general to incumbent Kelly Ayotte',
         ['https://en.wikipedia.org/wiki/2026_New_Hampshire_gubernatorial_election']),
        ('sam-bregman-gov', 'lost_primary', ' · LOST 6/2/2026 NM D gov primary to Deb Haaland',
         ['https://en.wikipedia.org/wiki/2026_New_Mexico_gubernatorial_election']),
        ('deb-haaland-gov', 'won', ' · WON Nov 3 2026 NM gov general vs Gregg Hull',
         ['https://en.wikipedia.org/wiki/2026_New_Mexico_gubernatorial_election']),
        ('mark-ronchetti-gov-2026', 'lost_primary', ' · did not become the 2026 NM R gov nominee (Gregg Hull was)',
         ['https://en.wikipedia.org/wiki/2026_New_Mexico_gubernatorial_election']),
        ('aaron-ford-gov', 'won', ' · WON Nov 3 2026 NV gov general, defeated incumbent Joe Lombardo',
         ['https://en.wikipedia.org/wiki/2026_Nevada_gubernatorial_election']),
        ('mike-mazzei-gov', 'won', ' · WON Nov 3 2026 OK gov general vs Cyndi Munson',
         ['https://www.multistate.us/elections/governor-race/oklahoma-2026']),
        ('helena-foulkes-gov', 'won', ' · WON Nov 3 2026 RI gov general (after beating McKee in the D primary)',
         ['https://en.wikipedia.org/wiki/2026_Rhode_Island_gubernatorial_election']),
        ('mia-mcleod-gov', 'lost_primary', ' · did not become the 2026 SC D gov nominee (Jermaine Johnson was)',
         ['https://en.wikipedia.org/wiki/2026_South_Carolina_gubernatorial_election']),
        ('joe-cunningham-gov', 'lost_primary', ' · did not become the 2026 SC D gov nominee (Jermaine Johnson was)',
         ['https://en.wikipedia.org/wiki/2026_South_Carolina_gubernatorial_election']),
        ('alan-wilson', 'won', ' · WON Nov 3 2026 SC gov general vs Jermaine Johnson',
         ['https://en.wikipedia.org/wiki/2026_South_Carolina_gubernatorial_election']),
        ('carol-swain-gov', 'lost_primary', ' · did not become the 2026 TN R gov nominee (Marsha Blackburn was)',
         ['https://www.tennessean.com/story/news/politics/elections/2026/11/03/tennessee-governor-election-results-winner-blackburn-green/92520117007/']),
        ('marsha-blackburn-gov', 'won', ' · WON Nov 3 2026 TN gov general vs Jerri Green',
         ['https://www.tennessean.com/story/news/politics/elections/2026/11/03/tennessee-governor-election-results-winner-blackburn-green/92520117007/']),
        ('tim-michels-gov-2026', 'lost_primary', ' · did not become the 2026 WI R gov nominee (Tom Tiffany was)',
         ['https://www.nbcnews.com/politics/2026-elections/wisconsin-governor-results']),
        ('tom-tiffany', 'lost', ' · LOST Nov 3 2026 WI gov general to David Crowley',
         ['https://www.nbcnews.com/politics/2026-elections/wisconsin-governor-results']),
    ]
    for slug, status, suffix, srcs in updates:
        upd(cands, slug, status, suffix, srcs, log)

    new_adds = [
        new_gov('Xavier Becerra', 'xavier-becerra-gov', 'CA', 'D',
                'WON Nov 3 2026 general, succeeding term-limited Gavin Newsom',
                'Former California Attorney General (2017-2021) and U.S. Secretary of Health and '
                'Human Services under Biden (2021-2025). Won the 2026 CA governor race, advancing '
                'from the June 2 top-two primary over Steve Hilton (R).',
                [bp('California_gubernatorial_election,_2026')]),
        new_gov('Brad Little', 'brad-little-gov', 'ID', 'R',
                'WON Nov 3 2026 general, 3rd term',
                'Incumbent Governor of Idaho since 2019, won renomination and a third term in 2026, '
                'defeating Terri Pickens (D) 56.9%-32.3% per MultiState. No prior scorecard record '
                'existed for him despite being a sitting governor seeking reelection.',
                ['https://www.multistate.us/elections/governor-race/idaho-2026',
                 'https://www.idahopress.com/elections/brad-little-elected-to-third-term-as-idaho-governor/article_c2a252d3-b4aa-478e-8cd8-aac9e4a4e293.html']),
        new_gov('David Crowley', 'david-crowley-gov', 'WI', 'D',
                'WON Nov 3 2026 general, succeeding retiring Tony Evers',
                'Milwaukee County Executive. Won the 2026 Wisconsin governor race, defeating U.S. '
                'Rep. Tom Tiffany (R), to succeed retiring Gov. Tony Evers (D).',
                ['https://www.nbcnews.com/politics/2026-elections/wisconsin-governor-results']),
    ]
    for rec in new_adds:
        if find(cands, rec['slug']):
            log.append(f"!! already exists, NOT re-added: {rec['slug']}")
            continue
        cands.append(rec)
        log.append(f"{rec['slug']} -> ADDED (won, {rec['party']}, {rec['state']} Governor)")

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions applied:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
