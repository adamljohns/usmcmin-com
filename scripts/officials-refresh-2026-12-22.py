#!/usr/bin/env python3
"""officials-refresh-2026-12-22.py — apply the officials refresh after the
November 3, 2026 election.

Reads  refinements/officials-refresh-2026-12-22.json
Writes data/scorecard.json   (then run build-data.py and the usual build)

What it does
  1. updates[]  office, district, status, candidacy status, next election date,
                contact details and portrait links on existing records. Every
                entry carries the old value ("was"). A field is written only
                when it still holds that old value; anything changed on main
                since then is left alone and reported.
  2. add_now[]  people already in office, plus newly elected statewide officers,
                who had no page. They are added with no answers and no grade.

What it never does: touch scores, footnotes, answer_footnotes, claims or notes
on an existing record. The script checks this itself and stops if it would.
add_later in the JSON is for a later round. Its seated_house[] members are already
in office and are left out only because scorecard.json is close to its size limit;
--with-seated-house adds them once the file has room.

Safe to run again: a second run changes nothing.

    python3 scripts/officials-refresh-2026-12-22.py            # dry run
    python3 scripts/officials-refresh-2026-12-22.py --apply
    python3 scripts/officials-refresh-2026-12-22.py --plan va-local-refresh-2026-12-22.json --apply
"""
import copy
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from tier_classify import classify_office_tier  # noqa: E402

SCORECARD = os.path.join(REPO, 'data', 'scorecard.json')
PLAN = os.path.join(REPO, 'refinements', 'officials-refresh-2026-12-22.json')
if '--plan' in sys.argv:   # another change file in the same format, e.g. the Virginia local one
    PLAN = os.path.join(REPO, 'refinements', os.path.basename(sys.argv[sys.argv.index('--plan') + 1]))
GRADED = ('scores', 'footnotes', 'answer_footnotes', 'claims', 'notes')
ALLOWED = {'office', 'jurisdiction', 'district', 'status', 'candidacy_status', 'website', 'photo'}

N, X = None, 'N/A'
STATE_MASK = {
    'sanctity_of_life': [N] * 5, 'biblical_marriage': [N] * 5,
    'family_child_sovereignty': [N] * 5, 'christian_liberty': [N] * 5,
    'economic_stewardship': [N, X, N, N, N], 'election_integrity': [N] * 5,
    'border_immigration': [N] * 5, 'self_defense': [N] * 5,
    'foreign_policy_restraint': [X] * 5, 'industry_capture': [X] * 5,
    'public_justice': [N] * 5, 'refuse_federal_overreach': [N] * 5,
    'refuse_state_overreach': [X] * 5,
}

# Same questions apply / do not apply as on the existing ungraded local records.
LOCAL_MASK = {
    'sanctity_of_life': [N, N, X, X, X], 'biblical_marriage': [N, X, N, X, N],
    'family_child_sovereignty': [N, N, N, X, X], 'christian_liberty': [N, X, N, N, N],
    'economic_stewardship': [X, X, N, X, X], 'election_integrity': [N, N, X, X, N],
    'border_immigration': [X, N, N, X, X], 'self_defense': [N, N, X, X, X],
    'foreign_policy_restraint': [X] * 5, 'industry_capture': [X] * 5,
    'public_justice': [N] * 5, 'refuse_federal_overreach': [X] * 5,
    'refuse_state_overreach': [N] * 5,
}

FEDERAL_NA = ('public_justice', 'refuse_federal_overreach', 'refuse_state_overreach')


def digest(c):
    return hashlib.sha256(json.dumps([c.get(k) for k in GRADED], sort_keys=True).encode()).hexdigest()


def main():
    apply = '--apply' in sys.argv
    sc = json.load(open(SCORECARD, encoding='utf-8'))
    plan = json.load(open(PLAN, encoding='utf-8'))
    cands = sc['candidates']
    by_id = {(c.get('state'), c['slug'], str(c['id'])): c for c in cands}
    before = {id(c): (digest(c), classify_office_tier(c)) for c in cands}

    changed = fields = already = 0
    conflicts, missing = [], []
    for u in plan['updates']:
        c = by_id.get((u['state'], u['slug'], str(u['id'])))
        if c is None:
            missing.append(f"{u['state']} {u['slug']}")
            continue
        prof = c.get('profile')
        if prof is None:
            prof = c['profile'] = {}
        n = 0
        for part, target in (('set', c), ('profile', prof)):
            for k, new in u[part].items():
                if part == 'set' and k not in ALLOWED:
                    raise SystemExit(f'STOP: field {k!r} is not one this script may write')
                cur, old = target.get(k), u['was'][part].get(k)
                if cur == new:
                    already += 1
                elif cur == old or (cur in (None, '') and old in (None, '')):
                    if new is None and part == 'profile':
                        target.pop(k, None)      # absent reads the same as null
                    else:
                        target[k] = copy.deepcopy(new)
                    n += 1
                else:
                    conflicts.append(f"{u['state']} {u['slug']} {k}: expected {old!r}, found {cur!r}")
        if n:
            src = c.get('sources') or []
            c['sources'] = src + [s for s in u['sources'] if s not in src]
            changed += 1
            fields += n

    slugs = {(c.get('state'), c['slug']) for c in cands}
    next_id = max(c['id'] for c in cands if isinstance(c['id'], int)) + 1
    added = 0
    adding = list(plan['add_now'])
    if '--with-seated-house' in sys.argv and plan.get('add_later'):
        adding += plan['add_later']['seated_house']
    for r in adding:
        if (r['state'], r['slug']) in slugs:
            continue
        rec = copy.deepcopy(r)
        rec['scores'] = ({k: [X if k in FEDERAL_NA else N] * 5 for k in STATE_MASK} if r['level'] == 'federal'
                         else copy.deepcopy(LOCAL_MASK if r['level'] == 'local' else STATE_MASK))
        rec['id'] = next_id
        next_id += 1
        cands.append(rec)
        added += 1

    # Guards: no graded content and no grading level may move.
    bad = [c['slug'] for c in cands if id(c) in before and digest(c) != before[id(c)][0]]
    tier = [f"{c['state']} {c['slug']}: {before[id(c)][1]} -> {classify_office_tier(c)} ({c['office']})"
            for c in cands if id(c) in before and classify_office_tier(c) != before[id(c)][1]]
    wrong_new = [c['slug'] for c in cands if id(c) not in before and classify_office_tier(c) != c['level']]
    if bad or tier or wrong_new:
        print('STOP: grading content or level would change', bad[:5], tier[:20], wrong_new[:10])
        return 1

    print(f"{'APPLY' if apply else 'DRY RUN'}: {changed} records changed ({fields} fields), "
          f"{already} fields already current, {added} records added, "
          f"{len(conflicts)} left alone (changed since), {len(missing)} not found")
    for x in (conflicts + missing)[:60]:
        print('  ', x)
    if apply and (changed or added):
        out = json.dumps(sc, indent=2, ensure_ascii=False) + '\n'
        mb = len(out.encode('utf-8')) / 1e6
        if mb > 97.5:
            raise SystemExit(f'STOP: scorecard.json would be {mb:.1f} MB')
        tmp = SCORECARD + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(out)
        os.replace(tmp, SCORECARD)
        print(f'wrote scorecard.json, {mb:.2f} MB')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
