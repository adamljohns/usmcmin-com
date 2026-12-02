#!/usr/bin/env python3
"""test-local-source-discover.py — regression guard for local-source-discover.py's
looks_thin(), the gate that decides whether a discovery search is worth running.

CID MBP-1202-CITSEL (follow-up). The 2026-12-01 00:00 round logged "0 quer(ies)" for a
20-candidate batch because looks_thin() returned False (skip discovery) for every record
whose `campaign_website` was actually a roster/sheriff-directory page -- the MBP-1201-
MILL-W1 pollution. This locks in that looks_thin() now reuses scorecard_source_kind.py
instead of a bare-presence check.

    python3 test-local-source-discover.py

Exit 0 = all pass. Exit 1 = at least one invariant broken (details printed).
"""
import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.abspath(__file__))
MODPATH = os.path.join(REPO, "local-source-discover.py")
FAILS, PASSES = [], []


def check(name, ok, detail=""):
    (PASSES if ok else FAILS).append(name)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))


def load_module():
    spec = importlib.util.spec_from_file_location("local_source_discover", MODPATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    disc = load_module()

    cases = [
        ({"campaign_website": "https://ballotpedia.org/Minnesota_State_Senate"}, True,
         "REGRESSION: a roster campaign_website must look thin (used to return False)"),
        ({"campaign_website": "https://vasheriff.org/va-sheriffs-directory/x/"}, True,
         "REGRESSION: a sheriff-directory campaign_website must look thin"),
        ({"office": "Sheriff (sitting)", "website": "https://www.hampton.gov/3317/About-the-Office"},
         True, "a sheriff's own .gov office page (in `website`, no campaign_website) looks thin"),
        ({"campaign_website": "https://www.votemarcellusharris.com/about-the-candidate/"}, False,
         "a real campaign site does NOT look thin"),
        ({"campaign_website": "https://www.fxbgadvance.com/p/questionnaire-x"}, False,
         "a questionnaire page does NOT look thin"),
        ({"campaign_website": "https://ballotpedia.org/Melanie_Levin"}, False,
         "an individual Ballotpedia bio does NOT look thin"),
        ({"website": "https://mgaleg.maryland.gov/x"}, True,
         "a bare gov bio (pre-existing behavior) still looks thin"),
        ({}, True, "nothing on file at all looks thin"),
    ]
    for rec, expect, label in cases:
        got = disc.looks_thin(rec)
        check(f"looks_thin({rec!r}) == {expect!r} -- {label}", got == expect, f"got {got!r}")

    print(f"\n{len(PASSES)} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
