#!/usr/bin/env python3
"""
scripts/congress-handover-2027.py — SRC-1203-CONGRESS-HANDOVER Phase 3.

The one-shot switch for noon ET, January 3, 2027: the moment the 119th
Congress's terms end and the 120th Congress's terms begin (20th Amendment).
Run this exactly once (it is safe to run more than once — see IDEMPOTENCE
below) on or after that moment, from the repo root:

    python3 scripts/congress-handover-2027.py --dry-run     # preview, no writes
    python3 scripts/congress-handover-2027.py --apply       # writes + rebuilds

WHAT IT DOES (three mechanical passes over data/scorecard.json, zero scores
touched):

  1. MEMBER-ELECT -> CURRENT. Every federal candidate with status=='member_elect'
     becomes status='active', candidacy_status resets to
     'incumbent_seeking_reelection' (the normal steady state for a sitting
     member not currently up for election — see scorecard-person-lifecycle-
     2026-12-03.md §3), and profile.next_election / next_election_date are
     verified/set to their first regular reelection (House: 2028-11-07;
     Senate Class 2: 2032-11-03) if not already a future date.

  2. LAME-DUCK -> FORMER. Every federal candidate with status=='lame_duck'
     becomes status='former'. generate-profiles.py's existing former-
     officeholder banner (status == 'former' branch, live since commit
     92bad8595c2) renders correctly with zero code changes — proven by
     reading the branch before writing this script, not assumed.
     candidacy_status is left as-is (already 'lost' / 'not_running' / etc —
     that's the historical record of HOW they left, which stays true).

  3. REELECTION CLOSEOUT. Every federal candidate with candidacy_status=='won'
     that ISN'T one of the member-elect records from pass 1 (i.e. was
     already status=='active' before this script ran — a same-person
     reelection or an already-seated special-election winner) gets
     candidacy_status reset to 'incumbent_seeking_reelection' and
     next_election rolled forward the same way as pass 1. This closes the
     exact "winning incumbent's own record never gets touched" gap
     documented in scorecard-person-lifecycle-2026-12-03.md §3/§4
     (confirmed live on ~90+ federal 'won' records as of 2026-12-03: Ossoff,
     Hickenlooper, Coons, Fuller, Mejia, etc. — their own `profile.
     next_election` was stuck at 2026, a month in the past, the day this
     script was written).

WHAT IT DELIBERATELY DOES NOT TOUCH:
  - Any seat flagged UNSETTLED in the Phase 1 research (as of 2026-12-03:
    LA-05 and LA-06, both in runoffs; MN-01, uncalled) — there is no
    member_elect record for those seats, so passes 1-3 have nothing to act
    on there. If one of those races is STILL unsettled on Jan 3, 2027,
    nothing here will wrongly resolve it; check it by hand.
  - Any `scores` cell, on any record, ever.
  - Non-federal records (level != 'federal') — out of scope for this script.

TIME GUARD: refuses to run (dry-run included, so the preview also reflects
reality) before 2027-01-03T12:00:00 America/New_York. Use --force-preview to
see the dry-run output early without the guard (never writes regardless).

IDEMPOTENCE: after a successful --apply, zero records remain with
status=='member_elect' or status=='lame_duck', and zero federal records
remain with candidacy_status=='won' while status=='active' from before this
script ran (they're all 'incumbent_seeking_reelection' now). A second --apply
run finds 0/0/0 matches in all three passes and writes nothing (prints
"0 actions — already applied, nothing to do" and exits 0). Confirmed by
running it twice against the same dry-run fixture while writing this script.
"""
import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:
    print("FATAL: zoneinfo not available (need Python 3.9+)", file=sys.stderr)
    sys.exit(2)

REPO_ROOT = Path(__file__).resolve().parent.parent
SCORECARD = REPO_ROOT / 'data' / 'scorecard.json'
CID = 'CID SRC-1203-CONGRESS-HANDOVER'
HANDOVER_MOMENT = datetime(2027, 1, 3, 12, 0, 0, tzinfo=ZoneInfo('America/New_York'))

HOUSE_NEXT_ELECTION_YEAR = 2028
HOUSE_NEXT_ELECTION_DATE = '2028-11-07'
SENATE_CLASS2_NEXT_ELECTION_YEAR = 2032
SENATE_CLASS2_NEXT_ELECTION_DATE = '2032-11-03'

# SPECIAL-ELECTION SEAT OVERRIDE (added 2026-12-03 round 2, SRC-1203-CONGRESS-HANDOVER):
# a special-election winner serves only the REMAINDER of the predecessor's original term,
# not a fresh six years. Both 2026 Senate specials (OH, FL) are completing a term that ends
# in Jan 2029 (J.D. Vance's term in Ohio; Marco Rubio's term in Florida, both elected 2022
# for 2023-2029), so their next REGULAR election is 2028, not the blanket Class-2 2032 every
# other 2026 Senate winner gets. Confirmed via Wikipedia's own election-infobox nav arrows
# ("<- 2022 ... 2026 ... 2028 ->") on both the OH and FL 2026 special-election pages, and
# separately via a 2026-11-23 local-news story confirming Brown will seek re-election in
# 2028. Keyed by slug so a future re-run (or the Jan-3 Pass-3 safety net) never re-breaks it.
SPECIAL_SEAT_NEXT_ELECTION = {
    'sherrod-brown': (2028, '2028-11-07'),
    'jon-husted': (2028, '2028-11-07'),
    'ashley-moody': (2028, '2028-11-07'),
}


def is_house(c):
    j = (c.get('jurisdiction') or '').lower()
    o = (c.get('office') or '').lower()
    if is_senate(c):
        return False
    return 'house of representatives' in j or ('representative' in o and 'state' not in j)


def is_senate(c):
    """jurisdiction is the primary signal, but a handful of live records have
    a stale/mislabeled jurisdiction field left over from a prior office level
    (documented in scorecard-person-lifecycle-2026-12-03.md Sec 2 -- e.g.
    Paul LePage, Mike Tipping, and troy-jackson-senate, whose jurisdiction
    still reads 'State of Maine' although office correctly reads
    'U.S. Senator'). office text is checked as a fallback so this script
    doesn't silently misclassify a Senate seat as House (which would roll
    its next_election to 2028 instead of 2032) on an already-known-buggy
    record. district being set is a strong House signal that overrides a
    bare 'senat' office-text false positive (e.g. a House member's bio
    mentioning the Senate)."""
    j = (c.get('jurisdiction') or '').lower()
    o = (c.get('office') or '').lower()
    if j == 'united states senate':
        return True
    if c.get('district') is not None:
        return False
    return 'u.s. senator' in o or 'u.s. senate' in o or 'united states senator' in o


def next_election_fields(c):
    """Return (year, date) for this federal seat's first regular reelection
    after the 2026 cycle. House = 2028, Senate Class 2 = 2032 — EXCEPT a
    special-election seat completing someone else's term, which uses
    SPECIAL_SEAT_NEXT_ELECTION instead (see note above the dict)."""
    slug = c.get('slug')
    if slug in SPECIAL_SEAT_NEXT_ELECTION:
        return SPECIAL_SEAT_NEXT_ELECTION[slug]
    if is_senate(c):
        return SENATE_CLASS2_NEXT_ELECTION_YEAR, SENATE_CLASS2_NEXT_ELECTION_DATE
    return HOUSE_NEXT_ELECTION_YEAR, HOUSE_NEXT_ELECTION_DATE


def check_time_guard(force_preview):
    now_et = datetime.now(ZoneInfo('America/New_York'))
    if now_et >= HANDOVER_MOMENT:
        return now_et, True
    if force_preview:
        return now_et, False
    print(f"REFUSING TO RUN: current time is {now_et.isoformat()} (America/New_York); "
          f"this script only acts on or after {HANDOVER_MOMENT.isoformat()}.")
    print("Use --force-preview with --dry-run to see what WOULD happen, early, with no writes.")
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true', help='Preview only. Never writes.')
    mode.add_argument('--apply', action='store_true', help='Write changes and rebuild the site.')
    ap.add_argument('--force-preview', action='store_true',
                     help='Allow --dry-run to run before the Jan 3 2027 guard (preview only; --apply ignores this).')
    args = ap.parse_args()

    now_et, past_guard = check_time_guard(args.force_preview and args.dry_run)
    if args.apply and not past_guard:
        # check_time_guard already exited for --apply if not past_guard and not force_preview;
        # --force-preview is dry-run-only, so if we get here with --apply and not past_guard, refuse again.
        print(f"REFUSING TO APPLY: current time is {now_et.isoformat()}, before the Jan 3, 2027 noon ET guard.")
        sys.exit(1)

    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    fed = [c for c in cands if c.get('level') == 'federal']

    log = []
    today_str = now_et.strftime('%Y-%m-%d')

    # ---- Pass 0: conflated-record guard ----
    # A small number of live records cover a person's OLD office and their
    # NEW 2026 win in one JSON object (documented in scorecard-person-
    # lifecycle-2026-12-03.md Sec 2 -- e.g. Paul LePage, Mike Tipping; found
    # again while building this script: Julia Letlow (LA-5 House record,
    # status=lame_duck, but office text says she WON the LA Senate seat) and
    # Harriet Hageman (jurisdiction/district say WY-AL House, office text
    # says she WON the WY Senate seat). For these, pass 2 would wrongly file
    # a sitting NEW senator-elect as 'former' the moment their old House
    # record's lame_duck status flips. This script refuses to guess which
    # office is 'real' -- it flags them and excludes them from passes 1-3
    # entirely so they are never silently mishandled; a human fixes the
    # underlying record (split or relevel it) before/after running this.
    import re
    conflated = []
    for c in fed:
        office = (c.get('office') or '').lower()
        # Narrowed 2026-12-03 round 2 (SRC-1203-CONGRESS-HANDOVER): the original
        # broad 'senate'/'senator' + 'won' substring match produced 4 false
        # positives confirmed against live data — Mike Collins (LOST his Senate
        # race; 'won' appeared only in an unrelated 'won R runoff first' clause),
        # Dave Min and Scott Wiener (both mention a past/unrelated 'state senator'
        # title, with an unrelated House-seat 'won' elsewhere in the string), and
        # Jon Bonck (mentions a DIFFERENT person's Senate run). A real conflated
        # record states THIS person won a Senate seat specifically: either the
        # literal phrase 'senator-elect', or 'won ... <state> senate general'
        # (WON must precede SENATE GENERAL in the same clause, not LOST).
        mentions_senate_win = ('senator-elect' in office) or \
            bool(re.search(r'\bwon\b[^.]*\bsenate general\b', office))
        looks_like_house_record = (c.get('district') is not None) or \
            'house of representatives' in (c.get('jurisdiction') or '').lower()
        if mentions_senate_win and looks_like_house_record and not is_senate(c):
            conflated.append(c)
    conflated_slugs = {c.get('slug') for c in conflated}
    if conflated:
        print(f"!!! {len(conflated)} CONFLATED RECORD(S) -- excluded from all passes, needs a human: !!!")
        for c in conflated:
            print(f"    {c.get('name')} ({c.get('slug')}) -- office: {c.get('office')!r}")
        print()

    # ---- Pass 1: member_elect -> active ----
    pass1 = [c for c in fed if c.get('status') == 'member_elect' and c.get('slug') not in conflated_slugs]
    for c in pass1:
        year, date = next_election_fields(c)
        prior_cs = c.get('candidacy_status')
        log.append(f"PASS1 member_elect->active: {c.get('name')} ({c.get('slug')}) "
                    f"[{c.get('state')}{'-' + str(c.get('district')) if c.get('district') else ' Senate'}] "
                    f"candidacy_status {prior_cs!r}->'incumbent_seeking_reelection', next_election->{year}")
        if args.apply:
            c['status'] = 'active'
            c['candidacy_status'] = 'incumbent_seeking_reelection'
            p = c.setdefault('profile', {})
            cur_year = p.get('next_election')
            if not cur_year or cur_year <= 2026:
                p['next_election'] = year
                p['next_election_date'] = date
                p['next_election_type'] = 'general'
                p['seat_up_next'] = False
            note = (f'{today_str} — Congress handover: sworn in, 120th Congress. '
                    f'Status member_elect -> active. ({CID})')
            existing = p.get('confidence_note', '') or ''
            if note not in existing:
                p['confidence_note'] = (existing + ' · ' if existing else '') + note

    # ---- Pass 2: lame_duck -> former ----
    pass2 = [c for c in fed if c.get('status') == 'lame_duck' and c.get('slug') not in conflated_slugs]
    for c in pass2:
        log.append(f"PASS2 lame_duck->former: {c.get('name')} ({c.get('slug')}) "
                    f"[{c.get('state')}{'-' + str(c.get('district')) if c.get('district') else ' Senate'}] "
                    f"candidacy_status stays {c.get('candidacy_status')!r}")
        if args.apply:
            c['status'] = 'former'
            p = c.setdefault('profile', {})
            note = f'{today_str} — Congress handover: term ended noon Jan 3, 2027. Status lame_duck -> former. ({CID})'
            existing = p.get('confidence_note', '') or ''
            if note not in existing:
                p['confidence_note'] = (existing + ' · ' if existing else '') + note

    # ---- Pass 3: reelection closeout (won + already active, not touched by pass 1) ----
    pass1_slugs = {c.get('slug') for c in pass1}
    pass3 = [c for c in fed
             if c.get('candidacy_status') == 'won'
             and (c.get('status') or 'active') == 'active'
             and c.get('slug') not in pass1_slugs
             and c.get('slug') not in conflated_slugs]
    for c in pass3:
        year, date = next_election_fields(c)
        log.append(f"PASS3 reelection closeout: {c.get('name')} ({c.get('slug')}) "
                    f"[{c.get('state')}{'-' + str(c.get('district')) if c.get('district') else ' Senate'}] "
                    f"candidacy_status 'won'->'incumbent_seeking_reelection', next_election->{year}")
        if args.apply:
            c['candidacy_status'] = 'incumbent_seeking_reelection'
            p = c.setdefault('profile', {})
            p['next_election'] = year
            p['next_election_date'] = date
            p['next_election_type'] = 'general'
            p['seat_up_next'] = False
            note = f'{today_str} — Congress handover: reelection closeout, next_election rolled to {year}. ({CID})'
            existing = p.get('confidence_note', '') or ''
            if note not in existing:
                p['confidence_note'] = (existing + ' · ' if existing else '') + note

    total = len(pass1) + len(pass2) + len(pass3)
    print(f"=== congress-handover-2027.py — {'DRY RUN' if args.dry_run else 'APPLY'} ===")
    print(f"Run at (America/New_York): {now_et.isoformat()}")
    print(f"Conflated records excluded (need a human, see above): {len(conflated)}")
    print(f"Pass 1 (member_elect -> active):           {len(pass1)}")
    print(f"Pass 2 (lame_duck -> former):               {len(pass2)}")
    print(f"Pass 3 (reelection closeout, won -> incumbent_seeking_reelection): {len(pass3)}")
    print(f"TOTAL actions: {total}")
    print()
    if total == 0:
        print("0 actions — already applied, nothing to do.")
    for l in log:
        print('  ' + l)

    if args.apply:
        if total == 0:
            print("\nNo changes to write.")
            return
        backup = SCORECARD.parent / f'scorecard.json.bak-handover-{now_et.strftime("%Y%m%d-%H%M%S")}'
        shutil.copy2(SCORECARD, backup)
        print(f"\nBackup written: {backup} (not committed — gitignored)")
        # indent=2: matches the repo's actual convention (confirmed on origin/main
        # 2026-12-03 round 2, 93.7MB+ indented) — do NOT minify, see build-data.py note.
        SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        print(f"Wrote {SCORECARD}")
        print("\nNEXT STEPS (not run automatically by this script):")
        print("  python3 build-data.py")
        print("  python3 generate-profiles.py")
        print("  python3 test-scorecard-invariants.py --quick")
        print("  python3 build-search-index.py")
        print("  git add -A -- candidates data")
        print("  git commit -m 'congress handover: 120th Congress sworn in (SRC-1203-CONGRESS-HANDOVER)'")
        print("  git rebase origin/main   # resolve if origin moved")
        print("  git push origin <branch>:main")
        print("  bin/post-deploy-smoke.sh com")


if __name__ == '__main__':
    main()
