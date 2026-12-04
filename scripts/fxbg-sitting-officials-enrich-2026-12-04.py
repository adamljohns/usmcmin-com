#!/usr/bin/env python3
"""
fxbg-sitting-officials-enrich-2026-12-04.py — CID SRC-1204-FXBG-PROFILES

Adam (Principal) saw Kerry Devine's usmcmin.com profile showing initials
instead of a photo and asked: do we have duplicates, can we get photos,
and can we add more accurate public information? Max (Adjutant) verified
there are no duplicates (17 Fredericksburg records, all distinct people).
This script carries the verified public-record corrections/additions for
the 14 SITTING Fredericksburg, VA officials only. It does NOT add photos
(see FINDINGS doc for why) and does NOT touch the 3 former records, any
score/grade/scored-answer cell, or any record outside Fredericksburg.

Idempotent: every write is guarded by a check for the exact fact/source
already being present, so re-running is a no-op after the first apply.
Dry-run: pass --dry to print the diff without writing data/scorecard.json.

Verified sources (fetched 2026-12-04; full citations in the FINDINGS doc
and per-record `sources[]`): fredericksburgva.gov council/CA/sheriff bio
pages (via archive.org where the live site 403'd the agent), fxbgschools.us
school-board page (direct, JS-rendered via browser tool), vpap.org
candidate-committee pages (official VA campaign-finance "Party:" field),
vasheriff.org Virginia Sheriffs' Association directory, and three
independent local-news outlets (Potomac Local, Fredericksburg Free Press,
fredericksburg.com) corroborating the Bailey resignation date and the
2023 at-large school-board race timing.

PARTY-LABEL FINDING: Fredericksburg city council, mayor, Commonwealth's
Attorney, and sheriff races are run on a NONPARTISAN local ballot. VPAP's
official campaign-finance "Party:" field (sourced from VA Dept of
Elections filings) shows "Independent" for Devine, Frye, Holmes, and
Humphries (checked directly); RESOLUTE Local (the companion civic tool,
cross-sourced from the same city roster) independently tags all seven
sitting council members "Independent"; and the scorecard's OWN existing
Susanna Finn record already carries party "I" with a background note
explaining she "self-identifies as Independent... but ran on the
Democratic-endorsed slate" — Devine's own notes field already uses the
identical framing ("Registered Independent but Dem-endorsed") but the
party field was never updated to match. This script applies the same,
already-established convention to the other five "D"-labeled sitting
records. Rowe and Crump's "D" was an explicit unverified seed default
(their own `scoring_rationale` field says so) with no VPAP record found
either way — downgraded to "Unknown" rather than guessed. Cowles had no
party on file; the VA Sheriffs' Association directory lists him "(I)" —
added as new information, not a correction.
"""
import json
import os
import sys
import copy

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORECARD = os.path.join(REPO, 'data', 'scorecard.json')
CID = 'SRC-1204-FXBG-PROFILES'
TODAY = '2026-12-04'

NOTE_TAG = f'[{TODAY} {CID}]'


def append_note(notes, text):
    notes = notes or ''
    marker = f'{NOTE_TAG} {text}'
    if marker in notes:
        return notes
    sep = '\n\n' if notes.strip() else ''
    return notes + sep + marker


def add_source(sources, url):
    sources = list(sources or [])
    if url not in sources:
        sources.append(url)
    return sources


def append_background(bg, addition):
    bg = bg or ''
    if addition in bg:
        return bg
    sep = ' ' if bg and not bg.endswith(' ') else ''
    return (bg + sep + addition).strip()


# ---------------------------------------------------------------------------
# Per-record directives. Each entry keyed by scorecard `id`.
# ---------------------------------------------------------------------------

PARTY_CORRECTIONS = {
    151: ('I', 'VPAP committee record (Party: Independent) + the record\'s '
          'own notes ("Registered Independent but Dem-endorsed") + '
          'RESOLUTE Local roster tag "Independent".'),
    152: ('I', 'VPAP committee record (Party: Independent); Fredericksburg '
          'council races are nonpartisan on the ballot.'),
    172: ('I', 'VPAP committee record (Party: Independent); VA '
          'Commonwealth\'s Attorney races in Fredericksburg are run '
          'nonpartisan.'),
    178: ('I', 'VPAP committee record (Party: Independent); RESOLUTE '
          'Local roster tag "Independent".'),
    179: ('I', 'RESOLUTE Local roster tag "Independent" (VPAP committee '
          'page did not resolve this pass; pattern consistent with the '
          'other six nonpartisan council seats checked).'),
    8428: ('Unknown', 'Record\'s own scoring_rationale admits "D" was an '
           'unverified party-default seed; no VPAP committee record '
           'found confirming either party. Downgraded rather than '
           'guessed.'),
    8429: ('Unknown', 'Same as Rowe: "D" was an unverified party-default '
           'seed per the record\'s own scoring_rationale; no VPAP record '
           'found.'),
    8589: ('I', 'Virginia Sheriffs\' Association directory '
           '(vasheriff.org) lists "Rashawn Cowles (I)" — new '
           'information, not a correction (field was previously null).'),
}

NEXT_ELECTION = {
    # id: (year, date, type)
    151: (2027, '2027-11-02', 'general'),   # Devine, Mayor At-Large, term thru 12/31/2027
    178: (2027, '2027-11-02', 'general'),   # Holmes, At-Large, term thru 12/31/2027
    179: (2027, '2027-11-02', 'general'),   # Mackintosh, At-Large, term thru 12/31/2027
    172: (2029, '2029-11-06', 'general'),   # Humphries, CA, re-elected Nov 2025, term thru 12/31/2029
    8589: (2029, '2029-11-06', 'general'),  # Cowles, Sheriff, took office 1/1/2026
    200: (2029, '2029-11-06', 'general'),   # Wolfenbarger, Ward 1, elected Nov 2025
    201: (2029, '2029-11-06', 'general'),   # Pomeroy, Ward 2, re-elected Nov 2025
    202: (2029, '2029-11-06', 'general'),   # Langdon, Ward 3, elected Nov 2025
    203: (2029, '2029-11-06', 'general'),   # Kay, Ward 4, re-elected Nov 2025
    205: (2027, '2027-11-02', 'general'),   # McFadden, At-Large, elected 2023 alongside Bailey
}

SOURCES_TO_ADD = {
    151: ['https://adamljohns.github.io/resolute-local/city/fredericksburg.html'],
    152: ['https://www.vpap.org/committees/249825/frye-for-fredericksburg-city-council-charlie/',
          'https://adamljohns.github.io/resolute-local/city/fredericksburg.html'],
    172: ['https://www.vpap.org/committees/370174/humphries-for-fredericksburg-commonwealths-attorney-libby/'],
    178: ['https://www.vpap.org/committees/449674/holmes-for-fredericksburg-city-council-jannan/',
          'https://adamljohns.github.io/resolute-local/city/fredericksburg.html'],
    179: ['https://adamljohns.github.io/resolute-local/city/fredericksburg.html'],
    8589: ['https://vasheriff.org/va-sheriffs-directory/fredericksburg-rashawn-cowles/',
           'https://www.fredericksburgva.gov/488/Sheriff-Rashawn-Cowles'],
    205: ['https://patch.com/virginia/fredericksburg/fredericksburg-school-board-election-results-2-challengers-vs-bailey',
          'https://www.fredericksburgfreepress.com/2026/07/20/on-the-agenda-0720/'],
}

BACKGROUND_ADDITIONS = {
    151: 'As councilmember/mayor, serves on the Central Rappahannock Regional '
         'Library Board and the Fredericksburg Regional Alliance; liaison to '
         'the 300th Anniversary Blue Ribbon Steering Committee '
         '(fredericksburgva.gov/691, accessed 2026-12-04).',
    8589: 'Sworn in as Sheriff of the City of Fredericksburg on Friday, '
          'December 19, 2025, at the Fredericksburg Circuit Court, '
          'administered by Circuit Court Judge the Hon. Gordon F. Willis; '
          'took office January 1, 2026. Office: 701 Princess Anne Street, '
          'Suite B, Fredericksburg, VA 22401; (540) 372-1056 '
          '(vasheriff.org directory + fredericksburgva.gov/488, accessed '
          '2026-12-04).',
}

# education field: only set where currently null/empty AND a primary-source
# fact was found this pass.
EDUCATION_SET = {
    152: '1996 graduate, James Monroe High School (Fredericksburg, VA)',
    178: 'Mary Washington College (BA); Master of Social Work, Virginia '
         'Commonwealth University',
    179: 'PhD, History, University of Michigan; BA, Swarthmore College',
    8429: 'BA, English, Pennsylvania State University; AA, Culinary Arts, '
          'The Art Institute of Atlanta',
}

# birthplace field: only set where currently null AND a primary-source fact
# was found this pass.
BIRTHPLACE_SET = {
    152: 'Savannah, Georgia',
}

EDUCATION_SOURCE_NOTE = {
    152: 'City bio (fredericksburgva.gov/674, archive.org capture '
         '2026-09-11, accessed via archive 2026-12-04).',
    178: 'City bio (fredericksburgva.gov/1944, archive.org capture '
         '2026-09-11, accessed via archive 2026-12-04).',
    179: 'City bio (fredericksburgva.gov/1943, archive.org capture '
         '2025-03-07, accessed via archive 2026-12-04) — his own bio page '
         'is stale (shows term end 2028) but the education/occupation '
         'facts are stable; current term end (2027) is taken from the '
         'live council roster, not this stale page.',
    8429: 'City bio (fredericksburgva.gov/1800, archive.org capture '
          '2026-08-04, accessed via archive 2026-12-04).',
}

HUMPHRIES_PREV_OPPONENT = (
    'Travis Bird — Humphries re-elected 66%-32%, Nov 4, 2025 '
    '(per the record\'s own background note); prior field read "Ran '
    'unopposed Nov 2021", which described the PRIOR cycle and was stale.'
)

ACCURACY_NOTES = {
    151: 'Voting-record block checked against the live RESOLUTE Local '
         'data file (~/.openclaw/workspace/resolute-local/data/'
         'fredericksburg.json, updated 2026-12-04T11:12:03Z): 177 '
         'recorded votes, 177 in majority, 0 dissents — recomputed '
         'independently from the same source data and matches exactly. '
         'No correction needed; confirmed current.',
    179: 'Term-end discrepancy found and resolved: Mackintosh\'s own '
         'individual city bio page (stale archive.org capture, '
         '2025-03-07) reads "Term: January 1, 2024 - December 31, 2028", '
         'but the live Council-Members roster page (archive.org capture '
         '2026-09-11) and this record\'s own background field both say '
         'term through December 31, 2027, matching the At-Large cycle '
         'shared with Devine and Holmes. Treated the roster page as '
         'authoritative; no change made to this record\'s existing '
         '(correct) 2027 term-end since it already matched the roster.',
}

# Photos: none added this pass. See FINDINGS doc for the full reasoning.
# No `photo` field is touched by this script.

FXBG_IDS = {151, 152, 153, 154, 172, 178, 179, 180, 200, 201, 202, 203, 204,
            205, 8428, 8429, 8589}
FORMER_IDS = {153, 154, 204}


def main():
    dry = '--dry' in sys.argv

    with open(SCORECARD, 'r', encoding='utf-8') as f:
        sc = json.load(f)

    by_id = {c.get('id'): c for c in sc['candidates']}
    missing = FXBG_IDS - set(by_id.keys())
    if missing:
        print(f'ERROR: expected Fredericksburg ids not found: {missing}', file=sys.stderr)
        sys.exit(1)

    changes = []

    for cid, rec_id_list in [('party', list(PARTY_CORRECTIONS.keys()))]:
        pass  # (placeholder to keep structure readable; real loops below)

    # 1. Party corrections
    for rid, (new_party, why) in PARTY_CORRECTIONS.items():
        c = by_id[rid]
        if rid in FORMER_IDS:
            continue
        old_party = c.get('party')
        if old_party != new_party:
            changes.append(f'{c["name"]} (id {rid}): party {old_party!r} -> {new_party!r}')
            if not dry:
                c['party'] = new_party
                c['notes'] = append_note(c.get('notes'), f'Party corrected {old_party!r} -> {new_party!r}. {why}')
        # idempotent even if already corrected: note still gets added once via append_note guard
        elif not dry:
            c['notes'] = append_note(c.get('notes'), f'Party reviewed, already {new_party!r}. {why}')

    # 2. next_election_year/date/type fill-ins (only where currently missing)
    for rid, (year, date, etype) in NEXT_ELECTION.items():
        c = by_id[rid]
        prof = c.setdefault('profile', {})
        cur_year = prof.get('next_election_year')
        if cur_year != year:
            changes.append(f'{c["name"]} (id {rid}): next_election_year {cur_year!r} -> {year!r}')
            if not dry:
                prof['next_election_year'] = year
                prof['next_election_date'] = date
                prof['next_election_type'] = etype

    # 3. Humphries stale prev_election_opponent / fix
    hc = by_id[172]
    prof = hc.setdefault('profile', {})
    if prof.get('prev_election_opponent') != HUMPHRIES_PREV_OPPONENT:
        changes.append(f'Humphries (id 172): prev_election_opponent corrected (stale 2021 reference replaced)')
        if not dry:
            prof['prev_election_opponent'] = HUMPHRIES_PREV_OPPONENT

    # 4. Sources additions (dedup)
    for rid, urls in SOURCES_TO_ADD.items():
        c = by_id[rid]
        for url in urls:
            if url not in (c.get('sources') or []):
                changes.append(f'{c["name"]} (id {rid}): + source {url}')
                if not dry:
                    c['sources'] = add_source(c.get('sources'), url)

    # 5. Background text additions
    for rid, addition in BACKGROUND_ADDITIONS.items():
        c = by_id[rid]
        prof = c.setdefault('profile', {})
        if addition not in (prof.get('background') or ''):
            changes.append(f'{c["name"]} (id {rid}): + background fact')
            if not dry:
                prof['background'] = append_background(prof.get('background'), addition)

    # 6. Education field fill-ins (only where currently null/empty)
    for rid, edu in EDUCATION_SET.items():
        c = by_id[rid]
        prof = c.setdefault('profile', {})
        if not prof.get('education'):
            changes.append(f'{c["name"]} (id {rid}): + education = {edu!r}')
            if not dry:
                prof['education'] = edu
                note = EDUCATION_SOURCE_NOTE.get(rid)
                if note:
                    c['notes'] = append_note(c.get('notes'), f'Education added: {edu}. Source: {note}')

    # 7. Birthplace field fill-ins
    for rid, bp in BIRTHPLACE_SET.items():
        c = by_id[rid]
        prof = c.setdefault('profile', {})
        if not prof.get('birthplace'):
            changes.append(f'{c["name"]} (id {rid}): + birthplace = {bp!r}')
            if not dry:
                prof['birthplace'] = bp

    # 8. Accuracy-check notes (informational; no data changed beyond the note)
    for rid, note in ACCURACY_NOTES.items():
        c = by_id[rid]
        if not dry:
            c['notes'] = append_note(c.get('notes'), note)
        else:
            marker = f'{NOTE_TAG} {note}'
            if marker not in (c.get('notes') or ''):
                changes.append(f'{c["name"]} (id {rid}): + accuracy-check note')

    print(f'{"DRY RUN — " if dry else ""}{len(changes)} change(s):')
    for ch in changes:
        print(' -', ch)

    if dry:
        print('\n(dry run — nothing written)')
        return

    sc.setdefault('meta', {})
    sc['meta']['last_updated'] = TODAY

    with open(SCORECARD, 'w', encoding='utf-8') as f:
        json.dump(sc, f, indent=2, ensure_ascii=False)
    print(f'\nWrote {SCORECARD}')


if __name__ == '__main__':
    main()
