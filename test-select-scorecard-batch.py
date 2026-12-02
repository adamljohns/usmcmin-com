#!/usr/bin/env python3
"""test-select-scorecard-batch.py — regression guard for select-scorecard-batch.py ordering.

CID MBP-1202-CITSEL (2026-12-02): the 2026-12-01 00:00/06:00 grind rounds scored nobody
because both 20-candidate batches were almost entirely Virginia sheriffs whose only source
(vasheriff.org directory entries) is confirmed site-nav chrome with zero policy text. The
old yield_tier() treated ANY populated `campaign_website` as tier 0 — including roster/
chamber pages shared across dozens of legislators and sheriff-association directory pages
— so real campaign sites, questionnaires, and individual Ballotpedia bios were never
actually prioritized ahead of them; the alphabetical tiebreak just picked off VA sheriffs
A-to-D.

This suite locks in: (1) source_kind() classifies each URL shape into the right bucket,
(2) yield_tier() ranks campaign/questionnaire sources ahead of individual bios ahead of
legislature bios ahead of sheriff/office pages ahead of shared roster pages, (3) the
existing grind_strikes-first, then-yield_tier, then-civic-impact-state, then-slug ordering
in rank() is unchanged and still the dominant key (we are NOT touching grind_strikes
rules), and (4) a full select() pass over a synthetic pool returns the right ordering with
nobody made ineligible by the reordering.

    python3 test-select-scorecard-batch.py

Exit 0 = all pass. Exit 1 = at least one invariant broken (details printed).
"""
import importlib.util
import json
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.abspath(__file__))
MODPATH = os.path.join(REPO, "select-scorecard-batch.py")
FAILS, PASSES = [], []


def check(name, ok, detail=""):
    (PASSES if ok else FAILS).append(name)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))


def load_module():
    spec = importlib.util.spec_from_file_location("select_scorecard_batch", MODPATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mk(slug, state="VA", website=None, campaign_website=None, strikes=0,
       confidence=None, scores=None, status="active", answered=None):
    return {
        "slug": slug, "state": state, "status": status, "website": website,
        "office": "Test Office", "level": "state", "party": "Unknown",
        "profile": {"campaign_website": campaign_website, "grind_strikes": strikes,
                    "confidence": confidence},
        "scores": scores or {"public_justice": [None, None]},
    }


def main():
    sel = load_module()

    # ---- 1. source_kind() classification -----------------------------------------
    cases = [
        (None, "none"),
        ("https://ballotpedia.org/Minnesota_State_Senate", "roster_only"),
        ("https://ballotpedia.org/Maryland_House_of_Delegates", "roster_only"),
        ("https://www.senate.ca.gov/senators", "roster_only"),
        ("https://www.poliwave.com/us/live/midterms-2026/hawaii/state-house", "roster_only"),
        ("https://vasheriff.org/va-sheriffs-directory/caroline-county-c-scott-moser/",
         "sheriff_office_page"),
        ("https://www.fxbgadvance.com/p/questionnaire-andy-wolfenbarger", "questionnaire_or_guide"),
        ("https://www.vpap.org/candidates/440234/elections/", "questionnaire_or_guide"),
        ("https://ballotpedia.org/Melanie_Levin", "ballotpedia_person"),
        ("https://ballotpedia.org/Marcus_Evans_(Illinois)", "ballotpedia_person"),
        ("https://mgaleg.maryland.gov/mgawebsite/Members/Details/123", "legislature_bio"),
        ("https://www.votemarcellusharris.com/about-the-candidate/", "campaign_site"),
    ]
    for url, expect in cases:
        got = sel.source_kind(url)
        check(f"source_kind({url!r}) == {expect!r}", got == expect, f"got {got!r}")

    # ---- 2. SOURCE_TIER ordering is the one Max asked for --------------------------
    order = ["questionnaire_or_guide", "campaign_site", "ballotpedia_person",
             "legislature_bio", "sheriff_office_page", "roster_only", "none"]
    tiers = [sel.SOURCE_TIER[k] for k in order]
    check("SOURCE_TIER: campaign/questionnaire tie for best (0)",
          sel.SOURCE_TIER["campaign_site"] == sel.SOURCE_TIER["questionnaire_or_guide"] == 0)
    check("SOURCE_TIER: strictly non-decreasing across the stated priority order",
          tiers == sorted(tiers), f"tiers={tiers}")
    check("SOURCE_TIER: roster_only is worse than sheriff_office_page",
          sel.SOURCE_TIER["roster_only"] > sel.SOURCE_TIER["sheriff_office_page"])
    check("SOURCE_TIER: sheriff_office_page is worse than legislature_bio",
          sel.SOURCE_TIER["sheriff_office_page"] > sel.SOURCE_TIER["legislature_bio"])

    # ---- 3. yield_tier() reads campaign_website first, falls back to website -------
    good = mk("good", campaign_website="https://www.votemarcellusharris.com/about-the-candidate/")
    roster = mk("roster", campaign_website="https://ballotpedia.org/Minnesota_State_Senate")
    sheriff = mk("sheriff", campaign_website="https://vasheriff.org/va-sheriffs-directory/x/")
    gov_fallback = mk("gov_fallback", website="https://mgaleg.maryland.gov/x")
    nonsite_fallback = mk("plain_fallback", website="https://example-campaign.com/issues")
    check("yield_tier: real campaign site beats a roster page",
          sel.yield_tier(good) < sel.yield_tier(roster))
    check("yield_tier: sheriff office page beats a shared roster page",
          sel.yield_tier(sheriff) < sel.yield_tier(roster))
    check("yield_tier: falls back to `website` when campaign_website is empty",
          sel.yield_tier(gov_fallback) == sel.SOURCE_TIER["legislature_bio"])
    check("yield_tier: a non-gov website-only record still beats a roster campaign_website",
          sel.yield_tier(nonsite_fallback) < sel.yield_tier(roster))

    # ---- 4. rank(): grind_strikes is still the dominant key (untouched rule) -------
    fresh_roster = mk("fresh_roster", strikes=0,
                       campaign_website="https://ballotpedia.org/Minnesota_State_Senate")
    struck_campaign = mk("struck_campaign", strikes=1,
                          campaign_website="https://www.votemarcellusharris.com/about-the-candidate/")
    check("rank(): strikes=0 always sorts ahead of strikes=1, regardless of source quality",
          sel.rank(fresh_roster) < sel.rank(struck_campaign),
          f"rank(fresh_roster)={sel.rank(fresh_roster)} rank(struck_campaign)={sel.rank(struck_campaign)}")

    # ---- 5. Full select() pass: synthetic pool, real main()-style filtering --------
    pool_src = [
        mk("z-sheriff-1", state="VA", campaign_website="https://vasheriff.org/va-sheriffs-directory/z/"),
        mk("a-sheriff-2", state="VA", campaign_website="https://vasheriff.org/va-sheriffs-directory/a/"),
        mk("md-roster-1", state="MD", campaign_website="https://ballotpedia.org/Maryland_State_Senate"),
        mk("real-campaign-site", state="VA",
           campaign_website="https://www.votemarcellusharris.com/about-the-candidate/"),
        mk("questionnaire-candidate", state="VA",
           campaign_website="https://www.fxbgadvance.com/p/questionnaire-someone"),
        mk("ballotpedia-person", state="DE", campaign_website="https://ballotpedia.org/Melanie_Levin"),
        mk("no-website-at-all", state="VA", campaign_website=None, website=None),
        mk("three-strikes-out", state="VA", strikes=3,
           campaign_website="https://www.votemarcellusharris.com/about-the-candidate/"),
        mk("already-evidence-scored", state="VA", confidence="evidence_reviewed",
           campaign_website="https://www.votemarcellusharris.com/about-the-candidate/"),
        mk("withdrawn-candidate", state="VA", status="withdrew",
           campaign_website="https://www.votemarcellusharris.com/about-the-candidate/"),
    ]
    with tempfile.TemporaryDirectory() as td:
        datadir = os.path.join(td, "data")
        os.makedirs(datadir)
        json.dump({"candidates": pool_src}, open(os.path.join(datadir, "scorecard.json"), "w"))
        cwd = os.getcwd()
        os.chdir(td)
        try:
            # N and OUT are parsed from sys.argv at MODULE LOAD TIME, not inside main() —
            # setting sys.argv here is too late. Patch the already-bound module globals
            # directly instead; main() reads data/scorecard.json relative to cwd.
            # N == the exact size of the unscored+website-having pool (6) so the
            # nosite-topup / deepen-tier branches (exercised separately, by design, in
            # the real grind and out of scope for this ordering test) never fire —
            # every record here is ranked and returned by the SAME selection path.
            out_path = os.path.join(td, "batch-out.json")
            sel.N = 6
            sel.OUT = out_path
            sel.main()
            batch = json.load(open(out_path))
        finally:
            os.chdir(cwd)

    slugs = [c["slug"] for c in batch]
    check("select(): website-less, 3-struck, evidence-scored, and withdrawn records excluded",
          all(s not in slugs for s in ("no-website-at-all", "three-strikes-out",
                                        "already-evidence-scored", "withdrawn-candidate")),
          f"batch slugs: {slugs}")
    check("select(): real campaign site and questionnaire source rank ahead of any VA sheriff",
          slugs.index("real-campaign-site") < slugs.index("z-sheriff-1")
          and slugs.index("questionnaire-candidate") < slugs.index("a-sheriff-2"),
          f"batch slugs: {slugs}")
    check("select(): individual Ballotpedia bio ranks ahead of the MD chamber-roster page",
          slugs.index("ballotpedia-person") < slugs.index("md-roster-1"),
          f"batch slugs: {slugs}")
    check("select(): VA sheriff office pages still rank ahead of the MD shared roster page "
          "(civic-impact state order preserved for tied source tiers)",
          slugs.index("z-sheriff-1") < slugs.index("md-roster-1"),
          f"batch slugs: {slugs}")
    check("select(): alphabetical slug is a stable tiebreak among same-tier VA sheriffs",
          slugs.index("a-sheriff-2") < slugs.index("z-sheriff-1"),
          f"batch slugs: {slugs}")

    print(f"\n{len(PASSES)} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
