#!/usr/bin/env python3
"""test-select-scorecard-batch.py — regression guard for select-scorecard-batch.py ordering.

CID MBP-1202-CITSEL. First pass fixed the alphabetical-tiebreak bug (both VA-sheriff
batches on 2026-12-01). The follow-up pass found the deeper cause -- MBP-1201-MILL-W1
banked 557 chamber-roster/sheriff-directory URLs straight into `profile.campaign_website`
-- and moved classification into scorecard_source_kind.py (tested separately in
test-scorecard-source-kind.py). This suite now covers what's specific to the SELECTOR:
yield_tier()'s wiring to the shared classifier, rank()'s grind_strikes-first/civic-impact
ordering (unchanged, NOT touched by either pass), and the full select() pass proving the
2026-12-02 unification -- website-having and site-less candidates are now ONE sorted pool,
so a legislator who merely needs a discovery query (SOURCE_TIER "none") ranks ahead of a
sheriff whose only page is a confirmed-empty office directory entry, which itself still
ranks ahead of a page shared verbatim across dozens of people (roster_only, worst).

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
       confidence=None, scores=None, status="active", office="Test Office", name=None):
    return {
        "slug": slug, "state": state, "status": status, "website": website,
        "office": office, "level": "state", "party": "Unknown",
        "name": name or slug.replace("-", " ").title(),
        "profile": {"campaign_website": campaign_website, "grind_strikes": strikes,
                    "confidence": confidence},
        "scores": scores or {"public_justice": [None, None]},
    }


def main():
    sel = load_module()

    # ---- 1. yield_tier() is correctly wired to the shared classifier ---------------
    good = mk("good", campaign_website="https://www.votemarcellusharris.com/about-the-candidate/")
    roster = mk("roster", campaign_website="https://ballotpedia.org/Minnesota_State_Senate")
    sheriff = mk("sheriff", office="Sheriff (sitting)",
                 campaign_website="https://vasheriff.org/va-sheriffs-directory/x/")
    nothing_on_file = mk("nothing_on_file")  # no website, no campaign_website
    gov_fallback = mk("gov_fallback", website="https://mgaleg.maryland.gov/x")
    check("yield_tier: real campaign site beats a roster page",
          sel.yield_tier(good) < sel.yield_tier(roster))
    check("yield_tier: sheriff office page beats a shared roster page",
          sel.yield_tier(sheriff) < sel.yield_tier(roster))
    check("yield_tier: nothing-on-file (discovery opportunity) beats a sheriff office page",
          sel.yield_tier(nothing_on_file) < sel.yield_tier(sheriff),
          f"nothing_on_file={sel.yield_tier(nothing_on_file)} sheriff={sel.yield_tier(sheriff)}")
    check("yield_tier: nothing-on-file beats a shared roster page",
          sel.yield_tier(nothing_on_file) < sel.yield_tier(roster))
    check("yield_tier: falls back to `website` when campaign_website is empty",
          sel.yield_tier(gov_fallback) == sel.yield_tier(mk("gb2", website="https://nebraskalegislature.gov")))

    # ---- 2. rank(): grind_strikes is still the dominant key (untouched by either pass) --
    fresh_roster = mk("fresh_roster", strikes=0,
                       campaign_website="https://ballotpedia.org/Minnesota_State_Senate")
    struck_campaign = mk("struck_campaign", strikes=1,
                          campaign_website="https://www.votemarcellusharris.com/about-the-candidate/")
    check("rank(): strikes=0 always sorts ahead of strikes=1, regardless of source quality",
          sel.rank(fresh_roster) < sel.rank(struck_campaign),
          f"rank(fresh_roster)={sel.rank(fresh_roster)} rank(struck_campaign)={sel.rank(struck_campaign)}")

    # ---- 3. Full select() pass: website-less and website-having are now ONE pool -----
    pool_src = [
        mk("z-sheriff-1", state="VA", office="Sheriff (sitting)",
           campaign_website="https://vasheriff.org/va-sheriffs-directory/z/"),
        mk("a-sheriff-2", state="VA", office="Sheriff (sitting)",
           campaign_website="https://vasheriff.org/va-sheriffs-directory/a/"),
        mk("md-roster-1", state="MD", campaign_website="https://ballotpedia.org/Maryland_State_Senate"),
        mk("real-campaign-site", state="VA", name="Marcellus L. Harris III",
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
    # exactly the size of the unscored pool (7) -- large enough that every eligible record
    # is returned, small enough that the deepen branch (len(pool) < N) never fires, so this
    # test observes ONLY the unified unscored-pool ordering it's checking.
    with tempfile.TemporaryDirectory() as td:
        datadir = os.path.join(td, "data")
        os.makedirs(datadir)
        json.dump({"candidates": pool_src}, open(os.path.join(datadir, "scorecard.json"), "w"))
        cwd = os.getcwd()
        os.chdir(td)
        try:
            # N and OUT are parsed from sys.argv at MODULE LOAD TIME, not inside main() --
            # setting sys.argv here is too late. Patch the already-bound module globals
            # directly instead; main() reads data/scorecard.json relative to cwd.
            out_path = os.path.join(td, "batch-out.json")
            sel.N = 7
            sel.OUT = out_path
            sel.main()
            batch = json.load(open(out_path))
        finally:
            os.chdir(cwd)

    slugs = [c["slug"] for c in batch]
    check("select(): 3-struck, evidence-scored, and withdrawn records still excluded",
          all(s not in slugs for s in ("three-strikes-out", "already-evidence-scored",
                                        "withdrawn-candidate")),
          f"batch slugs: {slugs}")
    check("select(): a website-less record is now INCLUDED (the 2026-12-02 unification --"
          " it used to be excluded from the primary pool entirely on a night the "
          "website-having pool didn't run dry)",
          "no-website-at-all" in slugs, f"batch slugs: {slugs}")
    check("select(): real campaign site and questionnaire source rank ahead of any VA sheriff",
          slugs.index("real-campaign-site") < slugs.index("z-sheriff-1")
          and slugs.index("questionnaire-candidate") < slugs.index("a-sheriff-2"),
          f"batch slugs: {slugs}")
    check("select(): individual Ballotpedia bio ranks ahead of the MD chamber-roster page",
          slugs.index("ballotpedia-person") < slugs.index("md-roster-1"),
          f"batch slugs: {slugs}")
    check("select(): a nothing-on-file record (discovery opportunity) ranks AHEAD of both VA "
          "sheriffs (confirmed-empty office pages) -- the specific ordering Max asked for",
          slugs.index("no-website-at-all") < slugs.index("a-sheriff-2")
          and slugs.index("no-website-at-all") < slugs.index("z-sheriff-1"),
          f"batch slugs: {slugs}")
    check("select(): VA sheriff office pages still rank ahead of the MD shared roster page",
          slugs.index("z-sheriff-1") < slugs.index("md-roster-1"),
          f"batch slugs: {slugs}")
    check("select(): alphabetical slug is a stable tiebreak among same-tier VA sheriffs",
          slugs.index("a-sheriff-2") < slugs.index("z-sheriff-1"),
          f"batch slugs: {slugs}")
    check("select(): batch dict carries `sources` through for the extractor to fetch "
          "relocated questionnaire/VPAP/news URLs",
          all("sources" in c for c in batch), f"batch[0] keys: {list(batch[0].keys())}")

    # ---- 4. 2026-12-07 (MBP-1207-CITIZEN): best source on file wins; local .gov bios sink --
    in_sources = mk("campaign-in-sources", name="Anthony Bonna")
    in_sources["sources"] = ["https://www.tcpalm.com/story/news/x", "https://www.anthonybonna.com/issues"]
    check("yield_tier: a campaign site listed only in `sources` counts as tier 0",
          sel.yield_tier(in_sources) == 0, f"tier={sel.yield_tier(in_sources)}")
    county_bio = mk("county-bio", name="Tyrone E. Nelson", website="https://henrico.gov/supervisors/varina-district")
    county_bio["level"] = "local"
    check("yield_tier: a LOCAL official whose best page is a county .gov bio ranks behind "
          "a nothing-on-file legislator (0 cells from ~60 such bios, Dec 2-7)",
          sel.yield_tier(county_bio) > sel.yield_tier(nothing_on_file),
          f"county_bio={sel.yield_tier(county_bio)} nothing={sel.yield_tier(nothing_on_file)}")
    state_bio = mk("state-bio", website="https://mgaleg.maryland.gov/x")
    check("yield_tier: a STATE legislature bio keeps its tier (the demotion is local-only)",
          sel.yield_tier(state_bio) < sel.yield_tier(nothing_on_file))
    ls_only = mk("legiscan-only", name="Karen Lewis Young")
    ls_only["sources"] = ["https://legiscan.com/MD/people/karen-lewis-young"]
    check("yield_tier: a LegiScan URL alone does not lift the tier (key expired 2026-08-29)",
          sel.yield_tier(ls_only) == sel.yield_tier(nothing_on_file))

    print(f"\n{len(PASSES)} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
