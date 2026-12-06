#!/usr/bin/env python3
"""
fix-stafford-2026-12-05.py — CID MBP-1205-QUALITY (Max/Adjutant).

Stafford County: website backfill (10 records, from each official's own
staffordcountyva.gov / staffordschools.net bio page already in sources) and
term data for the 7 Board-of-Supervisors + 7 School-Board district seats,
which follow Stafford's staggered 2-cycle magisterial-district pattern
(confirmed via Virginia Dept. of Elections' statewide county-BOS election
calendar, elections.virginia.gov/media/boardpapers/calendar/
2027_2031CountyBOS.pdf, and historical.elections.virginia.gov):

  Cycle A -- George Washington, Rock Hill, Griffis-Widewater districts:
    elected 2023-11-07, term 2024-01-01 to 2027-12-31, next election 2027.
  Cycle B -- Aquia, Falmouth, Garrisonville, Hartwood districts:
    elected 2025-11-04, term 2026-01-01 to 2029-12-31, next election 2029.

Left unresolved (NOT guessed): Commonwealth's Attorney Eric Olsen (174) and
Sheriff David Decatur (8653) -- both constitutional-officer 4-year terms,
but the exact 2023/2025/other election year was not independently
confirmed this pass. Leave null rather than guess.
"""
import json
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"

WEBSITE_FIXES = {
    157: "https://staffordcountyva.gov/government/elected_and_appointed_officials/board_of_supervisors/georgewashington.php",
    158: "https://staffordcountyva.gov/government/elected_and_appointed_officials/board_of_supervisors/rockhill.php",
    174: "https://staffordcountyva.gov/government/elected_and_appointed_officials/commonwealth_s_attorney/index.php",
    181: "https://staffordcountyva.gov/government/elected_and_appointed_officials/board_of_supervisors/griffiswidewater.php",
    194: "https://www.staffordschools.net/about-us/school-board",
    195: "https://www.staffordschools.net/about-us/school-board",
    196: "https://www.staffordschools.net/about-us/school-board",
    197: "https://www.staffordschools.net/about-us/school-board/committees/standing-committees/governance-committee",
    198: "https://www.staffordschools.net/schoolboard",
    199: "https://www.staffordschools.net/about-us/school-board",
}

CYCLE_A_IDS = {157, 158, 181, 193, 197, 198}  # GW/Rock Hill/Griffis-Widewater (BOS + school board)
CYCLE_B_IDS = {182, 183, 184, 185, 194, 195, 196, 199}  # Aquia/Falmouth/Garrisonville/Hartwood

CITE_A = "https://www.elections.virginia.gov/media/boardpapers/calendar/2027_2031CountyBOS.pdf"
CITE_B = "https://fredericksburg.com/news/local/article_03cbec75-763d-4184-ad9d-043f0d5dfc38.html"

NOTE_A = (
    " Term data added MBP-1205-QUALITY (2026-12-05): George Washington / "
    "Rock Hill / Griffis-Widewater districts elected 2023-11-07 for a "
    "2024-01-01 to 2027-12-31 term; next election 2027-11-02. Source: VA "
    "Dept. of Elections statewide county-BOS calendar."
)
NOTE_B = (
    " Term data added MBP-1205-QUALITY (2026-12-05): Aquia / Falmouth / "
    "Garrisonville / Hartwood districts elected 2025-11-04 for a "
    "2026-01-01 to 2029-12-31 term; next election 2029-11-06. Verified "
    "via Fredericksburg.com 2025 election coverage of the Falmouth seat."
)
WEBSITE_NOTE = (
    " Website backfilled MBP-1205-QUALITY (2026-12-05) from the official "
    "government bio page already cited in sources."
)


def apply_term(c, cite, note, year, date, term_end):
    prof = c.setdefault("profile", {})
    if prof.get("next_election_date") == date:
        return False
    prof["next_election"] = year
    prof["next_election_type"] = "general"
    prof["next_election_date"] = date
    prof["term_end"] = term_end
    prof["seat_up_next"] = year == 2027
    if cite not in (c.get("sources") or []):
        c.setdefault("sources", []).append(cite)
    c["notes"] = (c.get("notes") or "") + note
    return True


def main():
    with open(SCORECARD, encoding="utf-8") as f:
        data = json.load(f)

    changed = 0
    for c in data["candidates"]:
        cid = c.get("id")
        if cid in WEBSITE_FIXES:
            url = WEBSITE_FIXES[cid]
            if url not in (c.get("sources") or []):
                raise SystemExit(f"id {cid}: expected URL not in sources")
            if c.get("website") != url:
                c["website"] = url
                c["notes"] = (c.get("notes") or "") + WEBSITE_NOTE
                changed += 1
        if cid in CYCLE_A_IDS:
            if apply_term(c, CITE_A, NOTE_A, 2027, "2027-11-02", "2027-12-31"):
                changed += 1
        elif cid in CYCLE_B_IDS:
            if apply_term(c, CITE_B, NOTE_B, 2029, "2029-11-06", "2029-12-31"):
                changed += 1

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)

    print(f"Updated {changed} field-changes.")


if __name__ == "__main__":
    main()
