"""Public wording for a candidate record's `notes` field.

`notes` doubles as the staff work journal, and generate-profiles.py prints it on
the public profile. This turns journal shorthand into plain English at render
time. data/scorecard.json is never changed: no score, claim or source moves.

Disclosures a reader needs (how many answers came from a party platform, that a
record is not scored yet) are reworded, not dropped. What is left off the page:
contact-field bookkeeping, the 2026-10-07 restore log, and (2026-12-05,
com-public-cleanup) the research journal's internal layer: work tags such as
"[2026-07-18 VA sprint]" (the date is kept), task ids, desk and agent
attributions, confidence/density bookkeeping ("conf", "dens", "evidence_*",
"No score reset"), file paths, and sentences that only talk about the work
queue. A sentence that tells the reader something about the official stays.
"""
import re

_DATE = r'(\d{4}-\d{2}-\d{2})'
_DAY = r'(\d{4}-\d{2}(?:-\d{2})?)'

# Text shown when a record has notes but none of them is public.
STANDARD_WORDING = 'No research summary is published for this official yet. The answers below show their sources where one is on file.'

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
    (re.compile(r'Roster-only scaffold seeded'), lambda m: 'Roster listing added'),
    (re.compile(r'Ungraded roster scaffold -- not scored\.'), lambda m: 'Roster listing, not yet reviewed; not scored.'),
    (re.compile(r'\bRoster scaffold — not scored\.'), lambda m: 'Roster listing, not yet reviewed; not scored.'),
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

# ---- 2026-12-05 journal layer -------------------------------------------------

_AGENT = r'(?:Max|Hermes|Roy|Sheriff Roy|Rush|Carnegie|Sally|Pops|Chaps|Gus|Doc|Coach|Mac)'

# A work tag that opens a journal entry: "[2026-07-18 VA sprint]",
# "[2026-06 RESOLUTE refinement, state tier — overnight autopilot]",
# "[2026-06-11 14:05 RESOLUTE refinement]", "[2026-12-04 SRC-1204-FXBG-PROFILES]".
_TAG_TAIL = r'(?:[ T]\d{1,2}:\d{2})?[ ,·:;—–]+(?=[^\]\n]*[A-Za-z])[^\]\n]*\]'
_ENTRY_TAG = re.compile(r'\[' + _DAY + _TAG_TAIL)
_ENTRY_START = re.compile(r'(?=\[\d{4}-\d{2}(?:-\d{2})?' + _TAG_TAIL + ')')
# Tags with no date that carry only a work label.
_BARE_TAG = re.compile(r'\[(?:COA\d*|BATCH \d+[^\]\n]*|(?:MBP|SRC|PXA|CAB)-[^\]\n]*)\]\s*')

# Agent attribution prefixes inside prose: "rush 2026-10-07: ...",
# "roy correction 2026-08-16: ..." -> a plain dated entry.
_AGENT_PREFIX = re.compile(r'\b(?:rush|roy|max|sally|carnegie|pops|hermes|chaps|gus)( correction)? ' + _DATE + r':\s*')

# Ids, file paths and similar tokens removed inside a sentence that stays.
_STRIP = [
    (re.compile(r'\s*\((?:see )?data/[\w-]+\.json[^)]*\)'), ''),
    (re.compile(r' (?:via|by|in) [\w-]+\.py\b'), ''),
    (re.compile(r'\s*\b(?:MBP|SRC|PXA|CAB|HX)-\d{3,4}(?:-[A-Z0-9]+)*(?: round \d+| r\d+| Batch \d+)?\b'), ''),
    (re.compile(r'\bCID\s*'), ''),
    (re.compile(r'\s*\((?:Principal|Max)[^)]*\)'), ''),
    (re.compile(r'\s*\b(?:on |in |during |for )?this (?:pass|batch|turn|hop|run)\b'), ''),
    (re.compile(r'\bprior scaffold\b'), 'the earlier listing'),
    (re.compile(r'\b(?:roster )?scaffold(?:ing)?\b', re.I), 'listing'),
    # research shorthand for a scored question -> plain word
    (re.compile(r'(?<![\w-])cells(?!-| phone)'), 'answers'),
    (re.compile(r'(?<![\w-])cell(?![-\w]| phone)(?! (?:tower|site))'), 'answer'),
]

# A sentence holding any of these is staff bookkeeping; it is left off the page.
_DROP_SENTENCE = re.compile('(?i)' + '|'.join([
    r'\bconf\b', r'\bdens\b', r'\bdensity\b',
    r'\b(?:evidence|roster|platform|inference)_(?:curated|federal|state|local|verified|inferred|only|default)\b',
    r'\bhygiene\b', r'\bsprints?\b', r'\bbanked\b',
    r'\bscore reset\b', r'\bno reset\b', r'\b(?:no )?score changes?\b', r'\bScores? (?:unchanged|remain)',
    r'\brecage\b', r'\brescore pass\b', r'\bre-evidence\b', r'\bcitation (?:density|audit)\b',
    r'\bautopilot\b', r'\bnamesake\b', r'\bslug\b',
    r'\bqueue\b', r'\brunbook\b', r'\bhand-add\b', r'\bunattended\b', r'\b(?:namesake|leftover|evidence|second-pass) sweep\b',
    r'\brefine-scorecard\b', r'\brefine(?:ment)? (?:notes|pass|batch)\b', r'\brefinement\b',
    r'\bHonesty demotion\b', r'\bevidence label\b', r'\brelabell?ed\b',
    r'~/', r'/Users/', r'\.openclaw', r'\b[\w-]+\.py\b', r'\bscorecard\.json\b', r'\bdata/[\w-]+\.json\b',
    r'\bPrincipal (?:order|lock|GO|common-sense)\b',
    r'\bon this card\b', r'\bactive card\b', r'\bpersonal Chrome\b', r'\bbot-walled\b', r'\bno-captcha\b',
    r'\b' + _AGENT + r' (?:re-read|re-checked|verified|checked|confirmed|found|pulled|flagged|noted|added)\b',
    # code identifiers and scoring-engine bookkeeping (2026-12-06, night-com-debug)
    r'\bbuild_\w+', r'\bclassify_\w+',
    r'\bstaged\b', r'\bFOLLOW-UP:', r'\bTODO\b', r'\bblank beats wrong\b', r'^\s*No correction needed\b', r'\brefine with\b', r'-v\d+ expansion\b',
    # pure process bookkeeping, no information about the official (2026-12-08, day-approved-site-cleanups)
    r'\bCONFIDENCE PROMOTION\b',
]))

# Rubric and status field names a reader should see in words (2026-12-06,
# night-com-debug; Principal accepted option A "reword staff shorthand, scores
# unchanged"). Only names whose meaning is certain are listed. "null" is the
# scorecard's word for a question left unanswered; the public method page says
# "null = unscored", so the notes say "unscored" too.
_FIELD_WORDS = {
    'sanctity_of_life': 'Sanctity of Life', 'biblical_marriage': 'Biblical Marriage',
    'family_child_sovereignty': 'Family & Child Sovereignty', 'family_child_sov': 'Family & Child Sovereignty',
    'christian_liberty': 'Christian Liberty', 'economic_stewardship': 'Economic Stewardship',
    'election_integrity': 'Election Integrity', 'border_immigration': 'Border & Immigration',
    'self_defense': 'Self-Defense & 2A', 'self_def': 'Self-Defense & 2A',
    'foreign_policy_restraint': 'Foreign Policy Restraint', 'industry_capture': 'Industry Capture & Sovereignty',
    'public_justice': 'Public Justice & Law/Order', 'pub_justice': 'Public Justice & Law/Order',
    'refuse_overreach': 'Refuse Overreach (Federal & State)',
    'refuse_federal_overreach': 'Refuse Federal Overreach', 'refuse_state_overreach': 'Refuse State Overreach',
    'foreign_policy': 'foreign policy', 'school_choice': 'school choice', 'america_first': 'America First',
    'candidacy_status': 'candidacy status', 'next_election_date': 'next election date', 'seat_up_next': 'seat up next',
    'not_running': 'not running', 'lost_primary': 'lost primary', 'lame_duck': 'lame duck',
    'incumbent_seeking_reelection': 'incumbent seeking re-election', 'general_candidate': 'general-election candidate',
    'primary_candidate': 'primary candidate', 'running_higher_office': 'running for higher office',
}
_FIELD_RE = re.compile(r'(?<![\w/.-])(' + '|'.join(sorted(map(re.escape, _FIELD_WORDS), key=len, reverse=True)) + r')(?![\w/-]|\.\w)')
_WORDS = [
    (re.compile(r'\bcandidacy_status\s*=\s*'), 'candidacy status: '),
    (re.compile(r'\bcarried next_election_date (\d{4}-\d{2}-\d{2})'), r'listed a next election date of \1'),
    (re.compile(r'\s*(?:->|→)\s*(?:left )?null\b', re.I), ' → left unscored'),
    (re.compile(r'\bnull per discipline\b', re.I), 'left unscored'),
    (re.compile(r'\b(left|reset to|set to|kept|stays|stay|remains|remain|marked|is|are|as) null\b', re.I), lambda m: m[1] + ' unscored'),
    (re.compile(r'\(null\)', re.I), '(left unscored)'),
    (re.compile(r'(?<![\w/.-])null(?![\w/-]|\.\w)'), 'unscored'),
    (re.compile(r'(?<![\w/.-])NULL(?![\w/-]|\.\w)'), 'unscored'),
    (re.compile(r'\bNull scores\b'), 'Unscored answers'),
    (re.compile(r'(?<![\w/.-])Null(?![\w/-]|\.\w)'), 'Unscored'),
    (_FIELD_RE, lambda m: _FIELD_WORDS[m[1]]),
]

# Rubric question numbers, bare or bracketed, singly or in a short list/range
# (2026-12-08, day-approved-site-cleanups: night-com-debug row 34, "q0" indexes).
# "q1-q4" is a range (through); "q0/q1", "q0,q1", "q0+q1" are a short list.
# Scores and labels are untouched -- this only spells out which numbered
# question a sentence is talking about.
_QTOKEN = r'\[q[0-9]\]|(?<![\w])q[0-9]'
_QRUN = re.compile(r'(?:' + _QTOKEN + r')(?:\s*[/,+-]\s*(?:' + _QTOKEN + r'))*(?![\w\]])')


def _qrun_sub(m):
    raw = m.group(0)
    nums = re.findall(r'q([0-9])', raw)
    uniq = []
    for n in nums:
        if n not in uniq:
            uniq.append(n)
    if len(uniq) == 1:
        out = f'question {uniq[0]}'
    elif '-' in raw and '/' not in raw and ',' not in raw and '+' not in raw and len(uniq) == 2:
        out = f'questions {uniq[0]} through {uniq[1]}'
    elif len(uniq) == 2:
        out = f'questions {uniq[0]} and {uniq[1]}'
    else:
        out = 'questions ' + ', '.join(uniq[:-1]) + f' and {uniq[-1]}'
    # the bracket form is often glued straight onto the field name with no
    # space ("Restraint[q4]"); keep a space between words either way.
    prev = m.string[m.start() - 1:m.start()] if m.start() > 0 else ''
    if prev and re.match(r'[\w)]', prev):
        out = ' ' + out
    return out


# "HARD"/"SOFT" mark how direct the evidence behind a TRUE/FALSE call is.
# The TRUE/FALSE word itself is a label and is never changed; only the
# unexplained HARD/SOFT marker is spelled out (2026-12-08, day-approved-site-cleanups).
_HARDSOFT_WORDS = [
    (re.compile(r'\bHARD[- ](TRUE|FALSE)s\b'), lambda m: f'Confirmed {m[1]} findings (direct evidence)'),
    (re.compile(r'\bSOFT[- ](TRUE|FALSE)s\b'), lambda m: f'Likely {m[1]} findings (indirect evidence)'),
    (re.compile(r'\bHARD[- ](TRUE|FALSE)\b'), lambda m: f'Confirmed {m[1]} (direct evidence)'),
    (re.compile(r'\bSOFT[- ](TRUE|FALSE)\b'), lambda m: f'Likely {m[1]} (indirect evidence)'),
    (re.compile(r'\bHARD\s+evidence\b'), 'direct evidence'),
    (re.compile(r'\bSOFT\s+evidence\b'), 'indirect evidence'),
    (re.compile(r'\bHARD\b'), 'direct-evidence'),
    (re.compile(r'\bSOFT\b'), 'indirect-evidence'),
    (re.compile(r'\bCELL\b'), 'ANSWER'),
]

_WORDS.append((_QRUN, _qrun_sub))
_WORDS.extend(_HARDSOFT_WORDS)

# A rare, hand-checked phrase naming the research method rather than the
# official (2026-12-08, day-approved-site-cleanups).
_WORDS.append((re.compile(r'sparse-data,?\s*single-cell denominator'), 'based on a single answer'))
_WORDS.append((re.compile(r'sparse-data signal\b'), 'based on very limited evidence'))

_ABBREV = re.compile(r'(?:\b(?:U\.S|D\.C|Sen|Rep|Gov|Lt|Dr|St|Jr|Sr|Mr|Mrs|Ms|No|Inc|Co|Corp|vs|v|Jan|Feb|Mar|Apr|Aug|Sept|Sep|Oct|Nov|Dec|Ft|Mt|Gen|Col|Capt|Sgt|Hon|Asst|Dist|Pres|Atty|e\.g|i\.e|approx|est|[A-Z])\.)$')


def _sentences(text):
    """Split prose into sentences without breaking at 'U.S.' or 'Sen.'."""
    out, start = [], 0
    for m in re.finditer(r'[.!?]["\')\]]?\s+(?=[A-Z0-9\["(\'])', text):
        if _ABBREV.search(text[start:m.start() + 1]):
            continue
        out.append(text[start:m.end()])
        start = m.end()
    out.append(text[start:])
    return [s for s in out if s.strip()]


def _clean_prose(text):
    text = _AGENT_PREFIX.sub(lambda m: ('Correction ' if m[1] else '') + f'[{m[2]}] ', text)
    kept = []
    for s in _sentences(text):
        for rx, rep in _STRIP[:1]:  # a "(see data/x.json ...)" aside goes; the sentence may stay
            s = rx.sub(rep, s)
        if _DROP_SENTENCE.search(s):
            continue
        for rx, rep in _STRIP[1:]:
            s = rx.sub(rep, s)
        for rx, rep in _WORDS:
            s = rx.sub(rep, s)
        kept.append(s)
    return re.sub(r'^[\s.;,:—–-]+', '', ''.join(kept)).strip()


def _clean_paragraph(para):
    para = _BARE_TAG.sub('', para)
    out = []
    for chunk in _ENTRY_START.split(para):
        if not chunk.strip():
            continue
        m = _ENTRY_TAG.match(chunk)
        if m:
            body = _clean_prose(chunk[m.end():])
            if body:
                out.append(f'[{m[1]}] {body}')
        else:
            body = _clean_prose(chunk)
            if body:
                out.append(body)
    text = ' '.join(out)
    text = re.sub(r'\s{2,}', ' ', text).strip()
    # Dangling labels left when every sentence after them was internal.
    text = re.sub(r'(?:\s*\bPrior:)+\s*$', '', text).strip()
    return '' if re.fullmatch(r'(?:\[\d{4}-\d{2}(?:-\d{2})?\]\s*)*', text) else text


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
    paras = [_clean_paragraph(p) for p in text.split('\n\n')]
    return '\n\n'.join(p for p in paras if p)


def profile_notes(notes):
    """What the profile prints: the public notes, or the standard wording when a
    record carries notes but none of them is meant for readers."""
    text = public_notes(notes)
    if text:
        return text
    return STANDARD_WORDING if notes else ''
