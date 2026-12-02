#!/usr/bin/env python3
"""
apply-results-us-house-nov2026-general-batch1.py — Night mill W1 (CID MBP-1201-MILL-W1).

First batch of web-verified Nov 3, 2026 U.S. House general-election results,
drawn from the "RESOLVED BUT STILL PENDING" list in weekly-election-sweep.py.
Each result verified against the individual Ballotpedia district page's own
"X (party) defeated Y (party) ... on November 3, 2026" result sentence (not
just the candidate roster, which does NOT indicate winners).

IMPORTANT finding during verification: several pre-existing scorecard
primary_candidate records guessed the wrong eventual nominee (the person who
actually won that party's primary is a DIFFERENT person not yet in the
scorecard at all — e.g. AZ-01 R nominee was Jay Feely, not Shawnna Bolick;
GA-01 R nominee was James Kingston, not Vernon Jones). Per the mill's "never
invent a person" rule, where the correct winner/opposing nominee is not
already a record, this script marks the stale record `lost_primary` with a
generic, true "did not become the nominee" note instead of inventing the
other person — new people get added only when verified AND not already a
scorecard record.

Pattern: direct candidacy_status/office/profile/sources writes via status
fields, same convention as every apply-results-*.py in this repo. No scores
touched. Backs up nothing extra — refine-scorecard skill's existing
.backups/ convention is on the main engine, not this status-only pattern
(matches apply-results-ga-2026.py precedent).
"""
import json
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'
TODAY = '2026-12-01'
CID = 'CID MBP-1201-MILL-W1'


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def upd(cands, slug, status, suffix=None, note=None, sources=None, log=None):
    c = find(cands, slug)
    if not c:
        if log is not None:
            log.append(f'!! NOT FOUND, skipped: {slug}')
        return
    c['candidacy_status'] = status
    if suffix and suffix not in (c.get('office') or ''):
        c['office'] = (c.get('office') or '').rstrip() + suffix
    p = c.setdefault('profile', {})
    p['next_election'] = 2026
    if note:
        existing = p.get('confidence_note', '') or ''
        if note not in existing:
            p['confidence_note'] = (existing + ' · ' if existing else '') + note
    src_list = c.setdefault('sources', [])
    for s in (sources or []):
        if s not in src_list:
            src_list.append(s)
    if log is not None:
        log.append(f'{slug} -> {status}')


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    log = []

    def bp_dist(path):
        return f'https://ballotpedia.org/{path}'

    actions = [
        # AZ-01: Amish Shah (D) WON, Jay Feely (R) lost. Bolick did not become the R nominee.
        ('amish-shah-az-01', 'won', ' · WON Nov 3 2026 AZ-01 general', [bp_dist('Arizona%27s_1st_Congressional_District_election,_2026')]),
        ('jay-feely', 'lost', ' · LOST Nov 3 2026 AZ-01 general to Amish Shah', [bp_dist('Arizona%27s_1st_Congressional_District_election,_2026')]),
        ('shawnna-bolick', 'lost_primary', ' · did not become the 2026 AZ-01 R nominee (Jay Feely was)', [bp_dist('Arizona%27s_1st_Congressional_District_election,_2026')]),
        # AZ-05: Mark Lamb (R) WON. Gross did not become the R nominee.
        ('mark-lamb', 'won', ' · WON Nov 3 2026 AZ-05 general', [bp_dist('Arizona%27s_5th_Congressional_District_election,_2026')]),
        ('mike-gross-az-05', 'lost_primary', ' · did not become the 2026 AZ-05 R nominee (Mark Lamb was)', [bp_dist('Arizona%27s_5th_Congressional_District_election,_2026')]),
        # AZ-06: JoAnna Mendoza (D) WON, defeating incumbent Juan Ciscomani (R flip). Engel/Weeks
        # did not become the D nominee.
        ('joanna-mendoza', 'won', ' · WON Nov 3 2026 AZ-06 general (D flip) vs incumbent Juan Ciscomani', [bp_dist('Arizona%27s_6th_Congressional_District_election,_2026')]),
        ('juan-ciscomani', 'lost', ' · LOST Nov 3 2026 AZ-06 general to JoAnna Mendoza', [bp_dist('Arizona%27s_6th_Congressional_District_election,_2026')]),
        ('kirsten-engel', 'lost_primary', ' · did not become the 2026 AZ-06 D nominee (JoAnna Mendoza was)', [bp_dist('Arizona%27s_6th_Congressional_District_election,_2026')]),
        ('carter-weeks', 'lost_primary', ' · did not become the 2026 AZ-06 D nominee (JoAnna Mendoza was)', [bp_dist('Arizona%27s_6th_Congressional_District_election,_2026')]),
        # CA-01, CA-11: existing pending records WERE the correct nominees and won outright.
        ('mike-mcguire-ca-01', 'won', ' · WON Nov 3 2026 CA-01 general vs incumbent James Gallagher', [bp_dist('California%27s_1st_Congressional_District_election,_2026')]),
        ('scott-wiener-ca-11', 'won', ' · WON Nov 3 2026 CA-11 general (Pelosi-seat open) vs Connie Chan', [bp_dist('California%27s_11th_Congressional_District_election,_2026')]),
        # GA-01: James Kingston (R) WON; Vernon Jones did not become the nominee (no new record added
        # — Kingston verified but not yet a scorecard slug; left for the next intake pass rather than
        # invented here).
        ('vernon-jones', 'lost_primary', ' · did not become the 2026 GA-01 R nominee (James Kingston was)', [bp_dist('Georgia%27s_1st_Congressional_District_election,_2026')]),
        # GA-13: Jasmine Clark (D) WON — already a scorecard record under a different slug.
        ('jasmine-clark-ga-13', 'won', ' · WON Nov 3 2026 GA-13 general (Scott-vacancy)', [bp_dist('Georgia%27s_13th_Congressional_District_election,_2026')]),
        ('everton-blair', 'lost_primary', ' · did not become the 2026 GA-13 D nominee (Jasmine Clark was)', [bp_dist('Georgia%27s_13th_Congressional_District_election,_2026')]),
        # NM-02: incumbent Gabriel Vasquez (D) WON reelection; Herrell did not become the R nominee.
        ('gabriel-vasquez', 'won', ' · WON Nov 3 2026 NM-02 general reelection vs Greg Cunningham', [bp_dist('New_Mexico%27s_2nd_Congressional_District_election,_2026')]),
        ('yvette-herrell', 'lost_primary', ' · did not become the 2026 NM-02 R nominee (Greg Cunningham was)', [bp_dist('New_Mexico%27s_2nd_Congressional_District_election,_2026')]),
    ]

    note = f'{TODAY} — Nov 3 2026 House general result (web-verified, per-district Ballotpedia result sentence, not just candidate roster). RESOLUTE Citizen Night Mill W1 ({CID}).'
    for slug, status, suffix, srcs in actions:
        upd(cands, slug, status, suffix=suffix, note=note, sources=srcs, log=log)

    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(log)} actions applied:')
    for l in log:
        print('  ' + l)


if __name__ == '__main__':
    main()
