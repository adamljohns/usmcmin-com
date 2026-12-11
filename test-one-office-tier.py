#!/usr/bin/env python3
"""Regression guards for the single federal/state/local classifier.

The Python build decides each record's office_tier once.  Browser pages consume
that built value; they must never grow another free-text office classifier.
The search list and generated profile page must publish the same grade for every
record.
"""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile

from tier_classify import classify_office_tier

ROOT = os.path.dirname(os.path.abspath(__file__))
VALID = {'federal', 'state', 'local'}
FAILS = []


def check(label, ok, detail=''):
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f"\n          {detail}" if detail and not ok else ''))
    if not ok:
        FAILS.append(label)


def source_definitions():
    found = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {'.git', 'node_modules', '__pycache__'}]
        for name in filenames:
            if not name.endswith('.py') or name.startswith('test-'):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, ROOT)
            try:
                tree = ast.parse(open(path, encoding='utf-8').read(), filename=path)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == 'classify_office_tier':
                    found.append((rel, node.lineno))
    return found


CHIP_RE = re.compile(
    r'<span class="prof-score-chip"[^>]*>\s*'
    r'<span class="psc-letter">([^<]*)</span><span class="psc-sep">[^<]*</span>'
    r'<span class="psc-pts">(\d+)</span>'
)
NOT_SCORED_RE = re.compile(r'Not scored yet')


def profile_grade(state, slug):
    path = os.path.join(ROOT, 'candidates', state, f'{slug}.html')
    try:
        html = open(path, encoding='utf-8').read()
    except FileNotFoundError:
        return None
    match = CHIP_RE.search(html)
    if match:
        return match.group(1), int(match.group(2))
    if NOT_SCORED_RE.search(html):
        return None, 0
    return 'UNPARSEABLE', None


def main():
    defs = source_definitions()
    check('classify_office_tier is defined exactly once', len(defs) == 1 and defs[0][0] == 'tier_classify.py', str(defs))

    consumers = [
        'generate-profiles.py', 'refine-records.py', 'apply-tier-applicability.py',
        'backfill-v5-new-categories.py', 'build-data.py', 'build-search-index.py',
        'build-national-map.py',
    ]
    for name in consumers:
        text = open(os.path.join(ROOT, name), encoding='utf-8').read()
        check(f'{name} imports the shared classifier',
              'from tier_classify import' in text and 'classify_office_tier' in text)

    for name in ('find-my-reps.html', 'citizen.html', 'compare.html'):
        text = open(os.path.join(ROOT, name), encoding='utf-8').read()
        check(f'{name} has no JavaScript office classifier', 'classifyOfficeTier' not in text)
        check(f'{name} consumes built office_tier', 'office_tier' in text)

    fixtures = [
        ({'office_tier': 'federal', 'office': 'Board of Supervisors', 'level': 'local'}, 'federal',
         'explicit office_tier wins'),
        ({'office': 'Board of Supervisors — District 1', 'level': 'local'}, 'local',
         'Board of Supervisors is local'),
        ({'office': 'President of the Board of Supervisors — District 8', 'level': 'local'}, 'local',
         'President of a local board is not federal'),
        ({'office': 'Board of Aldermen — Ward 1', 'level': 'local'}, 'local',
         'Board of Aldermen is local'),
        ({'office': 'Common Council President — District 12', 'level': 'local'}, 'local',
         'Common Council is local'),
        ({'office': 'DC Council, At-Large', 'level': 'local'}, 'local',
         'DC Council is local in this dataset'),
        ({'office': 'Supervisor of Elections, Brevard County', 'level': 'local'}, 'local',
         'Supervisor of Elections is local'),
        ({'office': 'Clerk of the Circuit Court and Comptroller, Brevard County', 'level': 'local'}, 'local',
         'Clerk of the Circuit Court is local'),
        ({'office': 'Tax Collector, Brevard County', 'level': 'local'}, 'local',
         'Tax Collector is local'),
        ({'office': 'Property Appraiser, Brevard County', 'level': 'local'}, 'local',
         'Property Appraiser is local'),
        ({'office': 'President of the Senate', 'level': 'state'}, 'state',
         'state Senate president is state'),
        ({'office': 'Former President pro tempore of the Oklahoma Senate', 'level': 'state'}, 'state',
         'state Senate president pro tempore is state'),
        ({'office': 'Governor of Maryland (2028 presidential talk)', 'level': 'state'}, 'state',
         'presidential narrative does not override a state title'),
        ({'office': 'Unrecognized local body title', 'level': 'local'}, 'local',
         'unrecognized title falls back to record local level'),
        ({'office': 'Unrecognized state body title', 'level': 'state'}, 'state',
         'unrecognized title falls back to record state level'),
    ]
    for record, expected, label in fixtures:
        check(label, classify_office_tier(record) == expected,
              f"got {classify_office_tier(record)!r}")

    master = json.load(open(os.path.join(ROOT, 'data', 'scorecard.json'), encoding='utf-8'))
    by_state = {}
    for candidate in master['candidates']:
        by_state.setdefault((candidate.get('state') or '').lower(), []).append(candidate)

    built_count = 0
    built_bad = []
    for state, source_rows in by_state.items():
        path = os.path.join(ROOT, 'data', 'states', f'{state}.json')
        if not os.path.exists(path):
            built_bad.append((state, 'missing state file'))
            continue
        built_rows = json.load(open(path, encoding='utf-8')).get('candidates', [])
        if len(built_rows) != len(source_rows):
            built_bad.append((state, f'count {len(built_rows)} != {len(source_rows)}'))
            continue
        for source, built in zip(source_rows, built_rows):
            built_count += 1
            expected = classify_office_tier(source)
            if built.get('slug') != source.get('slug') or built.get('office_tier') != expected or expected not in VALID:
                built_bad.append((source.get('slug'), expected, built.get('office_tier')))
    check(f'build-data wrote one valid shared tier for all {built_count} records',
          not built_bad and built_count == len(master['candidates']), str(built_bad[:10]))

    # The refinement engine must accept a local-only rubric cell for a real
    # San Francisco Board of Supervisors row.  Dry-run proves the shared tier
    # reaches the engine without changing scorecard.json.
    with tempfile.TemporaryDirectory() as tmp:
        dossier_path = os.path.join(tmp, 'sf-board-local-cell.json')
        with open(dossier_path, 'w', encoding='utf-8') as f:
            json.dump({
                '_meta': {'author': 'test', 'date': '2026-12-11'},
                'records': {
                    'connie-chan-sf': {
                        'evidence': {
                            'refuse_state_overreach': {
                                '0': {'v': None, 'src': [], 'note': 'classification regression fixture'}
                            }
                        }
                    }
                }
            }, f)
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, 'refine-records.py'), dossier_path, '--dry-run'],
            cwd=ROOT, capture_output=True, text=True, timeout=120,
        )
        refine_output = proc.stdout + proc.stderr
        check('refine-records accepts a local cell for San Francisco Board of Supervisors',
              proc.returncode == 0 and 'connie-chan-sf' in refine_output and 'local' in refine_output
              and 'out-of-tier' not in refine_output,
              refine_output[-2000:])

    search = json.load(open(os.path.join(ROOT, 'data', 'search-index.json'), encoding='utf-8'))
    parity_bad = []
    for row in search['rows']:
        profile = profile_grade(row['st'], row['s'])
        if profile is None:
            parity_bad.append((row['s'], 'missing profile'))
            continue
        # Profile pages show absolute adjusted points for thin records (em dash),
        # dynamic percentage for graded records, and no chip when unanswered.
        if row['lg'] == '—' and row['ans'] == 0 and row['ts'] == 0:
            list_display = (None, 0)
        elif row['lg'] == '—':
            list_display = ('—', max(0, min(100, row['ts'])))
        else:
            list_display = (row['lg'], max(0, min(100, row['pct'])))
        if profile != list_display:
            parity_bad.append((row['s'], row['n'], row['tr'], list_display, profile))
    check(f'search list and profile page agree for all {len(search["rows"])} records',
          not parity_bad and len(search['rows']) == len(master['candidates']), str(parity_bad[:10]))

    print(f"\n{'PASS' if not FAILS else 'FAIL'}: one-office-tier, {len(FAILS)} broken")
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
