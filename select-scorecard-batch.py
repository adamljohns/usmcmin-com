#!/usr/bin/env python3
"""select-scorecard-batch.py — pick the next batch for the local grind.

Civic twin of select-enrichment-batch.js. Chooses ACTIVE, not-yet-evidence-scored
candidates that have a fetchable source (own website or campaign site — the extractor
also tries Ballotpedia), prioritized by civic impact: Virginia/DMV first, then large
swing-state legislatures (the ~7k-record frontier), then everyone else.

Usage: select-scorecard-batch.py [N] [OUT.json]
"""
import json, re, sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/scorecard-local-batch.json"

# Impact order: home turf + battlegrounds first; New-England citizen-legislatures last.
HIGH = ["VA", "MD", "DC", "TX", "FL", "GA", "NC", "PA", "AZ", "WI", "MI", "OH", "NV", "MN"]
DEFER = ["NH", "MA", "CT", "ME", "VT", "RI"]


def evid(c):
    return ((c.get("profile", {}) or {}).get("confidence", "") or "").startswith("evidence")


def active(c):
    return (c.get("status") or "active") not in ("lost", "former", "deceased", "withdrew", "not_running")


def website(c):
    return c.get("website") or (c.get("profile") or {}).get("campaign_website")


def strikes(c):
    try:
        return int((c.get("profile") or {}).get("grind_strikes") or 0)
    except (TypeError, ValueError):
        return 0


GOV_SITE = re.compile(r"\.gov|legis|assembly|senate\.|house\.|mgaleg|capitol|\.state\.", re.I)

# 2026-12-02 (CID MBP-1202-CITSEL): `campaign_website` is whatever URL got banked at seed or
# discovery time -- it is NOT always an actual campaign site. The 2026-12-01 00:00/06:00 rounds
# spent both 20-candidate batches on Virginia sheriffs because every one of them carries a
# `campaign_website` (so the old yield_tier put them ALL at tier 0, tied with real campaign
# sites) and the alphabetical tiebreak then picked off vasheriff.org entries A-to-D. A fetched
# sample (caroline-county-c-scott-moser) is confirmed 100% site-nav chrome -- About / Board of
# Directors / Resources / Donate -- with zero policy text; it cannot yield evidence by design,
# not by bad luck. The 443 ballotpedia.org "<State>_State_Senate" pages and 28
# "senate.ca.gov/senators" pages in the pool are worse: the SAME chamber-roster URL is banked on
# dozens of different legislators, so it is structurally incapable of carrying any one person's
# words. Classify the actual URL instead of trusting which field it happens to sit in.
ROSTER_URL = re.compile(
    r"state[-_ ]?senate$|state[-_ ]?house$|state[-_ ]?assembly$|state[-_ ]?legislature$|"
    r"general[-_ ]?assembly$|house[-_ ]?of[-_ ]?representatives$|house[-_ ]?of[-_ ]?delegates$|"
    r"/senators/?$|/representatives/?$|/members/?$",
    re.I,
)
OFFICE_DIRECTORY = re.compile(r"vasheriff\.org|sheriff.{0,30}directory|-directory/", re.I)
QUESTIONNAIRE_OR_GUIDE = re.compile(
    r"questionnaire|voter[-_]?guide|vote411|lwv\.|leagueofwomenvoters|vpap\.org", re.I
)


def source_kind(url):
    """Classify one URL by how likely it is to carry a quotable, person-specific position --
    without fetching it (the selector never fetches). Five buckets:
    campaign_site / questionnaire_or_guide (best) > ballotpedia_person > legislature_bio >
    sheriff_office_page > roster_only (worst -- a page shared verbatim across many people)."""
    if not url:
        return "none"
    if ROSTER_URL.search(url):
        return "roster_only"
    if OFFICE_DIRECTORY.search(url):
        return "sheriff_office_page"
    if QUESTIONNAIRE_OR_GUIDE.search(url):
        return "questionnaire_or_guide"
    if GOV_SITE.search(url):
        return "legislature_bio"
    if "ballotpedia.org" in url.lower():
        return "ballotpedia_person"
    return "campaign_site"


SOURCE_TIER = {
    "questionnaire_or_guide": 0,
    "campaign_site": 0,
    "ballotpedia_person": 1,
    "legislature_bio": 2,
    "sheriff_office_page": 3,
    "roster_only": 4,
    "none": 5,
}


def yield_tier(c):
    """Score-likelihood first: a candidate with a real campaign/personal site or a
    questionnaire/voter-guide page yields verbatim evidence at several times the rate of a
    gov-bio-only legislator or a shared roster page, so work them first. See SOURCE_TIER:
    0 = campaign site or questionnaire/voter guide · 1 = individual ballotpedia bio ·
    2 = legislature/gov bio (needs discovery) · 3 = sheriff/office directory entry
    (person-specific URL, verified policy-free) · 4 = roster/chamber page shared across
    many people (structurally can never be person-specific)."""
    camp = (c.get("profile") or {}).get("campaign_website")
    if camp:
        return SOURCE_TIER[source_kind(camp)]
    w = c.get("website") or ""
    if not w:
        return SOURCE_TIER["none"]
    return SOURCE_TIER[source_kind(w)]


def rank(c):
    # Fewest grind strikes FIRST — a candidate the grind already struck out on drops behind
    # every fresh candidate, so the pool head can't clog with permanent no-source strikeouts
    # (the Aug-7 hamster wheel: the same 20 MD delegates re-ground every round forever).
    # Then YIELD tier, then civic-impact state order.
    st = c.get("state") or "ZZ"
    tier = 0 if st in HIGH else (2 if st in DEFER else 1)
    hi = HIGH.index(st) if st in HIGH else 99
    return (strikes(c), yield_tier(c), tier, hi, st, c.get("slug") or "")


def main():
    C = json.load(open("data/scorecard.json"))["candidates"]
    # 3 strikes = out of the rotation (until a new source class resets the game)
    pool = [c for c in C if active(c) and not evid(c) and website(c) and strikes(c) < 3]
    pool.sort(key=rank)
    # 2026-09-30: the website pool ran dry (all 422 struck out) while 598 active, unscored,
    # SITE-LESS candidates were never selected -- so the Brave discovery step that exists to
    # find their sites never ran on them, and the grind idled for days. Top the batch up with
    # them. The extractor also tries Ballotpedia by name; the verbatim gate still decides what
    # scores, and the 3-strike rule still retires the ones nothing can be found for.
    if len(pool) < N:
        nosite = [c for c in C if active(c) and not evid(c) and not website(c) and strikes(c) < 3]
        nosite.sort(key=rank)
        pool += nosite
    # 2026-11-06 (Principal: "have local models work till the scorecard is done"): when the
    # unscored pool is dry, DEEPEN. ~2,500 evidence-scored records (curated / state / local /
    # federal) have a fetchable site but have never been through the local grind — avg 16 blank
    # sub-cells each. The batch carries `answered` so the extractor asks ONLY about blank
    # questions and the merge can never overwrite a curated or vote-derived cell. One pass each:
    # the merge stamps grind_attempted, which drops the record out of this pool for good.
    mode = "unscored"
    if len(pool) < N:
        def blanks(c):
            return sum(1 for v in (c.get("scores") or {}).values() if isinstance(v, list)
                       for x in v if x is None)

        def passed(c):
            p = c.get("profile") or {}
            return bool(p.get("grind_attempted")) or "Local-grind" in str(p.get("confidence_note") or "")

        deep = [c for c in C if active(c) and evid(c) and website(c) and not passed(c)
                and strikes(c) < 3 and blanks(c) > 0]
        # campaign/personal sites first (several times the verbatim-evidence yield of a gov bio),
        # then most blanks, then the civic-impact state order.
        deep.sort(key=lambda c: (yield_tier(c), -blanks(c)) + rank(c)[2:])
        if deep:
            mode = "deepen" if not pool else "unscored+deepen"
            # Interleave: unscored retries yield rarely (they struck out before), deepen records
            # have known-good sites. Half the batch each so a 473-deep bench can't starve the
            # deepen tier for a day of zero-yield rounds.
            if pool:
                pool = pool[:max(1, N // 2)] + deep
            else:
                pool = deep
        else:
            pool = pool

    def answered(c):
        return [f"{cat}:{qi}" for cat, v in (c.get("scores") or {}).items() if isinstance(v, list)
                for qi, x in enumerate(v) if x is not None]

    batch = [{
        "slug": c["slug"], "name": c.get("name"), "state": c.get("state"),
        "level": c.get("level"), "party": c.get("party"), "office": c.get("office"),
        "website": c.get("website"),
        "campaign_website": (c.get("profile") or {}).get("campaign_website"),
        "records_website": (c.get("profile") or {}).get("records_website"),
        "grind_strikes": strikes(c),
        # carried so a discovery-only bank can RE-STATE the existing confidence verbatim.
        # refine-records stamps evidence_<tier> on any record whose profile arrives WITHOUT a
        # confidence key — which would falsely mark an unscored candidate "evidence-reviewed".
        "confidence": (c.get("profile") or {}).get("confidence"),
        # cells already holding a verdict — the extractor skips these questions entirely.
        "answered": answered(c),
    } for c in pool[:N]]
    json.dump(batch, open(OUT, "w"), indent=1)
    print(f"selected {len(batch)} of {len(pool)} eligible (mode={mode}; unscored fetchable first, "
          f"then site-less for discovery, then deepen never-ground evidence records) -> {OUT}")
    # eligible-with-website is the fetchable frontier; the website-less remainder waits on Brave discovery.


if __name__ == "__main__":
    main()
