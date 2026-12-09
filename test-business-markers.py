#!/usr/bin/env python3
"""Guards the two-level C5iSR wording (Principal ruling 2026-12-08, TG10829, "M6 C5iSR
wording"; workspace/drafts/c5isr-line-1208/carnegie-two-levels.md section 1 option A and
section 3 option B).

1. Every business record carrying the Level-Two "personally visited" marker
   (`personally_visited: true`) must also carry a non-empty `personally_visited_date`.
   Only Adam turns this flag on, one business at a time, after his own visit; a flag
   with no date is a data bug, not a business decision, and must never render.
2. The default disclosure (option A) must be present, verbatim, on the directory
   landing page (fxbg/commerce/directory.html) and in the business-profile generator
   (fxbg/commerce/scripts/render-profile.py), so every regenerated profile carries it.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "fxbg/commerce/data/businesses.json"
DIRECTORY_HTML = ROOT / "fxbg/commerce/directory.html"
RENDER_PROFILE = ROOT / "fxbg/commerce/scripts/render-profile.py"

DISCLOSURE_A = ("Ratings on this page are compiled by C5iSR staff from publicly available "
                "information; none are personal endorsements unless a listing states otherwise.")

bad = []

data = json.loads(DATA.read_text())
for b in data.get("businesses") or []:
    if b.get("personally_visited") and not str(b.get("personally_visited_date") or "").strip():
        bad.append(f"{b.get('slug')}: personally_visited=true with no personally_visited_date")
    if b.get("personally_visited_date") and not b.get("personally_visited"):
        bad.append(f"{b.get('slug')}: personally_visited_date set but personally_visited is not true")

if DISCLOSURE_A not in DIRECTORY_HTML.read_text():
    bad.append(f"{DIRECTORY_HTML.relative_to(ROOT)}: default disclosure (option A) text missing")

spec = importlib.util.spec_from_file_location("render_profile_check", RENDER_PROFILE)
mod = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(RENDER_PROFILE.parent))
sys.path.insert(0, str(ROOT))
spec.loader.exec_module(mod)
if getattr(mod, "DISCLOSURE_A", "") != DISCLOSURE_A:
    bad.append(f"{RENDER_PROFILE.relative_to(ROOT)}: DISCLOSURE_A constant does not match the ruled option-A text")
if DISCLOSURE_A not in mod.disclosure_panel():
    bad.append(f"{RENDER_PROFILE.relative_to(ROOT)}: disclosure_panel() does not render the option-A text")

for b in bad:
    print("MARKER", b)
print("FAILED" if bad else "ok")
sys.exit(1 if bad else 0)
