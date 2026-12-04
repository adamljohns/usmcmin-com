#!/usr/bin/env python3
"""
scripts/apply-oh-senate-early-handover-2026-12-15.py — SRC-1203-CONGRESS-HANDOVER round 2.

The Ohio U.S. Senate seat does NOT wait for the Jan 3, 2027 noon-ET handover. Under Ohio
law, Jon Husted's appointed tenure (filling J.D. Vance's seat since Vance resigned to
become VP) ends Dec. 15, 2026 — a fixed statutory date — and Sherrod Brown, who won the
Nov 3, 2026 special election, is sworn in on or shortly after that (window runs to Jan 3,
2027 per the Columbus Dispatch, but Husted's OWN tenure ends Dec 15 regardless of the
exact oath logistics).

Run this ONCE, on or after Dec 15, 2026, from the repo root:

    python3 scripts/apply-oh-senate-early-handover-2026-12-15.py --dry-run
    python3 scripts/apply-oh-senate-early-handover-2026-12-15.py --apply

WHAT IT DOES: jon-husted status -> 'former' (candidacy_status stays 'lost', the historical
record of how he left). sherrod-brown status -> 'active' (candidacy_status stays 'won'
transitionally; a human/agent should run the normal reelection-closeout pattern — or just
let the main Jan 3 script's Pass 3 safety net catch it 19 days later, which is harmless).

TIME GUARD: refuses to run (dry-run included) before 2026-12-15T00:00:00 America/New_York.
Use --force-preview with --dry-run to see the preview early (never writes regardless).

WHY NOT JUST WAIT FOR THE MAIN JAN-3 SCRIPT: scripts/congress-handover-2027.py's Pass 2
(lame_duck -> former) only fires at noon ET Jan 3, 2027. If Husted stays shown as the
current Ohio senator until then, the site would be wrong for ~19 days after he's actually
left office and been replaced. This script exists specifically to close that gap.

Sources (two, confirmed 2026-12-03): Columbus Dispatch ("Possible dates Sherrod Brown
could be sworn in," 2026-11-04/05) + Akron Beacon Journal / PressReader reprint
confirming "Under state law, Husted will leave office on Dec. 15" — both cited in
apply-congress-handover-specials-2026-12-03.py's docstring.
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
HANDOVER_MOMENT = datetime(2026, 12, 15, 0, 0, 0, tzinfo=ZoneInfo('America/New_York'))


def find(cands, slug):
    return next((c for c in cands if c.get('slug') == slug), None)


def check_time_guard(force_preview):
    now_et = datetime.now(ZoneInfo('America/New_York'))
    if now_et >= HANDOVER_MOMENT:
        return now_et, True
    if force_preview:
        return now_et, False
    print(f"REFUSING TO RUN: current time is {now_et.isoformat()} (America/New_York); "
          f"this script only acts on or after {HANDOVER_MOMENT.isoformat()} (Husted's "
          f"statutory departure date under Ohio law).")
    print("Use --force-preview with --dry-run to see what WOULD happen, early, with no writes.")
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--apply', action='store_true')
    ap.add_argument('--force-preview', action='store_true')
    args = ap.parse_args()

    now_et, past_guard = check_time_guard(args.force_preview and args.dry_run)
    if args.apply and not past_guard:
        print(f"REFUSING TO APPLY: current time is {now_et.isoformat()}, before the Dec 15, 2026 guard.")
        sys.exit(1)

    data = json.loads(SCORECARD.read_text())
    cands = data['candidates']
    today_str = now_et.strftime('%Y-%m-%d')
    log = []

    jh = find(cands, 'jon-husted')
    if jh and jh.get('status') != 'former':
        log.append(f"jon-husted: status {jh.get('status')!r} -> 'former'")
        if args.apply:
            jh['status'] = 'former'
            p = jh.setdefault('profile', {})
            note = f'{today_str} — OH Senate early handover: appointed tenure ended Dec 15, 2026 per Ohio law. ({CID})'
            existing = p.get('confidence_note', '') or ''
            if note not in existing:
                p['confidence_note'] = (existing + ' · ' if existing else '') + note
    elif jh:
        log.append("jon-husted: already 'former', no change")
    else:
        log.append('!! jon-husted NOT FOUND')

    sb = find(cands, 'sherrod-brown')
    if sb and sb.get('status') != 'active':
        log.append(f"sherrod-brown: status {sb.get('status')!r} -> 'active'")
        if args.apply:
            sb['status'] = 'active'
            p = sb.setdefault('profile', {})
            note = f'{today_str} — OH Senate early handover: sworn in on/after Dec 15, 2026 (special-election winner, not a Jan-3 item). ({CID})'
            existing = p.get('confidence_note', '') or ''
            if note not in existing:
                p['confidence_note'] = (existing + ' · ' if existing else '') + note
    elif sb:
        log.append("sherrod-brown: already 'active', no change")
    else:
        log.append('!! sherrod-brown NOT FOUND')

    print(f"=== OH Senate early handover — {'DRY RUN' if args.dry_run else 'APPLY'} ===")
    print(f"Run at (America/New_York): {now_et.isoformat()}")
    for l in log:
        print('  ' + l)

    if args.apply:
        backup = SCORECARD.parent / f'scorecard.json.bak-ohsenate-{now_et.strftime("%Y%m%d-%H%M%S")}'
        shutil.copy2(SCORECARD, backup)
        SCORECARD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        print(f"\nBackup: {backup} (gitignored, not committed)")
        print(f"Wrote {SCORECARD}")
        print("\nNEXT STEPS: python3 build-data.py && python3 generate-profiles.py && "
              "python3 test-scorecard-invariants.py --quick && python3 build-search-index.py, "
              "then the normal commit/rebase/push/smoke-test cycle.")


if __name__ == '__main__':
    main()
