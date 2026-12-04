#!/usr/bin/env python3
"""
CID SRC-1204-FXBG-CARTER

Add ONE new record for Justin Carter to data/scorecard.json: the sixth
seated member of the Fredericksburg City School Board, elected Nov 3, 2026
to fill the At-Large seat Jarvis E. Bailey (id 204, status=former) resigned
from in July 2026.

Verified before this script was written (not by this script):
  - https://www.fxbgschools.us/school-board-home (official board page; lists
    "Justin Carter -- School Board Member" as a current member, fetched
    2026-12-04)
  - https://www.civicballot.com/virginia/elections/2026/2026-11-03-fredericksburg-school-division-member-school-board-at-large-special
    (Virginia Dept. of Elections certified export via CivicBallot: "Member
    School Board - At Large - Special", Nov 3 2026, Justin Michael Carter
    6,497 votes / 73.54%, Write-In 2,338 / 26.46%)
  - https://ballotpedia.org/Justin_Michael_Carter_(Fredericksburg_City_Public_Schools,_Member_at_Large,_Virginia,_candidate_2026)
    (independent corroboration; lists him "Nonpartisan")
  - https://www.fredericksburgfreepress.com/2026/11/03/justin-carter-wins-at-large-fredericksburg-school-board-seat/
    (independent local news; confirms seat vacated by Bailey, 73.4% as of
    8:35pm election night, defeated write-in candidate Stan Jones -- the
    interim appointee who was serving Bailey's seat through December 2026
    but did not qualify for the ballot)
  - https://www.fredericksburgfreepress.com/2026/09/08/qa-interview-with-justin-carter-at-large-candidate-for-fredericksburg-school-board/
    (independent local news; states the term he is filling "expires in
    December 2027" -- matches the 2027-11-02 general cycle already on
    Bailey's (204) and McFadden's (205) records for this same At-Large
    seat class)

Convention followed exactly, per ids 200-205 (Fredericksburg School Board)
and the local-office "ungraded roster scaffold" pattern used today in
scripts/fix-general-verify-2026-12-04.py (new_id = max existing id + 1;
scores dict present but unscored; status reflects reality -- here 'active'
since the official board page already lists him as a current member, not
'member_elect'):
  - party: "Unknown" (seats are nonpartisan on the ballot; VPAP does not
    display a party for school board races under Va. Code 22.1-57.3(E);
    Ballotpedia's own label is "Nonpartisan"; this exactly matches how
    Bailey (204), McFadden (205), Rowe (8428), and Crump (8429) are coded
    after today's SRC-1204-FXBG-PROFILES pass)
  - district: null, photo: null, website: null (school board members 200-205
    have no individual .gov bio page/photo, unlike council members)
  - scores: copied verbatim from Bailey/McFadden (identical ungraded
    null/N/A template for this board)
  - no scoring_rationale, no claims

Idempotent: checks for an existing record with slug "justin-carter" (or
name "Justin Carter" in City of Fredericksburg) before adding; running twice
is a no-op on the second run.
"""
import argparse
import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "scorecard.json"
CID = "SRC-1204-FXBG-CARTER"
TODAY = "2026-12-04"

NEW_SLUG = "justin-carter"
NEW_NAME = "Justin Carter"


def find_existing(cands):
    for c in cands:
        if c.get("slug") == NEW_SLUG:
            return c
        if c.get("name") == NEW_NAME and c.get("jurisdiction") == "City of Fredericksburg":
            return c
    return None


def next_id(cands):
    nums = [c["id"] for c in cands if isinstance(c.get("id"), int)]
    return max(nums) + 1


def mcfadden_scores_template(cands):
    """Base the category/N-A shape on McFadden (205) / Bailey (204) --
    same board, same office type, so the same categories are structurally
    N/A for a local school-board seat. McFadden/Bailey carry one real
    answered cell (family_child_sovereignty index 1 = False, a sourced
    district-policy fact tied to their own footnote "r1"). Per the brief
    ("no scores" for this new record), that cell is neutralized to null
    here rather than copied as an unattributed answer on Carter's own
    record -- he has not personally been sourced on that policy, and this
    record carries no footnotes to back it. Everything else in the
    null/N-A pattern (which rounds are structurally inapplicable to a
    local office) is preserved."""
    for c in cands:
        if c.get("id") == 205:
            template = json.loads(json.dumps(c["scores"]))  # deep copy
            # Neutralize the one real answered cell -- see docstring.
            fcs = template.get("family_child_sovereignty")
            if fcs and len(fcs) > 1:
                fcs[1] = None
            return template
    raise RuntimeError("McFadden record (id 205) not found; cannot clone scores template")


def build_record(new_id, scores_template):
    return {
        "name": NEW_NAME,
        "slug": NEW_SLUG,
        "office": "School Board — At-Large",
        "jurisdiction": "City of Fredericksburg",
        "level": "local",
        "party": "Unknown",
        "district": None,
        "id": new_id,
        "scores": scores_template,
        "notes": (
            "Elected in the November 3, 2026 special election to fill the "
            "At-Large seat Jarvis E. Bailey resigned from in July 2026, "
            "defeating a write-in campaign from Stan Jones (the interim "
            "appointee the board had seated through December 2026) with "
            "73.5% of the vote. Fredericksburg native and James Monroe High "
            "School graduate, father of two children in the school "
            "division, director of operations for a transportation/fuel "
            "company. Fills the remainder of Bailey's term, which runs "
            f"through December 2027. Added {CID} ({TODAY}), verified "
            "against the official fxbgschools.us board roster, the "
            "Virginia Dept. of Elections certified results, Ballotpedia, "
            "and independent local news. This record has not been scored "
            "yet."
        ),
        "photo": None,
        "website": None,
        "sources": [
            "https://www.fxbgschools.us/school-board-home",
            "https://www.civicballot.com/virginia/elections/2026/2026-11-03-fredericksburg-school-division-member-school-board-at-large-special",
            "https://ballotpedia.org/Justin_Michael_Carter_(Fredericksburg_City_Public_Schools,_Member_at_Large,_Virginia,_candidate_2026)",
            "https://www.fredericksburgfreepress.com/2026/11/03/justin-carter-wins-at-large-fredericksburg-school-board-seat/",
            "https://www.fredericksburgfreepress.com/2026/09/08/qa-interview-with-justin-carter-at-large-candidate-for-fredericksburg-school-board/",
        ],
        "profile": {
            "religion": None,
            "net_worth": None,
            "background": (
                "Fredericksburg City School Board, At-Large. Won the Nov. 3, "
                "2026 special election to serve out the remainder of Jarvis "
                "E. Bailey's term (resigned July 2026), 73.5% of the vote. "
                "Fredericksburg native, James Monroe High School graduate, "
                "director of operations for a global transportation and "
                "fuel company, father of two children currently enrolled in "
                "city schools."
            ),
            "birthplace": None,
            "education": "James Monroe High School (Fredericksburg, VA)",
            "prev_election_opponent": "Stan Jones (write-in, did not qualify for the ballot)",
            "next_election_year": 2027,
            "next_election_contenders": [],
            "confidence": None,
            "confidence_note": (
                f"{TODAY} -- ADDED as roster scaffold: official board page "
                "(fxbgschools.us) + VA Dept. of Elections certified results "
                f"confirm he is seated. Unscored. {CID}."
            ),
            "last_refined": TODAY,
            "next_election_date": "2027-11-02",
            "next_election_type": "general",
        },
        "state": "VA",
        "footnotes": {},
        "answer_footnotes": {},
        "status": "active",
        "claims": [],
    }


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    d = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    cands = d["candidates"]

    existing = find_existing(cands)
    if existing is not None:
        print(f"SKIP: record already exists -- id {existing.get('id')}, "
              f"name {existing.get('name')!r}, slug {existing.get('slug')!r}. "
              "No-op (idempotent).")
        return

    new_id = next_id(cands)
    scores_template = mcfadden_scores_template(cands)
    record = build_record(new_id, scores_template)

    print(f"{'DRY-RUN: would add' if args.dry_run else 'ADDING'} record id "
          f"{new_id}: {record['name']} -- {record['office']}")
    print(json.dumps(record, indent=2, ensure_ascii=False))

    if args.dry_run:
        print("\nDry run only -- no file written.")
        return

    cands.append(record)
    DATA_PATH.write_text(
        json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nWrote {DATA_PATH} -- candidates count now {len(cands)}.")


if __name__ == "__main__":
    main()
