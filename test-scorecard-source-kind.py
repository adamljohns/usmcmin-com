#!/usr/bin/env python3
"""test-scorecard-source-kind.py — regression guard for scorecard_source_kind.py.

CID MBP-1202-CITSEL (follow-up pass). This is the ONE classifier reused by the selector,
local-source-discover.py's looks_thin(), refine-records.py's write guard, and the one-off
data repair script — a bug here is a bug everywhere. Covers every URL shape actually found
in data/scorecard.json during the 2026-12-02 audit, including the two false-positive
regressions caught while building this (real campaign domains `tysonfornchouse.com` /
`mdjamesforsenate.com` misread as government bio pages; `fraserfor15.org/in-the-news`
misread as third-party news because it is the candidate's OWN branded domain).

    python3 test-scorecard-source-kind.py

Exit 0 = all pass. Exit 1 = at least one invariant broken (details printed).
"""
import sys

from scorecard_source_kind import (
    SOURCE_TIER, host_matches_name, is_gov_host, is_news_host, is_roster_or_office,
    source_kind,
)

FAILS, PASSES = [], []


def check(name, ok, detail=""):
    (PASSES if ok else FAILS).append(name)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))


def main():
    # ---- is_gov_host: HOST-based, not a substring scan ----------------------------
    check("is_gov_host: nebraskalegislature.gov is a gov host",
          is_gov_host("https://nebraskalegislature.gov"))
    check("is_gov_host: senate.ca.gov is a gov host", is_gov_host("https://www.senate.ca.gov/senators"))
    check("is_gov_host: mgaleg.maryland.gov is a gov host",
          is_gov_host("https://mgaleg.maryland.gov/mgawebsite/Members/Details/123"))
    check("is_gov_host: billstatus.ls.state.ms.us is a gov host (state. label)",
          is_gov_host("https://billstatus.ls.state.ms.us/members/house/cockerham.xml"))
    check("is_gov_host: REGRESSION -- tysonfornchouse.com is NOT a gov host",
          not is_gov_host("https://www.tysonfornchouse.com/issues"))
    check("is_gov_host: REGRESSION -- mdjamesforsenate.com is NOT a gov host",
          not is_gov_host("https://www.mdjamesforsenate.com"))
    check("is_gov_host: ilerforhouse.com is NOT a gov host", not is_gov_host("https://ilerforhouse.com"))

    # ---- is_news_host: known outlets only, by host -----------------------------------
    check("is_news_host: rhinotimes.com matches", is_news_host("https://www.rhinotimes.com/news/x"))
    check("is_news_host: REGRESSION -- fraserfor15.org/in-the-news is NOT a news host "
          "(candidate's own domain)", not is_news_host("https://www.fraserfor15.org/in-the-news"))
    check("is_news_host: REGRESSION -- marckorman.com/latest-news is NOT a news host",
          not is_news_host("https://www.marckorman.com/latest-news/community-leader-files-candidacy"))

    # ---- host_matches_name: the literal 'is this the candidate's own site' test ----
    check("host_matches_name: jarviscaldwell.com matches 'Jarvis Caldwell'",
          host_matches_name("https://www.jarviscaldwell.com", "Jarvis Caldwell"))
    check("host_matches_name: civoren.com/candidate/... does NOT match 'Cynthia L. Scott'",
          not host_matches_name("https://www.civoren.com/candidate/cynthia-l-scott-i9e4j",
                                 "Cynthia L. Scott"))
    check("host_matches_name: propublica.org does NOT match 'Jim Justice'",
          not host_matches_name("https://www.propublica.org/article/x", "Jim Justice"))
    check("host_matches_name: no name supplied -> True (absence of info is not a mismatch)",
          host_matches_name("https://www.anything.example", None))

    # ---- source_kind: every URL shape seen in production ---------------------------
    cases = [
        (None, None, None, "none"),
        ("https://ballotpedia.org/Minnesota_State_Senate", None, None, "roster_only"),
        ("https://ballotpedia.org/New_York_State_Senate", None, None, "roster_only"),  # 2-word state name
        ("https://ballotpedia.org/Maryland_House_of_Delegates", None, None, "roster_only"),
        ("https://www.senate.ca.gov/senators", None, None, "roster_only"),
        ("https://www.poliwave.com/us/live/midterms-2026/hawaii/state-house", None, None, "roster_only"),
        ("https://vasheriff.org/va-sheriffs-directory/caroline-county-c-scott-moser/",
         None, None, "sheriff_office_page"),
        ("https://www.hampton.gov/3317/About-the-Office", "Sheriff (sitting)", None, "sheriff_office_page"),
        ("https://www.fxbgadvance.com/p/questionnaire-andy-wolfenbarger", None, None, "questionnaire_or_guide"),
        ("https://www.vpap.org/candidates/440234/elections/", None, None, "questionnaire_or_guide"),
        ("https://ivoterguide.com/candidate/88494", None, None, "questionnaire_or_guide"),
        ("https://mgaleg.maryland.gov/mgawebsite/Members/Details/123", None, None, "legislature_bio"),
        ("https://ballotpedia.org/Melanie_Levin", None, None, "ballotpedia_person"),
        ("https://ballotpedia.org/Marcus_Evans_(Illinois)", None, None, "ballotpedia_person"),
        ("https://www.rhinotimes.com/news/hes-back-alan-branson-announces-candidacy",
         None, "Alan Branson", "news"),
        ("https://www.civoren.com/candidate/cynthia-l-scott-i9e4j", None, "Cynthia L. Scott", "news"),
        ("https://www.votemarcellusharris.com/about-the-candidate/", None, "Marcellus L. Harris III",
         "campaign_site"),
        ("https://www.tysonfornchouse.com/issues", None, "Steve Tyson", "campaign_site"),  # REGRESSION
        ("https://www.mdjamesforsenate.com", None, "Mary Dulany James", "campaign_site"),  # REGRESSION
        ("https://www.fraserfor15.org/in-the-news", None, "David Fraser-Hidalgo", "campaign_site"),  # REGRESSION
    ]
    for url, office, name, expect in cases:
        got = source_kind(url, office, name)
        check(f"source_kind({url!r}, office={office!r}, name={name!r}) == {expect!r}",
              got == expect, f"got {got!r}")

    # ---- SOURCE_TIER: the priority order Max asked for ------------------------------
    check("SOURCE_TIER: campaign_site and questionnaire_or_guide tie for best (0)",
          SOURCE_TIER["campaign_site"] == SOURCE_TIER["questionnaire_or_guide"] == 0)
    check("SOURCE_TIER: 'none' (undiscovered) ranks ahead of sheriff_office_page",
          SOURCE_TIER["none"] < SOURCE_TIER["sheriff_office_page"])
    check("SOURCE_TIER: sheriff_office_page ranks ahead of roster_only (worst)",
          SOURCE_TIER["sheriff_office_page"] < SOURCE_TIER["roster_only"])
    check("SOURCE_TIER: roster_only is the single worst tier",
          SOURCE_TIER["roster_only"] == max(SOURCE_TIER.values()))

    # ---- is_roster_or_office: exactly the two kinds the write-guard rejects --------
    check("is_roster_or_office: True for a chamber roster URL",
          is_roster_or_office("https://ballotpedia.org/Minnesota_State_Senate"))
    check("is_roster_or_office: True for a vasheriff.org directory entry",
          is_roster_or_office("https://vasheriff.org/va-sheriffs-directory/x/"))
    check("is_roster_or_office: False for a real campaign site",
          not is_roster_or_office("https://www.jarviscaldwell.com"))
    check("is_roster_or_office: False for a questionnaire (narrower than the data-repair set)",
          not is_roster_or_office("https://www.fxbgadvance.com/p/questionnaire-x"))

    # ---- claims[].kind own-record exclusion (2026-12-08, MBP-1208-WV-INFERRED) ------
    # NOTE: this is a DIFFERENT `kind` namespace than source_kind() above -- that one
    # classifies a URL (roster_only/news/campaign_site/...); this one classifies a
    # claims[] entry's evidentiary weight (record/party_platform/inferred). Added here
    # per Max's 2026-12-08 review because it is the file named "kind"; the primary,
    # fuller regression guard (synthetic candidate + the real 19 WV records) lives in
    # test-scorecard-invariants.py invariant #15 -- run that one for the authoritative
    # check. This is a light duplicate so running THIS file alone still catches the fault.
    import importlib.util
    import os as _os
    _repo = _os.path.dirname(_os.path.abspath(__file__))
    _spec = importlib.util.spec_from_file_location("genprof_src_kind_test", _os.path.join(_repo, "generate-profiles.py"))
    _genprof = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_genprof)
    _synthetic = {
        "name": "Test Candidate",
        "scores": {"self_defense": [True, True, True]},
        "claims": [
            {"category": "self_defense", "question_idx": 0, "kind": "record"},
            {"category": "self_defense", "question_idx": 1, "kind": "party_platform"},
            {"category": "self_defense", "question_idx": 2, "kind": "inferred"},
        ],
    }
    check("claims kind: documented_own_record_count excludes 'inferred' same as 'party_platform' (counts only 1 of 3)",
          _genprof.documented_own_record_count(_synthetic) == 1)

    print(f"\n{len(PASSES)} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
