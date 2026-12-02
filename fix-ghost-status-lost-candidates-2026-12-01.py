#!/usr/bin/env python3
"""
fix-ghost-status-lost-candidates-2026-12-01.py — Night mill W1 (CID MBP-1201-MILL-W1).

test-scorecard-invariants.py invariant #10 ("candidate-only records that lost
are not active") flagged 20 records after apply-results-us-senate-nov2026-
general.py and apply-results-us-house-nov2026-general-batch1.py: pure
challengers (no "sitting" office of their own) whose candidacy_status I set
to 'lost' but whose status field was still the default 'active'. Convention
(52 pre-existing passing examples, e.g. john-reid, paige-loud) is status:
'lost' for a candidate-only record that lost. This script applies that one
field, mirroring the test's own candidate_only() detector exactly so it never
drifts from what the test checks. No hand-edit — a scripted, targeted write,
same convention as every apply-results-*.py in this repo.
"""
import json
import re
from pathlib import Path

SCORECARD = Path(__file__).parent / 'data' / 'scorecard.json'


def candidate_only(off):
    if 'sitting' in off.lower():
        return False
    return bool(re.search(r'nominee', off, re.I) or re.search(r'\(20\d\d[^)]*candidate', off, re.I))


def main():
    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    fixed = []
    for c in cands:
        if ((c.get('status') or 'active') == 'active'
                and c.get('candidacy_status') in ('lost', 'lost_general')
                and candidate_only(c.get('office') or '')):
            c['status'] = 'lost'
            fixed.append(c['slug'])
    SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(f'{len(fixed)} record(s) patched (status -> lost):')
    for s in fixed:
        print('  ' + s)


if __name__ == '__main__':
    main()
