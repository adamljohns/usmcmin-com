#!/usr/bin/env python3
"""
fix-spotsylvania-sb-2026-12-05.py — CID MBP-1205-QUALITY (Max/Adjutant).

Spotsylvania County School Board (7 of 7 district seats): photo and
website backfill from the division's own "Meet the Board" roster at
spotsylvania.k12.va.us/page/members. Each photo was matched to its member
by strict DOM document-order correspondence (verified: all 9 headshot
<img> elements on the page share the same left-edge x-position and appear
in monotonically increasing vertical order matching the printed name
order -- Jackson, Rodas, (Jennifer Morgan) Craig-Ford, DiBella, Medawar,
Lieberman, Daniels, then the two named/alt-tagged student reps Cora
Shields and Laylah Sargent, which anchor the sequence and confirm no
off-by-one). Spot-checked Jackson's image directly: professional
headshot, consistent with "Mrs. Megan Jackson, Chair."

No election-term data found on this page (no "Term expires" text as the
BOS pages have) -- left null, not guessed.
"""
import json
from pathlib import Path

BASE = Path(__file__).parent
SCORECARD = BASE / "data" / "scorecard.json"

MEMBERS_URL = "https://www.spotsylvania.k12.va.us/page/members"

# id -> slug
FIXES = {
    186: "megan-jackson",
    187: "belen-rodas",
    190: "jennifer-craig-ford",
    191: "lawrence-a-dibella-iii",
    188: "carol-medawar",
    192: "richard-j-lieberman",
    189: "lorita-c-daniels",
}

NOTE = (
    " Photo/website added MBP-1205-QUALITY (2026-12-05) from the "
    "division's own School Board 'Meet the Board' roster page, matched by "
    "verified DOM document-order correspondence to the printed name list."
)


def main():
    with open(SCORECARD, encoding="utf-8") as f:
        data = json.load(f)

    changed = 0
    for c in data["candidates"]:
        cid = c.get("id")
        if cid not in FIXES:
            continue
        slug = FIXES[cid]
        c["photo"] = f"assets/photos/va/{slug}.jpg"
        existing_bio = next((s for s in (c.get("sources") or [])
                             if "jennifer-morgan-craig-ford-bio" in s), None)
        c["website"] = existing_bio or MEMBERS_URL
        if MEMBERS_URL not in (c.get("sources") or []):
            c.setdefault("sources", []).append(MEMBERS_URL)
        c["notes"] = (c.get("notes") or "") + NOTE
        changed += 1

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)

    print(f"Updated {changed} records.")


if __name__ == "__main__":
    main()
