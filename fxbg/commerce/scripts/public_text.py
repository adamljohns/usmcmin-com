"""Public wording for business listing text (2026-12-05, com-public-cleanup).

businesses.json `summary` and `owner_operator` double as the review desk's
working notes: they carry introduction routing ("confirm faith signals before
network intro", "Doc desk if clinical"), queue shorthand ("named principal
densify pending") and in-house labels ("Type B exemplar", "C3 discipleship
core"). render-profile.py prints them on the public page, so this drops the
staff-only sentences at render time. The data file is never changed: no band,
source or business fact moves. The `network_path` field is staff-only and is
not rendered at all.
"""
from __future__ import annotations

import re

STAFF_SENTENCE = re.compile('|'.join([
    r'\bnetwork (?:intros?|introductions?|path|core|exemplar)\b',
    r'\b(?:C5iSR|C3|formal|direct|brother|ministry|deeper(?: C5iSR)?|any)[- ]intro(?:duction)?s?\b',
    r'\bintro[- ]ready\b', r'\bintro candidate\b', r'\bbefore (?:any |formal |network |deeper )?intro',
    r'\bdiscipleship core\b', r'\bsmall-biz(?: network)? core\b', r'\bnot (?:network|C3|C5iSR)\b',
    r'\bdensif(?:y|ied|ication)\b', r'\bafter (?:owner|site|personal)[^.]{0,20}confirm',
    r'(?<!front-)\b(?:Doc|Carnegie|Sally|Pops|Rush|Max|Coach)[- ]desk\b',
    r'\bexemplar\b', r'\bType [ABC]\b', r'\bunattended\b', r'\bscoring run\b',
    r'\bconfirm (?:owner|personal|faith)[^.]{0,60}\bbefore\b',
    r'\bpending Christ-centered commerce review\b',
    r'\bnot locked this pass\b', r'\bthis pass\b', r'\bthis batch\b',
    r'\bintro(?:duce)? a brother\b', r'\bsend a brother\b', r'\b(?:small-biz|household) intros\b',
    r'(?<!flight )\bpath\b', r'\butility (?:only|path)\b', r'\bC5iSR\b', r'\b2:12 room\b',
    r'\bAdam circled\b', r'(?-i:\bPrincipal\b)', r'\bresearch next\b', r'\bNetwork(?: worthiness)? (?:Yellow|Green|Gray|Red)\b',
]), re.I)

# Staff shorthand inside a sentence that stays -> plain words.
REWORD = [
    (re.compile(r'Adam has operational connection \(fit20 income lane\)\.'),
     "Disclosure: Adam Johns, who publishes this directory, is paid as a personal trainer at fit20 Cosner's Corner — not an independent reviewer of this listing."),
    (re.compile(r"\bclaim is the Principal's\b"), "claim is the author's"),
    (re.compile(r'\b(?:legal )?named principal thin\b'), 'owner not publicly named'),
    (re.compile(r'\s+at (?:the )?(?:local|named-[\w]+|[\w-]+-principal|[\w]+) grain\b'), ''),
    (re.compile(r'\bnot (publicly )?locked\b'), lambda m: f'not {m[1] or ""}confirmed'),
    (re.compile(r'\blocked\b'), 'confirmed'),
]

_ABBREV = re.compile(r'(?:\b(?:U\.S|D\.C|Dr|St|Jr|Sr|Mr|Mrs|Ms|No|Inc|Co|Corp|LLC|vs|Ft|Mt|Hwy|Rd|Ave|Blvd|Ste|[A-Z])\.)$')


def _sentences(text: str) -> list[str]:
    out, start = [], 0
    for m in re.finditer(r'[.!?]["\')]?\s+(?=[A-Z0-9"(\'])', text):
        if _ABBREV.search(text[start:m.start() + 1]):
            continue
        out.append(text[start:m.end()])
        start = m.end()
    out.append(text[start:])
    return [s for s in out if s.strip()]


def public_text(text: str | None) -> str:
    """The reader-facing part of a summary/owner note ('' when nothing is public)."""
    if not text:
        return ''
    kept = []
    for s in _sentences(str(text)):
        if STAFF_SENTENCE.search(s):
            continue
        for rx, rep in REWORD:
            s = rx.sub(rep, s)
        kept.append(s)
    return ''.join(kept).strip()

