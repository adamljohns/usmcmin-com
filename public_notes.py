"""Public wording for a candidate record's `notes` field.

`notes` doubles as the staff work journal, and generate-profiles.py prints it on
the public profile. This turns journal shorthand into plain English at render
time. data/scorecard.json is never changed: no score, claim or source moves.

Disclosures a reader needs (how many answers came from a party platform, that a
record is not scored yet) are reworded, not dropped. Only contact-field
bookkeeping and the 2026-10-07 restore log are left off the page.
"""
import re

_DATE = r'(\d{4}-\d{2}-\d{2})'

# Whole paragraphs that only record staff bookkeeping.
_DROP = [
    re.compile(r'\[MBP-\d{4}-EMAILS(?:-[A-Z])?\] .*', re.S),
    re.compile(_DATE + r' \(SRC-\d{4}-NATRESTORE\): .*', re.S),
    re.compile(r'\[' + _DATE + r" Max\] confidence was '[a-z_]+' with no scored cell — relabelled [a-z_]+ until citable evidence exists\.?"),
]


def _count(n, one, many):
    return f'{n} {one if n == "1" else many}'


_REWORD = [
    (re.compile(r'Local-grind evidence pass ' + _DATE + r': (\d+) verbatim-verified position\(s\)\.'),
     lambda m: f'{_count(m[2], "position", "positions")} verified against quoted sources ({m[1]}).'),
    (re.compile(r'\[' + _DATE + r' platform pass\] (\d+) cell\(s\) from official party platform \(annotated\)\.'),
     lambda m: f'{_count(m[2], "answer", "answers")} drawn from the official party platform and marked as such ({m[1]}).'),
    (re.compile(r'Roster-only scaffold pending grind evidence'), lambda m: 'Roster listing, not yet reviewed'),
    (re.compile(r'RESOLUTE local cells not scored this hop — blank > guessed party default\.'),
     lambda m: 'Local positions are not scored yet; they are left blank rather than guessed from party.'),
    (re.compile(r'\[BATCH \d+ · SRC-[A-Z0-9-]+ · ' + _DATE + r'\]'), lambda m: f'[{m[1]}]'),
    (re.compile(r' · CID SRC-[A-Z0-9-]+(?: Batch \d+)?(?=\])'), lambda m: ''),
    (re.compile(r'\[' + _DATE + r' FULL GRIND SRC-[A-Z0-9-]+\]'), lambda m: f'[{m[1]}]'),
    (re.compile(r' Principal common-sense order applied\.'), lambda m: ''),
    (re.compile(r' Principal 2A recage\]'), lambda m: ']'),
    (re.compile(r' \(Principal lock\)'), lambda m: ''),
    (re.compile(r' \(MBP-\d{4}-[A-Z]+(?: r\d+)?\)'), lambda m: ''),
    # "Term data added MBP-1205-QUALITY (2026-12-05): ..." -> "Term data added (2026-12-05): ..."
    (re.compile(r' MBP-\d{4}-[A-Z]+(?:-[A-Z]+)*(?= \(\d{4}-\d{2}-\d{2}\))'), lambda m: ''),
]


def public_notes(notes):
    """Return the text to show on the profile page ('' when nothing is public)."""
    if not notes:
        return ''
    if isinstance(notes, dict):
        notes = '\n\n'.join(str(v) for v in notes.values() if v)
    elif isinstance(notes, (list, tuple)):
        notes = '\n\n'.join(str(v) for v in notes if v)
    kept = [p for p in str(notes).split('\n\n') if not any(rx.fullmatch(p.strip()) for rx in _DROP)]
    text = '\n\n'.join(kept)
    for rx, fn in _REWORD:
        text = rx.sub(fn, text)
    return text
