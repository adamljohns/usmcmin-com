#!/usr/bin/env python3
"""Deploy-time staff-field strip (D02, Principal 2026-12-06 / Max design 2026-12-08).

Runs ONLY against the CI job's checked-out working tree, after `actions/checkout`
and BEFORE the rclone sync to R2. It never touches the git-tracked source files on
any developer's machine, and it is never committed back — the pipelines keep
writing `notes_internal` / `notes` exactly as they do today. This script strips
those two staff-only fields from the *copy about to be published* so the live
bucket never carries them.

Fields removed, from the files actually served to the public:
  - fxbg/commerce/data/businesses.json  -> each business's `notes_internal`
  - data/scorecard.json                 -> each candidate's `notes`
  - data/states/*.json                  -> each candidate's `notes`
  - data/scorecard/*.json               -> each candidate's `notes` (the master's own files, which the
                                           workflow also keeps out of the sync: two locks, not one)

data/lists/*.json (the small copies pages load first) are built from a list of allowed
fields and hold neither one. This script checks that and stops the deploy if it is ever untrue.

Every other key, value, and record order is left exactly as read. No scoring
field, no candidate/business count, nothing else is touched. If a target file
is missing, has the wrong shape, or the JSON won't parse, this script exits
non-zero so the calling workflow step fails instead of publishing an
unstripped (or worse, corrupted) file.

Usage:
    python3 strip-staff-fields.py [repo-root]

Exits 0 and prints one summary line per file on success. Exits 1 on any
problem, with the problem on stderr.
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

BUSINESSES_REL = "fxbg/commerce/data/businesses.json"
SCORECARD_REL = "data/scorecard.json"
STATES_GLOB = "data/states/*.json"
LISTS_GLOB = "data/lists/*.json"
MASTER_GLOB = "data/scorecard/*.json"
MASTER_HEAD = "_head.json"


def strip_field_from_list(records: list, field: str) -> int:
    """Delete `field` from every dict in `records`, in place. Returns count removed."""
    removed = 0
    for rec in records:
        if not isinstance(rec, dict):
            raise ValueError(f"expected a dict record, got {type(rec).__name__}")
        if field in rec:
            del rec[field]
            removed += 1
    return removed


def strip_businesses(path: Path) -> tuple[int, int, int]:
    """Returns (business_count, removed_count, before_count) for businesses.json."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if "businesses" not in data or not isinstance(data["businesses"], list):
        raise ValueError(f"{path}: no 'businesses' list — refusing to touch an unexpected shape")
    before_count = len(data["businesses"])
    removed = strip_field_from_list(data["businesses"], "notes_internal")
    after_count = len(data["businesses"])
    if after_count != before_count:
        raise ValueError(f"{path}: record count changed ({before_count} -> {after_count})")
    path.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return after_count, removed, before_count


def strip_candidates_notes(path: Path) -> tuple[int, int, int]:
    """Returns (candidate_count, removed_count, before_count) for scorecard.json or a states/*.json file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if "candidates" not in data or not isinstance(data["candidates"], list):
        raise ValueError(f"{path}: no 'candidates' list — refusing to touch an unexpected shape")
    before_count = len(data["candidates"])
    removed = strip_field_from_list(data["candidates"], "notes")
    after_count = len(data["candidates"])
    if after_count != before_count:
        raise ValueError(f"{path}: record count changed ({before_count} -> {after_count})")
    # data/scorecard.json ships pretty-printed (indent=2) in this repo; data/states/*.json
    # ships compact. Match whichever style the file already used so we don't balloon or
    # shrink a file's shape for reasons unrelated to the field we're removing.
    pretty = path.name == "scorecard.json"
    if pretty:
        out = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    else:
        out = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path.write_text(out, encoding="utf-8")
    return after_count, removed, before_count


def check_list_file(path: Path) -> int:
    """Returns the candidate count of a data/lists/ file; raises if a staff field is in it."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if "candidates" not in data or not isinstance(data["candidates"], list):
        raise ValueError(f"{path}: no 'candidates' list — refusing to publish an unexpected shape")
    for rec in data["candidates"]:
        if "notes" in rec or "notes_internal" in rec:
            raise ValueError(f"{path}: staff-only field on {rec.get('slug')} — fix build_list_record() in build-data.py")
    return len(data["candidates"])


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path.cwd()

    businesses_path = root / BUSINESSES_REL
    scorecard_path = root / SCORECARD_REL
    state_paths = sorted(Path(p) for p in glob.glob(str(root / STATES_GLOB)))

    if not businesses_path.is_file():
        print(f"strip-staff-fields: missing {businesses_path}", file=sys.stderr)
        return 1
    if not scorecard_path.is_file():
        print(f"strip-staff-fields: missing {scorecard_path}", file=sys.stderr)
        return 1
    if not state_paths:
        print(f"strip-staff-fields: no files matched {root / STATES_GLOB}", file=sys.stderr)
        return 1

    try:
        count, removed, before = strip_businesses(businesses_path)
        print(f"ok  {businesses_path.relative_to(root)}  {before} businesses, {removed} notes_internal removed, {count} after")

        count, removed, before = strip_candidates_notes(scorecard_path)
        scorecard_count = count
        print(f"ok  {scorecard_path.relative_to(root)}  {before} candidates, {removed} notes removed, {count} after")

        total_states_removed = 0
        total_states_candidates = 0
        for sp in state_paths:
            count, removed, before = strip_candidates_notes(sp)
            if count != before:
                raise ValueError(f"{sp}: candidate count changed")
            total_states_removed += removed
            total_states_candidates += count
        master_paths = [Path(p) for p in sorted(glob.glob(str(root / MASTER_GLOB))) if Path(p).name != MASTER_HEAD]
        if master_paths:
            master = [strip_candidates_notes(mp) for mp in master_paths]
            if sum(m[0] for m in master) != scorecard_count:
                raise ValueError(f"data/scorecard/ holds {sum(m[0] for m in master)} candidates, scorecard.json {scorecard_count}")
            print(f"ok  {len(master_paths)} data/scorecard/*.json files  {sum(m[0] for m in master)} candidates total, "
                  f"{sum(m[1] for m in master)} notes removed")

        list_paths = sorted(Path(p) for p in glob.glob(str(root / LISTS_GLOB)))
        if list_paths:
            total = sum(check_list_file(lp) for lp in list_paths)
            print(f"ok  {len(list_paths)} data/lists/*.json files  {total} candidates total, no staff fields")

        print(f"ok  {len(state_paths)} data/states/*.json files  {total_states_candidates} candidates total, {total_states_removed} notes removed")
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"strip-staff-fields: FAILED: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
