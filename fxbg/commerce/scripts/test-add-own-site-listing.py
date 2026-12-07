#!/usr/bin/env python3
"""Offline tests for add-own-site-listing.py (no network). Exit 0 = all pass."""
import copy
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec_ = importlib.util.spec_from_file_location("addl", HERE / "add-own-site-listing.py")
addl = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(addl)

PAGE = """<html><head><title>Acme Signs</title></head><body>
<header><img src="https://acmesigns.example/wp-content/logo.png" alt="Acme Signs"><h1>Acme Signs</h1></header>
<p>540-555-0142 | 12 Sample Park Road, Suite 4 Fredericksburg, VA 22405</p>
<p>Business Hours Monday to Friday 8:30 am – 5:00 pm</p></body></html>"""
URL = "https://acmesigns.example/"
SPEC = {
    "name": "Acme Signs", "category": "printing", "lat": 38.31, "lng": -77.44, "geocode_source": "test",
    "summary": "Sign and print shop in Fredericksburg making banners and vehicle graphics.",
    "facts": {"address": {"street": "12 Sample Park Road, Suite 4", "city": "Fredericksburg", "state": "VA", "zip": "22405"},
              "phone": "(540) 555-0142", "hours": ["Mon–Fri: 8:30 AM–5:00 PM"], "web": URL,
              "image": "https://acmesigns.example/wp-content/logo.png"},
    "evidence": {
        "address": {"url": URL, "quote": "12 Sample Park Road, Suite 4 Fredericksburg, VA 22405", "evidence_type": "html_text"},
        "phone": {"url": URL, "quote": "540-555-0142", "evidence_type": "html_text"},
        "hours": {"url": URL, "quote": "Business Hours Monday to Friday 8:30 am – 5:00 pm", "evidence_type": "html_text"},
        "web": {"url": URL, "quote": "Acme Signs", "evidence_type": "html_text"},
        "image": {"url": URL, "quote": '<img src="https://acmesigns.example/wp-content/logo.png" alt="Acme Signs">', "evidence_type": "html_link"},
    },
}
EXISTING = [{"slug": "red-door-pro-wash", "name": "Red Door Pro Wash", "web": "https://reddoor.example/", "lat": None, "lng": None}]
fetch = lambda u: PAGE
noimg = lambda u: None
fails = 0


def expect_ok(name, spec, existing=EXISTING):
    global fails
    try:
        rec = addl.validate(spec, existing, fetch=fetch, image_check=noimg)
        print("PASS", name)
        return rec
    except addl.GateError as e:
        fails += 1
        print("FAIL", name, "->", e)


def expect_gate(name, spec, existing=EXISTING):
    global fails
    try:
        addl.validate(spec, existing, fetch=fetch, image_check=noimg)
        fails += 1
        print("FAIL", name, "-> no gate fired")
    except addl.GateError as e:
        print("PASS", name, "->", e)


def mutate(fn):
    s = copy.deepcopy(SPEC)
    fn(s)
    return s


rec = expect_ok("clean spec is accepted", SPEC)
if rec:
    checks = [rec["overall"] == "gray", all(v == "gray" for k, v in rec["scores"].items() if not k.endswith("_meta")),
              "full_review" not in rec, rec["publish"] is True, rec["owner_operator"] == addl.PENDING,
              rec["ingest_source"] == "own-site", rec["slug"] == "acme-signs", rec["hours_source"]["url"] == URL,
              rec["image_source"]["url"] == URL]
    if all(checks):
        print("PASS record is unrated (all gray, no full_review stamp) and carries its own-site sources")
    else:
        fails += 1
        print("FAIL record shape", checks)
expect_gate("phone digits not in quote", mutate(lambda s: s["facts"].__setitem__("phone", "(540) 555-0199")))
expect_gate("hours that differ from the quote", mutate(lambda s: s["facts"].__setitem__("hours", ["Mon–Sat: 8:30 AM–5:00 PM"])))
expect_gate("address number not in quote", mutate(lambda s: s["facts"]["address"].__setitem__("street", "14 Sample Park Road")))
expect_gate("quote not on the page", mutate(lambda s: s["evidence"]["phone"].__setitem__("quote", "540-555-0142 call now")))
expect_gate("evidence from another site", mutate(lambda s: s["evidence"]["phone"].__setitem__("url", "https://yelp.example/acme")))
expect_gate("missing image evidence", mutate(lambda s: s["evidence"].pop("image")))
expect_gate("summary that is a quotation", mutate(lambda s: s.__setitem__("summary", '"Best signs in town"')))
expect_gate("duplicate name", SPEC, EXISTING + [{"slug": "acme-signs", "name": "Acme Signs LLC", "web": "", "lat": None, "lng": None}])
expect_gate("duplicate web domain", SPEC, EXISTING + [{"slug": "acme-2", "name": "Acme", "web": "https://www.acmesigns.example/x", "lat": None, "lng": None}])
taken = expect_ok("slug collision gets a suffix", SPEC, EXISTING + [{"slug": "acme-signs", "name": "Other Thing", "web": "", "lat": None, "lng": None}])
if taken and taken["slug"] != "acme-signs-2":
    fails += 1
    print("FAIL slug suffix", taken["slug"])
print(f"{'ALL PASS' if not fails else str(fails) + ' FAILED'}")
sys.exit(1 if fails else 0)
