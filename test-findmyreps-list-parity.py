#!/usr/bin/env python3
"""test-findmyreps-list-parity.py — find-my-reps.html's own grade/letter display
must always agree with the grade/letter the SAME official's own profile page
shows. This is a parity guard, not a scoring test: it extracts the actual
JavaScript functions that compute the results-list chip from find-my-reps.html
(calcTotalTiered, letterGrade, backedAnswerCount, ownRecordCount,
computeDisplay, plus the precomputed office_tier in data/states/*.json, the
CATEGORY_PILLARS table and the
MIN_ANSWERED/MIN_BACKED constants), runs them for real under Node against
data/scorecard.json, and compares the result against each candidate's actual
rendered candidates/<state>/<slug>.html page.

WHY THIS TEST EXISTS (CID: findmyreps-ship-1208, 2026-12-08): the list page
used to carry its own, independent grading logic (raw True/False sum, no
thin-evidence guard, no score_adjustments). It silently drifted from the
profile-page backend (generate-profiles.py) until 4,907 of 9,767 candidates
(50.2%) showed a different letter on the list than on their own page. The fix
ported the backend's logic into the list page's JS. Nothing in the repo
enforces that the two stay in sync going forward except this test — it reads
the SHIPPED JS text out of find-my-reps.html (not a hand-maintained copy), so
a future edit to either file that breaks parity fails this test, loudly, with
the offending official named.

Requires a `node` binary on PATH (the list page's logic is JavaScript; there
is no way to check it without running it). If node is missing, this FAILS
(not skips) — a parity guard you cannot run is not a parity guard.

    python3 test-findmyreps-list-parity.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.abspath(__file__))
FIND_MY_REPS = os.path.join(REPO, "find-my-reps.html")
STATES_DIR = os.path.join(REPO, "data", "states")
CANDIDATES_DIR = os.path.join(REPO, "candidates")

FUNCTIONS_NEEDED = [
    "calcTotalTiered",
    "letterGrade",
    "backedAnswerCount",
    "ownRecordCount",
    "computeDisplay",
]
VARS_NEEDED = [
    "POINTS_PER_TRUE",
    "CATEGORY_PILLARS",
    "MIN_ANSWERED_FOR_DYNAMIC_GRADE",
    "MIN_BACKED_FOR_GRADE",
]

CHIP_RE = re.compile(
    r'<span class="prof-score-chip"[^>]*>\s*'
    r'<span class="psc-letter">([^<]*)</span><span class="psc-sep">[^<]*</span>'
    r'<span class="psc-pts">(\d+)</span>'
)
NOT_SCORED_RE = re.compile(r"Not scored yet")

# 2026-12-08 (MBP-1208-WV-INFERRED): the profile page's own "Documented to
# <name>'s own record" sentence (generate-profiles.py's own_record_html) uses
# the SAME documented_own_record_count()/ownRecordCount() split this fault
# touched -- a future edit to either implementation's kind-exclusion list
# could silently drift the two apart again (exactly what happened to grade
# parity before this test existed). Extract "N of M answered questions" from
# the rendered page and compare against the list page's own computeDisplay().
OWN_RECORD_RE = re.compile(r"own record:</strong>\s*(\d+) of (\d+) answered questions")


def _find_script_with(html, needle):
    for m in re.finditer(r"<script>(.*?)</script>", html, re.S):
        if needle in m.group(1):
            return m.group(1)
    return None


def _extract_balanced(src, start_at_brace):
    """From an index sitting on '{' (or '['), return the matching closing
    index using simple depth counting. Good enough for this file: none of
    the extracted functions/vars contain a brace or bracket character inside
    a string, regex, or comment that would confuse the count (verified by
    hand against the real file when this test was written)."""
    open_ch = src[start_at_brace]
    close_ch = {"{": "}", "[": "]"}[open_ch]
    depth = 0
    i = start_at_brace
    while i < len(src):
        if src[i] == open_ch:
            depth += 1
        elif src[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise AssertionError(f"unbalanced {open_ch!r} starting at {start_at_brace}")


def extract_function(src, name):
    idx = src.find(f"function {name}(")
    if idx == -1:
        raise AssertionError(f"could not find `function {name}(` in find-my-reps.html")
    brace = src.find("{", idx)
    end = _extract_balanced(src, brace)
    return src[idx : end + 1]


def extract_var(src, name):
    m = re.search(rf"var {re.escape(name)}\s*=\s*", src)
    if not m:
        raise AssertionError(f"could not find `var {name} =` in find-my-reps.html")
    rest = src[m.end():]
    first = rest[0]
    if first in ("{", "["):
        end = _extract_balanced(rest, 0)
        value_src = rest[: end + 1]
    else:
        semi = rest.find(";")
        if semi == -1:
            raise AssertionError(f"no terminating ';' for `var {name}`")
        value_src = rest[:semi]
    return f"var {name} = {value_src};"


def build_js_module(html):
    script = _find_script_with(html, "function computeDisplay(")
    if script is None:
        raise AssertionError("no <script> block in find-my-reps.html defines computeDisplay()")
    parts = [extract_var(script, v) for v in VARS_NEEDED]
    parts += [extract_function(script, f) for f in FUNCTIONS_NEEDED]
    parts.append(
        "module.exports = { calcTotalTiered, letterGrade, "
        "backedAnswerCount, ownRecordCount, computeDisplay };"
    )
    return "\n\n".join(parts)


RUNNER_JS = r"""
const fs = require('fs');
const path = require('path');
const m = require(process.argv[2]);
const builtDataPath = process.argv[3];
const data = JSON.parse(fs.readFileSync(builtDataPath, 'utf8'));
const out = [];
for (const c of data.candidates) {
  if (!c.slug) continue;
  let disp;
  try {
    disp = m.computeDisplay(c);
  } catch (e) {
    out.push({ name: c.name, state: c.state, error: String(e) });
    continue;
  }
  out.push({
    name: c.name,
    state: (c.state || 'us').toLowerCase(),
    slug: c.slug,
    grade: disp.unscored ? null : disp.grade,
    pct: disp.pct,
    ownRecord: disp.ownRecord,
    answered: disp.answered,
  });
}
process.stdout.write(JSON.stringify(out));
"""


def ground_truth(state, slug):
    path = os.path.join(CANDIDATES_DIR, state, f"{slug}.html")
    try:
        with open(path, encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        return "NO_PAGE", None, None, None
    m = CHIP_RE.search(html)
    own = OWN_RECORD_RE.search(html)
    own_pair = (int(own.group(1)), int(own.group(2))) if own else None
    if m:
        return "OK", m.group(1), int(m.group(2)), own_pair
    if NOT_SCORED_RE.search(html):
        return "OK", None, 0, own_pair
    return "UNPARSEABLE", None, None, None


def main():
    node = shutil.which("node")
    if not node:
        print("FAIL: `node` not found on PATH — this parity guard cannot run without it.")
        print("      Install Node (any recent version) to run this test.")
        return 1

    with open(FIND_MY_REPS, encoding="utf-8") as f:
        html = f.read()
    js_module = build_js_module(html)

    with tempfile.TemporaryDirectory() as tmp:
        module_path = os.path.join(tmp, "fmr_parity_module.js")
        runner_path = os.path.join(tmp, "fmr_parity_runner.js")
        with open(module_path, "w", encoding="utf-8") as f:
            f.write(js_module)
        with open(runner_path, "w", encoding="utf-8") as f:
            f.write(RUNNER_JS)

        built_candidates = []
        for filename in sorted(os.listdir(STATES_DIR)):
            if not filename.endswith(".json"):
                continue
            with open(os.path.join(STATES_DIR, filename), encoding="utf-8") as f:
                built_candidates.extend(json.load(f).get("candidates", []))
        built_path = os.path.join(tmp, "built-candidates.json")
        with open(built_path, "w", encoding="utf-8") as f:
            json.dump({"candidates": built_candidates}, f, ensure_ascii=False)

        proc = subprocess.run(
            [node, runner_path, module_path, built_path],
            capture_output=True, text=True, timeout=120,
        )
        if proc.returncode != 0:
            print("FAIL: the extracted find-my-reps.html JS did not run under node.")
            print(proc.stderr[-4000:])
            return 1
        rows = json.loads(proc.stdout)

    total = 0
    mismatches = []
    own_record_mismatches = []
    no_page = 0
    js_errors = []
    for row in rows:
        if row.get("error"):
            js_errors.append(row)
            continue
        status, gt_grade, gt_pct, gt_own = ground_truth(row["state"], row["slug"])
        if status == "NO_PAGE":
            no_page += 1
            continue
        if status == "UNPARSEABLE":
            mismatches.append((row["name"], row["state"], "profile page unparseable", None, None, None))
            continue
        total += 1
        if row["grade"] != gt_grade:
            mismatches.append((row["name"], row["state"], row["grade"], row["pct"], gt_grade, gt_pct))
        # Own-record parity (MBP-1208-WV-INFERRED): only checked when the profile page
        # actually rendered the "Documented to own record" sentence (gt_own is not None
        # -- unscored/zero-answered candidates render neither surface's version of it).
        if gt_own is not None and (row.get("ownRecord"), row.get("answered")) != gt_own:
            own_record_mismatches.append(
                (row["name"], row["state"], row.get("ownRecord"), row.get("answered"), gt_own[0], gt_own[1])
            )

    print(f"  checked {total} candidates with a generated profile page "
          f"({no_page} had no page on disk, {len(js_errors)} raised a JS error)")
    for e in js_errors[:10]:
        print(f"  FAIL  {e['name']} ({e.get('state')}): computeDisplay() threw: {e['error']}")

    if mismatches:
        print(f"\nFAIL: {len(mismatches)} official(s) show a different grade on the "
              f"results list than on their own profile page:")
        for name, state, list_grade, list_pct, profile_grade, profile_pct in mismatches[:25]:
            print(f"  FAIL  {name} ({state}): list says {list_grade!r} ({list_pct}), "
                  f"profile says {profile_grade!r} ({profile_pct})")
        if len(mismatches) > 25:
            print(f"  ... and {len(mismatches) - 25} more")
        return 1

    if own_record_mismatches:
        print(f"\nFAIL: {len(own_record_mismatches)} official(s) show a different "
              f"'documented to own record' count on the results list than on their own "
              f"profile page:")
        for name, state, list_own, list_ans, profile_own, profile_ans in own_record_mismatches[:25]:
            print(f"  FAIL  {name} ({state}): list says {list_own}/{list_ans}, "
                  f"profile says {profile_own}/{profile_ans}")
        if len(own_record_mismatches) > 25:
            print(f"  ... and {len(own_record_mismatches) - 25} more")
        return 1

    print(f"\nPASS: list-page grade matches the profile page for all {total} candidates, "
          f"0 disagreements. Own-record count also matches for all candidates where the "
          f"profile page renders it.")
    return 0 if not js_errors else 1


if __name__ == "__main__":
    sys.exit(main())
