#!/usr/bin/env python3
"""Proves strip-staff-fields.py removes only the two staff fields, nothing else.

Runs entirely against a scratch copy under a temp dir — never touches the real
repo's data/ or fxbg/commerce/data/. Checks:
  1. notes_internal is gone from every business afterward.
  2. notes is gone from every candidate (scorecard.json and a states file) afterward.
  3. Record counts are identical before and after, for every file.
  4. Every OTHER field on every record — including every `scores` field — is
     byte-for-byte identical before and after (we diff full records minus the
     stripped key).
  5. Record order is identical (same id/slug sequence).
  6. A data/lists/ file is left as it is, and one that holds a staff field stops the deploy.
  7. Missing-file and wrong-shape inputs make the script exit non-zero (so a
     broken checkout fails the deploy instead of publishing something wrong).
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import strip_staff_fields as strip  # noqa: E402  (module name has dashes on disk; see shim below)


def make_scratch_repo(base: Path) -> Path:
    repo = base / "repo"
    (repo / "fxbg" / "commerce" / "data").mkdir(parents=True)
    (repo / "data" / "states").mkdir(parents=True)

    businesses = {
        "schema_version": 1,
        "businesses": [
            {"id": "a", "slug": "biz-a", "name": "Biz A", "scores": {"x": 1}, "overall": "GREEN",
             "notes_internal": "staff eyes only: call back Tuesday"},
            {"id": "b", "slug": "biz-b", "name": "Biz B", "scores": {"x": 2}, "overall": "GRAY"},
            {"id": "c", "slug": "biz-c", "name": "Biz C", "scores": {"x": 3}, "overall": "RED",
             "notes_internal": ""},
        ],
    }
    (repo / "fxbg" / "commerce" / "data" / "businesses.json").write_text(json.dumps(businesses), encoding="utf-8")

    scorecard = {
        "meta": {"title": "t"},
        "categories": {"c1": "Category One"},
        "candidates": [
            {"id": 1, "slug": "cand-1", "name": "Cand One", "scores": {"total": 10}, "notes": "q0 HARD staff shorthand"},
            {"id": 2, "slug": "cand-2", "name": "Cand Two", "scores": {"total": 20}},
        ],
    }
    (repo / "data" / "scorecard.json").write_text(json.dumps(scorecard, indent=2), encoding="utf-8")

    va = {
        "meta": {"state": "VA", "count": 1},
        "candidates": [
            {"id": 3, "slug": "cand-3", "name": "Cand Three", "scores": {"total": 30}, "notes": "refuse_q0 archetype_curated"},
        ],
    }
    (repo / "data" / "states" / "va.json").write_text(json.dumps(va), encoding="utf-8")
    nc = {
        "meta": {"state": "NC", "count": 1},
        "candidates": [
            {"id": 4, "slug": "cand-4", "name": "Cand Four", "scores": {"total": 40}},
        ],
    }
    (repo / "data" / "states" / "nc.json").write_text(json.dumps(nc), encoding="utf-8")

    return repo


def record_without_key(rec: dict, key: str) -> dict:
    return {k: v for k, v in rec.items() if k != key}


def run() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo = make_scratch_repo(base)

        before_biz = json.loads((repo / "fxbg/commerce/data/businesses.json").read_text())
        before_sc = json.loads((repo / "data/scorecard.json").read_text())
        before_va = json.loads((repo / "data/states/va.json").read_text())
        before_nc = json.loads((repo / "data/states/nc.json").read_text())

        rc = strip.main(["strip-staff-fields.py", str(repo)])
        if rc != 0:
            bad.append(("exit code", rc))

        after_biz = json.loads((repo / "fxbg/commerce/data/businesses.json").read_text())
        after_sc = json.loads((repo / "data/scorecard.json").read_text())
        after_va = json.loads((repo / "data/states/va.json").read_text())
        after_nc = json.loads((repo / "data/states/nc.json").read_text())

        # 1. notes_internal gone from every business
        for b in after_biz["businesses"]:
            if "notes_internal" in b:
                bad.append(("notes_internal survived", b["slug"]))

        # 2. notes gone from every candidate, everywhere
        for c in after_sc["candidates"] + after_va["candidates"] + after_nc["candidates"]:
            if "notes" in c:
                bad.append(("notes survived", c["slug"]))

        # 3. record counts identical
        if len(after_biz["businesses"]) != len(before_biz["businesses"]):
            bad.append(("business count changed", len(before_biz["businesses"]), len(after_biz["businesses"])))
        if len(after_sc["candidates"]) != len(before_sc["candidates"]):
            bad.append(("scorecard candidate count changed",))
        if len(after_va["candidates"]) != len(before_va["candidates"]):
            bad.append(("va candidate count changed",))
        if len(after_nc["candidates"]) != len(before_nc["candidates"]):
            bad.append(("nc candidate count changed",))

        # 4. every other field, including every `scores` field, byte-identical
        for before, after, key in (
            (before_biz["businesses"], after_biz["businesses"], "notes_internal"),
            (before_sc["candidates"], after_sc["candidates"], "notes"),
            (before_va["candidates"], after_va["candidates"], "notes"),
            (before_nc["candidates"], after_nc["candidates"], "notes"),
        ):
            for b_rec, a_rec in zip(before, after):
                if record_without_key(b_rec, key) != a_rec:
                    bad.append(("record changed beyond the stripped field", b_rec.get("slug") or b_rec.get("id")))

        # also check top-level sibling keys (categories, meta, schema_version...) untouched
        if before_sc["categories"] != after_sc["categories"]:
            bad.append(("scorecard categories changed",))
        if before_sc["meta"] != after_sc["meta"]:
            bad.append(("scorecard meta changed",))
        if before_biz["schema_version"] != after_biz["schema_version"]:
            bad.append(("businesses schema_version changed",))

        # 5. record order identical (slug sequence)
        if [b["slug"] for b in before_biz["businesses"]] != [b["slug"] for b in after_biz["businesses"]]:
            bad.append(("business order changed",))
        if [c["slug"] for c in before_sc["candidates"]] != [c["slug"] for c in after_sc["candidates"]]:
            bad.append(("scorecard candidate order changed",))

        # explicitly re-assert every scoring field is present and unchanged
        for before, after in ((before_biz["businesses"], after_biz["businesses"]),):
            for b_rec, a_rec in zip(before, after):
                if a_rec["scores"] != b_rec["scores"] or a_rec.get("overall") != b_rec.get("overall"):
                    bad.append(("business scoring field changed", a_rec["slug"]))
        for before, after in (
            (before_sc["candidates"], after_sc["candidates"]),
            (before_va["candidates"], after_va["candidates"]),
            (before_nc["candidates"], after_nc["candidates"]),
        ):
            for b_rec, a_rec in zip(before, after):
                if a_rec["scores"] != b_rec["scores"]:
                    bad.append(("candidate scores field changed", a_rec["slug"]))

    # 6. data/lists/: clean files pass untouched, a staff field in one is refused
    with tempfile.TemporaryDirectory() as tmp_lists:
        repo = make_scratch_repo(Path(tmp_lists))
        lists = repo / "data" / "lists"
        lists.mkdir()
        clean = json.dumps({"meta": {"format": 1}, "candidates": [{"slug": "cand-3", "name": "Cand Three"}]})
        (lists / "va.json").write_text(clean, encoding="utf-8")
        if strip.main(["strip-staff-fields.py", str(repo)]) != 0 or (lists / "va.json").read_text() != clean:
            bad.append(("clean data/lists file was refused or changed",))
        (lists / "va.json").write_text(json.dumps({"candidates": [{"slug": "cand-3", "notes": "staff"}]}), encoding="utf-8")
        if strip.main(["strip-staff-fields.py", str(repo)]) == 0:
            bad.append(("staff field in data/lists was not refused",))

    # 7. missing-file / wrong-shape inputs fail loudly (non-zero), never silently publish
    with tempfile.TemporaryDirectory() as tmp2:
        empty_root = Path(tmp2)
        rc_missing = strip.main(["strip-staff-fields.py", str(empty_root)])
        if rc_missing == 0:
            bad.append(("missing-file case did not fail",))

    with tempfile.TemporaryDirectory() as tmp3:
        bad_shape_root = Path(tmp3)
        (bad_shape_root / "fxbg" / "commerce" / "data").mkdir(parents=True)
        (bad_shape_root / "data" / "states").mkdir(parents=True)
        (bad_shape_root / "fxbg/commerce/data/businesses.json").write_text(json.dumps({"no_businesses_key": True}))
        (bad_shape_root / "data/scorecard.json").write_text(json.dumps({"no_candidates_key": True}))
        (bad_shape_root / "data/states/zz.json").write_text(json.dumps({"candidates": []}))
        rc_bad_shape = strip.main(["strip-staff-fields.py", str(bad_shape_root)])
        if rc_bad_shape == 0:
            bad.append(("wrong-shape businesses.json did not fail",))

    for b in bad:
        print("FAIL", b)
    print("FAILED" if bad else "ok")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(run())
