#!/usr/bin/env python3
"""Tests for evidence_check.py: real quotes from the directory (2026-12-07 measurement), both sides.
Exit 0 = all pass."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence_check as ec  # noqa: E402

CASES = [
    # (factor, quote, expected verdict, expected kind or None)
    # ── financial integrity: prices and similar do not count ──
    ("financial_integrity", "Total Price: $48,995", "weak", "price"),
    ("financial_integrity", "Price $9,299.00", "weak", "price"),
    ("financial_integrity", "7 Days of Unlimited Yoga for $49", "weak", "price"),
    ("financial_integrity", "Butter Chicken $24", "weak", "price"),
    ("financial_integrity", "Price Transparency", "weak", "price"),
    ("financial_integrity", "You will pay no legal fees unless we secure a verdict, settlement or benefits for you.", "weak", "price"),
    ("financial_integrity", "Licensed in the Commonwealth of VA", "weak", "unnumbered-license-claim"),
    ("financial_integrity", "Did not try to upsell anything- highly recommend!!", "weak", "customer-review"),
    ("financial_integrity", "delivering honest and professional automotive repair and maintenance services", "weak", "bare-claim"),
    ("financial_integrity", "Ethics Hotline for Suppliers", "weak", "heading"),
    # ── financial integrity: what the rubric's "Licensed/transparent?" asks for ──
    ("financial_integrity", "Virginia Contractor License #2701-028781", "sound", "license-number"),
    ("financial_integrity", "FDIC-Insured – Backed by the full faith and credit of the U.S. Government", "sound", "named-regulator"),
    ("financial_integrity", "BBB Accredited Quality workmanship and exceptional customer service have earned us an A+ rating from the Better Business Bureau.", "sound", "named-regulator"),
    ("financial_integrity", "We back every repair with a written lifetime guarantee on the workmanship.", "sound", "warranty-term"),
    ("financial_integrity", "36/36 Roadworthy Warranty", "sound", "warranty-term"),
    ("financial_integrity", "It covers most parts and labor for 36 months or 36,000 miles / 60,000 kilometers, whichever comes first.", "sound", "warranty-term"),
    ("financial_integrity", "we offer written guarantees and upfront pricing", "sound", "warranty-term"),
    ("financial_integrity", "GPS Ministries is incorporated in the state of Virginia as a non-profit ministry.", "sound", "nonprofit-status"),
    # ── community fruit ("Local root or extractive?") ──
    ("community_fruit", "Est. in 1983", "sound", "tenure-number"),
    ("community_fruit", "Hyperion Espresso has been a fixture on the corner of William and Princess Anne for more than thirty years.", "sound", "tenure-number"),
    ("community_fruit", "Children's Miracle Network Star Supporter", "sound", "named-giving-or-civic-role"),
    ("community_fruit", "Driving Community Impact Through Recycled Rides® Volunteerism", "sound", "named-giving-or-civic-role"),
    ("community_fruit", "20% off beverages consumed on premise if you are a military, law enforcement, first responders, bus drivers, government workers and TEACHERS", "weak", "price"),
    ("community_fruit", "With more than 20 years of plumbing experience under our belts, there is no problem too difficult for Plumb Perfect Plumbing.", "weak", None),
    ("community_fruit", "We strive to procure other local products when possible.", "weak", "bare-claim"),
    ("community_fruit", "Shoe Donation", "weak", "heading"),
    ("community_fruit", "We’re part of Mary Washington Healthcare, a non-profit health system with a longstanding commitment to providing care to all people in our communities.", "wrong_factor", None),
    # ── worker dignity ("Public signal on how people are treated?") ──
    ("worker_dignity", "MWHC among Forbes America's Best-in-State Employers", "sound", "named-employer-award"),
    ("worker_dignity", "MISSION BBQ is closed on eight major holidays and closes early six days a year to allow Our Teammates more time with family and friends.", "sound", "staff-policy-with-number"),
    ("worker_dignity", "The staff is attentive and accommodating.", "weak", "customer-review"),
    ("worker_dignity", "delivering a best-in-class experience for customers, team members and business partners.", "weak", None),
    ("worker_dignity", "ICPI CERTIFIED STAFF", "wrong_factor", None),
    # ── christ-centered brand (type A: "Explicitly Christian business — faith is public identity") ──
    ("christ_centered_brand", "Salem Fields Learning Center is a licensed, faith-based early childhood development center committed to nurturing the whole child in a safe, loving, and Christ-centered environment.", "sound", "explicit-faith-identity"),
    ("christ_centered_brand", "Grace Preparatory School passionately pursues three primary purposes: To provide a Biblical foundation, to prepare each student for life", "sound", "explicit-faith-identity"),
    ("christ_centered_brand", "FAITH, HEALTH & FAMILY", "weak", None),
    ("christ_centered_brand", "You'll find photography, travel, Jesus, and lifestyle posts in this space!", "weak", "product-list"),
    # ── factors with no written quote rule ──
    ("truth", "Clear pricing from the start.", "weak", "no-rule"),
    ("financial_integrity", "", "weak", "no-quote"),
]

fails = 0
for factor, quote, verdict, kind in CASES:
    got = ec.classify(factor, quote)
    ok = got["verdict"] == verdict and (kind is None or got["kind"] == kind)
    if not ok:
        fails += 1
    print("PASS" if ok else "FAIL", factor, "|", quote[:70], "->", got["verdict"], got["kind"])
# counts() mirrors the verdict
if ec.counts("financial_integrity", "Total Price: $48,995") or not ec.counts("financial_integrity", "Virginia Contractor License #2701-028781"):
    fails += 1
    print("FAIL counts()")
# ── both paths go through the same check ──
import importlib.util  # noqa: E402
import json  # noqa: E402


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PRICE, LICENSE = "Total Price: $48,995", "Virginia Contractor License #2701-028781"


def check(name, ok):
    global fails
    if not ok:
        fails += 1
    print("PASS" if ok else "FAIL", name)


# local-model round, extract stage: a model finding on a price line is dropped, a license number kept
lce = load("lce", "local-commerce-extract.py")
lce.fetch = lambda url, timeout=14: "<p>" + PRICE + ". " + LICENSE + ". We serve the Fredericksburg area with care and honesty every day.</p>"
lce.chat = lambda *a, **k: json.dumps([{"factor": "financial_integrity", "band": "green", "quote": PRICE},
                                       {"factor": "financial_integrity", "band": "green", "quote": LICENSE}])
out = lce.process_one("http://x", "m", None, {"name": "T", "web": "https://t.example/", "gray_factors": ["financial_integrity"]}, False)
check("local extract keeps only sound findings", [f["quote"] for f in out["findings"]] == [LICENSE])
# local-model round, merge stage (also the replay path)
merge = load("mcl", "merge-commerce-local.py")
b = {"slug": "t", "scores": {}}
check("merge refuses a price green", merge.apply_finding(b, {"factor": "financial_integrity", "band": "green", "quote": PRICE}) is False
      and b["scores"].get("financial_integrity", "gray") == "gray")
check("merge accepts a license number", merge.apply_finding(b, {"factor": "financial_integrity", "band": "green", "quote": LICENSE}) is True)
# full review, patch builder: a price green becomes a needs-ruling row, never a change
bp = load("frbp", "full-review-build-patch.py")
bld = bp.Builder.__new__(bp.Builder)
bld.round_id, bld.biz, bld.n, bld.changes, bld.rulings = "fr-test", {"slug": "t"}, 0, [], []
bp.Builder.add(bld, "scores.financial_integrity", "set", "gray", "green", PRICE, "https://t.example/", "high", False, [])
check("full-review builder turns a price green into a ruling", not bld.changes and len(bld.rulings) == 1)
# full review, applier: a price green in an older patch is skipped
ap = load("afrp", "apply-full-review-patch.py")
b = {"slug": "t", "scores": {"financial_integrity": "gray"}}
r = ap.apply_change(b, {"field": "scores.financial_integrity", "op": "set", "old": "gray", "new": "green",
                        "evidence": {"url": "https://t.example/", "quote": PRICE, "evidence_type": "html_text"}}, "fr-test")
check("full-review applier skips a price green", r.startswith("skip: evidence check") and b["scores"]["financial_integrity"] == "gray")
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
