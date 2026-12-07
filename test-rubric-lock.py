#!/usr/bin/env python3
"""test-rubric-lock.py — the RESOLUTE Citizen rubric shape, locked by the Principal.

Adam Johns, 2026-12-06 21:52 ET (Telegram 10642), on the per-level breakdown:
"Yeah your 10 category breakdown is excellent. Let's make it so going forward and
ensure we don't forget. Lock it in!"

THE LOCK
  * 13 categories exist in total. No official is graded on all 13.
  * Every official is graded on exactly 10, chosen by the level of the office:
      federal  6 shared + Border & Immigration, Self-Defense & 2A,
               Foreign Policy Restraint, Industry Capture & Sovereignty      (60 / 40)
      state    6 shared + Public Justice | Refuse Federal Overreach,
               Border & Immigration, Self-Defense & 2A                       (70 / 30)
      local    6 shared + Public Justice | Refuse State Overreach,
               Border & Immigration, Self-Defense & 2A                       (70 / 30)
  * Each category is 5 questions at 2 points: 10 categories = 100 points per rubric.

This test fails if data/scorecard.json stops matching that shape. Changing the shape is
the Principal's decision alone: change LOCK below only with his dated order quoted in
RUBRIC-LOCK.md, never to make a failing build pass.

    python3 test-rubric-lock.py        Exit 0 = locked shape intact. Exit 1 = broken.
"""
import json, os, sys

REPO = os.path.dirname(os.path.abspath(__file__))
SCORECARD = os.path.join(REPO, "data", "scorecard.json")

SHARED = ["sanctity_of_life", "biblical_marriage", "family_child_sovereignty",
          "christian_liberty", "economic_stewardship", "election_integrity"]
LOCK = {
    "federal": {"split": [60, 40], "pillar_a": SHARED,
                "pillar_b": ["border_immigration", "self_defense",
                             "foreign_policy_restraint", "industry_capture"]},
    "state": {"split": [70, 30], "pillar_a": SHARED + ["public_justice"],
              "pillar_b": ["refuse_federal_overreach", "border_immigration", "self_defense"]},
    "local": {"split": [70, 30], "pillar_a": SHARED + ["public_justice"],
              "pillar_b": ["refuse_state_overreach", "border_immigration", "self_defense"]},
}
ALL_13 = sorted({c for r in LOCK.values() for c in r["pillar_a"] + r["pillar_b"]})
FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n          {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def main():
    d = json.load(open(SCORECARD))
    rub = (d.get("meta") or {}).get("rubrics") or {}
    cats = d.get("categories") or []
    ids = sorted(c.get("id") or c.get("key") or "" for c in cats)

    check("the lock itself names 13 categories", len(ALL_13) == 13, str(ALL_13))
    check("data defines exactly the 13 locked categories", ids == ALL_13,
          f"data has {len(ids)}: extra={sorted(set(ids) - set(ALL_13))} missing={sorted(set(ALL_13) - set(ids))}")
    check("exactly three rubrics: federal, state, local", sorted(rub) == ["federal", "local", "state"], str(sorted(rub)))
    for level, want in LOCK.items():
        got = rub.get(level) or {}
        a, b = got.get("pillar_a") or [], got.get("pillar_b") or []
        check(f"{level}: graded on exactly 10 categories", len(a) + len(b) == 10 and len(set(a + b)) == 10,
              f"got {len(a)} + {len(b)}")
        check(f"{level}: first-pillar categories match the lock", sorted(a) == sorted(want["pillar_a"]),
              f"got {a}")
        check(f"{level}: second-pillar categories match the lock", sorted(b) == sorted(want["pillar_b"]),
              f"got {b}")
        check(f"{level}: weighting is {want['split'][0]}/{want['split'][1]}", got.get("split") == want["split"],
              f"got {got.get('split')}")
    for c in cats:
        cid = c.get("id") or c.get("key")
        n = len(c.get("questions") or [])
        check(f"{cid}: 5 questions", n == 5, f"got {n}")

    print(f"\n{'PASS' if not FAILS else 'FAIL'}: rubric lock, {len(FAILS)} broken")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
