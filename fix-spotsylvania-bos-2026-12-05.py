#!/usr/bin/env python3
"""
fix-spotsylvania-bos-2026-12-05.py — CID MBP-1205-QUALITY (Max/Adjutant).

Spotsylvania County Board of Supervisors (6 active seats; Chancellor seat
left as-is -- Gerald Childress resigned 2026-08-06 and the county's own
Members page now lists Timothy J. McLaughlin as the sitting Chancellor
District supervisor, but adding a brand-new record is out of this pass's
scope and is flagged for a follow-up, not invented here):

- photo: downloaded directly from each supervisor's own district bio page
  on spotsylvania.va.us (same page already cited in sources).
- website: backfilled to that same district bio page.
- term data: each page states "Term expires: <date>" verbatim --
  Battlefield/Berkeley/Lee Hill = Dec 31, 2029 (elected 2025); Courtland/
  Livingston/Salem = Dec 31, 2027 (elected 2023).
"""
import json
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"

# id -> (slug, bio page url, term_end, next_election_year)
FIXES = {
    144: ("chris-yakabouski", "https://www.spotsylvania.va.us/1143/Battlefield-District-Supervisor", "2029-12-31", 2029),
    145: ("david-goosman", "https://www.spotsylvania.va.us/1144/Berkeley-District-Supervisor", "2029-12-31", 2029),
    147: ("drew-mullins", "https://www.spotsylvania.va.us/1146/Courtland-District-Supervisor", "2027-12-31", 2027),
    148: ("lori-hayes", "https://www.spotsylvania.va.us/1202/Lee-Hill-District-Supervisor", "2029-12-31", 2029),
    149: ("jacob-lane", "https://www.spotsylvania.va.us/1203/Livingston-District-Supervisor", "2027-12-31", 2027),
    150: ("deborah-h-frazier", "https://www.spotsylvania.va.us/1204/Salem-District-Supervisor", "2027-12-31", 2027),
}

NEXT_DATE = {2027: "2027-11-02", 2029: "2029-11-06"}

NOTE = (
    " Photo/website/term added MBP-1205-QUALITY (2026-12-05): downloaded "
    "from and backfilled to the official county district bio page already "
    "cited in sources, which states the member's term-expiration date "
    "verbatim."
)


def main():
    with open(SCORECARD, encoding="utf-8") as f:
        data = json.load(f)

    changed = 0
    for c in data["candidates"]:
        cid = c.get("id")
        if cid not in FIXES:
            continue
        slug, url, term_end, year = FIXES[cid]
        if url not in (c.get("sources") or []):
            raise SystemExit(f"id {cid}: expected URL not in sources")
        c["photo"] = f"assets/photos/va/{slug}.jpg"
        c["website"] = url
        prof = c.setdefault("profile", {})
        prof["next_election"] = year
        prof["next_election_type"] = "general"
        prof["next_election_date"] = NEXT_DATE[year]
        prof["term_end"] = term_end
        prof["seat_up_next"] = year == 2027
        c["notes"] = (c.get("notes") or "") + NOTE
        changed += 1

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)

    print(f"Updated {changed} records.")


if __name__ == "__main__":
    main()
