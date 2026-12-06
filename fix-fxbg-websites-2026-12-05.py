#!/usr/bin/env python3
"""
fix-fxbg-websites-2026-12-05.py — CID MBP-1205-QUALITY (Max/Adjutant).

Backfills the `website` field for City of Fredericksburg officials who
already carry their own official government bio-page URL in `sources` but
had no `website` set. Matches the existing convention used by every other
Fredericksburg record in this file (website == the fredericksburgva.gov /
fxbgschools.us bio-page URL already cited as a source). No new sources
added, no scores touched -- mechanical backfill only.

Also fills next_election/term_end for Charlie Frye Jr. (Ward 4) and
Susanna Finn (Ward 3): both elected 2025-11-04 for a 2026-01-01 to
2029-12-31 term on the city's staggered 2-yr council cycle; next election
2029-11-06. Verified via the city's 2026-01-06 swearing-in release.
"""
import json
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"

# id -> website URL (each already present verbatim in that record's sources[])
WEBSITE_FIXES = {
    153: "https://www.fredericksburgva.gov/1800/Jonathan-A-Gerlach-Ward-2",
    154: "https://www.fredericksburgva.gov/670/Jason-N-Graham-Ward-1",
    172: "https://www.fredericksburgva.gov/593/Libby-K-Humphries",
    200: "https://www.fxbgschools.us/school-board/school-board-members",
    201: "https://www.fxbgschools.us/school-board/school-board-members",
    202: "https://www.fxbgschools.us/school-board/school-board-members",
    203: "https://www.fxbgschools.us/school-board/school-board-members",
    204: "https://www.fxbgschools.us/school-board/school-board-members",
    205: "https://www.fxbgschools.us/school-board/school-board-members",
    9165: "https://www.fxbgschools.us/school-board-home",
}

TERM_FIXES = {152: "Charlie Frye Jr.", 180: "Susanna Finn"}
TERM_CITE = "https://www.fredericksburgfreepress.com/2026/01/06/new-members-of-fredericksburg-city-council-take-oaths-of-office/"
TERM_NOTE = (
    " Term data added MBP-1205-QUALITY (2026-12-05): elected Nov. 4, 2025 "
    "for a Jan. 1, 2026 - Dec. 31, 2029 term (ward/at-large seats elected "
    "on Fredericksburg's staggered 2-year council cycle); next election "
    "2029-11-06. Verified via city news release on the 2026-01-06 "
    "swearing-in."
)

WEBSITE_NOTE = (
    " Website backfilled MBP-1205-QUALITY (2026-12-05) from the official "
    "government bio page already cited in sources."
)


def main():
    with open(SCORECARD, encoding="utf-8") as f:
        data = json.load(f)

    changed = 0
    for c in data["candidates"]:
        cid = c.get("id")
        if cid in WEBSITE_FIXES:
            url = WEBSITE_FIXES[cid]
            if url not in (c.get("sources") or []):
                raise SystemExit(f"id {cid}: expected URL not found in sources, aborting")
            if c.get("website") != url:
                c["website"] = url
                c["notes"] = (c.get("notes") or "") + WEBSITE_NOTE
                changed += 1
        if cid in TERM_FIXES:
            assert c["name"] == TERM_FIXES[cid], c["name"]
            prof = c.setdefault("profile", {})
            if prof.get("next_election_date") != "2029-11-06":
                prof["next_election"] = 2029
                prof["next_election_type"] = "general"
                prof["next_election_date"] = "2029-11-06"
                prof["term_end"] = "2029-12-31"
                prof["seat_up_next"] = False
                if TERM_CITE not in (c.get("sources") or []):
                    c.setdefault("sources", []).append(TERM_CITE)
                c["notes"] = (c.get("notes") or "") + TERM_NOTE
                changed += 1

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)

    print(f"Updated {changed} records.")


if __name__ == "__main__":
    main()
