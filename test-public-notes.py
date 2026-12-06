#!/usr/bin/env python3
"""Guards public_notes(): journal shorthand stays off public profiles, substance stays on."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from public_notes import public_notes as pn  # noqa: E402

CASES = [
    ('Local-grind evidence pass 2026-08-14: 1 verbatim-verified position(s).',
     '1 position verified against quoted sources (2026-08-14).'),
    ('[2026-08-17 platform pass] 14 cell(s) from official party platform (annotated).',
     '14 answers drawn from the official party platform and marked as such (2026-08-17).'),
    ('Real finding.\n\n[MBP-1202-EMAILS] wrong email removed 2026-12-02 (x; y)', 'Real finding.'),
    ('[MBP-1202-EMAILS-B] phone corrected\n\nReal finding.', 'Real finding.'),
    ('Roster-only scaffold pending grind evidence — sitting sheriff; not scored.',
     'Roster listing, not yet reviewed — sitting sheriff; not scored.'),
    ('Candidacy currency 2026-10-03 (MBP-1003-NIGHT r2): lost.', 'Candidacy currency 2026-10-03: lost.'),
    ('Term data added MBP-1205-QUALITY (2026-12-05): elected 2023.', 'Term data added (2026-12-05): elected 2023.'),
    ({'a': 'One.', 'b': 'Two.'}, 'One.\n\nTwo.'),
    (['One.'], 'One.'),
    ('Nothing to change.', 'Nothing to change.'),
    (None, ''),
]
bad = [(i, pn(i), want) for i, want in CASES if pn(i) != want]
for b in bad:
    print('FAIL', b)
LEAK = re.compile(r'\bgrind\b|\bthis hop\b|\bMBP-\d|\bNATRESTORE\b|\bCID SRC-', re.I)
for c in json.loads((ROOT / 'data/scorecard.json').read_text())['candidates']:
    m = LEAK.search(pn(c.get('notes')))
    if m:
        bad.append(c['slug'])
        print('LEAK', c['slug'], m[0])
print('FAILED' if bad else 'ok')
sys.exit(1 if bad else 0)
