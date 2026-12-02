#!/usr/bin/env python3
"""scorecard_source_kind.py — single source of truth for classifying a candidate source
URL by how likely it is to carry a quotable, person-specific political position.

CID MBP-1202-CITSEL. First pass (ordering fix) duplicated this logic once inside
select-scorecard-batch.py's yield_tier(). The follow-up found the deeper cause: the
2026-12-01 MBP-1201-MILL-W1 night-mill pass banked chamber-roster and sheriff-association
pages directly into `profile.campaign_website` for 557 records (443 ballotpedia.org
"<State>_State_Senate"-style chamber pages, 28 "senate.ca.gov/senators", 76 vasheriff.org
directory entries, plus some real campaign sites and news/questionnaire pages mixed in).
That field is displayed to the public as "Campaign Website" (generate-profiles.py) and
read by local-source-discover.py's looks_thin() as "this candidate already has a real
site — skip discovery." Both were wrong for the roster/office rows. ONE classifier, reused
everywhere a source URL needs to be judged: the selector's priority order, the discovery
script's thin-check, the merge/apply engine's write guard, and the one-off repair script
that pulled the pollution back out.

Regex note (2026-12-02 fix): the original is_gov_host check was a bare substring test for
"house." / "senate." anywhere in the URL, which matched real campaign domains like
tysonfornchouse.com and mdjamesforsenate.com as "legislature bio" pages. This version
checks the actual HOST label, not an arbitrary substring.
"""
import re
from urllib.parse import urlparse

GOV_LABELS = {"senate", "house", "legis", "legislature", "assembly", "capitol", "mgaleg", "state"}


def is_gov_host(url):
    """True only when the URL's HOST is itself a government/legislature domain (ends in
    .gov, or has a label like `senate`/`house`/`legis`/`state` as a whole dot-segment) --
    never a substring match against the full URL, which falsely flags campaign domains
    like `tysonfornchouse.com` or `mdjamesforsenate.com`."""
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    if not host:
        return False
    if host.endswith(".gov"):
        return True
    labels = host.split(".")
    return any(lbl in GOV_LABELS for lbl in labels)


# Chamber-wide roster/directory pages: the IDENTICAL URL is banked on dozens of different
# legislators (a "<State>_State_Senate" Ballotpedia page, a bare "/senators" roster), so it
# is structurally incapable of carrying any one person's words. Bounded to 0-2 leading
# hyphen/underscore-joined words before the chamber phrase (covers one- and two-word state
# names: "Minnesota_State_Senate", "New_York_State_Senate") so it does NOT match an
# unrelated multi-word slug like a news headline ending "...-announces-candidacy-for-nc-
# state-house" (8+ words before "state-house" -- correctly falls through to the news/
# name-mismatch checks below instead).
ROSTER_URL = re.compile(
    r"/(?:[A-Za-z]+[-_]){0,2}(?:"
    r"State[-_]Senate|State[-_]House|State[-_]Assembly|State[-_]Legislature|"
    r"General[-_]Assembly|House[-_]of[-_]Representatives|House[-_]of[-_]Delegates"
    r")$|/senators/?$|/representatives/?$|/members/?$",
    re.I,
)
# Association/office directory entries: unique URL per person, but the page itself is pure
# site-nav chrome by design (verified on vasheriff.org — About/Board/Resources/Donate, zero
# policy text). A county sheriff's OWN .gov page is the same animal; that one needs the
# `office` hint below since the URL alone (e.g. "hampton.gov/3317/About-the-Office") carries
# no "sheriff" token.
OFFICE_DIRECTORY = re.compile(r"vasheriff\.org|sheriff.{0,30}directory|-directory/", re.I)
QUESTIONNAIRE_OR_GUIDE = re.compile(
    r"questionnaire|voter[-_]?guide|vote411|lwv\.|leagueofwomenvoters|vpap\.org", re.I
)
# Third-party news coverage ABOUT the candidate -- never the candidate's own site, even
# when it's the only source on file. Checked by HOST, not a path substring: an early draft
# matched any URL containing "in-the-news" or "latest-news" anywhere, which flagged
# fraserfor15.org/in-the-news and marckorman.com/latest-news/... as third-party news even
# though both hosts are the candidate's OWN branded campaign domain.
NEWS_HOSTS = re.compile(
    r"rhinotimes\.com|washingtonpost\.com|nytimes\.com|npr\.org|apnews\.com|vpm\.org|"
    r"freelancestar\.com|fredericksburg\.com|wtop\.com|axios\.com|politico\.com|"
    r"clevelandjewishnews\.com", re.I
)


def is_news_host(url):
    """True only when the URL's HOST is a known third-party news outlet."""
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    return bool(host) and bool(NEWS_HOSTS.search(host))


def name_tokens_for_match(name):
    """3+ letter tokens from a person's name, minus suffixes -- same spirit as
    local-source-discover.py's surname_toks(), used here to test whether a URL's HOST
    plausibly belongs to that person at all."""
    bad = {"jr", "sr", "ii", "iii", "iv", "dr"}
    return [t.lower() for t in re.findall(r"[A-Za-z]{3,}", name or "") if t.lower() not in bad]


def host_matches_name(url, name):
    """True when the URL's host contains a token of the candidate's own name (or no name
    was supplied to check against -- absence of information is not evidence of mismatch).
    False means this page's host carries nobody's name but a third party's -- a news outlet,
    a generic voter-info aggregator (civoren.com, atlantanewsfirst.com, flatheadbeacon.com),
    anything that is reporting ON the candidate rather than being run BY them."""
    if not name:
        return True
    try:
        host = urlparse(url).netloc.lower().replace("www.", "").replace("-", "").replace(".", "")
    except Exception:
        return True
    toks = name_tokens_for_match(name)
    return any(t in host for t in toks) if toks else True


def source_kind(url, office=None, name=None):
    """Classify one URL by how likely it is to carry a quotable, person-specific position
    -- without fetching it. `office` is an optional hint (e.g. "Sheriff (sitting)") used
    only to catch a county sheriff's own .gov page, which the URL text alone never names.
    `name` is an optional hint used to catch a generic third-party page (news coverage, a
    voter-info aggregator) whose HOST carries nobody's name but a reporter's or a site
    operator's -- the literal test Max asked for: "is not that person's own campaign site."
    Both hints are optional and safe to omit; omitting `name` just means this last check is
    skipped (never a false demotion for lack of information).

    Buckets, best to worst for evidence yield:
      campaign_site / questionnaire_or_guide  -- the candidate's own site, or a
          questionnaire/voter-guide page that quotes them directly.
      ballotpedia_person   -- an individual Ballotpedia bio (not a chamber roster).
      legislature_bio / news -- a government bio page or third-party coverage; occasionally
          quotable, usually not, but still person-specific.
      none                 -- nothing on file yet; a real discovery opportunity.
      sheriff_office_page  -- person-specific URL, verified policy-free by design.
      roster_only          -- worst: the identical URL is shared across many people.
    """
    if not url:
        return "none"
    if ROSTER_URL.search(url):
        return "roster_only"
    if OFFICE_DIRECTORY.search(url):
        return "sheriff_office_page"
    if office and re.search(r"sheriff", office, re.I):
        # A sitting/retired sheriff's on-file URL is their department's page far more often
        # than it is a personal campaign site, and that department page is NOT always on a
        # .gov host -- VA county sheriffs alone turned up co.prince-edward.va.us,
        # chesapeakesheriff.com, vbsheriff.com, sheriffsoffice.org, and even a department
        # Facebook page. When a name is available, "the host doesn't carry this person's
        # name" is a far more reliable signal than "is it a .gov" -- a real personal
        # campaign site (e.g. "electjoebaronforsheriff.com") WOULD carry their name, so
        # this correctly falls through to the normal checks for that case. With no name to
        # check, fall back to the narrower is_gov_host-only test.
        if name:
            if not host_matches_name(url, name):
                return "sheriff_office_page"
        elif is_gov_host(url):
            return "sheriff_office_page"
    if QUESTIONNAIRE_OR_GUIDE.search(url):
        return "questionnaire_or_guide"
    if is_gov_host(url):
        return "legislature_bio"
    if "ballotpedia.org" in url.lower():
        return "ballotpedia_person"
    if is_news_host(url):
        return "news"
    if not host_matches_name(url, name):
        return "news"  # third-party host with no trace of the candidate's own name
    return "campaign_site"


SOURCE_TIER = {
    "questionnaire_or_guide": 0,
    "campaign_site": 0,
    "ballotpedia_person": 1,
    "legislature_bio": 2,
    "news": 2,
    "none": 3,              # nothing on file -- worth a discovery query, ranks ahead of...
    "sheriff_office_page": 4,   # ...a confirmed-empty office/association page, which ranks ahead of...
    "roster_only": 5,       # ...a page shared verbatim across many different people (worst).
}

# Kinds that are NOT the candidate's own site -- never display these as "Campaign Website"
# and never let the merge/apply engine write one of these into profile.campaign_website.
NOT_OWN_SITE = ("roster_only", "sheriff_office_page")
# Broader set used by the one-off data repair: also pulls questionnaire/voter-guide and
# news pages out of campaign_website (third-party pages ABOUT the candidate, not run by
# them), while leaving real campaign sites, individual Ballotpedia bios, and government
# bio pages alone.
NOT_CANDIDATES_OWN_PAGE = ("roster_only", "sheriff_office_page", "questionnaire_or_guide", "news")


def is_roster_or_office(url, office=None):
    """True for the two kinds the standing write-guard (refine-records.py) rejects."""
    return source_kind(url, office) in NOT_OWN_SITE
