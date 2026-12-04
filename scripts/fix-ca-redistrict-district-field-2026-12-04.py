#!/usr/bin/env python3
"""
scripts/fix-ca-redistrict-district-field-2026-12-04.py -- SRC-1204-GENERAL-VERIFY
round 7 addendum.

Narrow, separately-scoped exception to the "status-field only" convention
(scorecard-person-lifecycle-2026-12-03.md Sec 2): California's Prop 50
mid-decade redistricting (effective 2026) changed district BOUNDARIES AND
NUMBERS for some incumbents. Three scorecard records still carry their
pre-redistricting district number, which collided with round 7's new,
correctly-numbered ADD records and produced seat-table anomalies (CA-3: no
winner; CA-6: two winner-shaped records; CA-40: no winner). This script
touches ONLY the `district` integer field on exactly these three existing
records -- nothing else (no level/jurisdiction/scores/claims/status changes;
those were already handled by fix-general-verify-2026-12-04.py).

  kevin-kiley   : district 3  -> 6  (ran/lost new CA-06, not old CA-03)
  ami-bera      : district 6  -> 3  (won new CA-03; his own office/status
                   were already correct -- only the number was stale)
  ken-calvert   : district 41 -> 40 (won new CA-40 incumbent-v-incumbent
                   race against Young Kim, whose district field already
                   correctly reads 40)

Evidence: Kiley's own pre-existing office text already said "running 2026
re-election in newly-redrawn CA-06"; Calvert's own pre-existing office text
already said "CA-41 -> CA-40 post-Prop-50 redistricting" -- both records
already *knew* their real number in free text, just never had the
structured `district` field corrected. NYT/CBS/CapRadio/Hanford Sentinel
(Kiley-Pan) and NYT/OC Register/Roll Call/Ballotpedia (Calvert-Kim) confirm
the real-world winners of CA-03, CA-06 and CA-40 under the new map.

Usage:
    python3 scripts/fix-ca-redistrict-district-field-2026-12-04.py --dry-run
    python3 scripts/fix-ca-redistrict-district-field-2026-12-04.py --apply
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / 'data' / 'scorecard.json'

FIXES = {
    'kevin-kiley': 6,
    'ami-bera': 3,
    'ken-calvert': 40,
}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--dry-run', action='store_true')
    g.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    d = json.loads(DATA_PATH.read_text())
    applied, skipped = [], []
    for c in d['candidates']:
        slug = c.get('slug')
        if slug in FIXES:
            new_dist = FIXES[slug]
            if c.get('district') == new_dist:
                skipped.append(f'{slug}: already district={new_dist}')
                continue
            applied.append((c, c.get('district'), new_dist))

    for c, old, new in applied:
        print(f"{c['slug']}: district {old} -> {new}")
    for s in skipped:
        print('ALREADY APPLIED:', s)

    if args.dry_run:
        print(f'\n--dry-run: {len(applied)} to apply, {len(skipped)} already applied. No changes written.')
        return

    for c, old, new in applied:
        c['district'] = new
        c.setdefault('profile', {})
        note = c['profile'].get('confidence_note') or ''
        c['profile']['confidence_note'] = (note + ' ' if note else '') + (
            f'2026-12-04 -- district field corrected {old}->{new} to match the actual 2026 '
            f'post-Prop-50 map (office text already said this; only the structured field was '
            f'stale). SRC-1204-GENERAL-VERIFY.')

    DATA_PATH.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    print(f'Applied {len(applied)} district corrections.')


if __name__ == '__main__':
    main()
