#!/usr/bin/env python3
"""Guards public_text(): review-desk routing stays off business pages, facts stay on (2026-12-05)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from public_text import public_text as pt  # noqa: E402

CASES = [
    # every staff pattern found on live listing pages, 2026-12-05
    ('Good downtown meeting venue. Owner Jeff Small is a named public official — confirm faith signals before network intro.',
     'Good downtown meeting venue.'),
    ('Confirm faith signal before network intro.', ''),
    ('Family-owned since 2010. No faith signal; confirm before C5iSR intro.', 'Family-owned since 2010.'),
    ('Strong local meeting location. Confirm personal faith stance before deeper C5iSR intro.', 'Strong local meeting location.'),
    ('No hostile signals. Gray: owner name not confirmed during this unattended scoring run — confirm ownership before network introduction.',
     'No hostile signals.'),
    ('Ownership Yellow. Brand Gray. Not C3 discipleship core.', 'Ownership Yellow. Brand Gray.'),
    ('Specialty oncology utility — Doc desk if clinical; not small-biz core.', ''),
    ('Ownership Green. Carnegie-desk review before any intro — not automatic C5iSR path. Licensed 2007.',
     'Ownership Green. Licensed 2007.'),
    ('Mixed reviews (occasional front-desk friction notes). NOT Red.', 'Mixed reviews (occasional front-desk friction notes). NOT Red.'),
    ('Downtown FXBG staple. Named principal densify pending.', 'Downtown FXBG staple.'),
    ('Dining utility path after densify. Prefer named-owner/faith Greens for network intros.', ''),
    ('First published exemplar. High-intensity training studio.', 'High-intensity training studio.'),
    ('Family-safe dining default. Network Yellow: fine for casual meal; not a C5iSR faith-exemplar.', 'Family-safe dining default.'),
    ('Would intro a brother for disciplined training. BOTB 2026 winner.', 'BOTB 2026 winner.'),
    ('Strong local pet-health path. Open since 1990.', 'Open since 1990.'),
    ('Adam circled #2 on roster. Realtor since 2004.', 'Realtor since 2004.'),
    ('Listing added from a Principal drive-by; facts from the official site only. Gray overall.', 'Gray overall.'),
    ('Adam has operational connection (fit20 income lane).',
     "Disclosure: Adam Johns, who publishes this directory, is paid as a personal trainer at fit20 Cosner's Corner — not an independent reviewer of this listing."),
    ('Ownership Yellow (named principal thin; multi-market).', 'Ownership Yellow (owner not publicly named; multi-market).'),
    ('Ownership Green at named-MD grain; AON network practice.', 'Ownership Green; AON network practice.'),
    ('Named principal not locked.', 'Named principal not confirmed.'),
    ('Site + credentials locked.', 'Site + credentials confirmed.'),
    # facts stay whole
    ('Melissa Huntley-Bosco, Esq., attorney and principal. Offices at 100 St. George St. since 2001.',
     'Melissa Huntley-Bosco, Esq., attorney and principal. Offices at 100 St. George St. since 2001.'),
    ('Operated by twin brothers Jose and Robert Gonzalez.', 'Operated by twin brothers Jose and Robert Gonzalez.'),
    (None, ''),
]
bad = [(i, pt(i), want) for i, want in CASES if pt(i) != want]
for b in bad:
    print('FAIL', b)

STAFF = re.compile('|'.join([
    r'\bnetwork (?:intros?|introductions?|path|core)\b', r'\bintro[- ]ready\b', r'\bintro candidate\b',
    r'\bbefore (?:any |formal |network |deeper )?(?:C5iSR )?intro', r'\bexemplar\b', r'\bType [ABC]\b',
    r'\bdensif(?:y|ied)\b', r'\bdiscipleship core\b', r'(?<!front-)\b(?:Doc|Carnegie)[- ]desk\b',
    r'\bC5iSR\b', r'\bunattended\b', r'\bintro a brother\b', r'\bincome lane\b', r'(?-i:\bPrincipal\b)',
]), re.I)
data = json.loads((HERE.parent / 'data' / 'businesses.json').read_text())
for b in data.get('businesses') or []:
    for field in ('summary', 'owner_operator'):
        m = STAFF.search(pt(b.get(field)))
        if m:
            bad.append((b.get('slug'), field))
            print('LEAK', b.get('slug'), field, m[0])

# The rendered template carries no staff panel or label.
render = (HERE / 'render-profile.py').read_text()
if '<h2>Network path</h2>' in render:
    bad.append('render-profile.py still renders the Network path panel')
    print('FAIL render-profile.py still renders the Network path panel')
print('FAILED' if bad else 'ok')
sys.exit(1 if bad else 0)
