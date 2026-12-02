#!/usr/bin/env python3
"""fix-nonpersonal-campaign-websites.py — one-off repair for the MBP-1201-MILL-W1
campaign_website pollution (CID MBP-1202-CITSEL follow-up, 2026-12-02).

PROBLEM: the 2026-12-01 night-mill pass banked chamber-roster pages, sheriff-association
directory entries, voter-guide/questionnaire pages, and news coverage straight into
`profile.campaign_website` across the whole dataset (not just that night's batch) --
1,274 records have the field set; 469 are a chamber-roster URL shared across dozens of
different legislators, 76 are a vasheriff.org directory entry, 48 are a questionnaire/
voter-guide page, and 74 are third-party news/aggregator coverage. That field is shown
to the public as "Campaign Website" (generate-profiles.py) and read by
local-source-discover.py's looks_thin() as "already has a real site, skip discovery" --
both wrong for every one of those rows.

FIX (uses the ONE shared classifier, scorecard_source_kind.py -- see that file for the
exact rules):
  - roster_only / sheriff_office_page / questionnaire_or_guide / news:
      remove profile.campaign_website; the URL is NOT discarded -- it moves into (or
      stays in) the record's `sources` list, where it belongs and cannot be mistaken
      for the candidate's own site.
  - campaign_site / ballotpedia_person / legislature_bio: untouched.
No other field is touched: scores, claims, grind_strikes, email/contact fields, notes,
footnotes are all byte-identical before and after for every record in this run.

SAFETY: builds a full before/after structural diff and REFUSES to write unless every
changed record differs ONLY by (a) profile.campaign_website removed and (b) `sources`
gaining exactly that one URL (never losing anything, never gaining anything else), and
every untouched record is byte-for-byte identical. This is the "programmatic before/
after diff" Max asked for -- it is not a report generated after the fact, it is the gate
that decides whether the write happens at all.

IDEMPOTENT: safe to re-run (e.g. after losing a push race to a concurrent agent) --
already-repaired records have no campaign_website left to reject, and `sources` already
contains the banked URL, so a second run makes zero further changes.

Usage:
    python3 fix-nonpersonal-campaign-websites.py            # apply + write
    python3 fix-nonpersonal-campaign-websites.py --dry-run  # report only, no write
"""
import copy
import json
import os
import sys

from scorecard_source_kind import NOT_CANDIDATES_OWN_PAGE, source_kind

REPO = os.path.dirname(os.path.abspath(__file__))
SCORECARD = os.path.join(REPO, "data", "scorecard.json")


def repair(sc):
    """Mutate sc['candidates'] in place. Returns (changed_log, counts_by_kind)."""
    changed = []
    counts = {}
    for c in sc["candidates"]:
        prof = c.get("profile") or {}
        url = prof.get("campaign_website")
        if not url:
            continue
        kind = source_kind(url, c.get("office"), c.get("name"))
        if kind not in NOT_CANDIDATES_OWN_PAGE:
            continue
        counts[kind] = counts.get(kind, 0) + 1
        del prof["campaign_website"]
        sources = c.setdefault("sources", [])
        # Compare rstripped: several existing `sources` entries already carry this exact
        # page with/without a trailing slash (e.g. mike-colvin's cityviewnc.com citation).
        # A naive exact-string check banked a near-duplicate differing only by that slash.
        existing_norm = {s.rstrip("/") for s in sources}
        banked = url.rstrip("/") not in existing_norm
        if banked:
            sources.append(url)
        changed.append({
            "slug": c.get("slug"), "state": c.get("state"), "kind": kind,
            "removed_campaign_website": url, "banked_to_sources": banked,
        })
    return changed, counts


def verify_diff_or_die(before, after, changed_slugs):
    """The gate: walk every candidate in both snapshots and assert the ONLY difference
    for a changed record is profile.campaign_website (removed) + sources (one URL
    appended), and that every OTHER record is byte-for-byte identical. Raises
    AssertionError (never writes) on any violation."""
    before_by_slug = {(c.get("slug"), c.get("state")): c for c in before["candidates"]}
    after_by_slug = {(c.get("slug"), c.get("state")): c for c in after["candidates"]}
    assert set(before_by_slug) == set(after_by_slug), "candidate set changed -- refusing to write"

    untouched_diffs = []
    wrong_field_diffs = []
    for key, b in before_by_slug.items():
        a = after_by_slug[key]
        if b == a:
            continue
        if key not in changed_slugs:
            untouched_diffs.append(key)
            continue
        # changed record: diff every top-level key except profile/sources, which get the
        # precise sub-diff below.
        b_keys = set(b.keys()) | set(a.keys())
        for k in b_keys:
            if k in ("profile", "sources"):
                continue
            if b.get(k) != a.get(k):
                wrong_field_diffs.append((key, k))
        # profile: every key except campaign_website must be identical; campaign_website
        # must be ABSENT in `a` (never merely changed to something else).
        bp, ap = (b.get("profile") or {}), (a.get("profile") or {})
        if "campaign_website" in ap:
            wrong_field_diffs.append((key, "profile.campaign_website still present"))
        for k in set(bp.keys()) | set(ap.keys()):
            if k == "campaign_website":
                continue
            if bp.get(k) != ap.get(k):
                wrong_field_diffs.append((key, f"profile.{k}"))
        # sources: must be a superset of before's sources, plus AT MOST the removed URL,
        # and preserve existing order/entries (list, not set, so dedupe-but-append only).
        b_sources = list(b.get("sources") or [])
        a_sources = list(a.get("sources") or [])
        if a_sources[:len(b_sources)] != b_sources:
            wrong_field_diffs.append((key, "sources: existing entries reordered/removed"))
        extra = a_sources[len(b_sources):]
        if len(extra) > 1:
            wrong_field_diffs.append((key, f"sources: gained {len(extra)} entries, expected <=1"))

    assert not untouched_diffs, f"{len(untouched_diffs)} UNTOUCHED record(s) changed anyway: {untouched_diffs[:5]}"
    assert not wrong_field_diffs, f"{len(wrong_field_diffs)} out-of-scope field change(s): {wrong_field_diffs[:5]}"


def main():
    dry = "--dry-run" in sys.argv
    with open(SCORECARD, encoding="utf-8") as f:
        sc = json.load(f)
    before = copy.deepcopy(sc)

    changed, counts = repair(sc)
    changed_slugs = {(c["slug"], c["state"]) for c in changed}

    print(f"{'='*70}\nfix-nonpersonal-campaign-websites.py{' [DRY RUN]' if dry else ''}")
    print(f"{'='*70}")
    print(f"{len(sc['candidates'])} total candidates; {len(changed)} record(s) repaired\n")
    print("by kind (removed from campaign_website, banked to sources):")
    for k, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {k:24s} {n:4d}")

    # the programmatic before/after diff -- the gate, not a report.
    verify_diff_or_die(before, sc, changed_slugs)
    print("\nDIFF VERIFIED: every changed record differs ONLY by "
          "profile.campaign_website (removed) + sources (<=1 URL appended); "
          "every other record is byte-for-byte identical.")

    if dry:
        print("\n[dry-run] no file written.")
        return 0

    with open(SCORECARD, "w", encoding="utf-8") as f:
        json.dump(sc, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"\nWrote {os.path.relpath(SCORECARD, REPO)}")
    print(f"\nsample of repaired records (first 10 of {len(changed)}):")
    for row in changed[:10]:
        print(f"  {row['slug']}@{row['state']:3s} [{row['kind']}] "
              f"-{row['removed_campaign_website']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
