#!/usr/bin/env python3
"""Guards public_notes(): journal shorthand stays off public profiles, substance stays on."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from public_notes import public_notes as pn, profile_notes, STANDARD_WORDING  # noqa: E402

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
    # ---- 2026-12-05 com-public-cleanup: every pattern found on live official pages ----
    # dated work tag (sprint) + conf/dens/evidence_*/promote/banked/score-reset bookkeeping (Ben Cline)
    ('Voted NAY on RFMA.\n\n[2026-07-18 VA sprint] conf hygiene: 2026-06 federal-tier refinement already banked '
     '(Heritage 98%) with footnotes — promote conf evidence_curated→evidence_federal. Dens still 19/50; '
     'more cells optional later. No score reset.\n\n2026-11-03 general election: WON.',
     'Voted NAY on RFMA.\n\n2026-11-03 general election: WON.'),
    # refinement tag keeps its date and the finding behind it
    ('U.S. Rep. since 2019. [2026-06 national refinement, federal tier] Heritage Action 98% lifetime.',
     'U.S. Rep. since 2019. [2026-06] Heritage Action 98% lifetime.'),
    ('[2026-06 RESOLUTE refinement, state tier — overnight autopilot] Uniformly progressive record.',
     '[2026-06] Uniformly progressive record.'),
    ('[2026-06-11 14:05 RESOLUTE refinement, FRESH research] Roster verified.', '[2026-06-11] Roster verified.'),
    # status-hygiene tag + "Scores unchanged."
    ('[2026-07-15 STATUS HYGIENE] Appointed Jan 2025 by Gov. DeSantis. Scores unchanged.',
     '[2026-07-15] Appointed Jan 2025 by Gov. DeSantis.'),
    ('[2026-07-15 STATUS HYGIENE · CID SRC-RC-0715-001 Batch 4] Sitting member via special election.',
     '[2026-07-15] Sitting member via special election.'),
    # task id in a tag, file path in the text (Kerry Devine)
    ('[2026-12-04 SRC-1204-FXBG-PROFILES] Party corrected. Voting-record block checked against the live data file '
     '(~/.openclaw/workspace/resolute-local/data/fredericksburg.json): 177 recorded votes. No correction needed; confirmed current.',
     '[2026-12-04] Party corrected.'),
    ('Added SRC-1205-VA-BOARDS (2026-12-05).', 'Added (2026-12-05).'),
    ('Added SRC-1204-GENERAL-VERIFY round 7 (independent verification against official state results).',
     'Added (independent verification against official state results).'),
    ('[2026-07-19 COA2] HARD: city Pride Month page.', '[2026-07-19] HARD: city Pride Month page.'),
    # agent names: tags, namesake sweep bookkeeping, attribution prefixes
    ('Pro-border security.  [2026-10-05 Max namesake sweep 2] Twitter handle @tedcruz belongs to ted-cruz — removed (blank beats wrong).',
     'Pro-border security.'),
    ('[2026-10-05 Max correction] Website/Twitter previously pointed at U.S. Sen. Mark Warner (warner.senate.gov) — namesake error, removed. '
     'Official bio: Stafford County Public Schools board page.',
     '[2026-10-05] Official bio: Stafford County Public Schools board page.'),
    ('rush 2026-10-07: Own issues page states she supports background checks.',
     '[2026-10-07] Own issues page states she supports background checks.'),
    ('roy correction 2026-08-16: SD-8 seat confirmed.', 'Correction [2026-08-16] SD-8 seat confirmed.'),
    ('[2026-08-18 leftover hunt] Campaign contact on flyer. Roy re-read Q&A — no new TRUE/FALSE.',
     '[2026-08-18] Campaign contact on flyer.'),
    # file paths, scaffolds, queue/runbook notes, "this pass"
    ('Soros-funded prosecutor (see data/soros_adjustments.json for the documented contribution total). Baseline applied.',
     'Soros-funded prosecutor. Baseline applied.'),
    ('See data/soros_adjustments.json for the adjustment layer. Charged in 2023.', 'Charged in 2023.'),
    ('Ungraded roster scaffold -- not scored.', 'Roster listing, not yet reviewed; not scored.'),
    ('No official long-form bio located this turn. Roster scaffold — not scored.',
     'No official long-form bio located. Roster listing, not yet reviewed; not scored.'),
    ('Status=former is the win this batch — record now exits active queue under runbook rules. Lost 2025.', 'Lost 2025.'),
    ('[2026-06 RESOLUTE LOCAL refinement — slug-collision RESOLVED batch-44 via disambiguate-rick-west.py]. HARD evidence: presided.',
     '[2026-06] HARD evidence: presided.'),
    ('VPAP bot-walled for her name on this pass; not pursued per the no-captcha-solving rule. Sworn 2024.', 'Sworn 2024.'),
    ('Honesty demotion 2026-09-03: evidence label removed — 0 documented cells.', ''),
    ('Added 2026-05-14 as part of foreign-influence-v2 expansion. Party-default Democrat baseline; refine with primary-source review.', ''),
    ('Local cells not scored — blank rather than a guessed party default.',
     'Local answers not scored — blank rather than a guessed party default.'),
    ('Opposes funding embryonic stem-cell research.', 'Opposes funding embryonic stem-cell research.'),
    ('[2026-07-17 STATUS UPDATE] Seat filled. Do not show \'seat vacant\' on this card.', '[2026-07-17] Seat filled.'),
    ('Office corrected from prior scaffold: George Freas is Councilmember.',
     'Office corrected from the earlier listing: George Freas is Councilmember.'),
    # a note plainly meant for readers stays whole
    ('[2026-07-18] Roster re-verified: Mayor At-Large, term Jan 1 2024 – Dec 31 2027.',
     '[2026-07-18] Roster re-verified: Mayor At-Large, term Jan 1 2024 – Dec 31 2027.'),
    ('Served in the U.S. Senate. Sen. Kaine endorsed her.', 'Served in the U.S. Senate. Sen. Kaine endorsed her.'),
    # ---- 2026-12-06 night-com-debug: "null", rubric keys, status codes in words; code talk off ----
    ('No recorded vote -> null (not inferred from party).', 'No recorded vote → left unscored (not inferred from party).'),
    ('Endorsement could NOT be confirmed (null). Other answers left NULL.', 'Endorsement could NOT be confirmed (left unscored). Other answers left unscored.'),
    ('Endorsed by REPRO Rising — sanctity_of_life q0 FALSE.', 'Endorsed by REPRO Rising — Sanctity of Life q0 FALSE.'),
    ('Marked False (foreign_policy_restraint[q4] for AIPAC).', 'Marked False (Foreign Policy Restraint[q4] for AIPAC).'),
    ('Cliff Groh filed -> candidacy_status set to not_running.', 'Cliff Groh filed -> candidacy status set to not running.'),
    ('Null where no evidence.', 'Unscored where no evidence.'),
    ('Currency 2026-08-25: candidacy_status=lost_primary; status set to lost.', 'Currency 2026-08-25: candidacy status: lost primary; status set to lost.'),
    ('Election-currency correction 2026-10-03: this record carried next_election_date 2026-06-02, a MS primary date. '
     "With no date, build_election_html renders no 'Next Election' banner.",
     'Election-currency correction 2026-10-03: this record listed a next election date of 2026-06-02, a MS primary date.'),
    ('Source: https://example.gov/null_page/sanctity_of_life.html', 'Source: https://example.gov/null_page/sanctity_of_life.html'),
]
bad = [(i, pn(i), want) for i, want in CASES if pn(i) != want]
for b in bad:
    print('FAIL', b)

# profile_notes: standard line only when the record had notes and none were public
for raw, want in [(None, ''), ('', ''), ('Real.', 'Real.'),
                  ('[2026-07-18 VA sprint] Dens 6/30. No score reset.', STANDARD_WORDING)]:
    if profile_notes(raw) != want:
        bad.append(('profile_notes', raw))
        print('FAIL profile_notes', repr(raw), repr(profile_notes(raw)))

# Corpus check: no internal vocabulary survives on any record.
AGENTS = r'(?:Max|Hermes|Sheriff Roy|Carnegie|Sally|Pops|Prof X|Chaps|Preacher John|Coach Arnie|Gus)'
LEAK = re.compile('|'.join([
    r'\bgrind\b', r'\bthis hop\b', r'\bMBP-\d', r'\bNATRESTORE\b', r'\bCID SRC-',
    r'\[\d{4}-\d{2}(?:-\d{2})?(?:[ T]\d{1,2}:\d{2})?[ ,·]+[^\]\n]{2,}\]',      # work tag after a date
    r'\bsprints?\b', r'\bhygiene\b', r'\brefinement\b', r'\bbanked\b', r'(?i:\bconf\b)', r'(?i:\bdens\b)',
    r'\b(?:evidence|roster|platform|inference)_(?:curated|federal|state|local|verified|inferred|only|default)\b',
    r'\bscore reset\b', r'\bno reset\b', r'\brecage\b', r'\bautopilot\b', r'\bnamesake\b', r'\bslug\b',
    r'\b(?:SRC|PXA|CAB)-\d{3,4}', r'\bCOA\d\b', r'\b' + AGENTS + r' (?:namesake|correction|sweep)\b',
    r'~/', r'/Users/', r'\.openclaw', r'\b[\w-]+\.py\b', r'(?<!/)\bscorecard\.json\b', r'\bdata/[\w-]+\.json\b',
    r'\bthis (?:pass|batch|turn|run)\b', r'\bscaffold\b', r'(?<![\w-])cells?\b(?![- ]phone|-)',
]))
for c in json.loads((ROOT / 'data/scorecard.json').read_text())['candidates']:
    m = LEAK.search(pn(c.get('notes')))
    if m:
        bad.append(c['slug'])
        print('LEAK', c['slug'], m[0])
print('FAILED' if bad else 'ok')
sys.exit(1 if bad else 0)
