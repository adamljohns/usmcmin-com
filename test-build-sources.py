#!/usr/bin/env python3
"""test-build-sources.py — regression guard for local-politician-extract.py's
build_sources(), specifically the 2026-12-02 (CID MBP-1202-CITSEL follow-up) change that
pulls questionnaire/VPAP/news URLs back in from `sources` after the data repair moved
them out of campaign_website, while still skipping roster/office entries recorded there
for provenance only.

    python3 test-build-sources.py

Exit 0 = all pass. Exit 1 = at least one invariant broken (details printed).
"""
import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.abspath(__file__))
MODPATH = os.path.join(REPO, "local-politician-extract.py")
FAILS, PASSES = [], []


def check(name, ok, detail=""):
    (PASSES if ok else FAILS).append(name)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))


def load_module():
    spec = importlib.util.spec_from_file_location("local_politician_extract", MODPATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ex = load_module()

    c = {
        "name": "Andy Wolfenbarger", "office": "School Board — Ward 1",
        "website": None, "campaign_website": "https://www.fxbgadvance.com/p/questionnaire-andy-wolfenbarger",
        "records_website": None,
        "sources": [
            "https://ballotpedia.org/Nebraska_State_Legislature",   # roster_only -- must be skipped
            "https://vasheriff.org/va-sheriffs-directory/x/",       # sheriff_office_page -- skipped
            "https://www.fredericksburgfreepress.com/some-article",  # news-ish, not in NOT_OWN_SITE -- kept
        ],
    }
    out = ex.build_sources(c)
    check("build_sources: includes the on-file campaign_website",
          "https://www.fxbgadvance.com/p/questionnaire-andy-wolfenbarger" in out, f"out={out}")
    check("build_sources: skips a roster_only entry found in `sources`",
          "https://ballotpedia.org/Nebraska_State_Legislature" not in out, f"out={out}")
    check("build_sources: skips a sheriff_office_page entry found in `sources`",
          "https://vasheriff.org/va-sheriffs-directory/x" not in out, f"out={out}")
    check("build_sources: pulls in a non-roster/office entry from `sources`",
          "https://www.fredericksburgfreepress.com/some-article" in out, f"out={out}")
    check("build_sources: still appends the by-name Ballotpedia guess",
          any("ballotpedia.org/Andy_Wolfenbarger" in u for u in out), f"out={out}")
    check("build_sources: no duplicates", len(out) == len(set(out)), f"out={out}")

    # no `sources` key at all -- must not crash, behaves exactly as before this change.
    c2 = {"name": "Jane Doe", "website": "https://janedoe.gov", "office": "State Senator"}
    out2 = ex.build_sources(c2)
    check("build_sources: backward compatible with no `sources` key",
          out2 == ["https://janedoe.gov", "https://ballotpedia.org/Jane_Doe"], f"out2={out2}")

    # 2026-12-02 (CID MBP-1202-CITSEL follow-up): regression for the billformd.com miss --
    # a live discovery proof run found a real campaign site whose issues page lives at
    # "/solutions" (not one of the original ISSUE_PATHS), so the extractor fetched only the
    # homepage and scored nothing. Locks in that the path and the discovery keyword exist.
    check("ISSUE_PATHS includes /solutions (billformd.com regression)",
          "/solutions" in ex.ISSUE_PATHS, f"ISSUE_PATHS={ex.ISSUE_PATHS}")
    check("ISSUEY matches 'solutions' so a discovered nav link to it gets crawled too",
          bool(ex.ISSUEY.search("https://www.billformd.com/solutions/")))

    # 2026-12-02 (CID MBP-1202-CITSEL follow-up): the gather_pages() tried-cap used to be
    # EXACTLY the static ISSUE_PATHS length (12 == 12), so every static path always
    # consumed the whole budget and a discover_links() result could never be tried for ANY
    # candidate -- confirmed live on billformd.com. Lock in that the cap has real headroom
    # beyond the static list, by reading the source (no live fetch in a unit test).
    import re as _re
    src = open(MODPATH).read()
    m = _re.search(r"len\(tried\)\s*<\s*(\d+)", src)
    check("gather_pages: tried-cap has headroom beyond the static ISSUE_PATHS list "
          "(a cap == len(ISSUE_PATHS) makes discover_links() permanently unreachable)",
          bool(m) and int(m.group(1)) > len(ex.ISSUE_PATHS),
          f"cap={m.group(1) if m else '?'} len(ISSUE_PATHS)={len(ex.ISSUE_PATHS)}")

    # 2026-12-07 (MBP-1207-CITIZEN): a page cut inside an unclosed <style> must not hand the
    # model raw CSS (casarforcongress.com/issues: 1.2 MB, cut at 500 KB, CSS-only "text").
    cut = "<html><head><style>.a{color:red}</style><style>.wix{--x:calc(24 * 1px)}.y{gap:1px}"
    t = ex.to_text(cut)
    check("to_text: an unclosed <style> tail is dropped, not returned as text",
          "calc(" not in t and "--x" not in t, f"text={t[:120]!r}")
    ok = ex.to_text("<style>.a{}</style><p>I will protect the Second Amendment.</p><script>var x=1")
    check("to_text: body text survives, unclosed <script> tail dropped",
          ok == "I will protect the Second Amendment.", f"text={ok!r}")
    check("fetch read cap is at least 1.5 MB (Wix/CMS pages put body copy past 1 MB)",
          ex.MAX_PAGE_BYTES >= 1_500_000, f"MAX_PAGE_BYTES={ex.MAX_PAGE_BYTES}")

    print(f"\n{len(PASSES)} passed, {len(FAILS)} failed")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
