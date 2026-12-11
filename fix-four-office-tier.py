#!/usr/bin/env python3
"""fix-four-office-tier.py — one-off: set an explicit `office_tier` override on
four records where classify_office_tier() (generate-profiles.py / tier_classify.py)
derives the wrong tier from a free-text `office` string that mentions a second
office. Principal-approved correction (CID: four-grades-fix, 2026-12-10) to
grade each at its OWN record level:

    id                          record level   classifier says    office_tier set to
    7593 (Pam Bondi)            executive       state               federal
    leslie-lewallen-wa          federal         local               federal
    marsha-blackburn-gov-tn     state           federal             state
    kelly-ayotte-gov-2026-nh    state           federal             state

This does not touch any other candidate and does not rewrite the classifier's
regexes. `office_tier`, once set to a valid 'federal'|'state'|'local', is read
FIRST by every copy of classify_office_tier before it falls back to the
free-text regex logic. See RUBRIC-LOCK.md / the four-grades-fix report for why.

    python3 fix-four-office-tier.py            # dry-run, prints the diff
    python3 fix-four-office-tier.py --apply    # writes data/scorecard.json
"""
import json
import sys

SCORECARD = 'data/scorecard.json'

OVERRIDES = {
    7593: 'federal',                     # Pam Bondi — executive record, classifier says state
    'leslie-lewallen-wa': 'federal',     # federal record, classifier says local (city-council mention)
    'marsha-blackburn-gov-tn': 'state',  # state (Governor) record, classifier says federal (Senator mention)
    'kelly-ayotte-gov-2026-nh': 'state', # state (Governor) record, classifier says federal (Senator mention)
}


def main():
    apply_mode = '--apply' in sys.argv
    with open(SCORECARD, encoding='utf-8') as f:
        sc = json.load(f)

    found = {}
    for c in sc['candidates']:
        if c.get('id') in OVERRIDES:
            found[c['id']] = c

    missing = set(OVERRIDES) - set(found)
    if missing:
        print(f"FAIL: could not find record(s): {missing}")
        return 1

    for cid, tier in OVERRIDES.items():
        c = found[cid]
        before = c.get('office_tier')
        print(f"{cid} | {c.get('name')} | level={c.get('level')} | office_tier: {before!r} -> {tier!r}")
        c['office_tier'] = tier

    if apply_mode:
        with open(SCORECARD, 'w', encoding='utf-8') as f:
            json.dump(sc, f, ensure_ascii=False, indent=2)
            f.write('\n')
        print(f"\nWrote {SCORECARD}")
    else:
        print("\nDry-run. Re-run with --apply to write.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
