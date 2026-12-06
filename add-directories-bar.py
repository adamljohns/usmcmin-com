#!/usr/bin/env python3
"""add-directories-bar.py — put the Directories bar (dirbar.py) on the
hand-written directory pages. Idempotent: re-running replaces the bar between
its markers, so a change to dirbar.py is rolled out by running this again.

Generated pages get the bar from their generators instead:
  candidates/**                 generate-profiles.py
  fxbg/commerce/business/*      fxbg/commerce/scripts/render-profile.py
  fxbg/commerce/categories/*    fxbg/commerce/scripts/build-categories.py

Run from the repo root:  python3 add-directories-bar.py [--check]
--check exits 1 if any listed page is missing the current bar.
"""
import re
import sys
from pathlib import Path

import dirbar

ROOT = Path(__file__).resolve().parent

# Pages under the fixed ministry masthead: page -> active item.
MAIN_PAGES = {
    "citizen.html": "officials", "citizen-table.html": "officials", "citizen-issues.html": "officials",
    "citizen-rankings.html": "officials", "citizen-formers.html": "officials",
    "find-my-reps.html": "reps", "compare.html": "officials", "scoring-system.html": "officials",
    "how-to-use.html": "officials", "stats.html": "officials", "changelog.html": "officials",
    "national-map.html": "officials", "map.html": "officials", "va-local-map.html": "officials",
    "council-notes.html": "officials", "fredericksburg.html": "officials", "petition.html": "officials",
    "methodology-foreign-influence.html": "officials", "state.html": "officials",
}
# Business-directory hand pages (no fixed masthead): bar goes in flow.
FLOW_PAGES = {
    # Stand-alone layouts on the main site with their own (non-fixed) top bar.
    "wire.html": "wire", "local.html": "officials", "local-richmond.html": "officials",
    "local-dc.html": "officials", "local-san-marcos.html": "officials",
    "fxbg/commerce/index.html": "businesses", "fxbg/commerce/directory.html": "businesses",
    "fxbg/commerce/methodology.html": "businesses", "fxbg/commerce/about.html": "businesses",
    "fxbg/commerce/suggest.html": "businesses",
}

BAR_RE = re.compile(re.escape(dirbar.MARK_START) + r".*?" + re.escape(dirbar.MARK_END), re.S)
HEAD_RE = re.compile(r'<link rel="stylesheet" href="/assets/css/directories\.css\?v=[^"]*"><script src="/assets/js/directories\.js\?v=[^"]*" defer></script>')


def apply(text: str, active: str, flow: bool) -> str:
    bar = dirbar.render(active, flow=flow)
    if HEAD_RE.search(text):
        text = HEAD_RE.sub(dirbar.HEAD_TAGS, text, count=1)
    else:
        text = text.replace("</head>", "  " + dirbar.HEAD_TAGS + "\n</head>", 1)
    if BAR_RE.search(text):
        text = BAR_RE.sub(lambda m: bar, text, count=1)
    elif flow:
        text = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + bar, text, count=1)
    else:
        body = text.find("<body")
        end = text.find("</nav>", body)
        if body < 0 or end < 0:
            raise ValueError("no masthead <nav> after <body>")
        end += len("</nav>")
        text = text[:end] + "\n" + bar + text[end:]
    if not flow:
        m = re.search(r"<html([^>]*)>", text)
        attrs = m.group(1)
        if "has-dirbar" not in attrs:
            if 'class="' in attrs:
                new = attrs.replace('class="', 'class="has-dirbar ', 1)
            else:
                new = attrs + ' class="has-dirbar"'
            text = text[: m.start()] + f"<html{new}>" + text[m.end():]
    return text


def main():
    check = "--check" in sys.argv
    bad = 0
    for pages, flow in ((MAIN_PAGES, False), (FLOW_PAGES, True)):
        for rel, active in pages.items():
            p = ROOT / rel
            if not p.exists():
                print(f"skip (missing): {rel}")
                continue
            old = p.read_text(encoding="utf-8")
            new = apply(old, active, flow)
            if new != old:
                if check:
                    print(f"STALE: {rel}")
                    bad += 1
                else:
                    p.write_text(new, encoding="utf-8")
                    print(f"updated: {rel}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
