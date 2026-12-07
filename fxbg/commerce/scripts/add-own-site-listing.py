#!/usr/bin/env python3
"""Add ONE business to the commerce directory from its own website, as an UNRATED (gray) listing.

Companion to import-osm-stubs.py for a business that is not on OpenStreetMap (2026-12-07,
Principal's A on "add it to the directory and have it rated through the normal review").
It writes the same gray stub shape: every factor gray, overall gray, no finding, no score.
The listing has no full_review date, so the normal full review picks it up in tier (a)
(select-full-review-batch.py); nothing here rates it.

  add-own-site-listing.py SPEC.json                 # dry run: re-checks every quote, prints the record
  add-own-site-listing.py SPEC.json --data COPY     # dry run against a copy (writes the copy only)
  add-own-site-listing.py SPEC.json --live          # writes data/businesses.json, renders the page,
                                                    # categories and stats, commits only those paths

SPEC (keep it outside the repo):
  {"name", "category", "summary" (our own words, one or two plain sentences),
   "lat", "lng", "geocode_source",
   "facts": {"address": {"street","city","state","zip"}, "phone", "hours": [...], "web", "image"},
   "evidence": {<fact>: {"url", "quote", "evidence_type": "html_text" | "html_link"}}}

Gates (a failed gate writes nothing):
  * every fact needs evidence from the business's OWN site (the web domain), re-found verbatim
    on the page fetched now; the image quote must be the <img>/<link> markup holding the image URL,
    and the image URL must answer 200 with an image type;
  * on-topic: the phone's digits are in its quote; the street number and street name are in the
    address quote; the hours parsed from the quote equal the proposed hours exactly;
  * not a duplicate: same normalised name, or a record on the same web domain, or the
    import-osm-stubs.py geo rule; the slug never overwrites one already taken;
  * the record carries no colour, score, finding, owner claim or full_review stamp.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import full_review_common as fr  # noqa: E402

_spec = importlib.util.spec_from_file_location("osm_stubs", SCRIPTS / "import-osm-stubs.py")
osm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(osm)

TODAY = date.today().isoformat()
REPO = fr.ROOT.parents[1]
PENDING = "Added from the business's own website — pending Christ-centered commerce review."
FACTS = ("address", "phone", "hours", "web", "image")


class GateError(Exception):
    pass


def check_quote_on_page(ev: dict, raw: str) -> None:
    q = ev.get("quote") or ""
    if not raw:
        raise GateError(f"page did not load: {ev.get('url')}")
    if ev.get("evidence_type") == "html_link":
        if q not in raw:
            raise GateError(f"markup quote not in page source: {q[:80]}")
        return
    if fr.nrm(q) not in fr.nrm(fr.page_text(raw)):
        raise GateError(f"quote not found verbatim on {ev.get('url')}: {q[:80]}")


def check_on_topic(fact: str, value, ev: dict, web_host: str) -> None:
    q = ev.get("quote") or ""
    if fr.host_of(ev.get("url", "")) != web_host:
        raise GateError(f"{fact}: evidence is not on the business's own site ({ev.get('url')})")
    if fact == "phone":
        if fr.digits(value)[-10:] not in fr.digits(q) or len(fr.digits(value)) < 10:
            raise GateError("phone: digits not in the quote")
    elif fact == "address":
        street = value.get("street", "")
        num, _, name = street.partition(" ")
        core = name.split(",")[0].split(" Suite")[0].split(" Ste")[0]
        if not num.isdigit() or num not in q or fr.nrm(core) not in fr.nrm(q):
            raise GateError("address: street number and name not both in the quote")
        if value.get("zip") and value["zip"] not in q:
            raise GateError("address: zip not in the quote")
    elif fact == "hours":
        parsed = fr.parse_hours(q)
        if not parsed.get("ok") or parsed.get("inferred"):
            raise GateError("hours: the quote does not parse cleanly (am/pm must be printed)")
        if fr.hours_lines(parsed) != list(value):
            raise GateError(f"hours: quote parses to {fr.hours_lines(parsed)}, not {value}")
    elif fact == "web":
        if fr.host_of(value) != web_host:
            raise GateError("web: address is not the evidence site")
    elif fact == "image":
        if not str(value).startswith("https://") or value not in q:
            raise GateError("image: https URL must appear in the quoted markup")


def check_image_url(url: str) -> None:
    req = urllib.request.Request(url, headers=fr.UA, method="GET")
    with urllib.request.urlopen(req, timeout=20, context=fr.CTX) as r:
        if r.status != 200 or not r.headers.get("Content-Type", "").startswith("image/"):
            raise GateError(f"image: {url} answered {r.status} {r.headers.get('Content-Type')}")


def check_duplicate(spec: dict, businesses: list) -> None:
    nn = osm.norm_name(spec["name"])
    host = fr.host_of(spec["facts"]["web"])
    for b in businesses:
        if osm.norm_name(b.get("name") or "") == nn:
            raise GateError(f"duplicate: same name as {b.get('slug')}")
        if host and fr.host_of(b.get("web") or "") == host:
            raise GateError(f"duplicate: {b.get('slug')} already uses {host}")
    _, _, geo = osm.existing_keys(businesses)
    if osm.duplicate(spec["name"], float(spec["lat"]), float(spec["lng"]), geo):
        raise GateError("duplicate: a record with a matching name sits at the same spot")


def build_record(spec: dict, slugs: set) -> dict:
    f, ev = spec["facts"], spec["evidence"]
    base = osm.slugify(spec["name"])
    slug, n = base, 2
    while slug in slugs:
        slug, n = f"{base}-{n}", n + 1
    src = lambda k, what: {"url": ev[k]["url"], "checked": TODAY, "how": "own site", "field": what,
                           "verbatim": ev[k]["quote"][:300]}
    a = f["address"]
    return {
        "id": slug, "name": spec["name"], "slug": slug, "category": spec["category"],
        "lat": float(spec["lat"]), "lng": float(spec["lng"]),
        "address": a["street"], "city": a["city"], "state": a.get("state") or "VA", "zip": a.get("zip") or "",
        "region": "FXBG", "web": f["web"], "phone": f["phone"], "hours": list(f["hours"]),
        "address_source": src("address", "address"), "phone_source": src("phone", "phone"),
        "hours_source": src("hours", "hours"), "web_source": src("web", "website"),
        "image": f["image"],
        "image_source": {"url": ev["image"]["url"], "checked": TODAY,
                         "field": "logo or lead image on the business's own website (hot-linked, not copied)"},
        "owner_operator": PENDING,
        "overall": "gray", "featured": False, "scores": osm.default_scores(),
        "summary": spec["summary"],
        "sources": [{"label": "Official site", "url": f["web"]}],
        "ingest_source": "own-site", "ingest_date": TODAY, "geocode_source": spec.get("geocode_source", ""),
        "publish": True, "claimed": False, "c5isr_fit": "watchlist", "updated": TODAY,
    }


def validate(spec: dict, businesses: list, fetch=None, image_check=check_image_url) -> dict:
    fetch = fetch or (lambda u: fr.polite_fetch(u)[2])
    for k in ("name", "category", "summary", "lat", "lng", "facts", "evidence"):
        if spec.get(k) in (None, ""):
            raise GateError(f"spec: missing {k}")
    if '"' in spec["summary"] or "“" in spec["summary"] or len(spec["summary"]) > 300:
        raise GateError("summary: our own words, no quotation, at most 300 characters")
    web_host = fr.host_of(spec["facts"].get("web", ""))
    if not web_host:
        raise GateError("web: missing")
    pages = {}
    for fact in FACTS:
        if fact not in spec["facts"] or fact not in spec["evidence"]:
            raise GateError(f"{fact}: value and own-site evidence are both required")
        ev = spec["evidence"][fact]
        check_on_topic(fact, spec["facts"][fact], ev, web_host)
        if ev["url"] not in pages:
            pages[ev["url"]] = fetch(ev["url"])
        check_quote_on_page(ev, pages[ev["url"]])
    image_check(spec["facts"]["image"])
    check_duplicate(spec, businesses)
    rec = build_record(spec, {b.get("slug") or "" for b in businesses})
    bad = [k for k, v in rec["scores"].items() if not k.endswith("_meta") and v != "gray"]
    if rec["overall"] != "gray" or bad or "full_review" in rec:
        raise GateError("record would carry a rating")
    return rec


def write_data(path: Path, data: dict, template: str) -> None:
    compact = "\n" not in template.strip()
    ascii_ = "\\u" in template[:200000]
    txt = json.dumps(data, ensure_ascii=ascii_, separators=(",", ":")) if compact else json.dumps(data, ensure_ascii=ascii_, indent=2) + "\n"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(txt)
    tmp.replace(path)


def main() -> None:
    args = sys.argv[1:]
    spec = json.load(open(args[0]))
    live = "--live" in args
    data_path = Path(args[args.index("--data") + 1]) if "--data" in args else fr.DATA
    if live and data_path != fr.DATA:
        sys.exit("--live writes the canonical data file only")
    if not live and data_path == fr.DATA and "--data" in args:
        sys.exit("refusing: a dry run never writes the canonical data file")
    lock = False
    if live:
        try:
            fr.GRIND_LOCK.mkdir()
            lock = True
        except FileExistsError:
            sys.exit("GRIND_RUNNING: commerce grind holds its lock; try again after the round")
    try:
        raw = data_path.read_text()
        data = json.loads(raw)
        businesses = data["businesses"]
        try:
            rec = validate(spec, businesses)
        except GateError as e:
            sys.exit(f"GATE FAILED, nothing written: {e}")
        print(json.dumps(rec, indent=1, ensure_ascii=False))
        if not live and "--data" not in args:
            print(f"DRY RUN: would add {rec['slug']} (gray, unrated). Nothing written.")
            return
        businesses.append(rec)
        data["updated"] = TODAY
        write_data(data_path, data, raw)
        if not live:
            print(f"DRY RUN on copy {data_path}: added {rec['slug']} there. Canonical file untouched.")
            return
        py = sys.executable
        subprocess.run([py, str(SCRIPTS / "render-profile.py"), rec["slug"]], cwd=fr.ROOT, check=True)
        subprocess.run([py, str(SCRIPTS / "build-categories.py")], cwd=fr.ROOT, check=True)
        subprocess.run([py, str(SCRIPTS / "build-stats.py")], cwd=fr.ROOT, check=True, stdout=subprocess.DEVNULL)
        paths = ["fxbg/commerce/data/businesses.json", "fxbg/commerce/data/stats.json",
                 "fxbg/commerce/data/directory-index.json", "fxbg/commerce/categories",
                 f"fxbg/commerce/business/{rec['slug']}.html"]
        subprocess.run(["git", "add", "--"] + paths, cwd=REPO, check=True)
        subprocess.run(["git", "commit", "-m", f"commerce: add {rec['name']} ({rec['slug']}) from its own website, "
                        "unrated (gray), queued for the full review"], cwd=REPO, check=True)
        print(f"LIVE: added {rec['slug']} and committed (not pushed).")
    finally:
        if lock:
            fr.GRIND_LOCK.rmdir()


if __name__ == "__main__":
    main()
