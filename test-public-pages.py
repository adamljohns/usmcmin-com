#!/usr/bin/env python3
"""Hand-filed public pages carry no staff wording (2026-12-05, com-public-cleanup).

Generated official and business pages are guarded by test-public-notes.py and
fxbg/commerce/scripts/test-public-text.py. This covers the pages people file by
hand: RESOLUTE Local, the Fredericksburg page and the business hub. A desk that
re-files one of them from an older draft will trip this before it ships.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGES = sorted(ROOT.glob('local*.html')) + [ROOT / 'fredericksburg.html', ROOT / 'fxbg/commerce/index.html']

STAFF = re.compile('|'.join([
    r'\bneed a body\b', r'\bstaging only\b', r'\bPublic door:', r'\bProposed VA five\b', r'\bNamed later\b',
    r'\bType [ABC] exemplar\b', r'\bexemplar\b', r'\bNetwork path\b', r'\bbefore (?:network|C5iSR) intro',
    r'\b(?:MBP|SRC|PXA|CAB)-\d{3,4}', r'\[\d{4}-\d{2}(?:-\d{2})? [^\]]*(?:sprint|refinement|hygiene|autopilot)[^\]]*\]',
    r'~/', r'/Users/', r'\.openclaw',
]), re.I)
# Visible text only: a link to the staging host inside an href is checked separately below.
TAGS = re.compile(r'(?is)<(script|style)[^>]*>.*?</\1>|<[^>]+>')

bad = []
for page in PAGES:
    if not page.exists():
        continue
    raw = page.read_text(errors='ignore')
    text = TAGS.sub(' ', raw)
    for m in STAFF.finditer(text):
        bad.append(f'{page.relative_to(ROOT)}: {m[0]!r}')
    # "Track this council live" and similar buttons must point at usmcmin.com, not the staging host.
    for m in re.finditer(r'href="(https?://adamljohns\.github\.io/[^"]*)"', raw):
        bad.append(f'{page.relative_to(ROOT)}: staging link {m[1]}')
for b in bad:
    print('STAFF', b)
print('FAILED' if bad else 'ok')
sys.exit(1 if bad else 0)
