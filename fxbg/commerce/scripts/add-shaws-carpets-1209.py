#!/usr/bin/env python3
"""One-off: add Shaw's Carpets (Lafayette Blvd, Fredericksburg) as a verified, UNRATED
(gray) listing carrying the Level-Two "personally visited" marker.

Principal ruling 2026-12-08 (workspace/drafts/midday-1208/principal-rulings-tg10829.md,
section "M6 C5iSR wording"): "B, this business has been personally visited and is
recommended. Like Shaw's Carpet. I recommend those guys on Lafayette." Shaw's Carpet is
the FIRST (and, as of this run, only) business to carry the Level-Two marker.

Every fact below is verified from a primary source on 2026-12-09 (see `sources`); no
score, band, finding or full_review is written — this is a plain commerce-directory
listing + the Level-Two flag, nothing else.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "businesses.json"
TODAY = "2026-12-09"

GRAY_META = {"band": "gray", "reason": "insufficient", "source_count": 0, "concern_count": 0}
FACTORS = ["ownership", "truth", "christ_centered_brand", "family_safety", "worker_dignity",
           "community_fruit", "reliability", "financial_integrity", "digital_integrity", "network_worthiness"]


def default_scores() -> dict:
    scores = {f: "gray" for f in FACTORS}
    for f in FACTORS:
        scores[f"{f}_meta"] = dict(GRAY_META)
    return scores


RECORD = {
    "id": "shaws-carpets-fxbg",
    "name": "Shaw's Carpets",
    "slug": "shaws-carpets-fxbg",
    "category": "flooring",
    "categories_secondary": ["home-improvement", "retail"],
    "address": "4424 Lafayette Blvd",
    "city": "Fredericksburg",
    "state": "VA",
    "zip": "22408",
    "region": "FXBG",
    "web": "https://www.shawscarpetsandfloors.com/",
    "phone": "(540) 898-4993",
    "owner_operator": "Started by Russ and Joyce Shaw in February 1967; family-owned, with its own in-house installers. The Fredericksburg location (this listing) opened in the late 1980s.",
    "entity_name": "Shaw's Carpets Inc.",
    "overall": "gray",
    "featured": False,
    "scores": default_scores(),
    "summary": None,
    "hours": ["Mon–Fri: 9:00 AM–5:00 PM", "Sat: 9:00 AM–4:00 PM", "Sun: Closed"],
    "hours_source": {
        "url": "https://www.shawscarpetsandfloors.com/contact",
        "checked": TODAY,
        "how": "hours as printed on the business's own website (Contact Us page)",
    },
    "description": "Even though their name says “Carpets,” they specialize in hardwood, luxury vinyl tile & plank, laminate flooring, vinyl tile and floorings.",
    "description_source": {
        "url": "https://www.shawscarpetsandfloors.com/about-us",
        "checked": TODAY,
        "field": "About Us page on the business's own website",
    },
    "personally_visited": True,
    "personally_visited_date": TODAY,
    "personally_visited_by": "Adam Johns",
    "sources": [
        {"label": "Business's own website — homepage (name, address, phone)",
         "url": "https://www.shawscarpetsandfloors.com/"},
        {"label": "Business's own website — Contact Us (address, hours)",
         "url": "https://www.shawscarpetsandfloors.com/contact"},
        {"label": "Business's own website — About Us (history, trade description)",
         "url": "https://www.shawscarpetsandfloors.com/about-us"},
        {"label": "Yelp listing (address/phone cross-check)",
         "url": "https://www.yelp.com/biz/shaws-carpets-fredericksburg"},
    ],
    "photos": [],
    "claimed": False,
    "ingest_source": "own-site",
    "ingest_date": TODAY,
    "publish": True,
    "c5isr_fit": "watchlist",
    "updated": TODAY,
}


def main() -> None:
    raw = DATA.read_text()
    data = json.loads(raw)
    businesses = data["businesses"]
    if any(b.get("slug") == RECORD["slug"] for b in businesses):
        print("already present, nothing written")
        return
    businesses.append(RECORD)
    data["updated"] = TODAY
    DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"added {RECORD['slug']}; businesses.json now has {len(businesses)} records")


if __name__ == "__main__":
    main()
