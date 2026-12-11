#!/usr/bin/env python3
"""test-four-grades-fix.py — locks in the four-grades-fix (CID: four-grades-fix,
2026-12-10): four records graded on the wrong office-tier because
classify_office_tier() derives the tier from the free-text `office` string,
which names a second office for each of these four.

Principal-approved correction — each graded at its OWN record level:

    id                          record level   office_tier
    7593 (Pam Bondi)            executive       federal
    leslie-lewallen-wa          federal         federal
    marsha-blackburn-gov-tn     state           state
    kelly-ayotte-gov-2026-nh    state           state

This test fails if:
  1. Any of the four candidates is missing, or its `office_tier` field is not
     the locked value above.
  2. classify_office_tier() (generate-profiles.py's copy — the one the
     profile pages and build-search-index.py both key off) returns a tier
     for any of the four other than the locked value.
  3. ANY candidate in data/scorecard.json carries an `office_tier` field that
     is not one of 'federal' | 'state' | 'local' (a typo'd or stray override
     would silently fall through to the free-text guess with no warning
     otherwise, since classify_office_tier() only checks membership in that
     3-value set).

Changing the locked table is Max's/Adam's decision — not a reason to edit
this test to make a failing build pass.

    python3 test-four-grades-fix.py        Exit 0 = locked. Exit 1 = broken.
"""
import json
import os
import sys
import importlib.util

REPO = os.path.dirname(os.path.abspath(__file__))
SCORECARD = os.path.join(REPO, 'data', 'scorecard.json')

LOCK = {
    7593: 'federal',
    'leslie-lewallen-wa': 'federal',
    'marsha-blackburn-gov-tn': 'state',
    'kelly-ayotte-gov-2026-nh': 'state',
}
VALID_TIERS = ('federal', 'state', 'local')
FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def main():
    spec = importlib.util.spec_from_file_location('gp', os.path.join(REPO, 'generate-profiles.py'))
    gp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gp)

    with open(SCORECARD, encoding='utf-8') as f:
        sc = json.load(f)
    by_id = {c.get('id'): c for c in sc['candidates']}

    for cid, want_tier in LOCK.items():
        c = by_id.get(cid)
        check(f"{cid}: record exists", c is not None, "record not found in scorecard.json")
        if c is None:
            continue
        check(f"{cid} ({c.get('name')}): office_tier field is {want_tier!r}",
              c.get('office_tier') == want_tier,
              f"got office_tier={c.get('office_tier')!r}")
        got_tier = gp.classify_office_tier(c)
        check(f"{cid} ({c.get('name')}): classify_office_tier() returns {want_tier!r}",
              got_tier == want_tier,
              f"got {got_tier!r} — the office_tier override is not being honored")

    bad_override = []
    for c in sc['candidates']:
        ot = c.get('office_tier')
        if ot is not None and ot not in VALID_TIERS:
            bad_override.append((c.get('id'), c.get('name'), ot))
    check("no candidate carries an invalid office_tier value",
          not bad_override,
          f"{len(bad_override)} record(s) with a bad office_tier: {bad_override[:10]}")

    print(f"\n{'PASS' if not FAILS else 'FAIL'}: four-grades-fix lock, {len(FAILS)} broken")
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
