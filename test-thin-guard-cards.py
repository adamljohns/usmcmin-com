#!/usr/bin/env python3
"""Regression test for thin-evidence grades on citizen.html and compare.html.

Runs the shipped JavaScript guard functions against every real record in
``data/states/*.json`` and compares their ``thin`` decision with the shipped
find-my-reps.html computeDisplay() implementation. It also proves that the two
card renderers call those functions and reports five real officials whose
formerly unconditional letter is now withheld.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))


def balanced(src, brace):
    depth = 0
    quote = None
    escape = False
    i = brace
    while i < len(src):
        ch = src[i]
        if quote:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                quote = None
        elif ch in ("'", '"', '`'):
            quote = ch
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise AssertionError("unbalanced JavaScript")


def function(src, name):
    start = src.find(f"function {name}(")
    if start < 0:
        raise AssertionError(f"missing function {name}")
    brace = src.find("{", start)
    return src[start:balanced(src, brace) + 1]


def variable(src, name):
    match = re.search(rf"var {re.escape(name)}\s*=\s*", src)
    if not match:
        raise AssertionError(f"missing variable {name}")
    start = match.start()
    pos = match.end()
    if src[pos] in "[{":
        close = balanced(src, pos) if src[pos] == "{" else None
        if close is None:
            raise AssertionError(f"unsupported array variable {name}")
        semi = src.find(";", close)
    else:
        semi = src.find(";", pos)
    return src[start:semi + 1]


def main():
    node = shutil.which("node")
    if not node:
        print("FAIL: node is required to run shipped card JavaScript")
        return 1

    fmr = open(os.path.join(ROOT, "find-my-reps.html"), encoding="utf-8").read()
    citizen = open(os.path.join(ROOT, "citizen.html"), encoding="utf-8").read()
    compare = open(os.path.join(ROOT, "compare.html"), encoding="utf-8").read()

    required_calls = {
        "citizen.html": "var display = computeCitizenCardDisplay(c, total);",
        "compare.html": "var display = computeCompareCardDisplay(c, t);",
    }
    for filename, call in required_calls.items():
        source = citizen if filename == "citizen.html" else compare
        if call not in source:
            raise AssertionError(f"{filename} does not use its thin guard in the card renderer")
        if "thin evidence, letter withheld" not in source:
            raise AssertionError(f"{filename} is missing the required plain tooltip")

    module = [function(citizen, "pyRound")]
    for name in ("POINTS_PER_TRUE", "CATEGORY_PILLARS", "MIN_ANSWERED_FOR_DYNAMIC_GRADE", "MIN_BACKED_FOR_GRADE"):
        module.append(variable(fmr, name))
    for name in ("calcTotalTiered", "letterGrade", "backedAnswerCount", "ownRecordCount", "computeDisplay"):
        module.append(function(fmr, name))
    # Rename page-local functions so both actual shipped implementations can run
    # in one Node module without one overwriting the other.
    for prefix, source, helper in (
        ("citizen", citizen, "computeCitizenCardDisplay"),
        ("compare", compare, "computeCompareCardDisplay"),
    ):
        parts = [function(source, "letterGrade"), function(source, "backedAnswerCount"), function(source, helper)]
        text = "\n".join(parts)
        text = re.sub(r"\bletterGrade\b", f"{prefix}LetterGrade", text)
        text = re.sub(r"\bbackedAnswerCount\b", f"{prefix}BackedAnswerCount", text)
        text = re.sub(rf"\b{helper}\b", f"{prefix}Display", text)
        module.append(text)
    module.append("module.exports={computeDisplay,citizenDisplay,compareDisplay};")

    candidates = []
    state_dir = os.path.join(ROOT, "data", "states")
    for filename in sorted(os.listdir(state_dir)):
        if filename.endswith(".json"):
            candidates.extend(json.load(open(os.path.join(state_dir, filename))).get("candidates", []))

    runner = r"""
const fs=require('fs'); const m=require(process.argv[2]);
const rows=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const out=[];
for (const c of rows) {
  const f=m.computeDisplay(c);
  const total={answered:f.answered,score:f.adjustedScore,pct:f.maxPossible?Math.max(0,Math.round(100*f.adjustedScore/f.maxPossible)):0,max_possible:f.maxPossible};
  const ci=m.citizenDisplay(c,total); const co=m.compareDisplay(c,total);
  out.push({name:c.name,state:c.state,slug:c.slug,fmr:f.thin,citizen:ci.thin,compare:co.thin,grade:f.grade,points:f.pct});
}
process.stdout.write(JSON.stringify(out));
"""
    with tempfile.TemporaryDirectory() as tmp:
        mod = os.path.join(tmp, "guards.js")
        run = os.path.join(tmp, "run.js")
        data = os.path.join(tmp, "records.json")
        open(mod, "w", encoding="utf-8").write("\n\n".join(module))
        open(run, "w", encoding="utf-8").write(runner)
        json.dump(candidates, open(data, "w", encoding="utf-8"))
        proc = subprocess.run([node, run, mod, data], text=True, capture_output=True, timeout=120)
        if proc.returncode:
            print(proc.stderr[-4000:])
            return 1
        rows = json.loads(proc.stdout)

    mismatches = [r for r in rows if r["fmr"] != r["citizen"] or r["fmr"] != r["compare"]]
    thin = [r for r in rows if r["fmr"]]
    if mismatches:
        print(f"FAIL: {len(mismatches)} thin-decision mismatch(es)")
        for row in mismatches[:20]:
            print(" ", row)
        return 1
    if len(thin) < 5:
        print(f"FAIL: expected at least five thin records; found {len(thin)}")
        return 1

    print(f"PASS: citizen.html and compare.html match find-my-reps.html for all {len(rows):,} real records.")
    print(f"PASS: {len(thin):,} officials' citizen cards now withhold the formerly unconditional letter.")
    print("Five examples that showed a letter before and now show a dash:")
    for row in thin[:5]:
        print(f"  - {row['name']} ({row.get('state') or '—'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
