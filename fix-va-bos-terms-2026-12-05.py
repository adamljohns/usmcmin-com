#!/usr/bin/env python3
"""
fix-va-bos-terms-2026-12-05.py — CID MBP-1205-QUALITY (Max/Adjutant).

Fills next_election / next_election_date / term_end for the 32 county
Board-of-Supervisors (County Board) records added 2026-12-05 for Fairfax,
Loudoun, Prince William, Henrico and Chesterfield counties (ids 9171-9206,
excluding sheriffs/Commonwealth's Attorneys which have their own cycles).

All five counties elect their full board concurrently in November of
odd-numbered years for 4-year terms beginning Jan 1 of the following year
(VA Code Title 24.2 county-manager/county-executive plan standard). Verified
against each county's own supervisors page and historical.elections.virginia.gov
showing the last full-board election was Nov 7, 2023 (term 2024-01-01 through
2027-12-31). Fairfax County's own official flyer states supervisors' terms
run "Until Dec. 31, 2027."

Next election: Tuesday, November 2, 2027 (first Tue after first Mon).

Idempotent: only touches records in TARGET_IDS; skips if next_election_date
already matches.
"""
import json
import subprocess
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"

TARGET_IDS = set(range(9171, 9207))

NEXT_ELECTION_YEAR = 2027
NEXT_ELECTION_DATE = "2027-11-02"
TERM_END = "2027-12-31"

NOTE_ADD = (
    " Term data added MBP-1205-QUALITY (2026-12-05): all-board election "
    "held 2023-11-07 for a 2024-01-01 to 2027-12-31 term (VA Code Title 24.2 "
    "county-manager/executive plan standard); next election 2027-11-02. "
    "Verified via the county's own Board of Supervisors page and "
    "historical.elections.virginia.gov."
)

CITATION = "https://historical.elections.virginia.gov/contest/163743"


def main():
    with open(SCORECARD) as f:
        data = json.load(f)

    changed = 0
    for c in data["candidates"]:
        if c.get("id") not in TARGET_IDS:
            continue
        prof = c.setdefault("profile", {})
        if prof.get("next_election_date") == NEXT_ELECTION_DATE:
            continue
        prof["next_election"] = NEXT_ELECTION_YEAR
        prof["next_election_type"] = "general"
        prof["next_election_date"] = NEXT_ELECTION_DATE
        prof["term_end"] = TERM_END
        prof["seat_up_next"] = True
        if CITATION not in (c.get("sources") or []):
            c.setdefault("sources", []).append(CITATION)
        c["notes"] = (c.get("notes") or "") + NOTE_ADD
        changed += 1

    with open(SCORECARD, "w") as f:
        json.dump(data, f, separators=(",", ":"))

    print(f"Updated {changed} records with term data.")


if __name__ == "__main__":
    main()
