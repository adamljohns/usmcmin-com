#!/usr/bin/env python3
"""
fix-stafford-photos-2026-12-05.py — CID MBP-1205-QUALITY (Max/Adjutant).

Sets `photo` for 14 Stafford County officials (7 Board of Supervisors, 7
School Board) to a jpg/webp pair already placed in assets/photos/va/, each
downloaded directly from the official bio-page image on
staffordcountyva.gov (BOS) or staffordschools.net (School Board) -- the
exact URLs are recorded as the citation added to each record's sources.
No campaign/press photos used.
"""
import json
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"

FIXES = {
    157: ("deuntay-t-diggs", "https://staffordcountyva.gov/Community%20Engagement/diggs.jpg"),
    158: ("crystal-vanuch", "https://staffordcountyva.gov/Board%20of%20Supervisors/Crystal%20Vanuch.png"),
    181: ("tinesha-allen", "https://staffordcountyva.gov/Board%20of%20Supervisors/tallen2.png"),
    182: ("maya-guy", "https://staffordcountyva.gov/Board%20of%20Supervisors/621.jpg"),
    183: ("kecia-evans", "https://staffordcountyva.gov/Board%20of%20Supervisors/662.jpg"),
    184: ("pamela-yeung", "https://staffordcountyva.gov/Board%20of%20Supervisors/pamela.png"),
    185: ("darrell-english", "https://staffordcountyva.gov/Board%20of%20Supervisors/darrell.png"),
    195: ("josh-regan", "https://www.staffordschools.net/about-us/school-board"),
    194: ("sarah-chase", "https://www.staffordschools.net/about-us/school-board"),
    196: ("wanda-blackwell", "https://www.staffordschools.net/about-us/school-board"),
    197: ("susan-randall", "https://www.staffordschools.net/about-us/school-board"),
    193: ("elizabeth-warner", "https://www.staffordschools.net/about-us/school-board"),
    199: ("shannon-fingerholz", "https://www.staffordschools.net/about-us/school-board"),
    198: ("patricia-healy", "https://www.staffordschools.net/about-us/school-board"),
}

NOTE = (
    " Photo added MBP-1205-QUALITY (2026-12-05): downloaded directly from "
    "the official government bio page (cite already present or added to "
    "sources); no news/social/campaign photo used."
)


def main():
    with open(SCORECARD, encoding="utf-8") as f:
        data = json.load(f)

    changed = 0
    for c in data["candidates"]:
        cid = c.get("id")
        if cid not in FIXES:
            continue
        slug, cite = FIXES[cid]
        c["photo"] = f"assets/photos/va/{slug}.jpg"
        if cite not in (c.get("sources") or []):
            c.setdefault("sources", []).append(cite)
        c["notes"] = (c.get("notes") or "") + NOTE
        changed += 1

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)

    print(f"Updated {changed} photos.")


if __name__ == "__main__":
    main()
