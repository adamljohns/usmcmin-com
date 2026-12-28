#!/usr/bin/env python3
"""select-scorecard-batch.py — pick the next batch for the local grind.

Civic twin of select-enrichment-batch.js. Chooses ACTIVE, not-yet-evidence-scored
candidates that have a fetchable source (own website or campaign site — the extractor
also tries Ballotpedia), prioritized by civic impact: Virginia/DMV first, then large
swing-state legislatures (the ~7k-record frontier), then everyone else.

Usage: select-scorecard-batch.py [N] [OUT.json]
"""
import json, sys

from scorecard_source_kind import SOURCE_TIER, source_kind

import scorecard_store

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


# 2026-12-02 (CID MBP-1202-CITSEL): `campaign_website` is whatever URL got banked at seed or
# discovery time -- it is NOT always an actual campaign site. The 2026-12-01 00:00/06:00 rounds
# spent both 20-candidate batches on Virginia sheriffs because every one of them carries a
# `campaign_website` (so the old yield_tier put them ALL at tier 0, tied with real campaign
# sites) and the alphabetical tiebreak then picked off vasheriff.org entries A-to-D. The
# follow-up pass found the deeper cause (MBP-1201-MILL-W1 banked 557 roster/office pages into
# that field) and moved the classifier into scorecard_source_kind.py, reused here, in
# local-source-discover.py's looks_thin(), and in refine-records.py's write guard.
def yield_tier(c):
    """Score-likelihood first: a candidate with a real campaign/personal site or a
    questionnaire/voter-guide page yields verbatim evidence at several times the rate of a
    gov-bio-only legislator or a shared roster page, so work them first. See SOURCE_TIER in
    scorecard_source_kind.py for the full order, including WHY "nothing on file yet" (tier 3)
    now ranks ahead of a confirmed-empty sheriff/office page (tier 4) or shared roster page
    (tier 5, worst): a legislator who still NEEDS a discovery query is a better bet than one
    whose only page is already proven to carry zero policy text."""
    # 2026-12-07 (CID MBP-1207-CITIZEN): rank by the BEST source on file, not just the first
    # URL. The extractor reads website + campaign_website + every useful `sources` entry
    # (build_sources), but this used to look only at campaign_website-or-website. So a VA
    # county supervisor whose one URL is a county .gov bio (tier 2) outranked 107 federal and
    # state officials whose campaign site sits in `sources` (ranked as "none", tier 3).
    # LegiScan URLs are skipped: the LegiScan key has returned "GAITS Pro trial account has
    # expired" on every call since 2026-08-29, so a records page yields nothing until renewed.
    p = c.get("profile") or {}
    urls = [p.get("campaign_website"), c.get("website")] + list(c.get("sources") or [])
    urls = [u for u in urls if u and isinstance(u, str) and "legiscan.com" not in u]
    kinds = [source_kind(u, c.get("office"), c.get("name")) for u in urls] or ["none"]
    tier = min(SOURCE_TIER[k] for k in kinds)
    # A LOCAL official whose best page is a county/city .gov bio page is the Dec 2-7 zero-yield
    # batch: 0 cells from ~60 of them (loudoun.gov, fairfaxcounty.gov, henrico.gov, arlingtonva.us
    # bios carry committee lists and contact details, never a rubric position; arlingtonva.us is
    # not a .gov host, so it classifies as "news", the same tier). Rank them with the
    # confirmed-empty sheriff office pages until a vote-record source exists for them.
    if c.get("level") == "local" and tier == SOURCE_TIER["legislature_bio"]:
        tier = SOURCE_TIER["sheriff_office_page"]
    return tier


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
    C = scorecard_store.load('.')["candidates"]
    # 3 strikes = out of the rotation (until a new source class resets the game)
    #
    # 2026-12-02 (CID MBP-1202-CITSEL follow-up): website-having and site-less candidates
    # used to be two SEPARATE pools, website-having first, site-less only topped up "if
    # len(pool) < N". With 76 VA sheriffs (person-specific office page, but confirmed empty
    # of policy text) always satisfying `website(c)`, the website-having pool almost never
    # ran short, so site-less state legislators -- who actually stand a chance once a
    # discovery query finds their real site -- could starve indefinitely behind sheriffs
    # whose page is already known to be a dead end. ONE unified sort fixes it: yield_tier's
    # "none" (nothing on file) now ranks ahead of "sheriff_office_page"/"roster_only" (SOURCE_TIER
    # in scorecard_source_kind.py), so legislators needing one more discovery step come before
    # confirmed-empty office/roster pages without a separate pool-split needed at all.
    pool = [c for c in C if active(c) and not evid(c) and strikes(c) < 3]
    pool.sort(key=rank)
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
        # 2026-12-02 (CID MBP-1202-CITSEL follow-up): the data repair moved questionnaire/VPAP/
        # news URLs OUT of campaign_website (they are not the candidate's own site -- see
        # scorecard_source_kind.py) and into `sources`, so the extractor needs this list to
        # still be able to fetch them. build_sources() in local-politician-extract.py filters
        # it through the same classifier and only adds back the genuinely useful entries.
        "sources": c.get("sources") or [],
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
