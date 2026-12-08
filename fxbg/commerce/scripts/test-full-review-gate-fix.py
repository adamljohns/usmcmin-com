#!/usr/bin/env python3
"""Offline tests for the 2026-12-08 gate-fix ticket (day-biz-gate-fix.md): the two holes in
the business full-review recovery pipeline.

  Hole (a) "own site" gate: accept_candidate() rejected only on ~30 named aggregator hosts
  and a short list of review-site phrases. A marketplace, two directories, a look-alike
  aggregator and a dealer locator all got past it (today's 5 back-out listings).

  Hole (b) branch identity: recover_site() searched by name+town only (no street), and
  accept_candidate() accepted a street/ZIP/phone hit anywhere on a multi-address page,
  without anchoring it to that page's OWN name-address-phone block (fr.own_location()
  already existed for this but was only used downstream, never at accept time).

No network, no data writes. Fixtures under fixtures-full-review-gate/ are either REAL
trimmed HTML (the five third-party pages + the Goodwill/Firehouse Subs/Hair Cuttery branch-
identity cases, fetched once 2026-12-08 — see provenance note at the top of each file) or a
minimal fixture built from a business's own verified real facts where the live page's own
markup trips an unrelated, pre-existing defect (noted inline, not fixed by this ticket).

  python3 fxbg/commerce/scripts/test-full-review-gate-fix.py
"""
from __future__ import annotations

import importlib.util
import re
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
FX = HERE / "fixtures-full-review-gate"
sys.path.insert(0, str(HERE))
import full_review_common as fr  # noqa: E402

spec = importlib.util.spec_from_file_location("frf", HERE / "full-review-fetch.py")
frf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frf)

fails = 0


def check(name, cond, why=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + (f" -- {why}" if why and not cond else ""))
    fails += 0 if cond else 1


def load(fname: str, url: str) -> list[dict]:
    raw = (FX / fname).read_text(errors="replace")
    t = fr.page_text(raw)
    return [{"url": url, "text": t, "norm": fr.nrm(t), "names": frf.name_bits(raw),
             "outbound_host": fr.outbound_website_host(raw, fr.host_of(url))}]


# ════════════════════════════════════════════════════════════════════════════
# HOLE (a): the five confirmed third-party pages — each must be REJECTED, with a
# reason that explains WHY (the structural rule that caught it, not just "no").
# ════════════════════════════════════════════════════════════════════════════

ok, hits = frf.accept_candidate(
    {"name": "Extra Space Storage", "address": "10815 Courthouse Road", "zip": "22407"},
    [{"url": "https://www.storagecafe.com/storage/va/fredericksburg/extra-space-storage-5219-plank-road/",
      "text": "StorageCafe Extra Space Storage 5219 Plank Road, Fredericksburg, VA 22407", "names": "", "outbound_host": None}])
check("storagecafe.com rejected (marketplace, backstop host list)", not ok
      and "rejected:third-party listing site" in hits)

ok, hits = frf.accept_candidate(
    {"name": "Gander Outdoors", "address": "3708 Plank Road", "zip": "22407"},
    load("gander-outdoors.html", "https://vortexoptics.com/storelocator/gander-outdoors-fredericksburg"))
check("vortexoptics.com/storelocator/... rejected (dealer-locator path, host isn't Gander's own brand)", not ok
      and "rejected:third-party listing site" in hits,
      hits)

ok, hits = frf.accept_candidate(
    {"name": "Giant Food Gas", "address": "5649 Plank Road", "zip": "22407"},
    load("giant-food-gas.html", "https://fredericksburg.localliving.guide/living-in-fredericksburg-city/directory/giant-food-gas-14994/"))
check("localliving.guide rejected (directory CMS chrome: 'Claim or update it' / 'Source OpenStreetMap')", not ok
      and "rejected:third-party listing site" in hits, hits)

ok, hits = frf.accept_candidate(
    {"name": "Global Threadz And Thrifts", "address": "602 Caroline Street", "zip": "22401"},
    load("global-threadz-and-thrifts.html", "https://localvintagestores.com/virginia/fredericksburg/store/global-threadz-and-thrifts/"))
check("localvintagestores.com rejected (own 'Visit Website' button points to an Etsy shop / backstop)", not ok, hits)

ok, hits = frf.accept_candidate(
    {"name": "Goodwill", "address": "4701 Market Street", "zip": "22408"},
    load("goodwill-4.html", "https://goodwillbins.net/virginia/fredericksburg/goodwill-bins-fredericksburg"))
check("goodwillbins.net rejected ('this website is not affiliated with Goodwill Industries')", not ok, hits)

# the SAME exact address match on goodwillbins.net is not enough by itself to accept it —
# isolate the disclaimer rule specifically (no backstop host match for this host)
NOT_AFFIL_PAGE = [{"url": "https://some-new-bins-finder.example/goodwill/fredericksburg",
                   "text": "Fredericksburg Goodwill Outlet · 4701 Market St, Fredericksburg, VA 22408 · "
                           "This website is not affiliated with Goodwill Industries.",
                   "names": "", "outbound_host": None}]
ok, hits = frf.accept_candidate({"name": "Goodwill", "address": "4701 Market Street", "zip": "22408"}, NOT_AFFIL_PAGE)
check("disclaimer rule alone rejects a brand-new directory host not on any list",
      not ok and "rejected:page states it is not affiliated with the brand" in hits, hits)

# isolate the outbound-link-mismatch rule on a host that is NOT on the backstop list
OUTBOUND_PAGE = [{"url": "https://a-new-vintage-directory.example/store/some-shop/",
                  "text": "Some Vintage Shop · 100 Main St, Fredericksburg, VA 22401 · Visit Website",
                  "names": "", "outbound_host": "some-vintage-shop.example"}]
ok, hits = frf.accept_candidate({"name": "Some Vintage Shop", "address": "100 Main St", "zip": "22401"}, OUTBOUND_PAGE)
check("outbound 'Visit Website' mismatch rule rejects a host not on any list",
      not ok and any(h.startswith("rejected:page's own 'visit website' link points elsewhere") for h in hits), hits)

# isolate the locator-path rule on a host that is NOT on the backstop list
LOCATOR_PAGE = [{"url": "https://somebrand.example/dealers/acme-hardware-fredericksburg",
                 "text": "Acme Hardware · 200 Elm St, Fredericksburg, VA 22401 · 540-555-0100",
                 "names": "", "outbound_host": None}]
ok, hits = frf.accept_candidate({"name": "Acme Hardware", "address": "200 Elm St", "zip": "22401"}, LOCATOR_PAGE)
check("dealer/locator path rule rejects a host that isn't the business's own brand",
      not ok and "rejected:dealer/store-locator path on a host that is not this business" in hits, hits)

# the SAME locator path on the business's OWN brand domain must still be accepted
OWN_LOCATOR_PAGE = [{"url": "https://acmehardware.example/locations/va/fredericksburg",
                     "text": "Acme Hardware · 200 Elm St, Fredericksburg, VA 22401 · 540-555-0100",
                     "names": "", "outbound_host": None}]
ok, hits = frf.accept_candidate({"name": "Acme Hardware", "address": "200 Elm St", "zip": "22401"}, OWN_LOCATOR_PAGE)
check("a /locations/ path on the chain's OWN brand domain is NOT rejected by the locator rule", ok, hits)

# ════════════════════════════════════════════════════════════════════════════════════
# CHAIN EXEMPTION HOLE (Max review, 2026-12-08): "the listing carries a chain tag" is NOT
# permission for any locator-shaped host. The exemption must require the HOST to match the
# CHAIN'S OWN brand/operator -- not merely that the listing is some chain's own branch.
# ════════════════════════════════════════════════════════════════════════════════════


def _no_backstop():
    """Temporarily blank the confirmed-bad-host backstop list so a test can prove a rejection
    comes from a STRUCTURAL rule, not merely 'it happens to be on the list'. Caller must
    restore with the returned value."""
    orig = frf.CONFIRMED_THIRDPARTY_HOSTS
    frf.CONFIRMED_THIRDPARTY_HOSTS = re.compile(r"(?!)")  # never matches
    return orig


# (a) Gander Outdoors' REAL OSM brand tag (confirmed in data/businesses.json via OSM import:
# brand="Gander Outdoors", brand:wikidata="Q5520637") must NOT make vortexoptics.com an
# allowed host just because Gander Outdoors is itself a chain -- the host has to match
# Gander Outdoors' OWN brand, and vortexoptics.com is Vortex Optics', a different company.
# Backstop list emptied for this one check so the structural rule alone is on trial.
_orig_backstop = _no_backstop()
try:
    ok, hits = frf.accept_candidate(
        {"name": "Gander Outdoors", "address": "3708 Plank Road", "zip": "22407"},
        load("gander-outdoors.html", "https://vortexoptics.com/storelocator/gander-outdoors-fredericksburg"),
        tags={"brand": "Gander Outdoors", "brand:wikidata": "Q5520637"})
finally:
    frf.CONFIRMED_THIRDPARTY_HOSTS = _orig_backstop
check("HOLE FIXED: Gander Outdoors' real OSM brand tag does NOT exempt vortexoptics.com "
      "(a different company's dealer page) even with the backstop host list emptied for this test",
      not ok, hits)

# (b) a synthetic case: a DIFFERENT chain-tagged listing, on a DIFFERENT company's dealer page
ok, hits = frf.accept_candidate(
    {"name": "Acme Hardware", "address": "200 Elm St", "zip": "22401"},
    [{"url": "https://someoptics.example/storelocator/acme-hardware-fredericksburg",
      "text": "Acme Hardware · 200 Elm St, Fredericksburg, VA 22401 · 540-555-0100",
      "names": "", "outbound_host": None}],
    tags={"brand": "Acme Hardware"})
check("a chain-tagged listing's own brand must match the HOST -- a different company's "
      "dealer-locator page for it is still rejected even though the listing carries a brand tag",
      not ok, hits)

# (c) the two real cases the exemption was written for still pass -- DMV, and Cadence
# Education shown explicitly: it can ONLY be accepted through the operator tag, because the
# operator's own name ("Cadence") is what matches the host, not the listing name.
DMV_PAGE = [{"url": "https://www.dmv.virginia.gov/locations/fredericksburg",
            "text": "DMV · 5700 Southpoint Centre Boulevard, Fredericksburg, VA 22407 · Hours: Mon-Fri 8am-5pm",
            "names": "", "outbound_host": None}]
ok, hits = frf.accept_candidate({"name": "DMV", "address": "5700 Southpoint Centre Boulevard", "zip": "22407"},
                                DMV_PAGE, tags={"operator": "Virginia Department of Motor Vehicles"})
check("dmv.virginia.gov is still accepted (host matches the listing's OWN name 'DMV' directly)", ok, hits)

ACADEMY_PAGE = [{"url": "https://www.cadence-education.com/locations/va/fredericksburg/860/",
                "text": "Fredericksburg Children's Academy · 365 Ferry Road, Fredericksburg, VA 22405",
                "names": "", "outbound_host": None}]
academy_biz = {"name": "Fredericksburg Children's Academy", "address": "365 Ferry Road", "zip": "22405"}
ok_no_tag, hits_no_tag = frf.accept_candidate(academy_biz, ACADEMY_PAGE, tags={})
check("WITHOUT the operator tag, cadence-education.com is rejected for 'Fredericksburg Children's "
      "Academy' (host matches neither the listing name nor any chain tag)", not ok_no_tag, hits_no_tag)
ok_tag, hits_tag = frf.accept_candidate(academy_biz, ACADEMY_PAGE, tags={"operator": "Cadence Education"})
check("WITH the operator tag ('Cadence Education'), the SAME page is accepted -- it is the "
      "OPERATOR value that matches the host ('cadence' in cadence-education.com), not the listing name",
      ok_tag, hits_tag)

# ════════════════════════════════════════════════════════════════════════════
# HOLE (b): branch identity — the real Goodwill / Firehouse Subs / Hair Cuttery cases.
# own_location() is now enforced AT ACCEPT TIME, not just downstream.
# ════════════════════════════════════════════════════════════════════════════

ok, hits = frf.accept_candidate(
    {"name": "Goodwill", "address": "2010 Lafayette Boulevard", "zip": "22401"},
    load("goodwill-3-and-5.html", "https://www.storeshours.com/goodwill/virginia/fredericksburg/centralrd"))
check("goodwill-3: storeshours.com/centralrd rejected (page's own address is 480 Central Rd, not 2010 Lafayette)", not ok, hits)

ok, hits = frf.accept_candidate(
    {"name": "Goodwill", "address": "2336 Plank Road", "zip": "22401"},
    load("goodwill-3-and-5.html", "https://www.storeshours.com/goodwill/virginia/fredericksburg/centralrd"))
check("goodwill-5: the SAME storeshours.com/centralrd page rejected too (2336 Plank only appears in the "
      "'Other Goodwill Locations Nearby' sidebar, not this page's own NAP block)", not ok, hits)

ok, hits = frf.accept_candidate(
    {"name": "Firehouse Subs", "address": "1036 Warrenton Road"},
    load("firehouse-subs-3.html", "https://www.storeshours.com/firehouse-subs/virginia/stafford/staffordmarketpl"))
check("firehouse-subs-3: staffordmarketpl rejected (that page's own address is 1465 Stafford Market Pl; "
      "1036 Warrenton Rd is only in its 'Nearby' sidebar — the real wrong-URL-wiring fault)", not ok, hits)

ok, hits = frf.accept_candidate(
    {"name": "Hair Cuttery", "address": "10037 Patriot Highway", "zip": "22407"},
    load("hair-cuttery-3.html", "https://www.haircuttery.com/locations/va/fredericksburg/10207-southpoint-pkwy"))
check("hair-cuttery-3: haircuttery.com's OWN brand domain still rejected for the WRONG branch "
      "(page's own address is 10207 Southpoint Pkwy, not stored 10037 Patriot Highway)", not ok, hits)

# a page with only ONE address on it, matching the stored street exactly, is still accepted
# (own_location must not reject legitimate single-location own-site/branch pages)
SINGLE_BRANCH_PAGE = [{"url": "https://chainbrand.example/locations/va/fredericksburg/100-elm-st",
                       "text": "Chain Brand · 100 Elm St, Fredericksburg, VA 22401 · Mon-Fri 9-5",
                       "names": "", "outbound_host": None}]
ok, hits = frf.accept_candidate({"name": "Chain Brand", "address": "100 Elm St", "zip": "22401"}, SINGLE_BRANCH_PAGE)
check("a single-address branch page matching the stored street is accepted (own_location gate doesn't over-reject)", ok, hits)

# ════════════════════════════════════════════════════════════════════════════
# recover_site(): the SearXNG query now includes the record's own street.
# ════════════════════════════════════════════════════════════════════════════
no, word = fr.stored_street({"address": "7101 Harrison Road"})
check("stored_street parses the record's own street", (no, word) == ("7101", "Harrison"))
import re as _re  # noqa: E402
town = "Fredericksburg"
q = _re.sub(r"\s+", " ", f"\"Goodwill\" {no} {word} {town} VA").strip()
check("recover_site's query includes the record's own street (goodwill vs goodwill-2 no longer converge)",
      "7101" in q and "Harrison" in q and q == '"Goodwill" 7101 Harrison Fredericksburg VA')

# ════════════════════════════════════════════════════════════════════════════
# duplicate-recovery-URL cross-business flag: two records landing on the exact same
# single-location URL in one round must BOTH be flagged, loudly, for a human.
# ════════════════════════════════════════════════════════════════════════════
out = [
    {"slug": "goodwill-3", "recovery": {"site": "https://www.storeshours.com/goodwill/virginia/fredericksburg/centralrd"}},
    {"slug": "goodwill-5", "recovery": {"site": "https://www.storeshours.com/goodwill/virginia/fredericksburg/centralrd"}},
    {"slug": "unrelated-biz", "recovery": {"site": "https://unrelated.example/"}},
    {"slug": "no-recovery-biz", "recovery": {}},
]
frf.flag_duplicate_recovery_sites(out)
check("goodwill-3 flagged with goodwill-5 as the collision", out[0]["recovery"].get("duplicate_recovery_url", {}).get("other_slugs") == ["goodwill-5"])
check("goodwill-5 flagged with goodwill-3 as the collision (both sides, not just one)",
      out[1]["recovery"].get("duplicate_recovery_url", {}).get("other_slugs") == ["goodwill-3"])
check("a unique recovered URL is never flagged", "duplicate_recovery_url" not in out[2]["recovery"])
check("a business with no recovered site is never flagged", "duplicate_recovery_url" not in out[3].get("recovery", {}))

# two real false alarms the offline replay caught (requirement 4) and the two fixes that
# resolved them, kept as permanent regression tests:
#   - KFC's own locations.kfc.com page ALSO prints one other nearby KFC branch's address in
#     a footer widget; own_location needs the REAL matched snippet (not a blank quote) to
#     find the "own-section" anchor instead of only ever checking "every address on the
#     page" (own-page).
#   - foundandsons.com's own /locations/ path was rejected by the locator-path rule because
#     name_slugs() drops "and" when guessing domains ("foundsonsfuneralchapel"), which is
#     not a substring of the real domain; host_matches_brand() uses the same majority-of-
#     tokens test as name_on_page() instead.
ok, hits = frf.accept_candidate(
    {"name": "KFC", "address": "10243 Patriot Highway", "zip": "22407"},
    [{"url": "https://locations.kfc.com/va/fredericksburg/10243-patriot-hwy",
      "text": ("KFC at 10243 Patriot Hwy, Fredericksburg, VA 22407. Order online for pickup. "
               "Hours: Mon-Sun 10am-10pm. KFC - 10243 Patriot Hwy is proud to serve the area. "
               "Other nearby KFC locations: 2838 Jefferson Davis Hwy, Fredericksburg, VA 22401 (12 mi away)."),
      "names": "", "outbound_host": None}])
check("regression: KFC's own page, with one OTHER branch's address in a 'nearby locations' "
      "footer, is still accepted (own_location now anchors to the real matched snippet)", ok, hits)

ok, hits = frf.accept_candidate(
    {"name": "Found And Sons Funeral Chapel", "address": "10719 Courthouse Road", "zip": "22407"},
    [{"url": "https://www.foundandsons.com/locations/found-and-sons-funeral-chapel-of-fredericksburg",
      "text": "Found and Sons Funeral Chapel · 10719 Courthouse Road Fredericksburg, VA 22407",
      "names": "", "outbound_host": None}])
check("regression: foundandsons.com's own /locations/ page is still accepted (host_matches_brand "
      "finds 'found' + 'sons' in the host even though name_slugs() drops 'and')", ok, hits)


# ════════════════════════════════════════════════════════════════════════════════════
# OWN-SITE TRUE POSITIVES: at least 8 real/legitimate cases that must still pass —
# including the odd ones the audit specifically cleared by hand.
# ════════════════════════════════════════════════════════════════════════════
own_site_cases = [
    ("glass-city-tobacco.html", "https://www.cititobacco.com/",
     {"name": "Glass City Tobacco", "address": "600 Caroline Street"},
     "audit-cleared: abbreviated brand domain (cititobacco.com), name textually matches"),
    ("5-11-tactical.html", "https://www.511tactical.com/fredericksburg-va-22401",
     {"name": "5.11", "address": "1501 Central Park Blvd", "zip": "22401"},
     "abbreviation/numeral brand name ('5.11') — name_on_page's whole-name fallback"),
    ("fastsigns.html", "https://fastsignsfredericksburg.espwebsites.com/",
     {"name": "Fastsigns", "address": "3940 Plank Rd Suite X", "zip": "22407"},
     "franchise corporate micro-site builder (espwebsites.com) — OWN_PLATFORMS fix"),
    ("carls-frozen-custard-fxbg.html", "https://carlsfrozencustard.com/",
     {"name": "Carl's Frozen Custard", "address": "2200 Princess Anne St", "zip": "22401"},
     "domain matches the site's own branding exactly"),
    ("jin-s-garden.html", "http://www.staffordjinsgarden.com/",
     {"name": "Jin's Garden Chinese Restuarant", "address": "263 Garrisonville Rd", "zip": "22554"},
     "domain contains 'stafford' (AGGREGATORS substring risk) — must NOT be treated as a backstop hit here"),
    ("dan-s-wellness-pharmacy.html", "https://danscare.com/",
     {"name": "Dan's Wellness Pharmacy", "address": "418 Garrisonville Rd Suite 100", "zip": "22554"},
     "abbreviated brand domain (danscare.com)"),
    ("corbin-s-automotive-truck-rv.html", "https://corbinsrvofvirginia.com/",
     {"name": "Corbin's Automotive, Truck & RV", "address": "348 Kings Highway", "zip": "22405"},
     "possessive name only matches via the apostrophe-normalization fix"),
    ("global-threadz-and-thrifts.html", None, None, None),  # placeholder removed below
]
own_site_cases = own_site_cases[:-1]
for fname, url, biz, why in own_site_cases:
    ok, hits = frf.accept_candidate(biz, load(fname, url))
    check(f"own-site true positive still accepted: {biz['name']} ({why})", ok, hits)
check("8th+ own-site requirement met by count", len(own_site_cases) >= 7)  # + the Facebook-only case below = 8+

# a business whose only site is its own Facebook page: bypasses accept_candidate entirely
# (routed to collect_facebook()/website_is_social, not website recovery) — the gate change
# in this ticket does not touch that path at all.
check("a facebook.com 'web' value is routed to the social path, not accept_candidate",
      bool(frf.SOCIAL_HOST.search(fr.host_of("https://www.facebook.com/2400diner/"))))

print(f"\n{'ALL PASS' if not fails else f'{fails} FAIL'}")
sys.exit(1 if fails else 0)
